#!/usr/bin/env python3
"""Download the new plugins and list any default configs packed inside them."""

import urllib.request
import zipfile
from pathlib import Path

UA = "lan-bedrock-setup/1.0 (family minecraft server)"
DEST = Path("/opt/minecraft/plugins")
JARS = {
	"GSit.jar": "https://hangarcdn.papermc.io/plugins/Gecolay/GSit/versions/3.8.0/PAPER/GSit-3.8.0.jar",
	"Backuper.jar": "https://cdn.modrinth.com/data/7cMAqMND/versions/PQ6Njsb2/Backuper-4.1.2.jar",
	"Plan.jar": "https://cdn.modrinth.com/data/wJQfHhxh/versions/atygmVru/Plan-5.9-dev-build-3786.jar",
	"OnePlayerSleep.jar": "https://cdn.modrinth.com/data/RfE1BSdK/versions/JwSofX5c/OnePlayerSleep-4.1.0.jar",
	"LagProtection.jar": "https://cdn.modrinth.com/data/St8gcjjJ/versions/PPyE8CS6/lag_protection-1.2.jar",
}


def download(url: str, dest: Path) -> None:
	"""Save a URL and reject anything that is not a jar."""
	req = urllib.request.Request(url, headers={"User-Agent": UA})
	with urllib.request.urlopen(req, timeout=180) as resp:
		data = resp.read()
	if not data.startswith(b"PK"):
		raise SystemExit(f"{dest.name} is not a jar ({len(data)} bytes)")
	dest.write_bytes(data)
	print(f"saved {dest.name} {len(data)}")


def list_configs(path: Path) -> None:
	"""Print config-like files stored in a plugin jar."""
	with zipfile.ZipFile(path) as archive:
		names = [name for name in archive.namelist() if name.endswith((".yml", ".yaml", ".conf"))]
		print(path.name, names[:30])


def main() -> None:
	"""Download every plugin, then show where its default config lives."""
	for name, url in JARS.items():
		download(url, DEST / name)
	for name in JARS:
		list_configs(DEST / name)


if __name__ == "__main__":
	main()
