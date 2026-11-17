package lan.idle;

import net.kyori.adventure.text.Component;
import net.kyori.adventure.title.Title;
import org.bukkit.Bukkit;
import org.bukkit.GameRule;
import org.bukkit.World;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.player.PlayerJoinEvent;
import org.bukkit.event.player.PlayerLoginEvent;
import org.bukkit.event.world.WorldLoadEvent;
import org.bukkit.plugin.java.JavaPlugin;
import org.geysermc.geyser.api.GeyserApi;
import org.geysermc.geyser.api.event.EventRegistrar;
import org.geysermc.geyser.api.event.connection.GeyserBedrockPingEvent;

import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.channels.FileChannel;
import java.nio.charset.StandardCharsets;
import java.nio.file.AtomicMoveNotSupportedException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.nio.file.StandardOpenOption;
import java.nio.file.attribute.PosixFilePermissions;
import java.time.Duration;
import java.time.Instant;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Freezes time and a few expensive world rules after the server has been empty for a while.
 * The server process keeps running so joins, backups, and the other plugins still work.
 * Paper's pause-when-empty setting is left off on purpose: it can stall plugin work.
 */
public final class IdleGuard extends JavaPlugin implements Listener {
	/** Rules to freeze, with the older names still accepted by some builds. */
	private static final IdleRule[] RULES = {
		new IdleRule("advance_time", false, "advance_time", "doDaylightCycle"),
		new IdleRule("advance_weather", false, "advance_weather", "doWeatherCycle"),
		new IdleRule("spawn_mobs", false, "spawn_mobs", "doMobSpawning"),
		new IdleRule("random_tick_speed", 0, "random_tick_speed", "randomTickSpeed"),
		new IdleRule("fire_spread_radius_around_player", 0, "fire_spread_radius_around_player"),
	};

	private final Map<String, GameRule<?>> resolved = new LinkedHashMap<String, GameRule<?>>();
	private final Map<String, Map<String, String>> baseline = new LinkedHashMap<String, Map<String, String>>();

	private int emptyLimit = 90;
	private int emptySeconds = 0;
	private boolean idle = false;
	private boolean captured = false;
	private int ticks = 0;
	private long lastMismatchLog = 0;
	private String shownMotd = "";
	private volatile String listTitle = "Family World";
	private volatile String listLine = "Nobody online";

	@Override
	public void onEnable() {
		saveDefaultConfig();
		emptyLimit = Math.max(30, Math.min(3600, getConfig().getInt("empty-seconds", 90)));
		resolveRules();
		// A hard stop can save the paused rules and lose the idle flag. A rest marker or a
		// world that is fully paused, with a saved baseline, is the same situation.
		boolean flagged = readIdleFlag();
		boolean pending = pendingSleep();
		boolean leftPaused = Files.exists(getDataFolder().toPath().resolve("baseline.txt")) && mismatch(true) == null;
		if (flagged || pending || leftPaused) {
			String why = flagged ? "idle flag" : (pending ? "rest marker" : "paused rules");
			loadBaseline();
			captured = true;
			applyBaseline();
			String problem = mismatch(false);
			if (problem == null) {
				idle = false;
				captured = false;
				markPending(false);
				writeIdleFlag();
				getLogger().info("Restored world rules after the server was stopped while resting (" + why + ").");
			} else {
				idle = true;
				writeIdleFlag();
				getLogger().warning("World rules were still paused after startup (" + problem + ").");
			}
		}
		writeState();
		getServer().getPluginManager().registerEvents(this, this);
		getServer().getPluginManager().registerEvents(new DeathNote(), this);
		registerBedrockList();
		getServer().getScheduler().runTaskTimer(this, this::tick, 20L, 20L);
	}

	@Override
	public void onDisable() {
		// Put the saved rules back before the world is written, so a restart does not stay frozen.
		if (!idle) {
			return;
		}
		applyBaseline();
		String problem = mismatch(false);
		if (problem == null) {
			idle = false;
			captured = false;
			markPending(false);
			writeIdleFlag();
			writeState();
			getLogger().info("Restored world rules before shutdown.");
			return;
		}
		// Leave the idle flag set so the next start tries the restore again.
		writeIdleFlag();
		writeState();
		getLogger().warning("World rules were still paused at shutdown (" + problem + ").");
	}

	/**
	 * A login means someone is coming back, so undo the freeze before they spawn.
	 */
	@EventHandler(priority = EventPriority.LOWEST)
	public void onLogin(PlayerLoginEvent event) {
		emptySeconds = 0;
		if (idle) {
			wake("player logging in");
		} else {
			writeState();
		}
	}

	/**
	 * Join is the point where the player is actually in the world.
	 */
	@EventHandler(priority = EventPriority.LOWEST)
	public void onJoin(PlayerJoinEvent event) {
		emptySeconds = 0;
		if (idle) {
			wake("player joined");
		} else {
			writeState();
		}
	}

	/**
	 * A world that loads while the server is resting should freeze too.
	 */
	@EventHandler
	public void onWorldLoad(WorldLoadEvent event) {
		if (!idle) {
			return;
		}
		applySleeping(event.getWorld());
		writeState();
	}

	/**
	 * Count an empty server once a second, then freeze or restore the world.
	 * A thrown exception would cancel this repeating task, so it is contained.
	 */
	private void tick() {
		try {
			tickOnce();
		} catch (Exception error) {
			getLogger().warning("Idle check failed: " + error.getMessage());
		}
	}

	/**
	 * One pass of the empty-server counter.
	 */
	private void tickOnce() {
		ticks++;
		boolean changed = false;
		Path forceWake = getDataFolder().toPath().resolve("force-wake");
		if (Files.exists(forceWake)) {
			try {
				Files.delete(forceWake);
			} catch (IOException error) {
				getLogger().warning("Could not clear the wake request: " + error.getMessage());
			}
			emptySeconds = 0;
			if (idle) {
				wake("wake requested");
				changed = true;
			}
		}
		if (Bukkit.getOnlinePlayers().isEmpty()) {
			int next = emptySeconds + 1;
			if (next != emptySeconds) {
				changed = true;
			}
			emptySeconds = next;
			if (emptySeconds == 1 && !idle) {
				getLogger().info("Server is empty. World activity pauses in " + emptyLimit + " seconds.");
			}
			if (!idle && emptySeconds >= emptyLimit) {
				sleep();
				changed = true;
			}
		} else {
			if (emptySeconds != 0) {
				changed = true;
			}
			emptySeconds = 0;
			if (idle) {
				wake("players online");
				changed = true;
			}
		}
		if (changed || ticks % 5 == 0) {
			writeState();
		}
	}

	/**
	 * Remember the awake rules once, apply the resting values, and only then say we are resting.
	 * Snapshotting again after a failed apply would save the paused values as the ones to restore.
	 */
	private void sleep() {
		if (!captured) {
			snapshot();
			saveBaseline();
			captured = true;
		}
		// The marker is written before the rules change, so a crash in the middle still restores.
		markPending(true);
		for (World world : Bukkit.getWorlds()) {
			applySleeping(world);
		}
		String problem = mismatch(true);
		if (problem != null) {
			warnOnce("Could not pause every world rule (" + problem + ").");
			return;
		}
		idle = true;
		writeIdleFlag();
		for (World world : Bukkit.getWorlds()) {
			world.save();
		}
		markPending(false);
		writeState();
		getLogger().info("Nobody is online. Time, weather, crops, mob spawning, and fire are paused.");
	}

	/**
	 * Put the remembered rules back and leave the resting state.
	 */
	private void wake(String reason) {
		boolean resting = idle;
		applyBaseline();
		String problem = mismatch(false);
		idle = false;
		emptySeconds = 0;
		if (problem == null) {
			captured = false;
		} else {
			warnOnce("Could not restore every world rule (" + problem + ").");
		}
		markPending(false);
		writeIdleFlag();
		writeState();
		getLogger().info("World activity restored (" + reason + ").");
		if (resting) {
			// The joining player is not in the world yet during login. Tell them on the next tick.
			getServer().getScheduler().runTask(this, this::announceWake);
		}
	}

	/**
	 * Tell whoever is here that joining brought time back.
	 */
	private void announceWake() {
		int told = 0;
		Title title = Title.title(
			Component.text("The world woke up"),
			Component.text("Time is moving again"),
			Title.Times.times(Duration.ofMillis(400), Duration.ofSeconds(4), Duration.ofMillis(800))
		);
		Component line = Component.text("The world was resting. Time starts again.");
		for (Player player : Bukkit.getOnlinePlayers()) {
			player.showTitle(title);
			player.sendMessage(line);
			told++;
		}
		if (told > 0) {
			getLogger().info("Told " + told + " player(s) the world woke up.");
		}
	}

	/**
	 * Put the current crowd, or the resting state, on the server list the PS5 reads.
	 */
	private void publishMotd() {
		int count = Bukkit.getOnlinePlayers().size();
		String second;
		if (count == 1) {
			second = "1 person playing";
		} else if (count > 1) {
			second = count + " people playing";
		} else if (idle) {
			second = "Resting";
		} else {
			second = "Nobody online";
		}
		String next = "Family World\n" + second;
		listTitle = "Family World";
		listLine = second;
		if (next.equals(shownMotd)) {
			return;
		}
		shownMotd = next;
		// One text block with a real line break. Geyser splits on that and gives each line to the PS5.
		getServer().motd(Component.text(next));
	}

	/**
	 * Ask Geyser to put our two lines on the Bedrock server list, which is what the PS5 shows.
	 */
	private void registerBedrockList() {
		try {
			GeyserApi.api().eventBus().subscribe(
				EventRegistrar.of(this),
				GeyserBedrockPingEvent.class,
				this::onBedrockList
			);
			getLogger().info("PS5 server list will follow who's online.");
		} catch (Throwable error) {
			getLogger().warning("Could not update the PS5 server list: " + error.getMessage());
		}
	}

	/**
	 * Replace both lines of a Bedrock ping. The Java list is updated separately.
	 */
	private void onBedrockList(GeyserBedrockPingEvent event) {
		event.primaryMotd(listTitle);
		event.secondaryMotd(listLine);
	}

	/**
	 * Find each rule by its current name, then by any older name.
	 */
	@SuppressWarnings("deprecation")
	private void resolveRules() {
		for (IdleRule rule : RULES) {
			GameRule<?> found = null;
			for (String name : rule.names) {
				found = GameRule.getByName(name);
				if (found != null) {
					break;
				}
			}
			if (found == null) {
				getLogger().warning("This server has no gamerule named " + rule.id + ". That part will not pause.");
				continue;
			}
			if (found.getType() != rule.sleepingValue.getClass()) {
				getLogger().warning("Gamerule " + rule.id + " has an unexpected type, so it was left alone.");
				continue;
			}
			resolved.put(rule.id, found);
			getLogger().info("Idle rule " + rule.id + " is available.");
		}
	}

	/**
	 * Copy the live value of every resolved rule in every world.
	 */
	@SuppressWarnings({"deprecation", "unchecked", "rawtypes"})
	private void snapshot() {
		baseline.clear();
		for (World world : Bukkit.getWorlds()) {
			Map<String, String> values = new LinkedHashMap<String, String>();
			for (Map.Entry<String, GameRule<?>> entry : resolved.entrySet()) {
				Object value = world.getGameRuleValue((GameRule) entry.getValue());
				if (value == null) {
					continue;
				}
				values.put(entry.getKey(), String.valueOf(value));
			}
			baseline.put(world.getName(), values);
		}
	}

	/**
	 * Write the remembered rules so a power loss can still be undone on the next boot.
	 */
	private void saveBaseline() {
		List<String> lines = new ArrayList<String>();
		for (Map.Entry<String, Map<String, String>> world : baseline.entrySet()) {
			for (Map.Entry<String, String> rule : world.getValue().entrySet()) {
				lines.add(world.getKey() + " " + rule.getKey() + " " + rule.getValue());
			}
		}
		writeLines(getDataFolder().toPath().resolve("baseline.txt"), lines, true);
	}

	/**
	 * Load the rules that were in effect before the world was put to sleep.
	 */
	private void loadBaseline() {
		baseline.clear();
		Path path = getDataFolder().toPath().resolve("baseline.txt");
		if (!Files.exists(path)) {
			getLogger().warning("No saved world rules were found. Restoring the usual defaults.");
			return;
		}
		try {
			for (String line : Files.readAllLines(path)) {
				String[] parts = line.split(" ", 3);
				if (parts.length != 3) {
					continue;
				}
				Map<String, String> values = baseline.get(parts[0]);
				if (values == null) {
					values = new LinkedHashMap<String, String>();
					baseline.put(parts[0], values);
				}
				values.put(parts[1], parts[2]);
			}
		} catch (IOException error) {
			getLogger().warning("Could not read saved world rules: " + error.getMessage());
		}
	}

	/**
	 * Set one rule without the compiler having to guess its boolean-or-number type.
	 */
	@SuppressWarnings({"unchecked", "rawtypes"})
	private boolean assign(World world, GameRule<?> rule, Object value) {
		GameRule raw = rule;
		return world.setGameRule(raw, value);
	}

	/**
	 * Read one rule's live value.
	 */
	@SuppressWarnings({"deprecation", "unchecked", "rawtypes"})
	private Object readRule(World world, GameRule<?> rule) {
		return world.getGameRuleValue((GameRule) rule);
	}

	/**
	 * Null when every loaded world has the expected resting or awake value.
	 */
	private String mismatch(boolean sleeping) {
		for (World world : Bukkit.getWorlds()) {
			for (IdleRule rule : RULES) {
				GameRule<?> found = resolved.get(rule.id);
				if (found == null) {
					continue;
				}
				Object actual = readRule(world, found);
				Object expected = sleeping ? rule.sleepingValue : expectedAwake(world.getName(), rule.id);
				if (expected == null || actual == null || !expected.equals(actual)) {
					return world.getName() + " " + rule.id + " is " + actual + ", expected " + expected;
				}
			}
		}
		return null;
	}

	/**
	 * Value to restore for one world, falling back to the usual vanilla value.
	 */
	private Object expectedAwake(String worldName, String id) {
		Map<String, String> values = baseline.get(worldName);
		String raw = values == null ? null : values.get(id);
		if (raw == null) {
			return defaultAwake(id);
		}
		return parseValue(id, raw);
	}

	/**
	 * Log a repeated failure at most twice a minute so a stuck rule cannot fill the log.
	 */
	private void warnOnce(String message) {
		long now = Instant.now().getEpochSecond();
		if (now - lastMismatchLog < 30) {
			return;
		}
		lastMismatchLog = now;
		getLogger().warning(message);
	}

	/**
	 * Put every world back to the values it had before resting.
	 */
	@SuppressWarnings("deprecation")
	private void applyBaseline() {
		for (World world : Bukkit.getWorlds()) {
			Map<String, String> values = baseline.get(world.getName());
			for (Map.Entry<String, GameRule<?>> entry : resolved.entrySet()) {
				String raw = values == null ? null : values.get(entry.getKey());
				Object value = raw == null ? defaultAwake(entry.getKey()) : parseValue(entry.getKey(), raw);
				if (value == null) {
					continue;
				}
				assign(world, entry.getValue(), value);
			}
		}
	}

	/**
	 * Apply the resting value of each rule in one world.
	 */
	private void applySleeping(World world) {
		for (IdleRule rule : RULES) {
			GameRule<?> found = resolved.get(rule.id);
			if (found == null) {
				continue;
			}
			assign(world, found, rule.sleepingValue);
		}
	}

	/**
	 * Usual value for a rule when a world has no saved value to return to.
	 */
	private Object defaultAwake(String id) {
		if ("random_tick_speed".equals(id)) {
			return 3;
		}
		if ("fire_spread_radius_around_player".equals(id)) {
			return 128;
		}
		return Boolean.TRUE;
	}

	/**
	 * Turn a saved word back into the boolean or number the rule expects.
	 */
	private Object parseValue(String id, String raw) {
		Object sample = sleepingValue(id);
		if (sample instanceof Integer) {
			try {
				return Integer.valueOf(raw);
			} catch (NumberFormatException error) {
				return sample;
			}
		}
		return Boolean.valueOf(raw);
	}

	/**
	 * Resting value for a rule id, used to know whether the saved text is a number.
	 */
	private Object sleepingValue(String id) {
		for (IdleRule rule : RULES) {
			if (rule.id.equals(id)) {
				return rule.sleepingValue;
			}
		}
		return Boolean.FALSE;
	}

	/**
	 * True when the last run was stopped while the world was resting.
	 * The dedicated flag is the durable copy. The status file is the older fallback.
	 */
	private boolean readIdleFlag() {
		Boolean flagged = readFlagFile(getDataFolder().toPath().resolve("idle.flag"));
		if (flagged != null) {
			return flagged;
		}
		flagged = readFlagFile(getDataFolder().toPath().resolve("state.txt"));
		return flagged != null && flagged;
	}

	/**
	 * Read an idle= line, or null when the file is missing or has no such line.
	 */
	private Boolean readFlagFile(Path path) {
		if (!Files.exists(path)) {
			return null;
		}
		try {
			for (String line : Files.readAllLines(path)) {
				if (line.startsWith("idle=")) {
					return "true".equals(line.substring(5).trim());
				}
			}
		} catch (IOException error) {
			getLogger().warning("Could not read " + path.getFileName() + ": " + error.getMessage());
		}
		return null;
	}

	/**
	 * Remember that a rest transition has started, so a crash during it still restores.
	 */
	private void markPending(boolean pending) {
		Path path = getDataFolder().toPath().resolve("pending.txt");
		if (!pending) {
			try {
				Files.deleteIfExists(path);
			} catch (IOException error) {
				getLogger().warning("Could not clear the rest marker: " + error.getMessage());
			}
			return;
		}
		List<String> lines = new ArrayList<String>();
		lines.add("pending=sleep");
		writeLines(path, lines, true);
	}

	/**
	 * True when a rest transition was started and not finished.
	 */
	private boolean pendingSleep() {
		return Files.exists(getDataFolder().toPath().resolve("pending.txt"));
	}

	/**
	 * Write the idle flag on its own, and push it to disk. The page's status file is updated more often.
	 */
	private void writeIdleFlag() {
		List<String> lines = new ArrayList<String>();
		lines.add("idle=" + idle);
		writeLines(getDataFolder().toPath().resolve("idle.flag"), lines, true);
	}

	/**
	 * Publish the current idle state for the power daemon and the status page.
	 */
	private void writeState() {
		List<String> lines = new ArrayList<String>();
		lines.add("idle=" + idle);
		lines.add("empty_seconds=" + emptySeconds);
		lines.add("limit=" + emptyLimit);
		lines.add("players=" + Bukkit.getOnlinePlayers().size());
		lines.add("updated=" + Instant.now().getEpochSecond());
		for (World world : Bukkit.getWorlds()) {
			for (IdleRule rule : RULES) {
				GameRule<?> found = resolved.get(rule.id);
				if (found == null) {
					continue;
				}
				lines.add("rule." + world.getName() + "." + rule.id + "=" + readRule(world, found));
			}
		}
		writeLines(getDataFolder().toPath().resolve("state.txt"), lines);
		publishMotd();
	}

	/**
	 * Replace a small text file without leaving a half-written copy behind.
	 */
	private void writeLines(Path target, List<String> lines) {
		writeLines(target, lines, false);
	}

	/**
	 * Replace a small text file. Durable writes are pushed to disk before the name changes.
	 * The frequent status file stays in memory so the server thread is not syncing every few seconds.
	 */
	private void writeLines(Path target, List<String> lines, boolean durable) {
		try {
			Files.createDirectories(target.getParent());
			String text = String.join("\n", lines) + "\n";
			Path temporary = target.resolveSibling(target.getFileName().toString() + ".tmp");
			try (FileChannel channel = FileChannel.open(
				temporary,
				StandardOpenOption.CREATE,
				StandardOpenOption.WRITE,
				StandardOpenOption.TRUNCATE_EXISTING
			)) {
				ByteBuffer buffer = ByteBuffer.wrap(text.getBytes(StandardCharsets.UTF_8));
				while (buffer.hasRemaining()) {
					channel.write(buffer);
				}
				if (durable) {
					channel.force(true);
				}
			}
			try {
				Files.move(temporary, target, StandardCopyOption.ATOMIC_MOVE, StandardCopyOption.REPLACE_EXISTING);
			} catch (AtomicMoveNotSupportedException error) {
				Files.move(temporary, target, StandardCopyOption.REPLACE_EXISTING);
			}
			if (durable) {
				try (FileChannel directory = FileChannel.open(target.getParent(), StandardOpenOption.READ)) {
					directory.force(true);
				} catch (Exception error) {
					// The file contents are already on disk. The directory update can follow.
				}
			}
			// The status page and the power daemon run as other users and need to read this.
			Files.setPosixFilePermissions(target.getParent(), PosixFilePermissions.fromString("rwxr-xr-x"));
			Files.setPosixFilePermissions(target, PosixFilePermissions.fromString("rw-r--r--"));
		} catch (IOException error) {
			getLogger().warning("Could not write " + target.getFileName() + ": " + error.getMessage());
		}
	}

	/**
	 * A world rule that should change while nobody is online.
	 */
	private static final class IdleRule {
		private final String id;
		private final String[] names;
		private final Object sleepingValue;

		private IdleRule(String id, Object sleepingValue, String... names) {
			this.id = id;
			this.names = names;
			this.sleepingValue = sleepingValue;
		}
	}
}
