#!/usr/bin/env python3
"""Print the saved gamerule file for each dimension."""

import gzip
import re
from pathlib import Path


def strings_of(data: bytes) -> list[str]:
	"""Readable text stored in one data file."""
	return [item.decode() for item in re.findall(rb"[\x20-\x7e]{3,}", data)]


def main() -> None:
	"""Show each dimension's saved rules."""
	root = Path("/opt/minecraft/world/dimensions/minecraft")
	for path in sorted(root.glob("*/data/minecraft/game_rules.dat")):
		raw = path.read_bytes()
		try:
			data = gzip.decompress(raw)
			kind = "gzip"
		except OSError:
			data = raw
			kind = "raw"
		print(path, kind, len(data))
		for item in strings_of(data):
			print(" ", item)


if __name__ == "__main__":
	main()
