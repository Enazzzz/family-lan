package lan.coins;

import java.io.IOException;
import java.nio.file.Files;
import java.util.List;

import net.kyori.adventure.text.Component;
import net.milkbowl.vault.economy.Economy;
import org.bukkit.Bukkit;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.OfflinePlayer;
import org.bukkit.World;
import org.bukkit.block.Block;
import org.bukkit.block.BlockFace;
import org.bukkit.block.Sign;
import org.bukkit.block.data.type.WallSign;
import org.bukkit.block.Chest;
import org.bukkit.command.Command;
import org.bukkit.command.CommandExecutor;
import org.bukkit.command.CommandSender;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.block.SignChangeEvent;
import org.bukkit.event.player.PlayerJoinEvent;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.BookMeta;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.plugin.ServicePriority;
import org.bukkit.plugin.java.JavaPlugin;

/**
 * Coins, one server chest shop, and the custom-model test item.
 */
public final class FamilyCoins extends JavaPlugin implements Listener, CommandExecutor {
	private static final String SHOP_OWNER = "Server";
	private FamilyEconomy economy;

	@Override
	public void onEnable() {
		economy = new FamilyEconomy(getDataFolder().toPath().resolve("balances.txt"));
		getServer().getServicesManager().register(Economy.class, economy, this, ServicePriority.Normal);
		if (getCommand("money") == null || getCommand("pay") == null || getCommand("model") == null) {
			throw new IllegalStateException("money, pay, or model is missing from plugin.yml");
		}
		getCommand("money").setExecutor(this);
		getCommand("pay").setExecutor(this);
		getCommand("model").setExecutor(this);
		getServer().getPluginManager().registerEvents(this, this);
		getLogger().info("Family coins are ready.");
	}

	@Override
	public boolean onCommand(CommandSender sender, Command command, String label, String[] args) {
		switch (command.getName()) {
			case "money" -> money(sender);
			case "pay" -> pay(sender, args);
			case "model" -> {
				if (sender instanceof Player player) {
					giveModel(player);
				} else {
					sender.sendMessage("A player has to run this.");
				}
			}
			default -> throw new IllegalStateException("Unhandled command " + command.getName());
		}
		return true;
	}

	/**
	 * Opens an account, gives the test items once, and builds the sample shop on the first visit.
	 */
	@EventHandler
	public void onJoin(PlayerJoinEvent event) {
		Player player = event.getPlayer();
		economy.createPlayerAccount(player);
		economy.remember(player);
		if (!hasModel(player)) {
			giveModel(player);
			giveBook(player);
			player.getInventory().addItem(new ItemStack(Material.COBBLESTONE, 32));
		}
		player.sendMessage(Component.text("You have " + economy.format(economy.getBalance(player)) + "."));
		player.sendMessage(Component.text("Accept the resource pack. The flint named Custom cube should turn into a magenta cube."));
		Bukkit.getScheduler().runTaskLater(this, () -> ensureShop(player), 20L);
	}

	/**
	 * Tells a player their balance.
	 */
	private void money(CommandSender sender) {
		if (!(sender instanceof Player player)) {
			sender.sendMessage("A player has to run this.");
			return;
		}
		sender.sendMessage("You have " + economy.format(economy.getBalance(player)) + ".");
	}

	/**
	 * Moves coins from the sender to another player who has joined before.
	 */
	private void pay(CommandSender sender, String[] args) {
		if (!(sender instanceof Player player)) {
			sender.sendMessage("A player has to run this.");
			return;
		}
		if (args.length != 2) {
			sender.sendMessage("Use /pay <name> <amount>.");
			return;
		}
		double amount;
		try {
			amount = Double.parseDouble(args[1]);
		} catch (NumberFormatException exception) {
			sender.sendMessage("That amount is not a number.");
			return;
		}
		if (amount <= 0) {
			sender.sendMessage("Pay more than zero.");
			return;
		}
		OfflinePlayer target = Bukkit.getOfflinePlayer(args[0]);
		if (!economy.hasAccount(target) && !economy.hasAccount(args[0])) {
			sender.sendMessage("That player has not joined yet.");
			return;
		}
		if (!economy.has(player, amount)) {
			sender.sendMessage("You do not have that many coins.");
			return;
		}
		economy.withdrawPlayer(player, amount);
		if (economy.hasAccount(target)) {
			economy.depositPlayer(target, amount);
		} else {
			economy.depositPlayer(args[0], amount);
		}
		sender.sendMessage("Paid " + economy.format(amount) + " to " + args[0] + ".");
	}

	/**
	 * Places one server-owned cobble shop south of spawn, once.
	 */
	private void ensureShop(Player player) {
		if (!player.isOnline() || getDataFolder().toPath().resolve("sample-shop.txt").toFile().exists()) {
			return;
		}
		try {
			World world = player.getWorld();
			BlockFace face = player.getFacing();
			if (face == BlockFace.UP || face == BlockFace.DOWN) {
				face = BlockFace.SOUTH;
			}
			Block feet = player.getLocation().getBlock().getRelative(face, 2);
			Block ground = world.getHighestBlockAt(feet.getX(), feet.getZ());
			Block chestBlock = ground.getRelative(BlockFace.UP);
			world.getChunkAt(chestBlock).load();
			chestBlock.setType(Material.CHEST);
			Chest chest = (Chest) chestBlock.getState();
			chest.getInventory().addItem(new ItemStack(Material.COBBLESTONE, 64));
			chest.update();
			Block signBlock = chestBlock.getRelative(BlockFace.SOUTH);
			signBlock.setType(Material.OAK_WALL_SIGN, false);
			WallSign data = (WallSign) signBlock.getBlockData();
			data.setFacing(BlockFace.SOUTH);
			signBlock.setBlockData(data);
			Sign sign = (Sign) signBlock.getState();
			sign.setLine(0, "1");
			sign.setLine(1, "B 5:S 2");
			sign.setLine(2, "Cobblestone");
			sign.setLine(3, SHOP_OWNER);
			sign.update(true, false);
			List<Component> lines = List.of(
				Component.text("1"),
				Component.text("B 5:S 2"),
				Component.text("Cobblestone"),
				Component.text(SHOP_OWNER)
			);
			Bukkit.getPluginManager().callEvent(new SignChangeEvent(signBlock, player, lines));
			int x = signBlock.getX();
			int y = signBlock.getY();
			int z = signBlock.getZ();
			Files.writeString(getDataFolder().toPath().resolve("sample-shop.txt"), x + " " + y + " " + z);
			player.sendMessage(Component.text("Server shop sign is at " + x + ", " + y + ", " + z + ". Tap it to buy cobble for $5."));
			getLogger().info("Sample chest shop created at " + x + " " + y + " " + z);
		} catch (RuntimeException | IOException exception) {
			getLogger().warning("Sample shop was not created: " + exception.getMessage());
		}
	}

	/**
	 * Gives the flint whose model is the magenta cube.
	 */
	private void giveModel(Player player) {
		ItemStack item = new ItemStack(Material.FLINT);
		ItemMeta meta = item.getItemMeta();
		meta.displayName(Component.text("Custom cube"));
		meta.lore(List.of(Component.text("With the pack on, this is a magenta cube.")));
		meta.setItemModel(new NamespacedKey("lan", "family_cube"));
		item.setItemMeta(meta);
		player.getInventory().addItem(item);
	}

	/**
	 * Whether the player is already carrying the test flint.
	 */
	private boolean hasModel(Player player) {
		NamespacedKey model = new NamespacedKey("lan", "family_cube");
		for (ItemStack stack : player.getInventory().getContents()) {
			if (stack != null && stack.getType() == Material.FLINT && stack.getItemMeta() != null && model.equals(stack.getItemMeta().getItemModel())) {
				return true;
			}
		}
		return false;
	}

	/**
	 * A book with the shop and auction steps, since taps in chat do nothing on Bedrock.
	 */
	private void giveBook(Player player) {
		ItemStack book = new ItemStack(Material.WRITTEN_BOOK);
		BookMeta meta = (BookMeta) book.getItemMeta();
		meta.title(Component.text("Shop test"));
		meta.author(Component.text("Family"));
		meta.addPages(
			Component.text("You start with $5000. /money shows it. /pay Name 10 sends coins."),
			Component.text("Chest shop: the sign south of spawn sells cobble for $5 and buys it for $2. Tap the sign to buy. Use the interact button to sell."),
			Component.text("To make your own: chest, items inside, sign on the chest. Lines: 1 / B 5:S 2 / Cobblestone / your name."),
			Component.text("Auction: hold an item and type /ah sell 10. Type /ah to open the house. Someone else can buy it."),
			Component.text("Custom model: hold the flint named Custom cube. Accept the pack. Java and Bedrock should both show a magenta cube. /model gives another.")
		);
		book.setItemMeta(meta);
		player.getInventory().addItem(book);
	}
}
