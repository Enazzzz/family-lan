#!/usr/bin/env python3
"""Print GameRule names and one plugin's api-version."""

import subprocess
import zipfile
from pathlib import Path


def main() -> None:
	"""Show the gamerule API the idle plugin has to call."""
	subprocess.run(
		[
			"javap",
			"-public",
			"-classpath",
			"/opt/minecraft/paper.jar",
			"org.bukkit.GameRule",
		],
		check=False,
	)
	plugins = Path("/opt/minecraft/plugins")
	for jar in sorted(plugins.glob("*.jar")):
		with zipfile.ZipFile(jar) as archive:
			name = "plugin.yml" if "plugin.yml" in archive.namelist() else None
			if name is None:
				continue
			text = archive.read(name).decode("utf-8", errors="replace")
			if "api-version" in text:
				print(f"\n===== {jar.name} =====")
				for line in text.splitlines():
					if line.startswith(("name:", "main:", "api-version:", "version:")):
						print(line)
				break


if __name__ == "__main__":
	main()
