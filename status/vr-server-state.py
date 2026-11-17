#!/usr/bin/env python3
"""Show the Geyser pack settings and whether anyone is online."""

import json
import urllib.request
from pathlib import Path

with urllib.request.urlopen("http://192.168.0.227:8090/api/status", timeout=5) as response:
	status = json.load(response)
print("online", status["minecraft"]["players"]["online"])
root = Path("/opt/minecraft/plugins/Geyser-Spigot")
print("geyser", root.exists())
for folder in ("packs", "custom_mappings"):
	path = root / folder
	print(folder, path.exists(), [item.name for item in path.iterdir()] if path.exists() else [])
config = root / "config.yml"
text = config.read_text(encoding="utf-8", errors="replace")
for line in text.splitlines():
	if any(key in line for key in ("enable-custom-content", "force-resource-packs", "enable-integrated-pack", "pack-urls")):
		print(line)
props = Path("/opt/minecraft/server.properties").read_text(encoding="utf-8", errors="replace")
for line in props.splitlines():
	if line.startswith("resource-pack"):
		print(line)
jars = sorted(path.name for path in Path("/opt/minecraft/plugins").glob("*.jar"))
print("jars", jars)
