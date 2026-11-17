"""Describe a few overworld map tiles."""
import struct
from pathlib import Path

root = Path("/opt/minecraft/bluemap/web/maps/world/tiles/1")
count = 0
for path in sorted(root.rglob("*.png")):
	data = path.read_bytes()
	width, height = struct.unpack(">II", data[16:24])
	print(path.relative_to(root), width, height, len(data))
	count += 1
	if count >= 12:
		break
