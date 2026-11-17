#!/usr/bin/env python3
"""Copy the largest rendered tile so it can be checked for real terrain colors."""

import shutil
from pathlib import Path

ROOT = Path("/opt/minecraft/bluemap/web/maps/world")


def main() -> None:
	"""Publish the biggest PNG and print its size."""
	pngs = list(ROOT.rglob("*.png"))
	print(f"pngs {len(pngs)}")
	if not pngs:
		return
	largest = max(pngs, key=lambda path: path.stat().st_size)
	dest = Path("/tmp/tile2.png")
	shutil.copy(largest, dest)
	dest.chmod(0o644)
	print(f"{largest} {largest.stat().st_size}")


if __name__ == "__main__":
	main()
