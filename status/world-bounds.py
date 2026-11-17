#!/usr/bin/env python3
"""Show disk space, Chunky settings, and the edges of the saved world."""

import subprocess
from pathlib import Path

print(subprocess.run(["df", "-h", "/opt/minecraft"], capture_output=True, text=True).stdout)
config = Path("/opt/minecraft/plugins/Chunky/config.yml")
print("--- chunky config ---")
print(config.read_text(encoding="utf-8") if config.exists() else "missing")
world = Path("/opt/minecraft/world/dimensions/minecraft")
for dimension in ("overworld", "the_nether", "the_end"):
	regions = list((world / dimension / "region").glob("r.*.mca")) if (world / dimension / "region").exists() else []
	xs = []
	zs = []
	for path in regions:
		parts = path.stem.split(".")
		xs.append(int(parts[1]))
		zs.append(int(parts[2]))
	if not xs:
		print(dimension, "no regions")
		continue
	print(
		dimension,
		"regions",
		len(regions),
		"x",
		min(xs),
		max(xs),
		"z",
		min(zs),
		max(zs),
		"bytes",
		sum(path.stat().st_size for path in regions),
	)
