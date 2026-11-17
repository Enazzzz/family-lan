#!/usr/bin/env python3
"""Find how BlueMap locates an overworld's region folder."""

import zipfile
from pathlib import Path

JAR = Path("/opt/minecraft/plugins/BlueMap.jar")
NEEDLES = (
	b"dimensions/minecraft/overworld",
	b"dimensions",
	b"/region",
	b"getRegionFolder",
)


def main() -> None:
	"""Print archive entries whose bytes mention the overworld region layout."""
	with zipfile.ZipFile(JAR) as archive:
		names = archive.namelist()
		print(f"entries {len(names)}")
		for name in names:
			if name.endswith(".jar") or "region" in name.lower() or name.endswith("plugin.yml"):
				print(name)
		for name in names:
			if "mca/MCA" in name or name.endswith("MCAWorld.class") or "World.class" in name and "mca" in name:
				print("class", name)


if __name__ == "__main__":
	main()
