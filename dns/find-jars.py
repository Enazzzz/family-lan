#!/usr/bin/env python3
"""Resolve the real jar links for Backuper and OnePlayerSleep."""

import json
import urllib.request

UA = "lan-bedrock-setup/1.0 (family minecraft server)"


def fetch(url: str) -> bytes:
	"""Download one URL with a non-generic user agent."""
	req = urllib.request.Request(url, headers={"User-Agent": UA})
	with urllib.request.urlopen(req, timeout=60) as resp:
		return resp.read()


def show_version(label: str, version: dict) -> None:
	"""Print the primary file for one Modrinth version."""
	files = version.get("files") or []
	primary = next((item for item in files if item.get("primary")), files[0])
	print(label, version.get("version_number"), version.get("game_versions"))
	print(primary.get("url"), primary.get("filename"))


def main() -> None:
	"""Print jar URLs."""
	show_version("BACKURER", json.loads(fetch("https://api.modrinth.com/v2/version/PQ6Njsb2")))
	versions = json.loads(fetch("https://api.modrinth.com/v2/project/RfE1BSdK/version?loaders=%5B%22paper%22%5D"))
	show_version("SLEEP", versions[0])


if __name__ == "__main__":
	main()
