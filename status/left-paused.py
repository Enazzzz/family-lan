#!/usr/bin/env python3
"""Boot with paused rule files and no idle flag, and check that startup undoes them.

The server is stopped only for the file swap. Awake copies are kept so a failed
check can be put back.
"""

import os
import pwd
import shutil
import subprocess
import time
from pathlib import Path

RULES = Path("/opt/minecraft/world/dimensions/minecraft")
PAUSED = Path("/tmp/paused-rules")
AWAKE = Path("/tmp/awake-rules")
PLUGIN = Path("/opt/minecraft/plugins/IdleGuard")
STATE = PLUGIN / "state.txt"


def run(args: list[str]) -> subprocess.CompletedProcess[str]:
	"""Run one command and keep its text."""
	return subprocess.run(args, capture_output=True, text=True, check=False)


def own(path: Path) -> None:
	"""Give a world or plugin file back to the Minecraft account."""
	owner = pwd.getpwnam("minecraft")
	os.chown(path, owner.pw_uid, owner.pw_gid)


def pairs(path: Path) -> dict[str, str]:
	"""Read a key=value file."""
	data = {}
	if not path.exists():
		return data
	for line in path.read_text(encoding="utf-8").splitlines():
		if "=" in line:
			key, value = line.split("=", 1)
			data[key] = value
	return data


def snapshot(folder: Path) -> None:
	"""Copy the three live rule files into one folder."""
	if folder.exists():
		shutil.rmtree(folder)
	for path in RULES.glob("*/data/minecraft/game_rules.dat"):
		target = folder / path.relative_to(RULES)
		target.parent.mkdir(parents=True, exist_ok=True)
		shutil.copy2(path, target)


def restore_awake() -> None:
	"""Put the awake rule files back if the check cannot finish."""
	for path in AWAKE.glob("*/data/minecraft/game_rules.dat"):
		target = RULES / path.relative_to(AWAKE)
		shutil.copy2(path, target)
		own(target)


def main() -> None:
	"""Swap in the paused files while stopped, then require the paused-rules restore."""
	state = pairs(STATE)
	if state.get("players") not in {None, "0"}:
		raise SystemExit(f"refusing: players={state.get('players')}")
	if not PAUSED.exists():
		raise SystemExit("paused copies are missing")
	print("stopping", flush=True)
	subprocess.run(["systemctl", "stop", "minecraft"], check=True)
	snapshot(AWAKE)
	for path in PAUSED.glob("*/data/minecraft/game_rules.dat"):
		target = RULES / path.relative_to(PAUSED)
		shutil.copy2(path, target)
		own(target)
	flag = PLUGIN / "idle.flag"
	flag.write_text("idle=false\n", encoding="utf-8")
	own(flag)
	pending = PLUGIN / "pending.txt"
	pending.unlink(missing_ok=True)
	baseline = (PLUGIN / "baseline.txt").read_text(encoding="utf-8")
	if "advance_time true" not in baseline:
		restore_awake()
		subprocess.run(["systemctl", "start", "minecraft"], check=True)
		raise SystemExit("baseline is not the awake rules; put the world back")
	print("starting with paused files", flush=True)
	started = time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime())
	subprocess.run(["systemctl", "start", "minecraft"], check=True)
	deadline = time.time() + 90
	reason = ""
	while time.time() < deadline:
		log = run(["journalctl", "-u", "minecraft", "--since", started, "--no-pager"])
		if "Restored world rules after the server was stopped while resting" in log.stdout and "Done (" in log.stdout:
			for line in log.stdout.splitlines():
				if "Restored world rules" in line:
					reason = line
			break
		time.sleep(2)
	else:
		subprocess.run(["systemctl", "stop", "minecraft"], check=False)
		restore_awake()
		subprocess.run(["systemctl", "start", "minecraft"], check=True)
		raise SystemExit("no restore line; awake files copied back and the server was started")
	print(reason)
	now = pairs(STATE)
	print("idle", now.get("idle"), "time", now.get("rule.world.advance_time"), "ticks", now.get("rule.world.random_tick_speed"))
	awake = now.get("rule.world.advance_time") == "true" and now.get("rule.world.random_tick_speed") == "3"
	if "(paused rules)" not in reason or not awake:
		subprocess.run(["systemctl", "stop", "minecraft"], check=False)
		restore_awake()
		subprocess.run(["systemctl", "start", "minecraft"], check=True)
		raise SystemExit("restore did not use the paused-rules path; awake files copied back")
	if now.get("players") not in {None, "0"}:
		raise SystemExit("a player appeared during the check")
	print("ok paused-rules restore")


if __name__ == "__main__":
	main()
