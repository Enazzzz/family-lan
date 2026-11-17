"""Measure only the lowres tiles that sit directly in an x folder."""
import struct
from pathlib import Path

root = Path("/opt/minecraft/bluemap/web/maps/world/tiles/1")
count = 0
for xdir in sorted(root.iterdir()):
	if not xdir.is_dir():
		continue
	for path in sorted(xdir.iterdir()):
		if not path.is_file() or path.suffix != ".png":
			continue
		data = path.read_bytes()
		width, height = struct.unpack(">II", data[16:24])
		print(xdir.name + "/" + path.name, width, height, len(data))
		count += 1
		if count >= 15:
			raise SystemExit
print("done", count)
