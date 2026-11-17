#!/usr/bin/env python3
"""Install the new plugin only when nobody is online."""

import subprocess
from pathlib import Path


def main() -> None:
	"""Refuse to restart Minecraft while a player is connected."""
	state = Path("/opt/minecraft/plugins/IdleGuard/state.txt").read_text(encoding="utf-8")
	players = ""
	for line in state.splitlines():
		if line.startswith("players="):
			players = line.split("=", 1)[1].strip()
	print("players", players)
	if players != "0":
		raise SystemExit("someone is online")
	subprocess.run(["python3", "/tmp/lan-setup/name-server.py"], check=True)
	subprocess.run(["python3", "/tmp/lan-setup/install.py"], check=True)


if __name__ == "__main__":
	main()
