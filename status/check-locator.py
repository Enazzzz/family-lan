#!/usr/bin/env python3
"""Print the live locator value and any spawn-like names in level.dat."""

import gzip
from pathlib import Path

world = Path("/opt/minecraft/world")
for path in sorted((world / "dimensions").rglob("game_rules.dat")):
	data = gzip.decompress(path.read_bytes())
	index = data.find(b"minecraft:locator_bar")
	value = data[index + len(b"minecraft:locator_bar")] if index >= 0 else None
	print(path.parent.parent.parent.name, "locator_bar", value)

level = gzip.decompress((world / "level.dat").read_bytes())
text = []
current = []
for byte in level:
	if 32 <= byte < 127:
		current.append(chr(byte))
	else:
		if len(current) >= 4:
			text.append("".join(current))
		current = []
for name in text:
	if "pawn" in name or "Spawn" in name or "Level" in name:
		print("name", name)
