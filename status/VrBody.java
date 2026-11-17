package lan.vr;

import net.kyori.adventure.text.Component;
import org.bukkit.Bukkit;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.World;
import org.bukkit.command.Command;
import org.bukkit.command.CommandExecutor;
import org.bukkit.command.CommandSender;
import org.bukkit.entity.ArmorStand;
import org.bukkit.entity.Entity;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.player.PlayerChangedWorldEvent;
import org.bukkit.event.player.PlayerJoinEvent;
import org.bukkit.event.player.PlayerQuitEvent;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.scheduler.BukkitTask;
import org.bukkit.util.EulerAngle;
import org.geysermc.floodgate.api.FloodgateApi;
import org.vivecraft.api.VRAPI;
import org.vivecraft.api.data.VRBodyPartData;
import org.vivecraft.api.data.VRPose;

import java.util.HashMap;
import java.util.HashSet;
import java.util.Iterator;
import java.util.Map;
import java.util.Set;
import java.util.UUID;

/**
 * Draws a Vivecraft player's headset and controllers for Bedrock, and only while they are in VR.
 * Java players keep the normal body. Bedrock players see three cubes and not that body.
 * The cubes are armor stands. Vivecraft Spigot Extension supplies the world poses.
 */
public final class VrBody extends JavaPlugin implements Listener, CommandExecutor {

	/**
	 * How far below the tracked point the armor stand's feet sit, so the helmet lands on that point.
	 * The stand's head pivot is 23 pixels up, and 16 pixels is one block.
	 */
	private static final double HEAD_PIVOT = 23.0 / 16.0;

	/** One rig per player who is currently in VR. */
	private final Map<UUID, Rig> rigs = new HashMap<>();

	/** Players showing a stand-in body so Bedrock can see the model without a headset. */
	private final Set<UUID> tests = new HashSet<>();

	/** Repeats the pose copy. */
	private BukkitTask task;

	/**
	 * Starts the tick loop. The Vivecraft API is a hard dependency, so it is present here.
	 */
	@Override
	public void onEnable() {
		Bukkit.getPluginManager().registerEvents(this, this);
		getCommand("vrbody").setExecutor(this);
		this.task = Bukkit.getScheduler().runTaskTimer(this, this::tick, 1L, 1L);
		getLogger().info("VR bodies follow Vivecraft poses for Bedrock viewers.");
	}

	/**
	 * Removes every stand so a reload does not leave them in the world.
	 */
	@Override
	public void onDisable() {
		if (this.task != null) {
			this.task.cancel();
		}
		for (Rig rig : this.rigs.values()) {
			rig.remove();
			reveal(rig.playerId);
		}
		this.rigs.clear();
		this.tests.clear();
	}

	/**
	 * Toggles a stand-in body on the player who runs it. The real VR path is unchanged.
	 */
	@Override
	public boolean onCommand(CommandSender sender, Command command, String label, String[] args) {
		if (!(sender instanceof Player player)) {
			sender.sendMessage(Component.text("Join the world, then run /vrbody test."));
			return true;
		}
		if (args.length != 1 || !args[0].equalsIgnoreCase("test")) {
			player.sendMessage(Component.text("Run /vrbody test. Run it again to take the stand-in body down."));
			return true;
		}
		if (!this.tests.add(player.getUniqueId())) {
			this.tests.remove(player.getUniqueId());
			Rig rig = this.rigs.remove(player.getUniqueId());
			if (rig != null) {
				rig.remove();
			}
			reveal(player.getUniqueId());
			player.sendMessage(Component.text("Stand-in body off."));
			return true;
		}
		player.sendMessage(Component.text("Stand-in body on. Look at this player from Bedrock. Java keeps the normal body."));
		return true;
	}

	/**
	 * Copies Vivecraft poses onto the stands, and creates or deletes a rig when VR starts or stops.
	 */
	private void tick() {
		VRAPI api = VRAPI.instance();
		for (Player player : Bukkit.getOnlinePlayers()) {
			if (this.tests.contains(player.getUniqueId())) {
				showStandIn(player);
				continue;
			}
			boolean inVr = api.isVRPlayer(player);
			Rig rig = this.rigs.get(player.getUniqueId());
			if (!inVr) {
				if (rig != null) {
					rig.remove();
					this.rigs.remove(player.getUniqueId());
					reveal(player.getUniqueId());
				}
				continue;
			}
			VRPose pose = api.getVRPose(player);
			if (pose == null) {
				continue;
			}
			if (rig == null) {
				rig = Rig.create(this, player);
				this.rigs.put(player.getUniqueId(), rig);
				hideBodyFromBedrock(player);
			}
			rig.follow(pose);
		}
		dropRigsWhosePlayerLeft();
	}

	/**
	 * Places the head and arms on a player who is not in a headset.
	 */
	private void showStandIn(Player player) {
		Rig rig = this.rigs.get(player.getUniqueId());
		if (rig == null) {
			rig = Rig.create(this, player);
			this.rigs.put(player.getUniqueId(), rig);
			hideBodyFromBedrock(player);
		}
		rig.followPlayer(player);
	}

	/**
	 * Forgets a rig if its player is already gone. Quit usually handles this first.
	 */
	private void dropRigsWhosePlayerLeft() {
		Iterator<Map.Entry<UUID, Rig>> entries = this.rigs.entrySet().iterator();
		while (entries.hasNext()) {
			Map.Entry<UUID, Rig> entry = entries.next();
			if (Bukkit.getPlayer(entry.getKey()) == null) {
				entry.getValue().remove();
				entries.remove();
			}
		}
	}

	/**
	 * A Bedrock join should see current VR bodies and should not see those players' real bodies.
	 * A Java join should not see the cubes.
	 */
	@EventHandler
	public void onJoin(PlayerJoinEvent event) {
		Player viewer = event.getPlayer();
		boolean bedrock = isBedrock(viewer);
		for (Rig rig : this.rigs.values()) {
			Player subject = Bukkit.getPlayer(rig.playerId);
			if (bedrock) {
				if (subject != null) {
					viewer.hideEntity(this, subject);
				}
			} else {
				rig.hideFrom(viewer);
			}
		}
	}

	/**
	 * Drops the cubes and restores the body as soon as the VR player leaves.
	 */
	@EventHandler
	public void onQuit(PlayerQuitEvent event) {
		this.tests.remove(event.getPlayer().getUniqueId());
		Rig rig = this.rigs.remove(event.getPlayer().getUniqueId());
		if (rig != null) {
			rig.remove();
		}
	}

	/**
	 * Stands do not change world with a player, so the next tick rebuilds them by seeing a world mismatch.
	 */
	@EventHandler
	public void onWorld(PlayerChangedWorldEvent event) {
		Rig rig = this.rigs.remove(event.getPlayer().getUniqueId());
		if (rig != null) {
			rig.remove();
		}
	}

	/**
	 * Whether this connection is a Floodgate Bedrock player.
	 */
	private static boolean isBedrock(Player player) {
		return FloodgateApi.getInstance().isFloodgatePlayer(player.getUniqueId());
	}

	/**
	 * Stops Bedrock viewers from receiving this VR player's normal entity.
	 */
	private void hideBodyFromBedrock(Player subject) {
		for (Player viewer : Bukkit.getOnlinePlayers()) {
			if (isBedrock(viewer)) {
				viewer.hideEntity(this, subject);
			}
		}
	}

	/**
	 * Sends the normal body to Bedrock again after VR ends.
	 */
	private void reveal(UUID playerId) {
		Player subject = Bukkit.getPlayer(playerId);
		if (subject == null) {
			return;
		}
		for (Player viewer : Bukkit.getOnlinePlayers()) {
			if (isBedrock(viewer)) {
				viewer.showEntity(this, subject);
			}
		}
	}

	/**
	 * Which Steve piece a stand wears. None of these items can be picked up in survival.
	 * The Java pack and the Bedrock pack both key off the item model name.
	 */
	private enum Part {
		/** Headset. A barrier. */
		HEAD(Material.BARRIER, "vr_head"),
		/** Right arm. A structure void, which has no block of its own for Bedrock to draw. */
		RIGHT_ARM(Material.STRUCTURE_VOID, "vr_right_arm"),
		/** Left arm. The same unseen item, with its own model, so it is not drawn as a dark structure block. */
		LEFT_ARM(Material.STRUCTURE_VOID, "vr_left_arm");

		private final Material material;
		private final String model;

		Part(Material material, String model) {
			this.material = material;
			this.model = model;
		}

		/**
		 * The item whose model is this piece of Steve.
		 */
		ItemStack item() {
			ItemStack stack = new ItemStack(this.material);
			ItemMeta meta = stack.getItemMeta();
			meta.displayName(Component.text(this.model));
			meta.setItemModel(new NamespacedKey("lan", this.model));
			stack.setItemMeta(meta);
			return stack;
		}
	}

	/**
	 * Head, main hand, and off hand. Each one is its own stand so each can yaw, pitch, and roll.
	 */
	private static final class Rig {

		/** Whose poses these stands copy. */
		private final UUID playerId;

		private final ArmorStand head;
		private final ArmorStand mainHand;
		private final ArmorStand offHand;

		private Rig(UUID playerId, ArmorStand head, ArmorStand mainHand, ArmorStand offHand) {
			this.playerId = playerId;
			this.head = head;
			this.mainHand = mainHand;
			this.offHand = offHand;
		}

		/**
		 * Spawns the three stands at the player and hides them from every Java viewer.
		 */
		static Rig create(VrBody plugin, Player player) {
			ArmorStand head = spawn(plugin, player);
			ArmorStand mainHand = spawn(plugin, player);
			ArmorStand offHand = spawn(plugin, player);
			Rig rig = new Rig(player.getUniqueId(), head, mainHand, offHand);
			for (Player viewer : Bukkit.getOnlinePlayers()) {
				if (!isBedrock(viewer)) {
					rig.hideFrom(viewer);
				}
			}
			return rig;
		}

		/**
		 * Moves each stand to its device. The main hand wears the left arm when the player is left handed.
		 */
		void follow(VRPose pose) {
			place(this.head, pose.getHead(), Part.HEAD);
			boolean leftHanded = pose.isLeftHanded();
			place(this.mainHand, pose.getMainHand(), leftHanded ? Part.LEFT_ARM : Part.RIGHT_ARM);
			place(this.offHand, pose.getOffHand(), leftHanded ? Part.RIGHT_ARM : Part.LEFT_ARM);
		}

		/**
		 * Puts the head at the eyes and an arm on each side, using the way the player is facing.
		 */
		void followPlayer(Player player) {
			Location eye = player.getEyeLocation();
			org.bukkit.util.Vector forward = eye.getDirection().clone();
			if (forward.lengthSquared() < 1.0E-4) {
				forward = new org.bukkit.util.Vector(0, 0, 1);
			}
			forward.normalize();
			org.bukkit.util.Vector right = forward.clone().crossProduct(new org.bukkit.util.Vector(0, 1, 0));
			if (right.lengthSquared() < 1.0E-4) {
				right = new org.bukkit.util.Vector(1, 0, 0);
			}
			right.normalize();
			double yaw = Math.toRadians(eye.getYaw());
			double pitch = Math.toRadians(eye.getPitch());
			placeAt(this.head, eye.getX(), eye.getY(), eye.getZ(), pitch, yaw, 0.0, Part.HEAD);
			placeAt(this.mainHand, eye.getX() + right.getX() * 0.45, eye.getY() - 0.5, eye.getZ() + right.getZ() * 0.45, pitch, yaw, 0.0, Part.RIGHT_ARM);
			placeAt(this.offHand, eye.getX() - right.getX() * 0.45, eye.getY() - 0.5, eye.getZ() - right.getZ() * 0.45, pitch, yaw, 0.0, Part.LEFT_ARM);
		}

		/**
		 * Hides all three stands from one Java viewer.
		 */
		void hideFrom(Player viewer) {
			viewer.hideEntity(VrBody.getPlugin(VrBody.class), this.head);
			viewer.hideEntity(VrBody.getPlugin(VrBody.class), this.mainHand);
			viewer.hideEntity(VrBody.getPlugin(VrBody.class), this.offHand);
		}

		/**
		 * Deletes the stands.
		 */
		void remove() {
			removeStand(this.head);
			removeStand(this.mainHand);
			removeStand(this.offHand);
		}

		/**
		 * An invisible marker stand wearing the cube on its head.
		 */
		private static ArmorStand spawn(VrBody plugin, Player player) {
			ArmorStand stand = player.getWorld().spawn(player.getLocation(), ArmorStand.class, created -> {
				created.setInvisible(true);
				created.setMarker(true);
				created.setGravity(false);
				created.setBasePlate(false);
				created.setArms(false);
				created.setPersistent(false);
				created.setInvulnerable(true);
				created.setSilent(true);
				created.customName(Component.text("vr-body"));
				created.setCustomNameVisible(false);
				created.getEquipment().setHelmet(Part.HEAD.item());
			});
			stand.addScoreboardTag("vr-body");
			return stand;
		}

		/**
		 * Puts the stand's head on the tracked point and copies yaw, pitch, and roll.
		 */
		private static void place(ArmorStand stand, VRBodyPartData data, Part part) {
			if (data == null) {
				return;
			}
			org.bukkit.util.Vector pos = data.getPos();
			placeAt(stand, pos.getX(), pos.getY(), pos.getZ(), data.getPitch(), data.getYaw(), data.getRoll(), part);
		}

		/**
		 * Puts the stand's head on a point and copies yaw, pitch, and roll.
		 */
		private static void placeAt(ArmorStand stand, double x, double y, double z, double pitch, double yaw, double roll, Part part) {
			if (stand == null || !stand.isValid()) {
				return;
			}
			stand.getEquipment().setHelmet(part.item());
			double feet = y - HEAD_PIVOT;
			feet = liftOutOfSolid(stand.getWorld(), x, feet, z, y);
			Location at = new Location(stand.getWorld(), x, feet, z, 0.0f, 0.0f);
			stand.teleport(at);
			stand.setHeadPose(new EulerAngle(pitched(part, pitch), yaw, roll));
		}

		/**
		 * Head pitch from Vivecraft is the opposite of an armor-stand head.
		 * Arms point along the controller once they are tipped down a quarter turn.
		 */
		private static double pitched(Part part, double pitch) {
			return switch (part) {
				case HEAD -> -pitch;
				case RIGHT_ARM, LEFT_ARM -> pitch - (Math.PI / 2.0);
			};
		}

		/**
		 * The helmet takes its light from the stand's feet. Feet inside a block render the model black.
		 * Move the feet up to the first air block, and never above the tracked point.
		 */
		private static double liftOutOfSolid(World world, double x, double feet, double z, double limit) {
			int bx = (int) Math.floor(x);
			int bz = (int) Math.floor(z);
			int by = (int) Math.floor(feet);
			int guard = 0;
			while (guard < 8 && by < limit && by < world.getMaxHeight() && world.getBlockAt(bx, by, bz).isSolid()) {
				by++;
				feet = by + 0.05;
				guard++;
			}
			return feet;
		}

		/**
		 * Removes one stand if it is still loaded.
		 */
		private static void removeStand(Entity stand) {
			if (stand != null && stand.isValid()) {
				stand.remove();
			}
		}
	}
}
