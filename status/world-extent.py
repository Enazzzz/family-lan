#!/usr/bin/env python3
"""Print who is online, free disk, and the block bounds of each saved dimension."""

import json
import urllib.request
from pathlib import Path

WORLD = Path("/opt/minecraft/world")


def region_bounds(folder: Path) -> str:
	"""Return the block box covered by region files in one dimension."""
	if not folder.exists():
		return "missing"
	xs = []
	zs = []
	files = 0
	for path in folder.glob("r.*.mca"):
		parts = path.stem.split(".")
		if len(parts) != 3:
			continue
		xs.append(int(parts[1]))
		zs.append(int(parts[2]))
		files += 1
	if not xs:
		return "no regions"
	min_x = min(xs) * 512
	max_x = (max(xs) + 1) * 512 - 1
	min_z = min(zs) * 512
	max_z = (max(zs) + 1) * 512 - 1
	return f"{files} regions, x {min_x}..{max_x}, z {min_z}..{max_z}"


def main() -> None:
	"""Describe the live world so a pregeneration radius can be chosen."""
	try:
		with urllib.request.urlopen("http://192.168.0.227:8090/api/status", timeout=5) as response:
			status = json.load(response)
		players = status.get("minecraft", {}).get("players", {})
		print("online", players.get("online"), "idle", status.get("idle"))
	except Exception as error:
		print("status", error)
	stat = Path("/").stat()
	usage = __import__("shutil").disk_usage("/opt/minecraft")
	print("disk free GiB", round(usage.free / 1024**3, 2), "used GiB", round(usage.used / 1024**3, 2))
	for name in ("overworld", "the_nether", "the_end"):
		print(name, region_bounds(WORLD / "dimensions" / "minecraft" / name / "region"))
	chunky = Path("/opt/minecraft/plugins/Chunky")
	print("chunky dir", chunky.exists())
	if chunky.exists():
		for path in sorted(chunky.rglob("*")):
			if path.is_file():
				print(path.relative_to(chunky), path.stat().st_size)


if __name__ == "__main__":
	main()
