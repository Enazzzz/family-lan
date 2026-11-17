#!/usr/bin/env python3
"""Find the jars needed to compile a Paper plugin."""

from pathlib import Path

needles = ("adventure-key", "bungeecord-chat", "adventure-text-serializer-gson")
for path in Path("/opt/minecraft/libraries").rglob("*.jar"):
	if any(needle in path.name for needle in needles):
		print(path)
