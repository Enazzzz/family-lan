package lan.backup;

import org.bukkit.Bukkit;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.scheduler.BukkitTask;

import java.io.File;
import java.time.Instant;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.ZoneId;
import java.time.format.DateTimeFormatter;
import java.time.format.DateTimeParseException;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * Decides when Backuper should run, and thins the zip folder as the copies get old.
 * Backuper's own timer is off. This plugin asks it to run.
 */
public final class FamilyBackup extends JavaPlugin {

	/** How often to look at who is online. */
	private static final long CHECK_TICKS = 20L * 15L;

	/** A backup while people are playing. */
	private static final long PLAY_GAP_MS = 30L * 60L * 1000L;

	/** One backup after the world has been empty for this long, then stop until someone returns. */
	private static final long REST_AFTER_MS = 90L * 1000L;

	/** Keep every zip younger than this. */
	private static final long KEEP_ALL_MS = 6L * 60L * 60L * 1000L;

	/** Between 6 hours and 2 days, keep one zip per this span. */
	private static final long HOURLY_BUCKET_MS = 6L * 60L * 60L * 1000L;

	/** Stop the 6-hour buckets after two days and keep one zip per calendar day. */
	private static final long DAILY_AFTER_MS = 2L * 24L * 60L * 60L * 1000L;

	/** Delete anything older than this. */
	private static final long DELETE_AFTER_MS = 14L * 24L * 60L * 60L * 1000L;

	/** Leave a zip alone if it was written moments ago. It may still be closing. */
	private static final long FRESH_MS = 2L * 60L * 1000L;

	/** Backuper writes names like 08-11-2026 16-31-22.zip. */
	private static final DateTimeFormatter NAME_TIME = DateTimeFormatter.ofPattern("dd-MM-yyyy HH-mm-ss");

	/** When the current empty stretch started. Zero while someone is online. */
	private long emptySince;

	/** The empty stretch already has its one backup. */
	private boolean rested;

	/** Last time this plugin asked Backuper to run. */
	private long lastRequest;

	private BukkitTask task;

	/**
	 * Starts the watcher. The first play-backup waits a full interval so a restart does not write one immediately.
	 */
	@Override
	public void onEnable() {
		this.lastRequest = System.currentTimeMillis();
		this.task = Bukkit.getScheduler().runTaskTimer(this, this::tick, CHECK_TICKS, CHECK_TICKS);
		getLogger().info("Backups run every 30 minutes while someone is online, once after a minute of rest, then not again until someone returns.");
	}

	/**
	 * Stops the watcher.
	 */
	@Override
	public void onDisable() {
		if (this.task != null) {
			this.task.cancel();
		}
	}

	/**
	 * Asks for a play backup, a single rest backup, or neither.
	 */
	private void tick() {
		long now = System.currentTimeMillis();
		if (!Bukkit.getOnlinePlayers().isEmpty()) {
			this.emptySince = 0L;
			this.rested = false;
			if (now - this.lastRequest >= PLAY_GAP_MS) {
				request("someone is online");
			}
			return;
		}
		if (this.emptySince == 0L) {
			this.emptySince = now;
		}
		if (!this.rested && now - this.emptySince >= REST_AFTER_MS) {
			this.rested = true;
			request("the world has been empty for a minute");
		}
	}

	/**
	 * Asks Backuper to write one zip, then drops the copies the retention rules no longer want.
	 */
	private void request(String reason) {
		this.lastRequest = System.currentTimeMillis();
		boolean accepted = Bukkit.dispatchCommand(Bukkit.getConsoleSender(), "backuper backup local");
		getLogger().info("Backup requested (" + reason + "): " + (accepted ? "accepted" : "refused") + ".");
		prune();
	}

	/**
	 * Deletes old zips. Young copies all stay. Older copies stay one per block of time.
	 */
	private void prune() {
		File folder = new File(getDataFolder().getParentFile(), "Backuper/Backups");
		File[] files = folder.listFiles((dir, name) -> name.endsWith(".zip"));
		if (files == null) {
			return;
		}
		long now = System.currentTimeMillis();
		List<Zip> zips = new ArrayList<>();
		for (File file : files) {
			Zip zip = Zip.of(file, now);
			if (zip != null) {
				zips.add(zip);
			}
		}
		zips.sort(Comparator.comparingLong(Zip::when).reversed());
		Map<Long, Boolean> keptBuckets = new HashMap<>();
		Map<LocalDate, Boolean> keptDays = new HashMap<>();
		ZoneId zone = ZoneId.systemDefault();
		int removed = 0;
		for (Zip zip : zips) {
			long age = now - zip.when();
			if (age < FRESH_MS || age < KEEP_ALL_MS) {
				continue;
			}
			boolean drop;
			if (age >= DELETE_AFTER_MS) {
				drop = true;
			} else if (age < DAILY_AFTER_MS) {
				long bucket = zip.when() / HOURLY_BUCKET_MS;
				drop = keptBuckets.putIfAbsent(bucket, Boolean.TRUE) != null;
			} else {
				LocalDate day = Instant.ofEpochMilli(zip.when()).atZone(zone).toLocalDate();
				drop = keptDays.putIfAbsent(day, Boolean.TRUE) != null;
			}
			if (drop && zip.file().delete()) {
				removed++;
			}
		}
		if (removed > 0) {
			getLogger().info("Removed " + removed + " old backup" + (removed == 1 ? "" : "s") + ".");
		}
	}

	/**
	 * One zip and the time written into its name.
	 */
	private record Zip(File file, long when) {

		/**
		 * Reads the time from the file name. A name that does not match is left alone.
		 */
		static Zip of(File file, long now) {
			String name = file.getName();
			if (!name.endsWith(".zip")) {
				return null;
			}
			String stamp = name.substring(0, name.length() - 4);
			try {
				long when = LocalDateTime.parse(stamp, NAME_TIME)
					.atZone(ZoneId.systemDefault())
					.toInstant()
					.toEpochMilli();
				if (when > now + 60_000L) {
					return null;
				}
				return new Zip(file, when);
			} catch (DateTimeParseException bad) {
				return null;
			}
		}
	}
}
