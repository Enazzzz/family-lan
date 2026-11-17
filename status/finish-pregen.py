#!/usr/bin/env python3
"""Reopen the server after pregeneration and load the fixed replay plugin."""

import json
import os
import pwd
import shutil
import subprocess
import time
import urllib.request
from pathlib import Path

MINECRAFT = Path("/opt/minecraft")
PLUGINS = MINECRAFT / "plugins"
STATUS_URL = "http://192.168.0.227:8090/api/status"


def run(command: list[str]) -> None:
	"""Run a command and stop if it fails."""
	subprocess.run(command, check=True)


def own(path: Path) -> None:
	"""Give a server file to the minecraft user."""
	account = pwd.getpwnam("minecraft")
	os.chown(path, account.pw_uid, account.pw_gid)


def players_online() -> str:
	"""Read the live player count from the status page."""
	with urllib.request.urlopen(STATUS_URL, timeout=5) as response:
		data = json.load(response)
	return str(data["minecraft"]["players"]["online"])


def finished_worlds() -> list[str]:
	"""Return the worlds Chunky has already reported as finished."""
	log = subprocess.run(
		["journalctl", "-u", "minecraft", "--since", "2026-11-08 02:15:00", "--no-pager"],
		capture_output=True,
		text=True,
		check=False,
	).stdout
	found = []
	for world in ("minecraft:overworld", "minecraft:the_nether", "minecraft:the_end"):
		if any("Task finished" in line and world in line for line in log.splitlines()):
			found.append(world)
			for line in log.splitlines():
				if "Task finished" in line and world in line:
					print(line, flush=True)
	return found


def set_whitelist(closed: bool) -> None:
	"""Allow joins again. The server reads this when it starts."""
	path = MINECRAFT / "server.properties"
	lines = path.read_text(encoding="utf-8").splitlines()
	value = "true" if closed else "false"
	for index, line in enumerate(lines):
		if line.startswith("white-list="):
			lines[index] = f"white-list={value}"
	path.write_text("\n".join(lines) + "\n", encoding="utf-8")
	print("white-list", value, flush=True)


def restore_bluemap() -> None:
	"""Put the map plugin back so it can draw the new chunks."""
	for path in PLUGINS.glob("BlueMap*.jar.paused"):
		restored = path.with_name(path.name.removesuffix(".paused"))
		path.rename(restored)
		print("restored", restored.name, flush=True)


def stop_extra_pregen() -> None:
	"""Leave finished tasks alone and do not start them again on the next boot."""
	config = PLUGINS / "Chunky" / "config.yml"
	text = config.read_text(encoding="utf-8")
	text = text.replace("continue-on-restart: true", "continue-on-restart: false")
	config.write_text(text, encoding="utf-8")
	own(config)
	tasks = PLUGINS / "Chunky" / "tasks"
	for path in tasks.glob("*.properties"):
		print(path.name, path.read_text(encoding="utf-8").strip(), flush=True)


def wait_for_boot(started_at: str) -> str:
	"""Return the log for the boot that began at started_at."""
	deadline = time.time() + 150
	while time.time() < deadline:
		log = subprocess.run(
			["journalctl", "-u", "minecraft", "--since", started_at, "--no-pager"],
			capture_output=True,
			text=True,
			check=False,
		).stdout
		if "Done (" in log and "Starting minecraft server" in log:
			return log
		time.sleep(2)
	raise SystemExit("minecraft did not finish starting")


def main() -> None:
	"""Swap in the fixed replay jar, restore the map, and open joins."""
	done = finished_worlds()
	if len(done) != 3:
		raise SystemExit(f"not all worlds finished: {done}")
	if players_online() != "0":
		raise SystemExit("someone is online")
	run(["systemctl", "stop", "minecraft"])
	print("minecraft stopped", flush=True)
	fixed = Path("/tmp/lan-setup/AdvancedReplay-fixed.jar")
	target = PLUGINS / "AdvancedReplay.jar"
	shutil.copy2(fixed, target)
	own(target)
	restore_bluemap()
	set_whitelist(False)
	stop_extra_pregen()
	run(["systemctl", "start", "minecraft-power"])
	started_at = time.strftime("%Y-%m-%d %H:%M:%S")
	run(["systemctl", "start", "minecraft"])
	log = wait_for_boot(started_at)
	needles = (
		"AdvancedReplay",
		"ProtocolLib",
		"Chunky",
		"BlueMap",
		"ERROR",
		"Exception",
		"Falling back",
		"Done (",
	)
	for line in log.splitlines():
		if any(needle in line for needle in needles):
			print(line, flush=True)


if __name__ == "__main__":
	main()
