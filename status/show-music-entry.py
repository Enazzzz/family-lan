"""Show one vanilla Bedrock music event so the pack can keep its tracks."""

import json

data = json.load(open("/tmp/lan-setup/sound_definitions.json", encoding="utf-8"))
entry = data["sound_definitions"]["music.overworld.forest"]
print(json.dumps(entry, indent=2)[:1500])
