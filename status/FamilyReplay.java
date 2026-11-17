package lan.replay;

import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;

import org.bukkit.Bukkit;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.player.PlayerJoinEvent;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.scheduler.BukkitTask;

import me.jumper251.replay.api.ReplayAPI;
import me.jumper251.replay.utils.ReplayManager;
import net.kyori.adventure.text.Component;

/**
 * Starts a replay when the family is on the server and saves it when they leave.
 * AdvancedReplay keeps one recording in memory and ends it after an hour, so a
 * longer visit is saved as the next file instead of one recording that never ends.
 */
public final class FamilyReplay extends JavaPlugin implements Listener {

	private static final DateTimeFormatter NAME_FORMAT = DateTimeFormatter.ofPattern("yyyy-MM-dd-HHmmss");

	private BukkitTask watch;

	@Override
	public void onEnable() {
		Bukkit.getPluginManager().registerEvents(this, this);
		// The hourly cap ends a recording on its own. This picks up the next one.
		watch = Bukkit.getScheduler().runTaskTimer(this, this::watchRecordings, 20L, 20L);
	}

	@Override
	public void onDisable() {
		if (watch != null) {
			watch.cancel();
		}
		saveOpenRecordings();
	}

	/** Start a recording as soon as the first person of a visit arrives. */
	@EventHandler
	public void onJoin(PlayerJoinEvent event) {
		if (ReplayManager.activeReplays.isEmpty()) {
			startRecording();
		}
	}

	/**
	 * Save a finished visit, and open a new file when the hour cap closes one
	 * while people are still online.
	 */
	private void watchRecordings() {
		int online = Bukkit.getOnlinePlayers().size();
		if (online == 0) {
			saveOpenRecordings();
			return;
		}
		if (ReplayManager.activeReplays.isEmpty()) {
			startRecording();
		}
	}

	/** Record everyone who is online under a time-based name. */
	private void startRecording() {
		if (!ReplayManager.activeReplays.isEmpty()) {
			return;
		}
		String name = "visit-" + LocalDateTime.now().format(NAME_FORMAT);
		ReplayAPI.getInstance().recordReplay(name, Bukkit.getConsoleSender());
		Component notice = Component.text("This visit is being recorded.");
		for (Player player : Bukkit.getOnlinePlayers()) {
			player.sendMessage(notice);
		}
		getLogger().info("Started replay " + name);
	}

	/** Write every open recording to disk. An empty one is skipped. */
	private void saveOpenRecordings() {
		for (String name : new ArrayList<>(ReplayManager.activeReplays.keySet())) {
			ReplayAPI.getInstance().stopReplay(name, true, true);
			getLogger().info("Saved replay " + name);
		}
	}
}
