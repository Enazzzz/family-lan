#!/usr/bin/env python3
"""Print readable strings from BlueMap's world-folder classes."""

import re
import zipfile
from pathlib import Path

JAR = Path("/opt/minecraft/plugins/BlueMap.jar")
CLASSES = (
	"de/bluecolored/bluemap/core/world/mca/MCAWorld.class",
	"de/bluecolored/bluemap/core/world/mca/MCAUtil.class",
	"de/bluecolored/bluemap/core/world/mca/region/RegionType.class",
	"de/bluecolored/bluemap/core/world/mca/MCAWorldRegionWatchService.class",
)


def main() -> None:
	"""Show path-related strings embedded in the world loader."""
	with zipfile.ZipFile(JAR) as archive:
		for name in CLASSES:
			data = archive.read(name)
			print(f"\n===== {name} =====")
			for match in re.findall(rb"[\x20-\x7e]{4,}", data):
				text = match.decode()
				if any(word in text.lower() for word in ("region", "dimension", "world", "overworld", "mca", "folder", "path")):
					print(text)


if __name__ == "__main__":
	main()
