#!/usr/bin/env python3
"""Replace the throwaway world with the converted family world and remove the test plugins."""

import gzip
import os
import pwd
import shutil
import struct
import subprocess
import time
import zipfile
from pathlib import Path

MINECRAFT = Path("/opt/minecraft")
PLUGINS = MINECRAFT / "plugins"
ZIP_PATH = Path("/tmp/lan-setup/world.zip")
LOCATOR = b"minecraft:locator_bar"
REMOVE_JARS = (
	"AuctionHouse.jar",
	"BedrockProbe.jar",
	"ChestShop.jar",
	"FamilyCoins.jar",
	"VaultUnlocked.jar",
)
REMOVE_DIRS = (
	"AuctionHouse",
	"ChestShop",
	"FamilyCoins",
	"Vault",
	"faststats",
)


def run(args: list[str]) -> None:
	"""Run one command and stop if it fails."""
	print("+", " ".join(args), flush=True)
	subprocess.run(args, check=True)


def players_online() -> str:
	"""Read the idle plugin's player count."""
	state = PLUGINS / "IdleGuard" / "state.txt"
	if not state.exists():
		return "missing"
	for line in state.read_text(encoding="utf-8").splitlines():
		if line.startswith("players="):
			return line.split("=", 1)[1].strip()
	return "missing"


def own_tree(folder: Path) -> None:
	"""Give a world tree to the minecraft user."""
	owner = pwd.getpwnam("minecraft")
	for path in [folder, *folder.rglob("*")]:
		os.chown(path, owner.pw_uid, owner.pw_gid)


def extract_world(destination: Path) -> None:
	"""Unpack the converted world, rejecting paths that escape the folder."""
	destination.mkdir()
	with zipfile.ZipFile(ZIP_PATH) as archive:
		for info in archive.infolist():
			name = info.filename.replace("\\", "/")
			parts = [part for part in name.split("/") if part not in ("", ".")]
			if ".." in parts:
				raise SystemExit(f"unsafe path {name}")
			target = destination.joinpath(*parts)
			if name.endswith("/"):
				target.mkdir(parents=True, exist_ok=True)
				continue
			target.parent.mkdir(parents=True, exist_ok=True)
			with archive.open(info) as source, target.open("wb") as output:
				shutil.copyfileobj(source, output)


def turn_off_locator(path: Path) -> None:
	"""Set locator_bar to false in one saved rules file."""
	data = bytearray(gzip.decompress(path.read_bytes()))
	index = data.find(LOCATOR)
	if index < 0:
		print("no locator rule in", path, flush=True)
		return
	length = struct.unpack(">H", data[index - 2:index])[0]
	if data[index - 3] != 1 or length != len(LOCATOR) or data[index + len(LOCATOR)] not in (0, 1):
		raise SystemExit(f"locator_bar looks unexpected in {path}")
	data[index + len(LOCATOR)] = 0
	path.write_bytes(gzip.compress(bytes(data)))
	print("locator off", path.relative_to(MINECRAFT / "world"), flush=True)


def clear_resource_pack() -> None:
	"""Stop offering the cube pack to Java clients."""
	path = MINECRAFT / "server.properties"
	wanted = {
		"resource-pack": "",
		"resource-pack-sha1": "",
		"resource-pack-prompt": "",
		"require-resource-pack": "false",
	}
	lines = []
	seen = set()
	for line in path.read_text(encoding="utf-8").splitlines():
		key = line.split("=", 1)[0]
		if key in wanted:
			lines.append(key + "=" + wanted[key])
			seen.add(key)
		else:
			lines.append(line)
	for key, value in wanted.items():
		if key not in seen:
			lines.append(key + "=" + value)
	path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def remove_tests() -> None:
	"""Delete the shop test, the probe, and the cube pack."""
	for name in REMOVE_JARS:
		path = PLUGINS / name
		if path.exists():
			path.unlink()
			print("removed", name, flush=True)
	for name in REMOVE_DIRS:
		path = PLUGINS / name
		if path.exists():
			shutil.rmtree(path)
			print("removed", name, flush=True)
	for path in (
		PLUGINS / "Geyser-Spigot" / "custom_mappings" / "family-cube.json",
		PLUGINS / "Geyser-Spigot" / "packs" / "family-cube-bedrock.zip",
	):
		if path.exists():
			path.unlink()
			print("removed", path.name, flush=True)
	map_root = MINECRAFT / "bluemap" / "web" / "maps"
	if map_root.exists():
		shutil.rmtree(map_root)
		print("cleared old map render", flush=True)
	clear_resource_pack()
	subprocess.run(["systemctl", "disable", "--now", "family-pack.service"], check=False)
	unit = Path("/etc/systemd/system/family-pack.service")
	if unit.exists():
		unit.unlink()
	pack_dir = Path("/var/lib/family-pack")
	if pack_dir.exists():
		shutil.rmtree(pack_dir)
	script = Path("/usr/local/sbin/family-pack.py")
	if script.exists():
		script.unlink()
	run(["systemctl", "daemon-reload"])


def spawn_of(level: Path) -> str:
	"""Read the saved spawn coordinates from level.dat."""
	data = gzip.decompress(level.read_bytes())
	found = []
	for name in (b"SpawnX", b"SpawnY", b"SpawnZ"):
		index = data.find(name)
		if index < 0 or data[index - 3] != 3:
			return "unknown"
		found.append(str(struct.unpack(">i", data[index + len(name):index + len(name) + 4])[0]))
	return ", ".join(found)


def wait_until_done() -> None:
	"""Wait until this boot has finished and the test plugins are gone."""
	deadline = time.time() + 120
	while time.time() < deadline:
		log = subprocess.run(
			["journalctl", "-u", "minecraft", "--since", "3 min ago", "--no-pager"],
			capture_output=True,
			text=True,
			check=False,
		).stdout
		if "Done (" not in log:
			time.sleep(2)
			continue
		if any(name in log for name in ("ChestShop", "AuctionHouse", "FamilyCoins", "BedrockProbe", "Enabling Vault")):
			# The previous boot is still inside the window. Keep waiting for a clean one.
			if log.rfind("Done (") > max(log.rfind("ChestShop"), log.rfind("AuctionHouse"), log.rfind("FamilyCoins")):
				print("started", flush=True)
				return
		else:
			print("started", flush=True)
			return
		time.sleep(2)
	raise SystemExit("minecraft did not finish starting")


def main() -> None:
	"""Stop, swap the world, remove the tests, and start again."""
	if players_online() != "0":
		raise SystemExit("someone is online")
	if not ZIP_PATH.exists():
		raise SystemExit("converted world zip is missing")
	run(["systemctl", "stop", "minecraft"])
	world = MINECRAFT / "world"
	backup = MINECRAFT / "world-throwaway"
	if backup.exists():
		backup = MINECRAFT / "world-throwaway-2"
	world.rename(backup)
	print("backed up throwaway world to", backup.name, flush=True)
	try:
		extract_world(world)
		if not (world / "level.dat").exists():
			raise SystemExit("converted zip has no level.dat")
		own_tree(world)
		rules = sorted(world.rglob("game_rules.dat"))
		if not rules:
			raise SystemExit("converted world has no game rules")
		for path in rules:
			turn_off_locator(path)
		print("spawn", spawn_of(world / "level.dat"), flush=True)
	except Exception:
		if world.exists():
			shutil.rmtree(world)
		backup.rename(world)
		run(["systemctl", "start", "minecraft"])
		raise
	remove_tests()
	if players_online() != "0":
		raise SystemExit("someone joined before start")
	run(["systemctl", "start", "minecraft"])
	wait_until_done()


if __name__ == "__main__":
	main()
