#!/usr/bin/env python3
"""Find a jar that contains the Bukkit API so the replay fix can compile."""

import zipfile
from pathlib import Path

candidates = [Path("/opt/minecraft/paper.jar")]
candidates.extend(Path("/opt/minecraft").rglob("*bukkit*.jar"))
candidates.extend(Path("/opt/minecraft").rglob("*paper-api*.jar"))
seen = 0
for path in candidates:
	if not path.is_file():
		continue
	seen += 1
	print("check", path, path.stat().st_size)
	try:
		with zipfile.ZipFile(path) as archive:
			names = archive.namelist()
	except zipfile.BadZipFile:
		print("bad zip", path)
		continue
	if "org/bukkit/Bukkit.class" in names:
		print("found", path)
	hits = [name for name in names if name.endswith("Bukkit.class") or name.endswith(".jar") and "paper" in name.lower()]
	print("hits", len(hits))
	for name in hits[:15]:
		print(" ", name)
