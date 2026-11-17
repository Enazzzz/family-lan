package lan.desk;

import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.core.Logger;
import org.apache.logging.log4j.core.appender.AbstractAppender;
import org.apache.logging.log4j.core.config.Property;
import org.apache.logging.log4j.core.LogEvent;
import org.bukkit.Bukkit;
import org.bukkit.Location;
import org.bukkit.command.Command;
import org.bukkit.command.CommandExecutor;
import org.bukkit.command.CommandSender;
import org.bukkit.command.PluginCommand;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.player.PlayerQuitEvent;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.scheduler.BukkitTask;

import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import java.util.regex.Pattern;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;

/**
 * Remembers where people walk, and lets the house website speak and run commands.
 * The walk totals keep growing in a file. The website reaches this plugin only
 * from the machine itself.
 */
public final class FamilyDesk extends JavaPlugin implements Listener, CommandExecutor {
	/** Name used for messages sent from the website. */
	private static final String HOUSE_NAME = "House";
	/** Local port the status page talks to. It is not open to the rest of the house. */
	private static final int DESK_PORT = 8094;
	private static final int MAX_BODY = 2000;

	private final Map<String, Long> visits = new ConcurrentHashMap<String, Long>();
	private final Map<UUID, int[]> lastBlock = new HashMap<UUID, int[]>();
	private HttpServer site;
	private ExecutorService pool;
	private BukkitTask sampleTask;
	private BukkitTask saveTask;

	private static final Pattern GUEST_NAME = Pattern.compile("[A-Za-z0-9_]{3,16}");
	/** Guest accounts that do not already exist get an id in this range. */
	private static final long GUEST_XUID_BASE = 9200000000000000L;

	/**
	 * Load the saved walks and open the local desk.
	 */
	@Override
	public void onEnable() {
		this.load();
		Bukkit.getPluginManager().registerEvents(this, this);
		PluginCommand guest = this.getCommand("guest");
		if (guest != null) {
			guest.setExecutor(this);
		}
		this.sampleTask = Bukkit.getScheduler().runTaskTimer(this, this::sample, 10L, 10L);
		this.saveTask = Bukkit.getScheduler().runTaskTimer(this, this::save, 1200L, 1200L);
		this.openDesk();
		this.getLogger().info("Tracking walks across " + this.visits.size() + " chunks.");
	}

	/**
	 * Write the walk totals and close the desk.
	 */
	@Override
	public void onDisable() {
		if (this.sampleTask != null) {
			this.sampleTask.cancel();
		}
		if (this.saveTask != null) {
			this.saveTask.cancel();
		}
		this.save();
		if (this.site != null) {
			this.site.stop(0);
		}
		if (this.pool != null) {
			this.pool.shutdownNow();
		}
	}

	/**
	 * Forget a player's last step when they leave, so the next join starts clean.
	 */
	@EventHandler
	public void onQuit(PlayerQuitEvent event) {
		this.lastBlock.remove(event.getPlayer().getUniqueId());
	}

	/**
	 * Add one visit to the chunk a player has moved into.
	 * Standing still does not add anything.
	 */
	private void sample() {
		for (Player player : Bukkit.getOnlinePlayers()) {
			Location location = player.getLocation();
			if (location.getWorld() == null) {
				continue;
			}
			int x = location.getBlockX();
			int y = location.getBlockY();
			int z = location.getBlockZ();
			int[] previous = this.lastBlock.get(player.getUniqueId());
			if (previous != null && previous[0] == x && previous[1] == y && previous[2] == z) {
				continue;
			}
			this.lastBlock.put(player.getUniqueId(), new int[] {x, y, z});
			if (previous == null) {
				continue;
			}
			String key = location.getWorld().getName() + "\t" + (x >> 4) + "\t" + (z >> 4);
			this.visits.merge(key, 1L, Long::sum);
		}
	}

	/**
	 * Read the saved chunk totals. A broken line is skipped.
	 */
	private void load() {
		Path file = this.getDataFolder().toPath().resolve("visits.txt");
		if (!Files.exists(file)) {
			return;
		}
		try {
			for (String line : Files.readAllLines(file, StandardCharsets.UTF_8)) {
				if (line.isBlank() || line.startsWith("#")) {
					continue;
				}
				String[] parts = line.split("\t");
				if (parts.length != 4) {
					continue;
				}
				long count = Long.parseLong(parts[3]);
				if (count > 0) {
					this.visits.put(parts[0] + "\t" + parts[1] + "\t" + parts[2], count);
				}
			}
		} catch (IOException | NumberFormatException error) {
			this.getLogger().warning("Could not read the walk totals: " + error.getMessage());
		}
	}

	/**
	 * Replace the walk file with the totals held in memory.
	 */
	private void save() {
		Path folder = this.getDataFolder().toPath();
		Path file = folder.resolve("visits.txt");
		Path temporary = folder.resolve("visits.txt.tmp");
		List<String> lines = new ArrayList<String>();
		lines.add("# world, chunk x, chunk z, visits");
		List<String> keys = new ArrayList<String>(this.visits.keySet());
		keys.sort(Comparator.naturalOrder());
		for (String key : keys) {
			Long count = this.visits.get(key);
			if (count != null && count > 0) {
				lines.add(key + "\t" + count);
			}
		}
		try {
			Files.createDirectories(folder);
			Files.write(temporary, lines, StandardCharsets.UTF_8);
			Files.move(temporary, file, StandardCopyOption.REPLACE_EXISTING, StandardCopyOption.ATOMIC_MOVE);
		} catch (IOException error) {
			this.getLogger().warning("Could not save the walk totals: " + error.getMessage());
		}
	}

	/**
	 * Listen on localhost for the status page.
	 */
	private void openDesk() {
		try {
			this.site = HttpServer.create(new InetSocketAddress("127.0.0.1", DESK_PORT), 0);
		} catch (IOException error) {
			this.getLogger().warning("The house desk could not listen on port " + DESK_PORT + ": " + error.getMessage());
			return;
		}
		this.pool = Executors.newFixedThreadPool(2, runnable -> {
			Thread thread = new Thread(runnable, "family-desk");
			thread.setDaemon(true);
			return thread;
		});
		this.site.setExecutor(this.pool);
		this.site.createContext("/heat", this::serveHeat);
		this.site.createContext("/chat", this::serveChat);
		this.site.createContext("/command", this::serveCommand);
		this.site.createContext("/splitscreen", this::serveSplitscreen);
		this.ensureSplitscreenName();
		this.site.start();
		this.getLogger().info("House desk is listening on 127.0.0.1:" + DESK_PORT);
	}

	/**
	 * Bedrock-only. /guest Name kicks you and the next Bedrock join uses that name.
	 * /guest off puts the next join back on their own account.
	 */
	@Override
	public boolean onCommand(CommandSender sender, Command command, String label, String[] args) {
		if (sender instanceof Player player && !player.getName().startsWith(".")) {
			sender.sendMessage(Component.text("Only a Bedrock player can use that.", NamedTextColor.RED));
			return true;
		}
		if (args.length != 1) {
			sender.sendMessage(Component.text("Use /guest Name, or /guest off to go back.", NamedTextColor.YELLOW));
			return true;
		}
		if (args[0].equalsIgnoreCase("off") || args[0].equalsIgnoreCase("reset")) {
			this.clearGuest(sender);
			return true;
		}
		String name = args[0];
		while (name.startsWith(".")) {
			name = name.substring(1);
		}
		if (!GUEST_NAME.matcher(name).matches()) {
			sender.sendMessage(Component.text("Use 3 to 16 letters, numbers, or underscores.", NamedTextColor.RED));
			return true;
		}
		KnownGuest known = this.knownGuest(name);
		String chosen = known != null ? known.name : name;
		long xuid = known != null ? known.xuid : this.syntheticXuid(chosen);
		String javaName = "." + chosen;
		for (Player online : Bukkit.getOnlinePlayers()) {
			if (online.getName().equalsIgnoreCase(javaName)) {
				sender.sendMessage(Component.text(javaName + " is already on the server.", NamedTextColor.RED));
				return true;
			}
		}
		this.writeGuest(chosen, xuid);
		String inventory = known != null ? "Their inventory is already here." : "The inventory starts empty.";
		sender.sendMessage(Component.text("Reconnect and you will be " + javaName + ". " + inventory, NamedTextColor.GOLD));
		if (sender instanceof Player player) {
			player.kick(Component.text("Reconnect to play as " + javaName, NamedTextColor.GOLD));
		}
		this.getLogger().info("Next Bedrock join will be " + javaName);
		return true;
	}

	/**
	 * Stop borrowing a name. The player who ran it is kicked so the next join is their own account.
	 */
	private void clearGuest(CommandSender sender) {
		String current = this.readGuestName();
		this.writeGuest("", 0L);
		sender.sendMessage(Component.text("The next Bedrock join uses their own account.", NamedTextColor.GOLD));
		if (sender instanceof Player player) {
			player.kick(Component.text("Your own account is back. Reconnect.", NamedTextColor.GOLD));
		} else if (!current.isEmpty()) {
			Player guest = Bukkit.getPlayerExact("." + current);
			if (guest != null) {
				guest.kick(Component.text("Your own account is back. Reconnect.", NamedTextColor.GOLD));
			}
		}
		this.getLogger().info("Bedrock guest name cleared");
	}

	/**
	 * The name currently waiting for the next Bedrock join, or blank.
	 */
	private String readGuestName() {
		Path file = this.getDataFolder().toPath().resolve("bedrock-guest.txt");
		try {
			String text = Files.readString(file).trim();
			int tab = text.indexOf('\t');
			return tab < 0 ? text : text.substring(0, tab);
		} catch (IOException ignored) {
			return "";
		}
	}

	/**
	 * Remember which name and Xbox id the next Bedrock join should use.
	 * A blank name turns it off.
	 */
	private void writeGuest(String name, long xuid) {
		Path folder = this.getDataFolder().toPath();
		Path file = folder.resolve("bedrock-guest.txt");
		Path temporary = folder.resolve("bedrock-guest.txt.tmp");
		String body = name.isEmpty() ? "" : name + "\t" + xuid + "\n";
		try {
			Files.createDirectories(folder);
			Files.writeString(temporary, body, StandardCharsets.UTF_8);
			Files.move(temporary, file, StandardCopyOption.REPLACE_EXISTING, StandardCopyOption.ATOMIC_MOVE);
		} catch (IOException error) {
			this.getLogger().warning("Could not save the Bedrock guest: " + error.getMessage());
		}
	}

	/**
	 * A Bedrock player who has already been on this server.
	 */
	private KnownGuest knownGuest(String name) {
		Path cache = Bukkit.getWorldContainer().toPath().resolve("usercache.json");
		String text;
		try {
			text = Files.readString(cache);
		} catch (IOException ignored) {
			return null;
		}
		String wanted = "." + name;
		int cursor = 0;
		while (cursor < text.length()) {
			int start = text.indexOf('{', cursor);
			int end = text.indexOf('}', start + 1);
			if (start < 0 || end < 0) {
				break;
			}
			String object = text.substring(start, end + 1);
			cursor = end + 1;
			String foundName = this.jsonField(object, "name");
			String foundUuid = this.jsonField(object, "uuid");
			if (foundName == null || foundUuid == null || !foundName.equalsIgnoreCase(wanted) || !foundName.startsWith(".")) {
				continue;
			}
			try {
				UUID uuid = UUID.fromString(foundUuid);
				if (uuid.getMostSignificantBits() == 0L && uuid.getLeastSignificantBits() > 0L) {
					return new KnownGuest(foundName.substring(1), uuid.getLeastSignificantBits());
				}
			} catch (IllegalArgumentException ignored) {
				return null;
			}
		}
		return null;
	}

	/**
	 * One JSON string field from a small object.
	 */
	private String jsonField(String object, String field) {
		String needle = "\"" + field + "\"";
		int key = object.indexOf(needle);
		if (key < 0) {
			return null;
		}
		int colon = object.indexOf(':', key + needle.length());
		int open = object.indexOf('"', colon + 1);
		int close = object.indexOf('"', open + 1);
		if (colon < 0 || open < 0 || close < 0) {
			return null;
		}
		return object.substring(open + 1, close);
	}

	/**
	 * A stable id for a name that has never played here. It stays the same every visit.
	 */
	private long syntheticXuid(String name) {
		long hash = name.toLowerCase(Locale.ROOT).hashCode() & 0xffffffffL;
		return GUEST_XUID_BASE + hash;
	}

	/**
	 * A Bedrock name that already has a player file, without the dot Floodgate adds.
	 */
	private record KnownGuest(String name, long xuid) {
	}

	/**
	 * Read or change the second controller's name. Geyser reads the same file on the next join.
	 */
	private void serveSplitscreen(HttpExchange exchange) throws IOException {
		if ("GET".equals(exchange.getRequestMethod())) {
			this.reply(exchange, 200, "{\"ok\":true,\"name\":" + jsonString(this.splitscreenName()) + "}");
			return;
		}
		if (!"POST".equals(exchange.getRequestMethod())) {
			this.reply(exchange, 405, "{\"ok\":false,\"text\":\"Use GET or POST.\"}");
			return;
		}
		String name = this.readBody(exchange).trim();
		if (!GUEST_NAME.matcher(name).matches()) {
			this.reply(exchange, 400, "{\"ok\":false,\"text\":\"Use 3 to 16 letters, numbers, or underscores.\"}");
			return;
		}
		this.writeSplitscreenName(name);
		this.reply(exchange, 200, "{\"ok\":true,\"text\":\"The second controller will join as ." + name + " next time they connect.\"}");
	}

	/**
	 * The saved guest name, or UnicornKiddy when nothing has been chosen.
	 */
	private String splitscreenName() {
		Path file = this.getDataFolder().toPath().resolve("splitscreen-name.txt");
		try {
			String name = Files.readString(file).trim();
			if (GUEST_NAME.matcher(name).matches()) {
				return name;
			}
		} catch (IOException ignored) {
			// The file is created below.
		}
		return "UnicornKiddy";
	}

	/**
	 * Keep UnicornKiddy as the name until the desk changes it.
	 */
	private void ensureSplitscreenName() {
		Path file = this.getDataFolder().toPath().resolve("splitscreen-name.txt");
		String current = "";
		try {
			current = Files.readString(file).trim();
		} catch (IOException ignored) {
			// Nothing saved yet.
		}
		if (!GUEST_NAME.matcher(current).matches() || "unicornkiddy".equals(current)) {
			this.writeSplitscreenName("UnicornKiddy");
		}
	}

	/**
	 * Save the guest name where Geyser reads it.
	 */
	private void writeSplitscreenName(String name) {
		Path folder = this.getDataFolder().toPath();
		Path file = folder.resolve("splitscreen-name.txt");
		Path temporary = folder.resolve("splitscreen-name.txt.tmp");
		try {
			Files.createDirectories(folder);
			Files.writeString(temporary, name + "\n", StandardCharsets.UTF_8);
			Files.move(temporary, file, StandardCopyOption.REPLACE_EXISTING, StandardCopyOption.ATOMIC_MOVE);
			this.getLogger().info("Second controller name is " + name);
		} catch (IOException error) {
			this.getLogger().warning("Could not save the second controller name: " + error.getMessage());
		}
	}

	/**
	 * Send the chunk totals as JSON.
	 */
	private void serveHeat(HttpExchange exchange) throws IOException {
		if (!"GET".equals(exchange.getRequestMethod())) {
			this.reply(exchange, 405, "{\"ok\":false,\"text\":\"Use GET.\"}");
			return;
		}
		this.reply(exchange, 200, this.heatJson());
	}

	/**
	 * Say something in the world as House.
	 */
	private void serveChat(HttpExchange exchange) throws IOException {
		if (!"POST".equals(exchange.getRequestMethod())) {
			this.reply(exchange, 405, "{\"ok\":false,\"text\":\"Use POST.\"}");
			return;
		}
		String text = this.readBody(exchange).trim();
		if (text.isEmpty()) {
			this.reply(exchange, 400, "{\"ok\":false,\"text\":\"Write a message first.\"}");
			return;
		}
		if (text.length() > 256) {
			text = text.substring(0, 256);
		}
		String message = text;
		try {
			String result = Bukkit.getScheduler().callSyncMethod(this, () -> this.say(message)).get(8, TimeUnit.SECONDS);
			this.reply(exchange, 200, "{\"ok\":true,\"text\":" + jsonString(result) + "}");
		} catch (Exception error) {
			this.reply(exchange, 500, "{\"ok\":false,\"text\":" + jsonString("The message was not sent. " + error.getMessage()) + "}");
		}
	}

	/**
	 * Run one command as the server.
	 */
	private void serveCommand(HttpExchange exchange) throws IOException {
		if (!"POST".equals(exchange.getRequestMethod())) {
			this.reply(exchange, 405, "{\"ok\":false,\"text\":\"Use POST.\"}");
			return;
		}
		String text = this.readBody(exchange).trim();
		if (text.startsWith("/")) {
			text = text.substring(1).trim();
		}
		if (text.isEmpty()) {
			this.reply(exchange, 400, "{\"ok\":false,\"text\":\"Write a command first.\"}");
			return;
		}
		String command = text;
		LineCapture capture = new LineCapture();
		Logger root = (Logger) LogManager.getRootLogger();
		capture.start();
		root.addAppender(capture);
		Boolean accepted = null;
		Exception failure = null;
		try {
			accepted = Bukkit.getScheduler().callSyncMethod(this, () -> Bukkit.dispatchCommand(Bukkit.getConsoleSender(), command)).get(12, TimeUnit.SECONDS);
			this.waitForLines(capture);
		} catch (Exception error) {
			failure = error;
		} finally {
			root.removeAppender(capture);
			capture.stop();
		}
		this.getLogger().info("House ran: " + command);
		if (failure != null) {
			this.reply(exchange, 500, "{\"ok\":false,\"text\":" + jsonString("The command did not finish. " + failure.getMessage()) + "}");
			return;
		}
		String printed = capture.printed();
		if (!printed.isEmpty()) {
			this.reply(exchange, 200, "{\"ok\":true,\"text\":" + jsonString(printed) + "}");
			return;
		}
		if (!Boolean.TRUE.equals(accepted)) {
			this.reply(exchange, 200, "{\"ok\":false,\"text\":\"The server did not know that command.\"}");
			return;
		}
		this.reply(exchange, 200, "{\"ok\":true,\"text\":\"Ran, with nothing printed back.\"}");
	}

	/**
	 * Give the server log a moment to hand command output over.
	 */
	private void waitForLines(LineCapture capture) {
		try {
			Thread.sleep(250);
		} catch (InterruptedException error) {
			Thread.currentThread().interrupt();
		}
	}

	/**
	 * Broadcast one line from House to everyone online and to the server log.
	 */
	private String say(String text) {
		Component line = Component.text(HOUSE_NAME, NamedTextColor.GOLD)
			.append(Component.text(" " + text, NamedTextColor.WHITE));
		Bukkit.broadcast(line);
		this.getLogger().info(HOUSE_NAME + " " + text);
		return "Sent as " + HOUSE_NAME + ".";
	}

	/**
	 * Build the heatmap JSON from the chunk totals.
	 */
	private String heatJson() {
		Map<String, StringBuilder> worlds = new HashMap<String, StringBuilder>();
		for (Map.Entry<String, Long> entry : this.visits.entrySet()) {
			String[] parts = entry.getKey().split("\t");
			if (parts.length != 3 || entry.getValue() == null) {
				continue;
			}
			int chunkX;
			int chunkZ;
			try {
				chunkX = Integer.parseInt(parts[1]);
				chunkZ = Integer.parseInt(parts[2]);
			} catch (NumberFormatException ignored) {
				continue;
			}
			StringBuilder cells = worlds.computeIfAbsent(parts[0], name -> new StringBuilder());
			if (cells.length() > 0) {
				cells.append(',');
			}
			cells.append('[').append(chunkX).append(',').append(chunkZ).append(',').append(entry.getValue()).append(']');
		}
		StringBuilder json = new StringBuilder();
		json.append("{\"worlds\":{");
		boolean first = true;
		List<String> names = new ArrayList<String>(worlds.keySet());
		names.sort(Comparator.naturalOrder());
		for (String name : names) {
			if (!first) {
				json.append(',');
			}
			first = false;
			json.append(jsonString(name)).append(":[").append(worlds.get(name)).append(']');
		}
		json.append("}}");
		return json.toString();
	}

	/**
	 * Read a small request body.
	 */
	private String readBody(HttpExchange exchange) throws IOException {
		int length = Integer.parseInt(exchange.getRequestHeaders().getFirst("Content-Length") == null
			? "0"
			: exchange.getRequestHeaders().getFirst("Content-Length"));
		length = Math.max(0, Math.min(length, MAX_BODY));
		InputStream input = exchange.getRequestBody();
		byte[] buffer = input.readNBytes(length);
		return new String(buffer, StandardCharsets.UTF_8);
	}

	/**
	 * Send one JSON response and close the exchange.
	 */
	private void reply(HttpExchange exchange, int code, String body) throws IOException {
		byte[] bytes = body.getBytes(StandardCharsets.UTF_8);
		exchange.getResponseHeaders().set("Content-Type", "application/json; charset=utf-8");
		exchange.sendResponseHeaders(code, bytes.length);
		try (OutputStream output = exchange.getResponseBody()) {
			output.write(bytes);
		}
	}

	/**
	 * Quote a string for JSON.
	 */
	private static String jsonString(String value) {
		StringBuilder out = new StringBuilder();
		out.append('"');
		for (int index = 0; index < value.length(); index++) {
			char character = value.charAt(index);
			if (character == '\\' || character == '"') {
				out.append('\\').append(character);
			} else if (character == '\n') {
				out.append("\\n");
			} else if (character == '\r') {
				out.append("\\r");
			} else if (character < 0x20) {
				out.append(' ');
			} else {
				out.append(character);
			}
		}
		out.append('"');
		return out.toString();
	}

	/**
	 * Keeps the lines the server log prints while a desk command is running.
	 */
	private static final class LineCapture extends AbstractAppender {
		private final List<String> lines = new ArrayList<String>();

		private LineCapture() {
			super("FamilyDeskCapture", null, null, true, Property.EMPTY_ARRAY);
		}

		/**
		 * Whether the command has printed anything yet.
		 */
		private boolean isEmpty() {
			synchronized (this.lines) {
				return this.lines.isEmpty();
			}
		}

		/**
		 * The text captured so far, oldest first.
		 */
		private String printed() {
			synchronized (this.lines) {
				return String.join("\n", this.lines);
			}
		}

		@Override
		public void append(LogEvent event) {
			String text = event.getMessage().getFormattedMessage();
			if (text == null || text.isBlank()) {
				return;
			}
			synchronized (this.lines) {
				if (this.lines.size() < 80) {
					this.lines.add(text);
				}
			}
		}
	}
}
