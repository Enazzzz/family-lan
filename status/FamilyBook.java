package lan.book;

import org.bukkit.Bukkit;
import org.bukkit.GameRule;
import org.bukkit.Keyed;
import org.bukkit.NamespacedKey;
import org.bukkit.World;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.player.PlayerJoinEvent;
import org.bukkit.inventory.Recipe;
import org.bukkit.plugin.java.JavaPlugin;

import java.util.HashSet;
import java.util.Iterator;
import java.util.Set;

/**
 * Keeps the recipe book fully open and keeps phantoms from appearing.
 */
public final class FamilyBook extends JavaPlugin implements Listener {

	/**
	 * Apply the world rules and fill the book for anyone already here.
	 */
	@Override
	public void onEnable() {
		this.applyRules();
		Bukkit.getPluginManager().registerEvents(this, this);
		for (Player player : Bukkit.getOnlinePlayers()) {
			this.unlock(player);
		}
	}

	/**
	 * Fill the book as soon as someone joins, including people who were offline.
	 */
	@EventHandler
	public void onJoin(PlayerJoinEvent event) {
		this.unlock(event.getPlayer());
	}

	/**
	 * Stop phantom spawns and stop the book from hiding unfound recipes.
	 */
	private void applyRules() {
		for (World world : Bukkit.getWorlds()) {
			world.setGameRule(GameRule.DO_INSOMNIA, false);
			world.setGameRule(GameRule.DO_LIMITED_CRAFTING, false);
			this.getLogger().info(world.getName() + " phantoms " + world.getGameRuleValue(GameRule.DO_INSOMNIA) + ", limited crafting " + world.getGameRuleValue(GameRule.DO_LIMITED_CRAFTING));
		}
	}

	/**
	 * Mark every server recipe as known so the book shows the full list.
	 */
	private void unlock(Player player) {
		Set<NamespacedKey> keys = new HashSet<NamespacedKey>();
		Iterator<Recipe> recipes = Bukkit.recipeIterator();
		while (recipes.hasNext()) {
			Recipe recipe = recipes.next();
			if (recipe instanceof Keyed keyed) {
				keys.add(keyed.getKey());
			}
		}
		int added = player.discoverRecipes(keys);
		this.getLogger().info(player.getName() + " knows the recipe book (" + added + " newly opened, " + keys.size() + " total).");
	}
}
