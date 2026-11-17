#!/usr/bin/env python3
"""Print BlueMap storage paths."""

from pathlib import Path

root = Path("/opt/minecraft/plugins/BlueMap/storages")
for path in sorted(root.glob("*.conf")):
	print("---", path.name)
	print(path.read_text(encoding="utf-8"))
