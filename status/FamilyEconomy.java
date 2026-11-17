package lan.coins;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

import net.milkbowl.vault.economy.AbstractEconomy;
import net.milkbowl.vault.economy.EconomyResponse;
import org.bukkit.Bukkit;
import org.bukkit.OfflinePlayer;

/**
 * A small coin balance so shops and the auction house have money to move.
 */
public final class FamilyEconomy extends AbstractEconomy {
	private static final double STARTING = 5000;
	private final Path file;
	private final Map<UUID, Double> balances = new HashMap<>();
	private final Map<String, UUID> names = new HashMap<>();

	/**
	 * Loads the saved balances.
	 */
	public FamilyEconomy(Path file) {
		this.file = file;
		load();
	}

	@Override
	public boolean isEnabled() {
		return true;
	}

	@Override
	public String getName() {
		return "FamilyCoins";
	}

	@Override
	public int fractionalDigits() {
		return 0;
	}

	@Override
	public String format(double amount) {
		return "$" + (long) amount;
	}

	@Override
	public String currencyNamePlural() {
		return "coins";
	}

	@Override
	public String currencyNameSingular() {
		return "coin";
	}

	@Override
	public boolean hasBankSupport() {
		return false;
	}

	@Override
	public EconomyResponse createBank(String name, String player) {
		return unsupported();
	}

	@Override
	public EconomyResponse deleteBank(String name) {
		return unsupported();
	}

	@Override
	public EconomyResponse bankBalance(String name) {
		return unsupported();
	}

	@Override
	public EconomyResponse bankHas(String name, double amount) {
		return unsupported();
	}

	@Override
	public EconomyResponse bankWithdraw(String name, double amount) {
		return unsupported();
	}

	@Override
	public EconomyResponse bankDeposit(String name, double amount) {
		return unsupported();
	}

	@Override
	public EconomyResponse isBankOwner(String name, String playerName) {
		return unsupported();
	}

	@Override
	public EconomyResponse isBankMember(String name, String playerName) {
		return unsupported();
	}

	@Override
	public List<String> getBanks() {
		return List.of();
	}

	/**
	 * Banks are not part of this test.
	 */
	private EconomyResponse unsupported() {
		return new EconomyResponse(0, 0, EconomyResponse.ResponseType.NOT_IMPLEMENTED, "no banks");
	}

	@Override
	public boolean hasAccount(String playerName) {
		return names.containsKey(playerName.toLowerCase());
	}

	@Override
	public boolean hasAccount(OfflinePlayer player) {
		return balances.containsKey(player.getUniqueId());
	}

	@Override
	public boolean hasAccount(String playerName, String worldName) {
		return hasAccount(playerName);
	}

	@Override
	public boolean hasAccount(OfflinePlayer player, String worldName) {
		return hasAccount(player);
	}

	@Override
	public double getBalance(String playerName) {
		UUID id = names.get(playerName.toLowerCase());
		if (id == null) {
			return 0;
		}
		return balances.getOrDefault(id, 0.0);
	}

	@Override
	public double getBalance(OfflinePlayer player) {
		return balances.getOrDefault(player.getUniqueId(), 0.0);
	}

	@Override
	public double getBalance(String playerName, String world) {
		return getBalance(playerName);
	}

	@Override
	public double getBalance(OfflinePlayer player, String world) {
		return getBalance(player);
	}

	@Override
	public boolean has(String playerName, double amount) {
		return getBalance(playerName) >= amount;
	}

	@Override
	public boolean has(OfflinePlayer player, double amount) {
		return getBalance(player) >= amount;
	}

	@Override
	public boolean has(String playerName, String worldName, double amount) {
		return has(playerName, amount);
	}

	@Override
	public boolean has(OfflinePlayer player, String worldName, double amount) {
		return has(player, amount);
	}

	@Override
	public EconomyResponse withdrawPlayer(String playerName, double amount) {
		UUID id = names.get(playerName.toLowerCase());
		if (id == null) {
			return failed("unknown account");
		}
		return change(id, -amount);
	}

	@Override
	public EconomyResponse withdrawPlayer(OfflinePlayer player, double amount) {
		return change(player.getUniqueId(), -amount);
	}

	@Override
	public EconomyResponse withdrawPlayer(String playerName, String worldName, double amount) {
		return withdrawPlayer(playerName, amount);
	}

	@Override
	public EconomyResponse withdrawPlayer(OfflinePlayer player, String worldName, double amount) {
		return withdrawPlayer(player, amount);
	}

	@Override
	public EconomyResponse depositPlayer(String playerName, double amount) {
		UUID id = names.get(playerName.toLowerCase());
		if (id == null) {
			return failed("unknown account");
		}
		return change(id, amount);
	}

	@Override
	public EconomyResponse depositPlayer(OfflinePlayer player, double amount) {
		return change(player.getUniqueId(), amount);
	}

	@Override
	public EconomyResponse depositPlayer(String playerName, String worldName, double amount) {
		return depositPlayer(playerName, amount);
	}

	@Override
	public EconomyResponse depositPlayer(OfflinePlayer player, String worldName, double amount) {
		return depositPlayer(player, amount);
	}

	@Override
	public boolean createPlayerAccount(String playerName) {
		return createPlayerAccount(Bukkit.getOfflinePlayer(playerName));
	}

	@Override
	public boolean createPlayerAccount(OfflinePlayer player) {
		remember(player);
		balances.putIfAbsent(player.getUniqueId(), STARTING);
		save();
		return true;
	}

	@Override
	public boolean createPlayerAccount(String playerName, String worldName) {
		return createPlayerAccount(playerName);
	}

	@Override
	public boolean createPlayerAccount(OfflinePlayer player, String worldName) {
		return createPlayerAccount(player);
	}

	/**
	 * Remembers the name a shop or /pay will use for this player.
	 */
	public void remember(OfflinePlayer player) {
		if (player.getName() != null) {
			names.put(player.getName().toLowerCase(), player.getUniqueId());
		}
	}

	/**
	 * Adds or removes coins and refuses a withdrawal the account cannot cover.
	 */
	private synchronized EconomyResponse change(UUID id, double delta) {
		double balance = balances.getOrDefault(id, STARTING);
		if (delta < 0 && balance + delta < 0) {
			return new EconomyResponse(0, balance, EconomyResponse.ResponseType.FAILURE, "not enough coins");
		}
		double updated = balance + delta;
		balances.put(id, updated);
		save();
		return new EconomyResponse(Math.abs(delta), updated, EconomyResponse.ResponseType.SUCCESS, "");
	}

	/**
	 * A failed economy call.
	 */
	private EconomyResponse failed(String message) {
		return new EconomyResponse(0, 0, EconomyResponse.ResponseType.FAILURE, message);
	}

	/**
	 * Reads uuid=amount lines.
	 */
	private void load() {
		if (!Files.exists(file)) {
			return;
		}
		try {
			for (String line : Files.readAllLines(file)) {
				String[] parts = line.split("=", 2);
				if (parts.length == 2) {
					balances.put(UUID.fromString(parts[0]), Double.parseDouble(parts[1]));
				}
			}
		} catch (IOException | IllegalArgumentException exception) {
			Bukkit.getLogger().warning("Could not read coin balances: " + exception.getMessage());
		}
	}

	/**
	 * Writes every balance. Names are learned again when those players join.
	 */
	private void save() {
		List<String> lines = balances.entrySet().stream()
			.map(entry -> entry.getKey() + "=" + entry.getValue())
			.sorted()
			.toList();
		try {
			Files.createDirectories(file.getParent());
			Files.write(file, lines);
		} catch (IOException exception) {
			Bukkit.getLogger().warning("Could not save coin balances: " + exception.getMessage());
		}
	}
}
