#!/usr/bin/env python3
"""Give the server a 6G ceiling and turn on the safe Paper performance settings."""

from pathlib import Path

MINECRAFT = Path("/opt/minecraft")
UNIT = Path("/etc/systemd/system/minecraft.service")


def replace_once(path: Path, old: str, new: str) -> None:
	"""Replace one exact setting and stop if the file no longer matches."""
	text = path.read_text(encoding="utf-8")
	if old not in text:
		raise SystemExit(f"missing in {path}: {old}")
	path.write_text(text.replace(old, new, 1), encoding="utf-8")


def raise_heap() -> None:
	"""Let the heap grow to 6G, starting at 5G so the OS still has room."""
	replace_once(UNIT, "-Xms2G -Xmx4G", "-Xms5G -Xmx6G -XX:+UseStringDeduplication")


def properties() -> None:
	"""Keep a far view, but tick fewer chunks and skip LAN packet compression."""
	path = MINECRAFT / "server.properties"
	replace_once(path, "simulation-distance=10", "simulation-distance=6")
	replace_once(path, "network-compression-threshold=256", "network-compression-threshold=-1")
	replace_once(path, "entity-broadcast-range-percentage=100", "entity-broadcast-range-percentage=80")


def spigot() -> None:
	"""Merge loose items and stop far-away mobs from thinking every tick."""
	path = MINECRAFT / "spigot.yml"
	replace_once(path, "    arrow-despawn-rate: 1200", "    arrow-despawn-rate: 300")
	replace_once(path, "      animals: 32", "      animals: 24")
	replace_once(path, "      monsters: 32", "      monsters: 24")
	replace_once(path, "      misc: 16", "      misc: 12")
	replace_once(path, "      water: 16", "      water: 12")
	replace_once(path, "      villagers: 32", "      villagers: 24")
	replace_once(path, "      flying-monsters: 32", "      flying-monsters: 24")
	replace_once(path, "      item: 0.5", "      item: 3.0")
	replace_once(path, "      exp: -1.0", "      exp: 4.0")


def paper_world() -> None:
	"""Use the faster redstone engine and cheaper explosions, armor stands, and farm junk."""
	path = MINECRAFT / "config" / "paper-world-defaults.yml"
	replace_once(path, "    do-collision-entity-lookups: true", "    do-collision-entity-lookups: false")
	replace_once(path, "    inactive-mob-goal-selector-throttle-rate: disabled", "    inactive-mob-goal-selector-throttle-rate: 10")
	replace_once(path, "      enabled: false", "      enabled: true")
	replace_once(path, "    non-player-arrow-despawn-rate: default", "    non-player-arrow-despawn-rate: 200")
	replace_once(path, "  optimize-explosions: false", "  optimize-explosions: true")
	replace_once(path, "  disable-move-event: false", "  disable-move-event: true")
	replace_once(path, "  redstone-implementation: VANILLA", "  redstone-implementation: ALTERNATE_CURRENT")
	replace_once(path, "  update-pathfinding-on-block-update: true", "  update-pathfinding-on-block-update: false")


def paper_global() -> None:
	"""Keep more region files cached now that the heap is larger."""
	path = MINECRAFT / "config" / "paper-global.yml"
	replace_once(path, "  region-file-cache-size: 256", "  region-file-cache-size: 512")


def bukkit() -> None:
	"""Lower the hostile mob cap a little. Animals stay as they were."""
	path = MINECRAFT / "bukkit.yml"
	replace_once(path, "  monsters: 70", "  monsters: 50")


def main() -> None:
	"""Apply the memory change and the gameplay-safe performance settings."""
	raise_heap()
	properties()
	spigot()
	paper_world()
	paper_global()
	bukkit()
	print("updated")


if __name__ == "__main__":
	main()
