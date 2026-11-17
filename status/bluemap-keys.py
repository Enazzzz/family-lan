#!/usr/bin/env python3
"""Print the BlueMap settings that would compete with chunk generation."""

from pathlib import Path

root = Path("/opt/minecraft/plugins/BlueMap")
for path in sorted(root.rglob("*.conf")):
	print("---", path.relative_to(root))
	text = path.read_text(encoding="utf-8", errors="replace")
	for line in text.splitlines():
		lower = line.lower()
		if "thread" in lower or "update" in lower or "render" in lower or "write" in lower:
			print(line)
