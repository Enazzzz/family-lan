#!/usr/bin/env python3
"""Install the join-triggered replay helper and make hour-long files save."""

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
SETUP = Path("/tmp/lan-setup")
STATUS_URL = "http://192.168.0.227:8090/api/status"
SOURCE = SETUP / "FamilyReplay.java"
PLUGIN_YML = SETUP / "family-replay.yml"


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


def compile_plugin() -> Path:
	"""Build FamilyReplay.jar against Paper and AdvancedReplay."""
	classes = SETUP / "family-replay-classes"
	if classes.exists():
		shutil.rmtree(classes)
	classes.mkdir(parents=True)
	jars = [
		"/opt/minecraft/libraries/io/papermc/paper/paper-api/26.3.build.244-stable/paper-api-26.3.build.244-stable.jar",
		"/tmp/jetbrains-annotations.jar",
		str(PLUGINS / "AdvancedReplay.jar"),
		"/opt/minecraft/libraries/net/md-5/bungeecord-chat/1.21-R0.2-deprecated+build.21/bungeecord-chat-1.21-R0.2-deprecated+build.21.jar",
	]
	jars.extend(str(path) for path in Path("/opt/minecraft/libraries/net/kyori").rglob("*.jar"))
	classpath = ":".join(jars)
	compiled = subprocess.run(
		["javac", "--release", "17", "-cp", classpath, "-d", str(classes), str(SOURCE)],
		capture_output=True,
		text=True,
	)
	print(compiled.stdout)
	print(compiled.stderr)
	if compiled.returncode != 0:
		raise SystemExit(compiled.returncode)
	staged = classes / "plugin.yml"
	shutil.copy2(PLUGIN_YML, staged)
	jar_path = SETUP / "FamilyReplay.jar"
	pack = subprocess.run(
		["jar", "cf", str(jar_path), "plugin.yml", "lan/replay/FamilyReplay.class"],
		cwd=classes,
		capture_output=True,
		text=True,
	)
	print(pack.stdout)
	print(pack.stderr)
	if pack.returncode != 0:
		raise SystemExit(pack.returncode)
	print("built", jar_path.stat().st_size, flush=True)
	return jar_path


def keep_hourly_files() -> None:
	"""Save a recording when its hour ends, and include people who join mid-visit."""
	path = PLUGINS / "AdvancedReplay" / "config.yml"
	text = path.read_text(encoding="utf-8")
	text = text.replace("save_on_stop: false", "save_on_stop: true")
	text = text.replace("add_new_players: false", "add_new_players: true")
	path.write_text(text, encoding="utf-8")
	own(path)
	print(path.read_text(encoding="utf-8"), flush=True)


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
	"""Compile the helper, adjust the hour-cap save, and restart if nobody is on."""
	if players_online() != "0":
		raise SystemExit("someone is online")
	jar_path = compile_plugin()
	if players_online() != "0":
		raise SystemExit("someone joined before the restart")
	run(["systemctl", "stop", "minecraft"])
	target = PLUGINS / "FamilyReplay.jar"
	shutil.copy2(jar_path, target)
	own(target)
	keep_hourly_files()
	started_at = time.strftime("%Y-%m-%d %H:%M:%S")
	run(["systemctl", "start", "minecraft"])
	log = wait_for_boot(started_at)
	for line in log.splitlines():
		if any(needle in line for needle in ("FamilyReplay", "AdvancedReplay", "ERROR", "Exception", "Done (")):
			print(line, flush=True)


if __name__ == "__main__":
	main()
