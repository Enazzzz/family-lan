#!/usr/bin/env python3
"""Print the Geyser keys that control custom items and resource packs."""

from pathlib import Path

path = Path("/opt/minecraft/plugins/Geyser-Spigot/config.yml")
needles = ("custom", "pack", "enable-", "force")
for line in path.read_text(encoding="utf-8").splitlines():
	lower = line.lower()
	if any(needle in lower for needle in needles):
		print(line)
