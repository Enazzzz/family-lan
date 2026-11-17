#!/usr/bin/env python3
"""Summarize BlueMap tile files and copy one low-res tile out for inspection."""

import os
import shutil
from collections import Counter
from pathlib import Path

ROOT = Path("/opt/minecraft/bluemap/web/maps/world")


def main() -> None:
	"""Print extension counts and publish a sample tile."""
	counts: Counter[str] = Counter()
	for dirpath, _dirs, files in os.walk(ROOT):
		for name in files:
			counts[name.rsplit(".", 1)[-1]] += 1
	print(dict(counts))
	src = ROOT / "tiles" / "1" / "x0" / "z0.png"
	dest = Path("/tmp/tile.png")
	shutil.copy(src, dest)
	dest.chmod(0o644)
	print(src, src.stat().st_size)


if __name__ == "__main__":
	main()
