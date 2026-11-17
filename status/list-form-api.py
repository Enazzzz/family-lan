#!/usr/bin/env python3
"""List Floodgate and Geyser classes we can call for Bedrock forms."""

import zipfile
from pathlib import Path


def names(path: Path, needles: tuple[str, ...]) -> None:
	"""Print class names that mention forms or the Floodgate API."""
	print("---", path.name)
	with zipfile.ZipFile(path) as jar:
		for entry in jar.namelist():
			if not entry.endswith(".class"):
				continue
			lower = entry.lower()
			if any(needle in lower for needle in needles):
				print(entry)


def main() -> None:
	"""Scan the installed bridge jars."""
	plugins = Path("/opt/minecraft/plugins")
	for path in sorted(plugins.glob("*.jar")):
		if "floodgate" in path.name.lower() or "geyser" in path.name.lower():
			names(path, ("floodgateapi", "simpleform", "cumulus", "plugin.yml"))


if __name__ == "__main__":
	main()
