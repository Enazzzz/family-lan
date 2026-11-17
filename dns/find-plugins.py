#!/usr/bin/env python3
"""Print the newest Hangar and Modrinth downloads for the plugins we are adding."""

import json
import urllib.request

UA = "lan-bedrock-setup/1.0 (family minecraft server)"


def fetch(url: str) -> bytes:
	"""Download one URL with a non-generic user agent."""
	req = urllib.request.Request(url, headers={"User-Agent": UA})
	with urllib.request.urlopen(req, timeout=60) as resp:
		return resp.read()


def hangar(author: str, slug: str) -> None:
	"""Print the Paper jar URL for the newest Hangar release."""
	version = fetch(f"https://hangar.papermc.io/api/v1/projects/{author}/{slug}/latestrelease").decode().strip().strip('"')
	meta = json.loads(fetch(f"https://hangar.papermc.io/api/v1/projects/{author}/{slug}/versions/{urllib.parse.quote(version, safe='')}"))
	paper = (meta.get("downloads") or {}).get("PAPER") or {}
	url = paper.get("externalUrl") or paper.get("downloadUrl")
	print(f"HANGAR {slug} {version}")
	print(url or "NO PAPER DOWNLOAD")
	plats = meta.get("platformDependencies") or meta.get("platformDependenciesFormatted") or {}
	print("platforms", plats)


def modrinth(slug: str) -> None:
	"""Print the newest Paper 26.3 file for a Modrinth project."""
	url = f"https://api.modrinth.com/v2/project/{slug}/version?loaders=%5B%22paper%22%5D&game_versions=%5B%2226.3%22%5D"
	versions = json.loads(fetch(url))
	if not versions:
		print(f"MODRINTH {slug} none for paper 26.3")
		return
	version = versions[0]
	files = version.get("files") or []
	primary = next((item for item in files if item.get("primary")), files[0])
	print(f"MODRINTH {slug} {version.get('version_number')} {version.get('name')}")
	print(primary.get("url"))
	print("game", version.get("game_versions"))


def main() -> None:
	"""Look up every plugin before anything is installed."""
	import urllib.parse
	hangar("Gecolay", "GSit")
	hangar("Collagen", "Backuper")
	hangar("AuroraLS3", "Plan-Player-Analytics")
	hangar("lunocratic", "OnePlayerSleep")
	modrinth("lag-protection")
	modrinth("plan")


if __name__ == "__main__":
	main()
