"""Print BlueMap map settings and which tile zoom levels exist."""
import json
from pathlib import Path

maps = Path("/opt/minecraft/bluemap/web/maps")
for world in sorted(p for p in maps.iterdir() if p.is_dir()):
	print("WORLD", world.name)
	settings = world / "settings.json"
	if settings.exists():
		text = settings.read_text(encoding="utf-8", errors="replace")
		print(text[:2500])
	tiles = world / "tiles"
	if tiles.exists():
		for lod in sorted(tiles.iterdir()):
			pngs = list(lod.rglob("*.png"))
			print(" LOD", lod.name, "pngs", len(pngs))
			if pngs:
				print("  sample", pngs[0].relative_to(world))
