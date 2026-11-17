#!/usr/bin/env python3
"""Check that the newest backup archive actually contains the world."""

import zipfile
from pathlib import Path

FOLDER = Path("/opt/minecraft/plugins/Backuper/Backups")


def main() -> None:
	"""Print a few world files from the newest zip."""
	newest = max(FOLDER.glob("*.zip"), key=lambda path: path.stat().st_mtime)
	print(newest.name, newest.stat().st_size)
	with zipfile.ZipFile(newest) as archive:
		names = archive.namelist()
	print(f"entries {len(names)}")
	for name in names:
		if name.endswith("level.dat") or "/region/" in name or name.endswith(".mca"):
			print(name)
			break
	else:
		print("no world file found")
		print("\n".join(names[:15]))


if __name__ == "__main__":
	main()
