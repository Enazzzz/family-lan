package lan.probe;

import java.time.Duration;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.text.event.ClickEvent;
import net.kyori.adventure.title.Title;
import org.bukkit.Bukkit;
import org.bukkit.Material;
import org.bukkit.Particle;
import org.bukkit.Sound;
import org.bukkit.boss.BarColor;
import org.bukkit.boss.BarStyle;
import org.bukkit.boss.BossBar;
import org.bukkit.command.Command;
import org.bukkit.command.CommandExecutor;
import org.bukkit.command.CommandSender;
import org.bukkit.entity.BlockDisplay;
import org.bukkit.entity.Display;
import org.bukkit.entity.ItemDisplay;
import org.bukkit.entity.Player;
import org.bukkit.entity.TextDisplay;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.inventory.InventoryClickEvent;
import org.bukkit.event.inventory.InventoryDragEvent;
import org.bukkit.event.player.PlayerJoinEvent;
import org.bukkit.event.player.PlayerQuitEvent;
import org.bukkit.inventory.Inventory;
import org.bukkit.inventory.InventoryHolder;
import org.bukkit.inventory.InventoryView;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.BookMeta;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.potion.PotionEffect;
import org.bukkit.potion.PotionEffectType;
import org.bukkit.scoreboard.Criteria;
import org.bukkit.scoreboard.DisplaySlot;
import org.bukkit.scoreboard.Objective;
import org.bukkit.scoreboard.Scoreboard;
import org.geysermc.cumulus.form.CustomForm;
import org.geysermc.cumulus.form.SimpleForm;
import org.geysermc.floodgate.api.FloodgateApi;

/**
 * A temporary menu that tries the plugin features a PS5 may or may not show.
 */
public final class BedrockProbe extends JavaPlugin implements Listener, CommandExecutor {
	private final Map<UUID, BossBar> bars = new HashMap<>();
	private final Map<UUID, List<org.bukkit.entity.Entity>> displays = new HashMap<>();

	@Override
	public void onEnable() {
		if (getCommand("probe") == null) {
			throw new IllegalStateException("probe command is missing from plugin.yml");
		}
		getCommand("probe").setExecutor(this);
		getServer().getPluginManager().registerEvents(this, this);
		getLogger().info("Bedrock boundary tests are ready. Type /probe.");
	}

	@Override
	public void onDisable() {
		for (BossBar bar : bars.values()) {
			bar.removeAll();
		}
		bars.clear();
		for (List<org.bukkit.entity.Entity> spawned : displays.values()) {
			for (org.bukkit.entity.Entity entity : spawned) {
				entity.remove();
			}
		}
		displays.clear();
	}

	@Override
	public boolean onCommand(CommandSender sender, Command command, String label, String[] args) {
		if (!(sender instanceof Player player)) {
			sender.sendMessage("A player has to run this.");
			return true;
		}
		if (args.length > 0 && "here".equalsIgnoreCase(args[0])) {
			say(player, "The tap worked. Clickable chat works on this screen.");
			return true;
		}
		openMenu(player);
		return true;
	}

	/**
	 * Tells a joining player how to start the test.
	 */
	@EventHandler
	public void onJoin(PlayerJoinEvent event) {
		Player player = event.getPlayer();
		String screen = bedrock(player) ? "PS5" : "Java";
		say(player, "You are on " + screen + ". Type /probe to test plugin menus.");
	}

	/**
	 * Removes bars and floating entities when the tester leaves.
	 */
	@EventHandler
	public void onQuit(PlayerQuitEvent event) {
		clear(event.getPlayer());
	}

	/**
	 * Keeps the test chest from changing a real inventory.
	 */
	@EventHandler
	public void onClick(InventoryClickEvent event) {
		if (!(event.getInventory().getHolder() instanceof Menu)) {
			return;
		}
		event.setCancelled(true);
		if (!(event.getWhoClicked() instanceof Player player)) {
			return;
		}
		int slot = event.getRawSlot();
		if (slot < 0 || slot >= Test.values().length) {
			return;
		}
		Test test = Test.values()[slot];
		getLogger().info(player.getName() + " tried " + test.name());
		run(player, test);
	}

	/**
	 * Stops a drag from pulling the test icons into a pocket.
	 */
	@EventHandler
	public void onDrag(InventoryDragEvent event) {
		if (event.getInventory().getHolder() instanceof Menu) {
			event.setCancelled(true);
		}
	}

	/**
	 * Opens the chest of tests and says which kind of screen this player has.
	 */
	private void openMenu(Player player) {
		String screen = bedrock(player) ? "PS5" : "Java";
		say(player, "This screen is " + screen + ". Tap a picture.");
		Inventory inventory = Bukkit.createInventory(new Menu(), 27, Component.text("Bedrock tests"));
		for (Test test : Test.values()) {
			inventory.setItem(test.ordinal(), icon(test.material, test.label, test.hint));
		}
		player.openInventory(inventory);
	}

	/**
	 * Runs the one test that was tapped.
	 */
	private void run(Player player, Test test) {
		switch (test) {
			case TITLE -> showTitle(player);
			case ACTION -> showAction(player);
			case BOSS -> showBoss(player);
			case SIDEBAR -> showSidebar(player);
			case FLOATING_TEXT -> showText(player);
			case FLOATING_ITEM -> showItem(player);
			case FLOATING_BLOCK -> showBlock(player);
			case BOOK -> showBook(player);
			case NAMED_ITEM -> giveNamed(player);
			case GLOW -> glow(player);
			case SOUND -> playSound(player);
			case CHAT -> clickable(player);
			case BUTTON_FORM -> buttonForm(player);
			case FIELD_FORM -> fieldForm(player);
			case OFFHAND -> offhand(player);
			case ANVIL -> station(player, "If an anvil opened, that workstation works.", () -> {
				InventoryView view = player.openAnvil(player.getLocation(), true);
				if (view != null) {
					view.setItem(0, new ItemStack(Material.IRON_INGOT));
				}
				return view;
			});
			case ENCHANT -> station(player, "If an enchanting table opened, that workstation works.", () -> player.openEnchanting(player.getLocation(), true));
			case LOOM -> station(player, "If a loom opened, that workstation works.", () -> player.openLoom(player.getLocation(), true));
			case GRINDSTONE -> station(player, "If a grindstone opened, that workstation works.", () -> player.openGrindstone(player.getLocation(), true));
			case SMITHING -> station(player, "If a smithing table opened, that workstation works.", () -> player.openSmithingTable(player.getLocation(), true));
			case STONECUTTER -> station(player, "If a stonecutter opened, that workstation works.", () -> player.openStonecutter(player.getLocation(), true));
			case CARTOGRAPHY -> station(player, "If a cartography table opened, that workstation works.", () -> player.openCartographyTable(player.getLocation(), true));
			case CLEAR -> {
				clear(player);
				say(player, "Cleared the bar, the sidebar, the glow, and the floating objects.");
			}
			default -> throw new IllegalStateException("Unhandled test " + test);
		}
	}

	/**
	 * Big text in the middle of the screen.
	 */
	private void showTitle(Player player) {
		player.showTitle(Title.title(
			Component.text("Title"),
			Component.text("Subtitle"),
			Title.Times.times(Duration.ofMillis(200), Duration.ofSeconds(3), Duration.ofMillis(500))
		));
		say(player, "Look for big text that says Title.");
	}

	/**
	 * Small text just above the hotbar.
	 */
	private void showAction(Player player) {
		player.sendActionBar(Component.text("Action bar"));
		say(player, "Look just above the hotbar for Action bar.");
	}

	/**
	 * A green bar across the top.
	 */
	private void showBoss(Player player) {
		removeBar(player.getUniqueId());
		BossBar bar = Bukkit.createBossBar("Boss bar", BarColor.GREEN, BarStyle.SOLID);
		bar.setProgress(0.6);
		bar.addPlayer(player);
		bars.put(player.getUniqueId(), bar);
		say(player, "Look at the top for a green Boss bar.");
	}

	/**
	 * A list pinned to the side of the screen.
	 */
	private void showSidebar(Player player) {
		Scoreboard board = Bukkit.getScoreboardManager().getNewScoreboard();
		Objective objective = board.registerNewObjective("probe", Criteria.DUMMY, Component.text("Sidebar"));
		objective.setDisplaySlot(DisplaySlot.SIDEBAR);
		objective.getScore("One").setScore(1);
		objective.getScore("Two").setScore(2);
		player.setScoreboard(board);
		say(player, "Look at the side of the screen for Sidebar.");
	}

	/**
	 * Words floating in the world, the same idea as the death chest label.
	 */
	private void showText(Player player) {
		TextDisplay display = player.getWorld().spawn(player.getLocation().add(0, 2, 0), TextDisplay.class, entity -> {
			entity.text(Component.text("Floating text"));
			entity.setBillboard(Display.Billboard.CENTER);
			entity.setPersistent(false);
		});
		remember(player, display);
		say(player, "Look above your head for Floating text.");
	}

	/**
	 * A diamond floating in the world with no item frame.
	 */
	private void showItem(Player player) {
		ItemDisplay display = player.getWorld().spawn(player.getLocation().add(1, 1.2, 0), ItemDisplay.class, entity -> {
			entity.setItemStack(new ItemStack(Material.DIAMOND));
			entity.setBillboard(Display.Billboard.CENTER);
			entity.setPersistent(false);
		});
		remember(player, display);
		say(player, "Look beside you for a floating diamond.");
	}

	/**
	 * A glass block floating in the world.
	 */
	private void showBlock(Player player) {
		BlockDisplay display = player.getWorld().spawn(player.getLocation().add(-1, 1, 0), BlockDisplay.class, entity -> {
			entity.setBlock(Material.GLASS.createBlockData());
			entity.setPersistent(false);
		});
		remember(player, display);
		say(player, "Look beside you for a floating glass block.");
	}

	/**
	 * Opens a written book, which is a different screen from a chest.
	 */
	private void showBook(Player player) {
		ItemStack book = new ItemStack(Material.WRITTEN_BOOK);
		BookMeta meta = (BookMeta) book.getItemMeta();
		meta.title(Component.text("Boundary"));
		meta.author(Component.text("Family"));
		meta.addPages(
			Component.text("If you can read this page, books work."),
			Component.text("This is page two.")
		);
		book.setItemMeta(meta);
		give(player, book);
		player.closeInventory();
		Bukkit.getScheduler().runTask(this, () -> {
			if (player.isOnline()) {
				player.openBook(book);
			}
		});
	}

	/**
	 * Puts a renamed sword with colored lore into the inventory.
	 */
	private void giveNamed(Player player) {
		ItemStack sword = icon(Material.IRON_SWORD, "Named sword", "Green lore");
		ItemMeta meta = sword.getItemMeta();
		meta.displayName(Component.text("Named sword", NamedTextColor.GOLD));
		meta.lore(List.of(Component.text("Green lore", NamedTextColor.GREEN)));
		sword.setItemMeta(meta);
		give(player, sword);
		say(player, "A gold Named sword with green lore is in your inventory.");
	}

	/**
	 * Applies the glowing outline for a short look.
	 */
	private void glow(Player player) {
		player.addPotionEffect(new PotionEffect(PotionEffectType.GLOWING, 20 * 20, 0, false, false, true));
		say(player, "You should glow, or show a glowing icon, for 20 seconds.");
	}

	/**
	 * Plays a note and a small burst of particles.
	 */
	private void playSound(Player player) {
		player.playSound(player.getLocation(), Sound.BLOCK_NOTE_BLOCK_BELL, 1f, 1f);
		player.spawnParticle(Particle.END_ROD, player.getLocation().add(0, 1, 0), 20, 0.4, 0.4, 0.4, 0.01);
		say(player, "You should hear a bell and see sparkles.");
	}

	/**
	 * Sends a chat word that runs a command when tapped. Bedrock usually cannot tap it.
	 */
	private void clickable(Player player) {
		player.closeInventory();
		player.sendMessage(Component.text("Tap this word: ")
			.append(Component.text("HERE", NamedTextColor.GOLD).clickEvent(ClickEvent.runCommand("/probe here"))));
		say(player, "If chat only shows the word and nothing happens, taps in chat do not work.");
	}

	/**
	 * Opens the native two-button menu Bedrock uses instead of a chest.
	 */
	private void buttonForm(Player player) {
		if (!bedrock(player)) {
			say(player, "That menu is only sent to the PS5.");
			return;
		}
		player.closeInventory();
		UUID id = player.getUniqueId();
		SimpleForm form = SimpleForm.builder()
			.title("PS5 menu")
			.content("This is a console menu, not a chest. Tap a button.")
			.button("Yes")
			.button("No")
			.validResultHandler(response -> report(id, "You tapped " + (response.clickedButtonId() == 0 ? "Yes" : "No") + ". Button menus work."))
			.build();
		send(player, form);
	}

	/**
	 * Opens a native menu with a text box, a list, a slider, and a switch.
	 */
	private void fieldForm(Player player) {
		if (!bedrock(player)) {
			say(player, "That menu is only sent to the PS5.");
			return;
		}
		player.closeInventory();
		UUID id = player.getUniqueId();
		CustomForm form = CustomForm.builder()
			.title("PS5 fields")
			.input("Type a word", "word")
			.dropdown("Pick one", "Apple", "Boat", "Creeper")
			.slider("A number", 0f, 10f, 1f, 4f)
			.toggle("A switch", true)
			.validResultHandler(response -> {
				String word = response.asInput(0);
				int choice = response.asDropdown(1);
				float number = response.asSlider(2);
				boolean on = response.asToggle(3);
				String[] choices = {"Apple", "Boat", "Creeper"};
				String picked = choice >= 0 && choice < choices.length ? choices[choice] : "?";
				report(id, "Fields came back: " + word + ", " + picked + ", " + (int) number + ", switch " + on + ".");
			})
			.build();
		send(player, form);
	}

	/**
	 * Puts a torch in the offhand when that slot is empty.
	 */
	private void offhand(Player player) {
		ItemStack holding = player.getInventory().getItemInOffHand();
		if (holding != null && holding.getType() != Material.AIR) {
			say(player, "Your offhand already has something, so I left it alone.");
			return;
		}
		player.getInventory().setItemInOffHand(new ItemStack(Material.TORCH));
		say(player, "A torch should now be in your offhand.");
	}

	/**
	 * Closes the test chest and opens one workstation on the next tick.
	 */
	private void station(Player player, String hint, StationOp opener) {
		say(player, hint);
		player.closeInventory();
		Bukkit.getScheduler().runTask(this, () -> {
			if (!player.isOnline()) {
				return;
			}
			if (opener.open() == null) {
				say(player, "That screen refused to open.");
			}
		});
	}

	/**
	 * Sends a Floodgate form after the chest has closed.
	 */
	private void send(Player player, org.geysermc.cumulus.form.Form form) {
		UUID id = player.getUniqueId();
		Bukkit.getScheduler().runTask(this, () -> {
			Player online = Bukkit.getPlayer(id);
			if (online == null) {
				return;
			}
			boolean sent = FloodgateApi.getInstance().sendForm(id, form);
			if (!sent) {
				say(online, "The PS5 menu did not open.");
			}
		});
	}

	/**
	 * Delivers a form result on the server thread.
	 */
	private void report(UUID id, String message) {
		Bukkit.getScheduler().runTask(this, () -> {
			Player online = Bukkit.getPlayer(id);
			if (online != null) {
				say(online, message);
				getLogger().info(online.getName() + " form result: " + message);
			}
		});
	}

	/**
	 * Remembers a floating entity so Clear and leaving can remove it.
	 */
	private void remember(Player player, org.bukkit.entity.Entity entity) {
		displays.computeIfAbsent(player.getUniqueId(), ignored -> new ArrayList<>()).add(entity);
	}

	/**
	 * Removes this player's bar, sidebar, glow, and floating entities.
	 */
	private void clear(Player player) {
		removeBar(player.getUniqueId());
		player.setScoreboard(Bukkit.getScoreboardManager().getMainScoreboard());
		player.removePotionEffect(PotionEffectType.GLOWING);
		List<org.bukkit.entity.Entity> spawned = displays.remove(player.getUniqueId());
		if (spawned == null) {
			return;
		}
		for (org.bukkit.entity.Entity entity : spawned) {
			entity.remove();
		}
	}

	/**
	 * Removes one boss bar if this player still has one.
	 */
	private void removeBar(UUID id) {
		BossBar bar = bars.remove(id);
		if (bar != null) {
			bar.removeAll();
		}
	}

	/**
	 * Gives an item, or drops it if the inventory is full.
	 */
	private void give(Player player, ItemStack stack) {
		HashMap<Integer, ItemStack> leftover = player.getInventory().addItem(stack);
		for (ItemStack extra : leftover.values()) {
			player.getWorld().dropItem(player.getLocation(), extra);
		}
	}

	/**
	 * Builds one menu icon.
	 */
	private ItemStack icon(Material material, String name, String hint) {
		ItemStack stack = new ItemStack(material);
		ItemMeta meta = stack.getItemMeta();
		meta.displayName(Component.text(name));
		meta.lore(List.of(Component.text(hint)));
		stack.setItemMeta(meta);
		return stack;
	}

	/**
	 * Says whether Floodgate considers this player a Bedrock account.
	 */
	private boolean bedrock(Player player) {
		return FloodgateApi.getInstance().isFloodgatePlayer(player.getUniqueId());
	}

	/**
	 * Sends one plain chat line.
	 */
	private void say(Player player, String message) {
		player.sendMessage(Component.text(message));
	}

	/**
	 * Marker holder so clicks in the test chest can be recognized.
	 */
	public static final class Menu implements InventoryHolder {
		@Override
		public Inventory getInventory() {
			return null;
		}
	}

	/**
	 * Opens a workstation for the player who tapped it.
	 */
	@FunctionalInterface
	private interface StationOp {
		/**
		 * Opens the screen and returns it, or null if the server refused.
		 */
		InventoryView open();
	}

	/**
	 * One picture in the test chest. The order is the slot order.
	 */
	private enum Test {
		TITLE(Material.NAME_TAG, "Title", "Big text in the middle"),
		ACTION(Material.PAPER, "Action bar", "Text above the hotbar"),
		BOSS(Material.DRAGON_HEAD, "Boss bar", "A bar across the top"),
		SIDEBAR(Material.ITEM_FRAME, "Sidebar", "A list on the side"),
		FLOATING_TEXT(Material.OAK_SIGN, "Floating text", "Words in the world"),
		FLOATING_ITEM(Material.DIAMOND, "Floating item", "A diamond with no frame"),
		FLOATING_BLOCK(Material.GLASS, "Floating block", "Glass with no support"),
		BOOK(Material.WRITTEN_BOOK, "Book", "A written book"),
		NAMED_ITEM(Material.IRON_SWORD, "Named item", "A renamed sword"),
		GLOW(Material.GLOW_INK_SAC, "Glow", "A glowing outline"),
		SOUND(Material.NOTE_BLOCK, "Sound", "A bell and sparkles"),
		CHAT(Material.OAK_BUTTON, "Tappable chat", "A word you can tap"),
		BUTTON_FORM(Material.AMETHYST_SHARD, "PS5 buttons", "A native button menu"),
		FIELD_FORM(Material.REPEATER, "PS5 fields", "Typing, a list, a slider"),
		OFFHAND(Material.TORCH, "Offhand", "A torch in the other hand"),
		ANVIL(Material.ANVIL, "Anvil", "The anvil screen"),
		ENCHANT(Material.ENCHANTING_TABLE, "Enchanting", "The enchanting screen"),
		LOOM(Material.LOOM, "Loom", "The loom screen"),
		GRINDSTONE(Material.GRINDSTONE, "Grindstone", "The grindstone screen"),
		SMITHING(Material.SMITHING_TABLE, "Smithing", "The smithing screen"),
		STONECUTTER(Material.STONECUTTER, "Stonecutter", "The stonecutter screen"),
		CARTOGRAPHY(Material.CARTOGRAPHY_TABLE, "Cartography", "The map table screen"),
		CLEAR(Material.BARRIER, "Clear", "Remove the tests");

		private final Material material;
		private final String label;
		private final String hint;

		Test(Material material, String label, String hint) {
			this.material = material;
			this.label = label;
			this.hint = hint;
		}
	}
}
