#!/usr/bin/env python3
"""Sample BlueMap tiles and print the map config that controls rendering."""

import os
import struct
import zlib
from pathlib import Path

MAPS = Path("/opt/minecraft/plugins/BlueMap")
TILES = Path("/opt/minecraft/bluemap/web/maps/world/tiles")


def png_size_and_colors(path: Path) -> str:
	"""Read a PNG's size and a rough count of non-black pixels."""
	data = path.read_bytes()
	if data[:8] != b"\x89PNG\r\n\x1a\n":
		return f"{path.name} not a png ({len(data)} bytes)"
	# IHDR is the first chunk.
	length = struct.unpack(">I", data[8:12])[0]
	ctype = data[12:16]
	ihdr = data[16:16 + length]
	width, height, bit_depth, color_type = struct.unpack(">IIBB", ihdr[:10])
	return f"{path.relative_to(TILES)} {width}x{height} depth={bit_depth} color={color_type} bytes={len(data)}"


def main() -> None:
	"""Report tile headers and the BlueMap map configs."""
	pngs = sorted(TILES.rglob("*.png"))
	print(f"pngs {len(pngs)}")
	for path in pngs[:12]:
		print(png_size_and_colors(path))
	print("---configs---")
	for path in sorted(MAPS.rglob("*")):
		if path.is_file() and path.suffix in {".conf", ".txt", ".yml"}:
			print(f"\n===== {path} =====")
			print(path.read_text(encoding="utf-8")[:4000])


if __name__ == "__main__":
	main()
