#!/usr/bin/env python3
"""Show how LuckPerms stores permissions, without printing secrets."""

from pathlib import Path

root = Path("/opt/minecraft/plugins/LuckPerms")
print("exists", root.exists())
if not root.exists():
	raise SystemExit(0)
for path in sorted(root.rglob("*")):
	if path.is_file() and path.stat().st_size < 2_000_000:
		print(path.relative_to(root), path.stat().st_size)
