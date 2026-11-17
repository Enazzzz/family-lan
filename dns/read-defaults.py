#!/usr/bin/env python3
"""Print the default settings we need to change before the first boot."""

import zipfile
from pathlib import Path

PLUGINS = Path("/opt/minecraft/plugins")
FILES = {
	"Backuper.jar": [
		"config.yml",
		"local_config.yml",
		"backup_config.yml",
		"ftp_config.yml",
		"sftp_config.yml",
		"webdav_config.yml",
		"google_drive_config.yml",
		"plugin.yml",
	],
	"LagProtection.jar": ["plugin.yml", "config.yml"],
	"OnePlayerSleep.jar": ["plugin.yml", "config.yml"],
}


def main() -> None:
	"""Show packed configs for the plugins whose defaults matter."""
	for jar_name, names in FILES.items():
		with zipfile.ZipFile(PLUGINS / jar_name) as archive:
			for name in names:
				print(f"\n===== {jar_name} {name} =====")
				print(archive.read(name).decode("utf-8", "replace")[:5000])
	with zipfile.ZipFile(PLUGINS / "Plan.jar") as archive:
		text = archive.read("assets/plan/config.yml").decode("utf-8", "replace")
	print("\n===== Plan config excerpts =====")
	keep = False
	for line in text.splitlines():
		if line.startswith("  ") is False and line.endswith(":") and not line.startswith(" "):
			keep = line.split(":")[0] in {
				"Webserver",
				"Database",
				"Plugin",
				"Data_gathering",
				"Geolocation",
			}
		if keep:
			print(line)


if __name__ == "__main__":
	main()
