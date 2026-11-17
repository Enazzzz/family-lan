#!/usr/bin/env python3
"""List plugin jars and the map folders that belong to the throwaway world."""

from pathlib import Path

plugins = Path("/opt/minecraft/plugins")
print("--- jars ---")
for path in sorted(plugins.glob("*.jar")):
	print(path.name)
print("--- dirs ---")
for path in sorted(plugins.iterdir()):
	if path.is_dir():
		print(path.name)
bluemap = plugins / "BlueMap"
if bluemap.exists():
	print("--- bluemap ---")
	for path in sorted(bluemap.rglob("*")):
		if path.is_dir() and path.parent == bluemap:
			print(path.relative_to(bluemap))
chunky = plugins / "Chunky"
if chunky.exists():
	print("--- chunky ---")
	for path in sorted(chunky.iterdir()):
		print(path.name)
