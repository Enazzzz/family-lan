#!/usr/bin/env python3
"""Print readable names in level.dat that mention spawn or the player position."""

import gzip
import struct
from pathlib import Path

world = Path("/opt/minecraft/world")
level = gzip.decompress((world / "level.dat").read_bytes())
words = []
current = []
for byte in level:
	if 32 <= byte < 127:
		current.append(chr(byte))
	else:
		if len(current) >= 4:
			words.append("".join(current))
		current = []
for word in words:
	lower = word.lower()
	if "spawn" in lower or "player" in lower or "pos" == lower:
		print(word)

player = world / "players" / "data" / "00000000-0000-0000-0000-000000000000.dat"
if player.exists():
	data = gzip.decompress(player.read_bytes())
	index = data.find(b"Pos")
	print("player Pos tag", index)
	if index >= 0:
		# TAG_List of 3 doubles follows the name when the type byte is 9.
		payload = index + 3
		if data[index - 3] == 9:
			print("list type", data[payload], "count", struct.unpack(">i", data[payload + 1:payload + 5])[0])
			start = payload + 5
			print([struct.unpack(">d", data[start + 8 * i:start + 8 * i + 8])[0] for i in range(3)])
