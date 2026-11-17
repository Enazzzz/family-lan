package lan.anvil;

import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.inventory.InventoryOpenEvent;
import org.bukkit.event.inventory.PrepareAnvilEvent;
import org.bukkit.inventory.AnvilInventory;
import org.bukkit.inventory.view.AnvilView;
import org.bukkit.plugin.java.JavaPlugin;

/**
 * Vanilla stops an anvil combine at 40 levels, and the Java client
 * draws "Too Expensive" from that same number. This raises the server
 * cap when the anvil opens, then sends 39 so the client allows the take.
 */
public final class FamilyAnvil extends JavaPlugin implements Listener {

	/** The Java client refuses the result at this cost. */
	private static final int CLIENT_LIMIT = 40;

	@Override
	public void onEnable() {
		this.getServer().getPluginManager().registerEvents(this, this);
		this.getLogger().info("Anvils no longer stop at Too Expensive.");
	}

	/**
	 * Raise the cap before the items are placed. The cost check runs
	 * before PrepareAnvilEvent, so changing it there is too late.
	 */
	@EventHandler
	public void onOpen(InventoryOpenEvent event) {
		if (!(event.getInventory() instanceof AnvilInventory)) {
			return;
		}
		AnvilView view = (AnvilView) event.getView();
		view.setMaximumRepairCost(Integer.MAX_VALUE);
	}

	/**
	 * Keep the result, and tell the client the cost is one under its hard stop.
	 */
	@EventHandler
	public void onPrepare(PrepareAnvilEvent event) {
		AnvilView view = event.getView();
		view.setMaximumRepairCost(Integer.MAX_VALUE);
		if (view.getRepairCost() >= CLIENT_LIMIT) {
			view.setRepairCost(CLIENT_LIMIT - 1);
		}
	}
}
