#!/usr/bin/env python3
"""Show the player-info wrapper method that failed on startup."""

import subprocess
from pathlib import Path

jar = Path("/opt/minecraft/plugins/AdvancedReplay.jar")
result = subprocess.run(
	["javap", "-classpath", str(jar), "-c", "-p", "me.jumper251.replay.libs.com.comphenix.packetwrapper.WrapperPlayServerPlayerInfo"],
	capture_output=True,
	text=True,
)
text = result.stdout
start = text.find("setData")
print(text[start:start + 1800])
print(result.stderr)
