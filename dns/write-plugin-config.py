#!/usr/bin/env python3
"""Install local backup settings and keep Plan on the home network."""

import zipfile
from pathlib import Path

PLUGINS = Path("/opt/minecraft/plugins")


def write_backuper() -> None:
	"""Turn on a local backup every 30 minutes and keep a day of copies."""
	with zipfile.ZipFile(PLUGINS / "Backuper.jar") as archive:
		text = archive.read("config.yml").decode("utf-8")
	text = text.replace("autoBackupPeriod: 1440", "autoBackupPeriod: 30", 1)
	text = text.replace("maxBackupsNumber: 0", "maxBackupsNumber: 48", 1)
	text = text.replace("maxBackupsWeight: 0", "maxBackupsWeight: 20480", 1)
	text = text.replace("checkUpdates: true", "checkUpdates: false", 1)
	folder = PLUGINS / "Backuper"
	folder.mkdir(parents=True, exist_ok=True)
	(folder / "config.yml").write_text(text, encoding="utf-8")
	print("backuper config written")


def write_plan() -> None:
	"""Keep the Plan website on the LAN and skip the update check."""
	with zipfile.ZipFile(PLUGINS / "Plan.jar") as archive:
		text = archive.read("assets/plan/config.yml").decode("utf-8")
	text = text.replace("Check_for_updates: true", "Check_for_updates: false", 1)
	text = text.replace(
		"    IP_whitelist:\n      Enabled: false",
		"    IP_whitelist:\n      Enabled: true",
		1,
	)
	text = text.replace('- "192.168.0.0"', '- "192.168.0.0/16"\n        - "127.0.0.1"', 1)
	folder = PLUGINS / "Plan"
	folder.mkdir(parents=True, exist_ok=True)
	(folder / "config.yml").write_text(text, encoding="utf-8")
	print("plan config written")


def show_lag() -> None:
	"""Print the Lag Protection description packed in its jar."""
	with zipfile.ZipFile(PLUGINS / "LagProtection.jar") as archive:
		print(archive.read("plugin.yml").decode("utf-8", "replace"))


def main() -> None:
	"""Write both configs before the server starts the new plugins."""
	write_backuper()
	write_plan()
	show_lag()


if __name__ == "__main__":
	main()
