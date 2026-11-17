#!/usr/bin/env python3
"""Stop the Java process with SIGKILL while the world is resting, then wait for it to return.

Refuses to run if a player is online. The fresh world has a local backup.
"""

import shutil
import subprocess
import time
from pathlib import Path

RULES = Path("/opt/minecraft/world/dimensions/minecraft")
STATE = Path("/opt/minecraft/plugins/IdleGuard/state.txt")
KEEP = Path("/tmp/paused-rules")


def pairs(path: Path) -> dict[str, str]:
	"""Read a key=value file."""
	data = {}
	for line in path.read_text(encoding="utf-8").splitlines():
		if "=" in line:
			key, value = line.split("=", 1)
			data[key] = value
	return data


def main() -> None:
	"""Kill the resting server and report whether the next start put the rules back."""
	state = pairs(STATE)
	if state.get("players") != "0" or state.get("idle") != "true":
		raise SystemExit(f"refusing: players={state.get('players')} idle={state.get('idle')}")
	if KEEP.exists():
		shutil.rmtree(KEEP)
	for path in RULES.glob("*/data/minecraft/game_rules.dat"):
		target = KEEP / path.relative_to(RULES)
		target.parent.mkdir(parents=True, exist_ok=True)
		shutil.copy2(path, target)
	print("saved paused rule files", len(list(KEEP.rglob('*.dat'))))
	subprocess.run(["systemctl", "kill", "-s", "SIGKILL", "minecraft"], check=True)
	print("sent SIGKILL", flush=True)
	deadline = time.time() + 90
	restored = False
	while time.time() < deadline:
		result = subprocess.run(
			["systemctl", "is-active", "minecraft"],
			capture_output=True,
			text=True,
			check=False,
		)
		if result.stdout.strip() == "active":
			log = subprocess.run(
				["journalctl", "-u", "minecraft", "--since", "2 min ago", "--no-pager"],
				capture_output=True,
				text=True,
				check=False,
			)
			if "Done (" in log.stdout and "Restored world rules after the server was stopped while resting" in log.stdout:
				restored = True
				break
		time.sleep(2)
	log = subprocess.run(
		["journalctl", "-u", "minecraft", "--since", "2 min ago", "--no-pager"],
		capture_output=True,
		text=True,
		check=False,
	)
	for line in log.stdout.splitlines():
		if "IdleGuard" in line or "ERROR" in line or "Done (" in line:
			print(line)
	if not STATE.exists():
		raise SystemExit("state file missing after restart")
	now = pairs(STATE)
	print("idle", now.get("idle"), "players", now.get("players"))
	for key, value in now.items():
		if key.startswith("rule."):
			print(key, value)
	if not restored:
		raise SystemExit("server did not report a restore")
	overworld = now.get("rule.world.advance_time")
	ticks = now.get("rule.world.random_tick_speed")
	fire = now.get("rule.world.fire_spread_radius_around_player")
	if overworld != "true" or ticks != "3" or fire != "128":
		raise SystemExit("rules were not restored in memory")
	print("ok crash restore")


if __name__ == "__main__":
	main()
