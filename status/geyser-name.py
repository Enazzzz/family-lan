#!/usr/bin/env python3
"""Print Geyser's plugin name so IdleGuard can load after it."""

import zipfile
from pathlib import Path


def main() -> None:
	"""Show the name field from Geyser's plugin.yml."""
	jar = Path("/opt/minecraft/plugins/Geyser-Spigot.jar")
	with zipfile.ZipFile(jar) as archive:
		text = archive.read("plugin.yml").decode()
	for line in text.splitlines():
		if line.startswith("name:") or line.startswith("main:"):
			print(line)


if __name__ == "__main__":
	main()
