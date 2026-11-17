"""Print heatmap worlds and whether nether tiles cover those chunks."""
import json
import urllib.request
from pathlib import Path

with urllib.request.urlopen("http://127.0.0.1:8094/heat", timeout=5) as response:
	payload = json.load(response)

print("keys", list(payload)[:20] if isinstance(payload, dict) else type(payload))
worlds = payload.get("worlds", payload) if isinstance(payload, dict) else payload
if isinstance(worlds, dict):
	for name, cells in worlds.items():
		print("WORLD", name, "cells", len(cells) if hasattr(cells, "__len__") else cells)
		if "nether" in name and isinstance(cells, list):
			for cell in cells[:12]:
				print(" ", cell)
				cx, cz = cell[0], cell[1]
				block_x, block_z = cx * 16, cz * 16
				tile_x, tile_z = block_x // 500, block_z // 500
				root = Path("/opt/minecraft/bluemap/web/maps") / name / "tiles"
				for lod, size in ((1, 500), (2, 2500), (3, 12500)):
					tx, tz = block_x // size, block_z // size
					path = root / str(lod) / ("x" + str(tx)) / ("z" + str(tz) + ".png")
					print("   lod", lod, "tile", tx, tz, "exists", path.is_file(), path)
