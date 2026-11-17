#!/usr/bin/env python3
"""Print the facts the idle-mode test needs from the live server."""

from pathlib import Path


def main() -> None:
	"""Show plugin state, the latest IdleGuard log lines, and listen addresses."""
	state = Path("/opt/minecraft/plugins/IdleGuard/state.txt")
	print("STATE")
	print(state.read_text(encoding="utf-8", errors="replace") if state.exists() else "missing")
	log = Path("/opt/minecraft/logs/latest.log")
	print("LOG")
	for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
		if "IdleGuard" in line or "Done (" in line or "ERROR" in line or "Exception" in line:
			print(line)
	print("LISTEN")
	listen = Path("/proc/net/tcp")
	# Local port 1F9A is 8090. State 0A is LISTEN.
	for line in listen.read_text(encoding="utf-8").splitlines()[1:]:
		parts = line.split()
		local = parts[1]
		if local.endswith(":1F9A") and parts[3] == "0A":
			print(local)


if __name__ == "__main__":
	main()
