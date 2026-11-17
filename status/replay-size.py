#!/usr/bin/env python3
"""Print the replay storage settings and any saved recordings."""

from pathlib import Path

root = Path("/opt/minecraft/plugins/AdvancedReplay")
print("exists", root.exists())
if not root.exists():
	raise SystemExit(0)
for path in sorted(root.rglob("*")):
	if path.is_file():
		print(path.relative_to(root), path.stat().st_size)
config = root / "config.yml"
if config.exists():
	print("--- config ---")
	print(config.read_text(encoding="utf-8", errors="replace"))
