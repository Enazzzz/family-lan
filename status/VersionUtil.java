package me.jumper251.replay.utils;

import java.lang.reflect.Field;
import java.util.Arrays;

import org.bukkit.Bukkit;
import org.bukkit.entity.Player;

/**
 * Detects the server version. Paper 26.3 reports a build token in the version
 * string, which the original parser tried to read as a number.
 */
public class VersionUtil {

	public static VersionEnum VERSION;

	static {
		VERSION = VersionEnum.parseVersion();
	}

	/** True when the running server is exactly this version. */
	public static boolean isCompatible(VersionEnum ve) {
		return VERSION.equals(ve);
	}

	/** True when the running server is this version or newer. */
	public static boolean isAbove(VersionEnum ve) {
		return VERSION.getOrder() >= ve.getOrder();
	}

	/** True when the running server is this version or older. */
	public static boolean isBelow(VersionEnum ve) {
		return VERSION.getOrder() <= ve.getOrder();
	}

	/** True when the running server sits between the two versions, inclusive. */
	public static boolean isBetween(VersionEnum ve1, VersionEnum ve2) {
		return isAbove(ve1) && isBelow(ve2);
	}

	/** Loads a legacy net.minecraft.server class. Kept so the rest of the plugin still links. */
	public static Class<?> getNmsClass(String nmsClassName) throws ClassNotFoundException {
		return Class.forName("net.minecraft.server." + Bukkit.getServer().getClass().getPackage().getName().replace(".", ",").split(",")[3] + "." + nmsClassName);
	}

	/** Sends one packet through the old NMS path. The current plugin uses ProtocolLib instead. */
	public static void sendPacket(Player player, Object packet) {
		try {
			Object nmsPlayer = player.getClass().getMethod("getHandle").invoke(player);
			Field playerConnectionField = nmsPlayer.getClass().getField("playerConnection");
			Object connection = playerConnectionField.get(nmsPlayer);
			connection.getClass().getMethod("sendPacket", Class.forName("net.minecraft.server." + VersionUtil.VERSION + ".Packet")).invoke(connection, packet);
		} catch (Exception error) {
			error.printStackTrace();
		}
	}

	/** Versions AdvancedReplay knows how to branch on. */
	public enum VersionEnum {

		V1_8(1),
		V1_9(2),
		V1_10(3),
		V1_11(4),
		V1_12(5),
		V1_13(6),
		V1_14(7),
		V1_15(8),
		V1_16(9),
		V1_17(10),
		V1_18(11),
		V1_19(12),
		V1_20(13),
		V1_21(14),
		V1_21_10(15),
		V26_1(16);

		private int order;

		VersionEnum(int order) {
			this.order = order;
		}

		/** Position of this version in the list, oldest first. */
		public int getOrder() {
			return order;
		}

		/** The third numeric part of the enum name, or 0 when the name has none. */
		public int getPatch() {
			String[] parts = this.name().split("_");
			if (parts.length == 3) {
				return Integer.parseInt(parts[2]);
			}
			return 0;
		}

		/**
		 * Maps the server version onto the newest enum this plugin understands.
		 * Paper 26.3 puts the word "build" in the version, so only numeric parts count.
		 */
		public static VersionEnum parseVersion() {
			String version = Bukkit.getBukkitVersion().split("-")[0];
			String[] parts = version.split("\\.");
			String major = parts[0];
			String minor = parts.length > 1 ? parts[1] : "0";
			int parsedPatch = 0;
			if (parts.length > 2 && isNumber(parts[2])) {
				parsedPatch = Integer.parseInt(parts[2]);
			}
			final int patchInt = parsedPatch;
			String patchStr = String.valueOf(patchInt);
			String majorMinor = major + "_" + minor;
			String majorMinorPatch = majorMinor + "_" + patchStr;
			return Arrays.stream(VersionEnum.values())
				.filter(candidate -> candidate.toString().equals("V" + majorMinorPatch)
					|| (candidate.getPatch() != 0 && candidate.getPatch() < patchInt))
				.findAny()
				.orElseGet(() -> {
					try {
						return VersionEnum.valueOf("V" + majorMinor);
					} catch (IllegalArgumentException error) {
						Bukkit.getLogger().warning("[AdvancedReplay] Detected untested or unsupported Minecraft version: " + version + ". Falling back to latest known version.");
						return VersionEnum.values()[VersionEnum.values().length - 1];
					}
				});
		}

		/** True when every character is a digit. */
		private static boolean isNumber(String value) {
			if (value.isEmpty()) {
				return false;
			}
			for (int index = 0; index < value.length(); index++) {
				if (!Character.isDigit(value.charAt(index))) {
					return false;
				}
			}
			return true;
		}
	}
}
