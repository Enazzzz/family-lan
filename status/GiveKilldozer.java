package lan.disc;

import org.bukkit.Bukkit;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.player.PlayerJoinEvent;
import org.bukkit.plugin.java.JavaPlugin;

import java.io.File;
import java.io.IOException;

/**
 * Gives 3n4z the Killdozer disc once, because nobody on the server is an operator.
 */
public final class GiveKilldozer extends JavaPlugin implements Listener {

	/** Disc id stored by peyajCustomDisc. */
	private static final String DISC_ID = "killdozer__army_tank__05da";

	/** Player who asked for the disc. */
	private static final String PLAYER = "3n4z";

	/**
	 * Listens for the join until the disc has been given.
	 */
	@Override
	public void onEnable() {
		if (this.alreadyGiven()) {
			return;
		}
		Bukkit.getPluginManager().registerEvents(this, this);
		this.getLogger().info("Waiting to give the Killdozer disc to " + PLAYER + ".");
	}

	/**
	 * Hands over the disc the first time that player joins.
	 */
	@EventHandler
	public void onJoin(PlayerJoinEvent event) {
		if (!PLAYER.equals(event.getPlayer().getName()) || this.alreadyGiven()) {
			return;
		}
		String reply = Bukkit.dispatchCommand(
			Bukkit.getConsoleSender(),
			"disc give " + PLAYER + " " + DISC_ID
		) ? "sent" : "refused";
		this.getLogger().info("Give command " + reply + ".");
		this.markGiven();
	}

	/**
	 * True after a previous boot already handed the disc over.
	 */
	private boolean alreadyGiven() {
		return new File(this.getDataFolder(), "given").isFile();
	}

	/**
	 * Records that the disc was handed over so a later join does not give another.
	 */
	private void markGiven() {
		this.getDataFolder().mkdirs();
		try {
			if (!new File(this.getDataFolder(), "given").createNewFile()) {
				this.getLogger().warning("The give marker was already there.");
			}
		} catch (IOException error) {
			this.getLogger().warning("Could not write the give marker: " + error.getMessage());
		}
	}
}
