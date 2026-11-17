"""Show the real BlueMap tile folders, two levels down."""
from pathlib import Path

root = Path("/opt/minecraft/bluemap/web/maps/world/tiles/1")
for xdir in sorted(root.iterdir())[:4]:
	print("X", xdir.name)
	for child in sorted(xdir.iterdir())[:8]:
		kind = "dir" if child.is_dir() else child.stat().st_size
		print(" ", child.name, kind)
		if child.is_dir():
			for file in sorted(child.iterdir())[:6]:
				print("   ", file.name, file.stat().st_size)
