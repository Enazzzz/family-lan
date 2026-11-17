package lan.rails;

import org.bukkit.Bukkit;
import org.bukkit.GameMode;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.Sound;
import org.bukkit.World;
import org.bukkit.block.Block;
import org.bukkit.enchantments.Enchantment;
import org.bukkit.entity.Entity;
import org.bukkit.entity.Player;
import org.bukkit.entity.minecart.HopperMinecart;
import org.bukkit.entity.minecart.PoweredMinecart;
import org.bukkit.entity.minecart.StorageMinecart;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.player.PlayerAnimationEvent;
import org.bukkit.inventory.ItemStack;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.potion.PotionEffect;
import org.bukkit.potion.PotionEffectType;
import org.bukkit.util.Vector;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Iterator;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;

/**
 * Chest, hopper, and furnace minecarts keep their chunk working, those carts
 * can take an aligned nether portal, and nether-roof bedrock can be mined.
 */
public final class FamilyRails extends JavaPlugin implements Listener {
	/** Saved cart chunks, so a restart does not forget a farm until someone walks back to it. */
	private static final int CART_LIMIT = 96;

	/** How long a cart sits in a portal before it is sent through, in ticks. */
	private static final int PORTAL_WAIT = 80;

	/** A missed portal is not searched again for this many ticks. */
	private static final int PORTAL_RETRY = 600;

	/** A swing still counts as holding the button for this many ticks. */
	private static final int SWING_WINDOW = 12;

	private final Map<Spot, Integer> tickets = new HashMap<Spot, Integer>();
	private final Set<Spot> remembered = new HashSet<Spot>();
	private final Map<UUID, Integer> portalTime = new HashMap<UUID, Integer>();
	private final Map<UUID, Integer> portalPause = new HashMap<UUID, Integer>();
	private final Map<UUID, Dig> digging = new HashMap<UUID, Dig>();
	private int tick;
	private boolean warnedLimit;

	@Override
	public void onEnable() {
		this.loadRemembered();
		this.getServer().getPluginManager().registerEvents(this, this);
		this.getServer().getScheduler().runTaskTimer(this, this::tickCarts, 10L, 10L);
		this.getServer().getScheduler().runTaskTimer(this, this::tickMining, 1L, 1L);
		this.getLogger().info("Minecart chunks, nether cart portals, and the nether roof are on.");
	}

	@Override
	public void onDisable() {
		this.releaseAll();
		this.saveRemembered();
	}

	/**
	 * An arm swing is how both Java and the console say the button is held.
	 */
	@EventHandler
	public void onSwing(PlayerAnimationEvent event) {
		Dig dig = this.digging.computeIfAbsent(event.getPlayer().getUniqueId(), ignored -> new Dig());
		dig.lastSwing = this.tick;
	}

	/**
	 * Keep loader carts in memory, and move one through a portal that already exists.
	 */
	private void tickCarts() {
		if (Bukkit.getOnlinePlayers().isEmpty()) {
			this.releaseAll();
			this.portalTime.clear();
			return;
		}
		Set<Spot> needed = new HashSet<Spot>();
		Set<Spot> seen = new HashSet<Spot>();
		for (World world : Bukkit.getWorlds()) {
			for (Entity entity : world.getEntities()) {
				if (!isLoader(entity)) {
					continue;
				}
				this.noteCart(entity, needed, seen);
				this.notePortal(entity);
			}
		}
		this.forgetEmpty(seen);
		for (Spot spot : this.remembered) {
			needed.add(spot);
		}
		this.applyTickets(needed);
	}

	/**
	 * Advance a roof break while the pick is held on nether bedrock.
	 */
	private void tickMining() {
		this.tick++;
		Iterator<Map.Entry<UUID, Dig>> entries = this.digging.entrySet().iterator();
		while (entries.hasNext()) {
			Map.Entry<UUID, Dig> entry = entries.next();
			Player player = Bukkit.getPlayer(entry.getKey());
			if (player == null || !player.isOnline()) {
				entries.remove();
				continue;
			}
			if (!this.advanceDig(player, entry.getValue())) {
				this.clearCrack(entry.getValue());
				entries.remove();
			}
		}
	}

	/**
	 * Remember the cart's chunk and the chunk it is about to enter.
	 */
	private void noteCart(Entity entity, Set<Spot> needed, Set<Spot> seen) {
		Location location = entity.getLocation();
		Spot here = new Spot(location.getWorld().getName(), location.getBlockX() >> 4, location.getBlockZ() >> 4);
		seen.add(here);
		if (this.remembered.size() < CART_LIMIT || this.remembered.contains(here)) {
			if (this.remembered.add(here)) {
				this.saveRemembered();
			}
			needed.add(here);
		} else if (!this.warnedLimit) {
			this.warnedLimit = true;
			this.getLogger().warning("Stopped remembering cart chunks past " + CART_LIMIT + ".");
		}
		Vector velocity = entity.getVelocity();
		if (Math.abs(velocity.getX()) > 0.01 || Math.abs(velocity.getZ()) > 0.01) {
			int aheadX = location.getBlockX() + (int) Math.signum(velocity.getX()) * 8;
			int aheadZ = location.getBlockZ() + (int) Math.signum(velocity.getZ()) * 8;
			needed.add(new Spot(location.getWorld().getName(), aheadX >> 4, aheadZ >> 4));
		}
	}

	/**
	 * Send a loader cart through an existing portal and put it on a rail.
	 */
	private void notePortal(Entity entity) {
		UUID id = entity.getUniqueId();
		Integer pause = this.portalPause.get(id);
		if (pause != null && this.tick < pause) {
			return;
		}
		if (!this.inPortal(entity)) {
			this.portalTime.remove(id);
			this.portalPause.remove(id);
			return;
		}
		int waited = this.portalTime.getOrDefault(id, 0) + 10;
		this.portalTime.put(id, waited);
		if (waited < PORTAL_WAIT) {
			return;
		}
		this.portalTime.remove(id);
		if (this.sendThroughPortal(entity)) {
			this.portalPause.put(id, this.tick + PORTAL_WAIT);
		} else {
			this.portalPause.put(id, this.tick + PORTAL_RETRY);
		}
	}

	/**
	 * True when the cart is touching a nether portal block.
	 */
	private boolean inPortal(Entity entity) {
		Block feet = entity.getLocation().getBlock();
		if (feet.getType() == Material.NETHER_PORTAL) {
			return true;
		}
		return feet.getRelative(0, 1, 0).getType() == Material.NETHER_PORTAL;
	}

	/**
	 * Move the same cart to the linked portal. No new portal is made.
	 */
	private boolean sendThroughPortal(Entity cart) {
		World from = cart.getWorld();
		World destination = this.otherSide(from);
		if (destination == null) {
			return false;
		}
		double scale = from.getEnvironment() == World.Environment.NETHER ? 8.0 : 1.0 / 8.0;
		int x = (int) Math.floor(cart.getLocation().getX() * scale);
		int z = (int) Math.floor(cart.getLocation().getZ() * scale);
		Block portal = this.findPortal(destination, x, z);
		if (portal == null) {
			this.getLogger().info("A cart reached a portal with no linked portal on the other side.");
			return false;
		}
		Location arrival = this.railNear(portal);
		if (arrival == null) {
			arrival = portal.getLocation().add(0.5, 0, 0.5);
		}
		arrival.setYaw(cart.getLocation().getYaw());
		Spot spot = new Spot(destination.getName(), arrival.getBlockX() >> 4, arrival.getBlockZ() >> 4);
		if (this.remembered.add(spot)) {
			this.saveRemembered();
		}
		destination.addPluginChunkTicket(spot.x, spot.z, this);
		this.tickets.put(spot, 1);
		List<Entity> riders = new ArrayList<Entity>(cart.getPassengers());
		for (Entity rider : riders) {
			cart.removePassenger(rider);
		}
		boolean moved = cart.teleport(arrival);
		if (!moved) {
			this.getLogger().warning("A cart could not be placed at the linked portal.");
			return false;
		}
		for (Entity rider : riders) {
			rider.teleport(arrival);
			cart.addPassenger(rider);
		}
		return true;
	}

	/**
	 * The overworld for a nether cart, or the nether for an overworld cart.
	 */
	private World otherSide(World from) {
		World.Environment want;
		if (from.getEnvironment() == World.Environment.NETHER) {
			want = World.Environment.NORMAL;
		} else if (from.getEnvironment() == World.Environment.NORMAL) {
			want = World.Environment.NETHER;
		} else {
			return null;
		}
		for (World world : Bukkit.getWorlds()) {
			if (world.getEnvironment() == want) {
				return world;
			}
		}
		return null;
	}

	/**
	 * The nearest existing portal to the scaled coordinate. The search starts at the center.
	 */
	private Block findPortal(World world, int centerX, int centerZ) {
		long deadline = System.nanoTime() + 150_000_000L;
		int minY = world.getMinHeight();
		int maxY = world.getMaxHeight();
		for (int radius = 0; radius <= 128; radius++) {
			for (int dx = -radius; dx <= radius; dx++) {
				for (int dz = -radius; dz <= radius; dz++) {
					if (radius != 0 && Math.abs(dx) != radius && Math.abs(dz) != radius) {
						continue;
					}
					int x = centerX + dx;
					int z = centerZ + dz;
					for (int y = minY; y < maxY; y++) {
						if ((y & 31) == 0 && radius > 16 && System.nanoTime() > deadline) {
							return null;
						}
						if (world.getBlockAt(x, y, z).getType() == Material.NETHER_PORTAL) {
							return world.getBlockAt(x, y, z);
						}
					}
				}
			}
		}
		return null;
	}

	/**
	 * A rail beside the portal, or null when the track was not built yet.
	 */
	private Location railNear(Block portal) {
		for (int dy = -1; dy <= 2; dy++) {
			for (int dx = -3; dx <= 3; dx++) {
				for (int dz = -3; dz <= 3; dz++) {
					Block block = portal.getRelative(dx, dy, dz);
					Material type = block.getType();
					if (type == Material.RAIL || type == Material.POWERED_RAIL || type == Material.DETECTOR_RAIL || type == Material.ACTIVATOR_RAIL) {
						return block.getLocation().add(0.5, 0, 0.5);
					}
				}
			}
		}
		return null;
	}

	/**
	 * Drop a remembered chunk once it is loaded and the cart is gone.
	 */
	private void forgetEmpty(Set<Spot> seen) {
		Iterator<Spot> spots = this.remembered.iterator();
		boolean changed = false;
		while (spots.hasNext()) {
			Spot spot = spots.next();
			if (seen.contains(spot)) {
				continue;
			}
			World world = Bukkit.getWorld(spot.world);
			if (world == null || !world.isChunkLoaded(spot.x, spot.z)) {
				continue;
			}
			boolean stillThere = false;
			for (Entity entity : world.getChunkAt(spot.x, spot.z).getEntities()) {
				if (isLoader(entity)) {
					stillThere = true;
					break;
				}
			}
			if (!stillThere) {
				spots.remove();
				changed = true;
			}
		}
		if (changed) {
			this.saveRemembered();
		}
	}

	/**
	 * Match plugin chunk tickets to the chunks carts still need.
	 */
	private void applyTickets(Set<Spot> needed) {
		for (Spot spot : needed) {
			if (this.tickets.containsKey(spot)) {
				continue;
			}
			World world = Bukkit.getWorld(spot.world);
			if (world == null) {
				continue;
			}
			world.addPluginChunkTicket(spot.x, spot.z, this);
			this.tickets.put(spot, 1);
		}
		Iterator<Spot> held = this.tickets.keySet().iterator();
		while (held.hasNext()) {
			Spot spot = held.next();
			if (needed.contains(spot)) {
				continue;
			}
			World world = Bukkit.getWorld(spot.world);
			if (world != null) {
				world.removePluginChunkTicket(spot.x, spot.z, this);
			}
			held.remove();
		}
	}

	/**
	 * Let every cart chunk unload. The remembered list stays for the next login.
	 */
	private void releaseAll() {
		for (Spot spot : this.tickets.keySet()) {
			World world = Bukkit.getWorld(spot.world);
			if (world != null) {
				world.removePluginChunkTicket(spot.x, spot.z, this);
			}
		}
		this.tickets.clear();
	}

	/**
	 * Continue one player's roof break. False means they stopped.
	 */
	private boolean advanceDig(Player player, Dig dig) {
		if (player.getGameMode() == GameMode.SPECTATOR || this.tick - dig.lastSwing > SWING_WINDOW) {
			return false;
		}
		ItemStack held = player.getInventory().getItemInMainHand();
		Block block = player.getTargetBlockExact(6);
		if (!isRoofPick(held) || block == null || !isRoof(block)) {
			this.clearCrack(dig);
			return true;
		}
		String key = block.getWorld().getName() + " " + block.getX() + " " + block.getY() + " " + block.getZ();
		if (!key.equals(dig.blockKey)) {
			this.clearCrack(dig);
			dig.blockKey = key;
			dig.progress = 0f;
			dig.crack = block.getLocation();
		}
		if (player.getGameMode() == GameMode.CREATIVE) {
			this.breakRoof(block, dig);
			return false;
		}
		dig.progress += this.damagePerTick(player, held);
		this.showCrack(block, Math.min(dig.progress, 1f));
		if (dig.progress >= 1f) {
			this.breakRoof(block, dig);
			return false;
		}
		return true;
	}

	/**
	 * How much of the block one tick removes. Roof bedrock takes 1.5 times that pick's obsidian time.
	 */
	private float damagePerTick(Player player, ItemStack pick) {
		float speed = pick.getType() == Material.NETHERITE_PICKAXE ? 9f : 8f;
		int efficiency = this.enchantLevel(pick, "efficiency");
		if (efficiency > 0) {
			speed += efficiency * efficiency + 1;
		}
		PotionEffectType haste = potion("haste");
		if (haste != null) {
			PotionEffect effect = player.getPotionEffect(haste);
			if (effect != null) {
				speed *= 1f + 0.2f * (effect.getAmplifier() + 1);
			}
		}
		PotionEffectType fatigue = potion("mining_fatigue");
		if (fatigue != null) {
			PotionEffect effect = player.getPotionEffect(fatigue);
			if (effect != null) {
				speed *= (float) Math.pow(0.3, effect.getAmplifier() + 1);
			}
		}
		if (player.isInWater() && this.enchantLevel(pick, "aqua_affinity") == 0) {
			speed /= 5f;
		}
		if (!player.isOnGround()) {
			speed /= 5f;
		}
		// Obsidian is hardness 50. 1.5 times slower is hardness 75, with the correct tool.
		return speed / 75f / 30f;
	}

	/**
	 * Remove the roof block. It does not drop.
	 */
	private void breakRoof(Block block, Dig dig) {
		this.clearCrack(dig);
		if (!isRoof(block)) {
			return;
		}
		Location location = block.getLocation().add(0.5, 0.5, 0.5);
		block.getWorld().playSound(location, Sound.BLOCK_STONE_BREAK, 1f, 0.8f);
		block.setType(Material.AIR);
	}

	/**
	 * Show cracks to anyone close enough to see them.
	 */
	private void showCrack(Block block, float progress) {
		Location location = block.getLocation();
		for (Player viewer : block.getWorld().getPlayers()) {
			if (viewer.getLocation().distanceSquared(location) <= 64d * 64d) {
				viewer.sendBlockDamage(location, progress);
			}
		}
	}

	/**
	 * Clear the crack marker for the block this player was mining.
	 */
	private void clearCrack(Dig dig) {
		if (dig.crack == null || dig.crack.getWorld() == null) {
			dig.progress = 0f;
			dig.blockKey = "";
			return;
		}
		for (Player viewer : dig.crack.getWorld().getPlayers()) {
			viewer.sendBlockDamage(dig.crack, 0f);
		}
		dig.progress = 0f;
		dig.blockKey = "";
		dig.crack = null;
	}

	/**
	 * Nether bedrock from Y 120 through 127. Floor, overworld, and End bedrock stay solid.
	 */
	private static boolean isRoof(Block block) {
		if (block.getType() != Material.BEDROCK) {
			return false;
		}
		if (block.getWorld().getEnvironment() != World.Environment.NETHER) {
			return false;
		}
		int y = block.getY();
		return y >= 120 && y <= 127;
	}

	/**
	 * The only tools that can mine the roof.
	 */
	private static boolean isRoofPick(ItemStack item) {
		if (item == null) {
			return false;
		}
		Material type = item.getType();
		return type == Material.DIAMOND_PICKAXE || type == Material.NETHERITE_PICKAXE;
	}

	/**
	 * A chest minecart, hopper minecart, or furnace minecart.
	 */
	private static boolean isLoader(Entity entity) {
		return entity instanceof StorageMinecart || entity instanceof HopperMinecart || entity instanceof PoweredMinecart;
	}

	/**
	 * The level of one enchantment, by its name.
	 */
	private int enchantLevel(ItemStack item, String name) {
		for (Map.Entry<Enchantment, Integer> entry : item.getEnchantments().entrySet()) {
			NamespacedKey key = entry.getKey().getKey();
			if (key != null && name.equals(key.getKey())) {
				return entry.getValue();
			}
		}
		return 0;
	}

	/**
	 * A status effect by its current name.
	 */
	private static PotionEffectType potion(String name) {
		return PotionEffectType.getByKey(NamespacedKey.minecraft(name));
	}

	/**
	 * Read the cart chunks saved last time.
	 */
	private void loadRemembered() {
		Path file = this.getDataFolder().toPath().resolve("chunks.txt");
		if (!Files.isRegularFile(file)) {
			return;
		}
		try {
			for (String line : Files.readAllLines(file, StandardCharsets.UTF_8)) {
				String[] parts = line.split("\t");
				if (parts.length != 3) {
					continue;
				}
				this.remembered.add(new Spot(parts[0], Integer.parseInt(parts[1]), Integer.parseInt(parts[2])));
			}
		} catch (IOException | NumberFormatException error) {
			this.getLogger().warning("Could not read cart chunks: " + error.getMessage());
		}
	}

	/**
	 * Write the cart chunks so the next login can load them again.
	 */
	private void saveRemembered() {
		Path folder = this.getDataFolder().toPath();
		List<String> lines = new ArrayList<String>();
		for (Spot spot : this.remembered) {
			lines.add(spot.world + "\t" + spot.x + "\t" + spot.z);
		}
		try {
			Files.createDirectories(folder);
			Files.write(folder.resolve("chunks.txt"), lines, StandardCharsets.UTF_8);
		} catch (IOException error) {
			this.getLogger().warning("Could not save cart chunks: " + error.getMessage());
		}
	}

	/**
	 * One chunk a cart is keeping awake.
	 */
	private record Spot(String world, int x, int z) {
	}

	/**
	 * One player's progress on the roof.
	 */
	private static final class Dig {
		private int lastSwing = -1000;
		private float progress;
		private String blockKey = "";
		private Location crack;
	}
}
