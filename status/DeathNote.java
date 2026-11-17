package lan.idle;

import net.kyori.adventure.text.Component;
import org.bukkit.Bukkit;
import org.bukkit.World;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.entity.PlayerDeathEvent;

/**
 * Tells the family where someone died. DeadChest keeps the items. This is the coordinates.
 */
public final class DeathNote implements Listener {
	/**
	 * Broadcast one plain line with the block the player died on.
	 */
	@EventHandler
	public void onDeath(PlayerDeathEvent event) {
		Player player = event.getPlayer();
		World world = player.getWorld();
		int x = player.getLocation().getBlockX();
		int y = player.getLocation().getBlockY();
		int z = player.getLocation().getBlockZ();
		String line = player.getName() + " died at " + x + ", " + y + ", " + z + " in " + place(world);
		Bukkit.broadcast(Component.text(line));
		Bukkit.getLogger().info(line);
	}

	/**
	 * A short world name for chat. A new world kind uses its own name.
	 */
	private static String place(World world) {
		World.Environment environment = world.getEnvironment();
		switch (environment) {
			case NORMAL:
				return "the overworld";
			case NETHER:
				return "the Nether";
			case THE_END:
				return "the End";
			case CUSTOM:
				return world.getName();
			default:
				return world.getName();
		}
	}
}
