#!/usr/bin/env python3
"""Find a Geyser event our plugin can use to set both server-list lines."""

import zipfile
from pathlib import Path


def main() -> None:
	"""Print class names that look like a Bedrock ping event."""
	jar = Path("/opt/minecraft/plugins/Geyser-Spigot.jar")
	with zipfile.ZipFile(jar) as archive:
		for name in archive.namelist():
			if "Ping" in name and name.endswith(".class"):
				print(name)


if __name__ == "__main__":
	main()
