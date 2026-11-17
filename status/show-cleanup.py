#!/usr/bin/env python3
"""Show BlueMap, Chunky, and resource-pack files before they are cleared."""

from pathlib import Path

plugins = Path("/opt/minecraft/plugins")
for folder in (plugins / "BlueMap" / "maps", plugins / "BlueMap" / "storages", plugins / "Chunky" / "tasks", plugins / "Updater", plugins / "faststats"):
	print("---", folder)
	if not folder.exists():
		print("missing")
		continue
	for path in sorted(folder.iterdir()):
		print(path.name)
props = Path("/opt/minecraft/server.properties")
for line in props.read_text(encoding="utf-8").splitlines():
	if line.startswith("resource-pack"):
		print(line)
geyser = plugins / "Geyser-Spigot"
for folder in (geyser / "custom_mappings", geyser / "packs"):
	print("---", folder)
	if folder.exists():
		for path in sorted(folder.iterdir()):
			print(path.name)
