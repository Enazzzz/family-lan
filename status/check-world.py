#!/usr/bin/env python3
"""Confirm the family world booted and find the locator rule."""

import gzip
import subprocess
from pathlib import Path

world = Path("/opt/minecraft/world")
print("--- rules ---")
for path in sorted(world.rglob("game_rules.dat")):
	raw = path.read_bytes()
	try:
		data = gzip.decompress(raw)
	except OSError:
		data = raw
	print(path.relative_to(world), "bytes", len(data), "locator", data.find(b"locator_bar"))

log = subprocess.run(
	["journalctl", "-u", "minecraft", "--since", "4 min ago", "--no-pager"],
	capture_output=True,
	text=True,
	check=False,
).stdout
print("--- log ---")
for line in log.splitlines():
	if any(word in line for word in ("Done (", "Preparing spawn", "plugin", "ERROR", "ChestShop", "AuctionHouse", "FamilyCoins", "BedrockProbe", "Vault v", "Spawned", "level")):
		if "geolocation" in line or "Unsafe" in line or "floodgate" in line and "WARN" in line:
			continue
		print(line)
