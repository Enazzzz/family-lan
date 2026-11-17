"""Show how BlueMap stores map tiles so the heatmap can sit on them."""
from pathlib import Path

roots = [
	Path("/opt/minecraft/plugins/BlueMap"),
	Path("/opt/minecraft/bluemap"),
	Path("/opt/minecraft/plugins/BlueMap/web"),
]
for root in roots:
	print("ROOT", root, root.exists())

# Find a few png tiles and the map settings.
base = Path("/opt/minecraft/plugins/BlueMap")
if base.exists():
	for path in base.rglob("*"):
		if path.is_dir():
			continue
		name = path.name.lower()
		if name in {"settings.json", "maps.json", "webapp.conf", "plugin.conf"} or name.endswith(".conf"):
			print("CONF", path, path.stat().st_size)
		if name.endswith(".png") and "tile" in str(path).lower():
			print("TILE", path)
			break
