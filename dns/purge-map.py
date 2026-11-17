#!/usr/bin/env python3
"""Delete the blank BlueMap tiles so the next start renders them with textures."""

import shutil
from pathlib import Path

MAPS = Path("/opt/minecraft/bluemap/web/maps")


def main() -> None:
	"""Remove rendered tiles and the progress records for every map."""
	for map_dir in sorted(MAPS.iterdir()):
		if not map_dir.is_dir():
			continue
		for name in ("tiles", "rstate"):
			path = map_dir / name
			if path.exists():
				shutil.rmtree(path)
				print(f"removed {path}")


if __name__ == "__main__":
	main()
