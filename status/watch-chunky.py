#!/usr/bin/env python3
"""Watch Chunky until the three worlds finish, or memory gets too tight."""

import subprocess
import time

WORLDS = ("minecraft:overworld", "minecraft:the_nether", "minecraft:the_end")


def snapshot() -> tuple[str, str]:
	"""Return the recent Chunky log and the memory summary."""
	log = subprocess.run(
		["journalctl", "-u", "minecraft", "--since", "2026-11-08 02:15:00", "--no-pager"],
		capture_output=True,
		text=True,
		check=False,
	).stdout
	memory = subprocess.run(["free", "-m"], capture_output=True, text=True, check=False).stdout
	return log, memory


def finished(log: str, world: str) -> bool:
	"""True once Chunky has reported that world as finished."""
	for line in log.splitlines():
		if world in line and ("Task finished" in line or "100.00%" in line or "100%" in line and "Processed" in line):
			return True
	return False


def memory_tight(memory: str) -> bool:
	"""True when the machine has started swapping or has little free RAM."""
	for line in memory.splitlines():
		if line.startswith("Mem:"):
			parts = line.split()
			available = int(parts[6])
			if available < 300:
				return True
		if line.startswith("Swap:"):
			used = int(line.split()[2])
			if used > 200:
				return True
	return False


def main() -> None:
	"""Poll for about 45 minutes. Exit 0 when generation is done, 2 if memory drops."""
	for _ in range(90):
		log, memory = snapshot()
		latest = [line for line in log.splitlines() if "Task running" in line or "Task finished" in line]
		if latest:
			print(latest[-1], flush=True)
		print(memory.strip(), flush=True)
		if memory_tight(memory):
			raise SystemExit(2)
		if all(finished(log, world) for world in WORLDS):
			print("all worlds finished", flush=True)
			return
		time.sleep(30)
	raise SystemExit("chunky still running")


if __name__ == "__main__":
	main()
