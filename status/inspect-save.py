#!/usr/bin/env python3
"""Show what the resting save actually wrote, and which rule names are in level.dat."""

import gzip
import re
import time
from pathlib import Path


def main() -> None:
	"""Print recent world files and the readable strings inside level.dat."""
	now = time.time()
	world = Path("/opt/minecraft/world")
	recent = []
	for path in world.rglob("*"):
		try:
			if not path.is_file():
				continue
			age = now - path.stat().st_mtime
		except OSError:
			continue
		if age < 300:
			recent.append((age, path.stat().st_size, path))
	recent.sort()
	print("recent files", len(recent))
	for age, size, path in recent[:40]:
		print(f"{int(age):4d}s {size:8d} {path}")
	data = gzip.open(world / "level.dat", "rb").read()
	print("uncompressed", len(data))
	strings = re.findall(rb"[\x20-\x7e]{4,}", data)
	print("strings", len(strings))
	for item in strings:
		print(" ", item.decode())


if __name__ == "__main__":
	main()
