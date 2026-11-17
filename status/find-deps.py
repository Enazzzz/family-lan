#!/usr/bin/env python3
"""Find the two jars needed to compile against the Paper API."""

from pathlib import Path

needles = ("annotations", "adventure-api")
for path in Path("/opt/minecraft/libraries").rglob("*.jar"):
	name = path.name.lower()
	if any(needle in name for needle in needles):
		print(path)
tmp = Path("/tmp/jetbrains-annotations.jar")
print("tmp annotations", tmp.exists(), tmp.stat().st_size if tmp.exists() else 0)
