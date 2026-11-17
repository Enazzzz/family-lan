"""Download vanilla Bedrock sound definitions and print the music events."""

import json
import urllib.request

URL = "https://raw.githubusercontent.com/Mojang/bedrock-samples/preview/resource_pack/sounds/sound_definitions.json"
DEST = "/tmp/lan-setup/sound_definitions.json"

urllib.request.urlretrieve(URL, DEST)
data = json.load(open(DEST, encoding="utf-8"))
definitions = data.get("sound_definitions", data)
print("top", list(data)[:8] if isinstance(data, dict) else type(data))
print("format", data.get("format_version"))
keys = sorted(key for key in definitions if str(key).startswith("music."))
print("count", len(keys))
for key in keys:
	entry = definitions[key]
	sounds = entry.get("sounds", []) if isinstance(entry, dict) else []
	print(key, "category", entry.get("category") if isinstance(entry, dict) else None, "sounds", len(sounds))
