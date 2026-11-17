package lan.time;

/**
 * Sets the overworld to day inside the already running server.
 * This class cannot mention Bukkit directly. The agent loader cannot see those classes.
 */
public final class TimeAgent {
	/**
	 * Called when this jar is attached to the running Minecraft process.
	 */
	public static void agentmain(String arguments) throws Exception {
		ClassLoader loader = bukkitLoader();
		Class<?> bukkit = Class.forName("org.bukkit.Bukkit", true, loader);
		Object plugins = bukkit.getMethod("getPluginManager").invoke(null);
		Object plugin = plugins.getClass().getMethod("getPlugin", String.class).invoke(plugins, "FamilyCoins");
		if (plugin == null) {
			Object[] all = (Object[]) plugins.getClass().getMethod("getPlugins").invoke(plugins);
			plugin = all[0];
		}
		Object scheduler = bukkit.getMethod("getScheduler").invoke(null);
		Object console = bukkit.getMethod("getConsoleSender").invoke(null);
		Class<?> sender = Class.forName("org.bukkit.command.CommandSender", true, loader);
		Class<?> pluginType = Class.forName("org.bukkit.plugin.Plugin", true, loader);
		Runnable task = () -> {
			try {
				bukkit.getMethod("dispatchCommand", sender, String.class).invoke(null, console, "time set day");
				Object logger = bukkit.getMethod("getLogger").invoke(null);
				logger.getClass().getMethod("info", String.class).invoke(logger, "Set the time to day.");
			} catch (Exception exception) {
				exception.printStackTrace();
			}
		};
		scheduler.getClass().getMethod("runTask", pluginType, Runnable.class).invoke(scheduler, plugin, task);
	}

	/**
	 * Finds the class loader that already loaded Bukkit.
	 */
	private static ClassLoader bukkitLoader() {
		for (Thread thread : Thread.getAllStackTraces().keySet()) {
			ClassLoader loader = thread.getContextClassLoader();
			if (loader == null) {
				continue;
			}
			try {
				Class.forName("org.bukkit.Bukkit", false, loader);
				return loader;
			} catch (ClassNotFoundException ignored) {
				// This thread is not the Minecraft server.
			}
		}
		throw new IllegalStateException("Bukkit is not loaded");
	}
}
