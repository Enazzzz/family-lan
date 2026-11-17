#!/usr/bin/env python3
"""Print the Guava jar path."""

from pathlib import Path

for path in Path("/opt/minecraft/libraries").rglob("guava-*.jar"):
	print(path)
