package lan.grass;

import org.bukkit.Bukkit;
import org.bukkit.Material;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.player.PlayerJoinEvent;
import org.bukkit.inventory.ItemStack;
import org.bukkit.plugin.java.JavaPlugin;

import java.io.File;
import java.io.IOException;

/**
 * Hands 3n4z a single grass block, because nobody on the server is an operator.
 */
public final class GiveGrass extends JavaPlugin implements Listener {

	/** Player who asked for the block. */
	private static final String PLAYER = "3n4z";

	/**
	 * Listen until the block has been given.
	 */
	@Override
	public void onEnable() {
		if (this.alreadyGiven()) {
			return;
		}
		Bukkit.getPluginManager().registerEvents(this, this);
		Player online = Bukkit.getPlayerExact(PLAYER);
		if (online != null) {
			this.handOver(online);
		}
	}

	/**
	 * Gives the block the first time that player joins.
	 */
	@EventHandler
	public void onJoin(PlayerJoinEvent event) {
		if (!PLAYER.equals(event.getPlayer().getName()) || this.alreadyGiven()) {
			return;
		}
		this.handOver(event.getPlayer());
	}

	/**
	 * Puts one grass block in the inventory, or drops it if the inventory is full.
	 */
	private void handOver(Player player) {
		ItemStack block = new ItemStack(Material.GRASS_BLOCK, 1);
		if (!player.getInventory().addItem(block).isEmpty()) {
			player.getWorld().dropItemNaturally(player.getLocation(), block);
		}
		try {
			new File(this.getDataFolder(), "given").createNewFile();
		} catch (IOException error) {
			this.getLogger().warning("Could not record the grass block handoff.");
		}
		this.getLogger().info("Gave a grass block to " + player.getName() + ".");
	}

	/**
	 * True once the handoff file exists.
	 */
	private boolean alreadyGiven() {
		return new File(this.getDataFolder(), "given").isFile();
	}
}
