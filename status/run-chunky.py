#!/usr/bin/env python3
"""Close joins, install the replay plugin, and pregenerate the family world.

Chunky runs inside the server, so the process stays up. Joins are refused
until the generation pass is finished and the whitelist is opened again.
"""

import json
import os
import pwd
import shutil
import subprocess
import time
import urllib.request
import zipfile
from pathlib import Path

MINECRAFT = Path("/opt/minecraft")
PLUGINS = MINECRAFT / "plugins"
SETUP = Path("/tmp/lan-setup")
PROTOCOL_URL = "https://github.com/dmulloy2/ProtocolLib/releases/download/dev-build/ProtocolLib.jar"
REPLAY_URL = "https://cdn.modrinth.com/data/QgPMZJP2/versions/8AJTvkx0/Replay.jar"
STATUS_URL = "http://192.168.0.227:8090/api/status"
CPU_ROOT = Path("/sys/devices/system/cpu")

# Saved overworld regions run from x -1536..1535 and z -1536..2047.
# The rectangle is that box plus about one region of spare ground.
OVERWORLD = {
	"world": "world",
	"center-x": "0.0",
	"center-z": "256.0",
	"radius": "2048.0",
	"radius-z": "2304.0",
	"shape": "rectangle",
}
# Nether and End each have the four regions around the origin.
SMALL = {
	"center-x": "0.0",
	"center-z": "0.0",
	"radius": "768.0",
	"shape": "square",
}


def run(command: list[str]) -> None:
	"""Run a command and stop if it fails."""
	subprocess.run(command, check=True)


def players_online() -> str:
	"""Read the live player count from the status page."""
	with urllib.request.urlopen(STATUS_URL, timeout=5) as response:
		data = json.load(response)
	return str(data["minecraft"]["players"]["online"])


def download(url: str, destination: Path) -> None:
	"""Download a jar and reject anything that is not a plugin zip."""
	request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
	with urllib.request.urlopen(request, timeout=120) as response:
		destination.write_bytes(response.read())
	if not zipfile.is_zipfile(destination):
		destination.unlink(missing_ok=True)
		raise SystemExit(f"download was not a jar: {destination.name}")
	text = plugin_description(destination)
	if "name:" not in text:
		raise SystemExit(f"plugin description missing from {destination.name}")
	print("downloaded", destination.name, destination.stat().st_size, flush=True)


def plugin_description(path: Path) -> str:
	"""Read plugin.yml, or paper-plugin.yml when that is what the jar ships."""
	with zipfile.ZipFile(path) as archive:
		names = set(archive.namelist())
		for name in ("plugin.yml", "paper-plugin.yml"):
			if name in names:
				return archive.read(name).decode("utf-8", errors="replace")
	raise SystemExit(f"no plugin description in {path.name}")


def own(path: Path) -> None:
	"""Give a server file to the minecraft user."""
	account = pwd.getpwnam("minecraft")
	os.chown(path, account.pw_uid, account.pw_gid)


def write_task(name: str, fields: dict[str, str]) -> None:
	"""Save one Chunky task so it resumes when the server starts."""
	lines = [
		f"world={name}",
		"cancelled=false",
		f"center-x={fields['center-x']}",
		f"center-z={fields['center-z']}",
		f"radius={fields['radius']}",
		f"shape={fields['shape']}",
		"pattern=region",
		"chunks=0",
		"time=0",
		"rate-limit=0",
	]
	if "radius-z" in fields:
		lines.insert(5, f"radius-z={fields['radius-z']}")
	folder = PLUGINS / "Chunky" / "tasks"
	folder.mkdir(parents=True, exist_ok=True)
	path = folder / f"{name}.properties"
	path.write_text("\n".join(lines) + "\n", encoding="utf-8")
	own(path)
	own(folder)
	print("task", name, fields["shape"], fields["radius"], flush=True)


def set_whitelist(closed: bool) -> None:
	"""Refuse or allow joins. The server reads this when it starts."""
	path = MINECRAFT / "server.properties"
	lines = path.read_text(encoding="utf-8").splitlines()
	value = "true" if closed else "false"
	found = False
	for index, line in enumerate(lines):
		if line.startswith("white-list="):
			lines[index] = f"white-list={value}"
			found = True
	if not found:
		lines.append(f"white-list={value}")
	path.write_text("\n".join(lines) + "\n", encoding="utf-8")
	print("white-list", value, flush=True)


def grant_replay() -> None:
	"""Let everyone on this family server record and watch a replay."""
	path = MINECRAFT / "permissions.yml"
	existing = path.read_text(encoding="utf-8") if path.exists() else ""
	if "family-replay:" in existing:
		print("replay permissions already present", flush=True)
		return
	block = """
family-replay:
  description: Family can record and watch replays
  default: true
  children:
    replay.command: true
    replay.command.start: true
    replay.command.stop: true
    replay.command.info: true
    replay.command.play: true
    replay.command.overview: true
    replay.command.list: true
    replay.command.jump: true
"""
	path.write_text(existing.rstrip() + "\n" + block, encoding="utf-8")
	own(path)
	print("replay permissions added", flush=True)


def pause_bluemap() -> None:
	"""Move BlueMap aside so it does not render every new chunk during pregen."""
	for path in PLUGINS.glob("BlueMap*.jar"):
		if path.name.endswith(".paused"):
			continue
		paused = path.with_name(path.name + ".paused")
		path.rename(paused)
		print("paused", paused.name, flush=True)


def set_performance() -> None:
	"""Run the cores flat out while nobody is playing and chunks are generating."""
	turbo = CPU_ROOT / "intel_pstate" / "no_turbo"
	if turbo.exists():
		turbo.write_text("0", encoding="utf-8")
	for path in sorted(CPU_ROOT.glob("cpu[0-9]*/cpufreq/scaling_governor")):
		path.write_text("performance", encoding="utf-8")
	print("cpu performance", flush=True)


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
	"""Install the replay plugin and start pregeneration with joins closed."""
	if players_online() != "0":
		raise SystemExit("someone is online")
	SETUP.mkdir(parents=True, exist_ok=True)
	protocol = SETUP / "ProtocolLib.jar"
	replay = SETUP / "AdvancedReplay.jar"
	download(PROTOCOL_URL, protocol)
	download(REPLAY_URL, replay)
	protocol_yml = plugin_description(protocol)
	replay_yml = plugin_description(replay)
	if "name: ProtocolLib" not in protocol_yml or "name: AdvancedReplay" not in replay_yml:
		raise SystemExit("downloaded jars are not the expected plugins")
	if players_online() != "0":
		raise SystemExit("someone joined before the stop")
	run(["systemctl", "stop", "minecraft"])
	print("minecraft stopped", flush=True)
	for source, name in ((protocol, "ProtocolLib.jar"), (replay, "AdvancedReplay.jar")):
		target = PLUGINS / name
		shutil.copy2(source, target)
		own(target)
	config = PLUGINS / "Chunky" / "config.yml"
	text = config.read_text(encoding="utf-8")
	text = text.replace("continue-on-restart: false", "continue-on-restart: true")
	text = text.replace("update-interval: 1", "update-interval: 15")
	config.write_text(text, encoding="utf-8")
	own(config)
	write_task("world", OVERWORLD)
	write_task("world_nether", {"world": "world_nether", **SMALL})
	write_task("world_the_end", {"world": "world_the_end", **SMALL})
	pause_bluemap()
	set_whitelist(True)
	grant_replay()
	run(["systemctl", "stop", "minecraft-power"])
	set_performance()
	started_at = time.strftime("%Y-%m-%d %H:%M:%S")
	run(["systemctl", "start", "minecraft"])
	log = wait_for_boot(started_at)
	needles = ("ProtocolLib", "AdvancedReplay", "Chunky", "ERROR", "Exception", "white-list", "Done (")
	for line in log.splitlines():
		if any(needle in line for needle in needles):
			print(line, flush=True)


if __name__ == "__main__":
	main()
