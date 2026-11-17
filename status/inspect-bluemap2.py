"""Print BlueMap storage path and a sample of tile files."""
from pathlib import Path

print("--- file.conf ---")
print(Path("/opt/minecraft/plugins/BlueMap/storages/file.conf").read_text(encoding="utf-8", errors="replace"))
print("--- webserver.conf ---")
print(Path("/opt/minecraft/plugins/BlueMap/webserver.conf").read_text(encoding="utf-8", errors="replace")[:2000])

roots = [Path("/opt/minecraft/bluemap"), Path("/var/lib/bluemap"), Path("/opt/minecraft/plugins/BlueMap/web")]
for root in roots:
	print("LIST", root, root.exists())
	if not root.exists():
		continue
	count = 0
	for path in root.rglob("*.png"):
		print("PNG", path)
		count += 1
		if count >= 8:
			break
	if count == 0:
		# show top entries
		for child in sorted(root.iterdir())[:30]:
			print("CHILD", child.name, "dir" if child.is_dir() else child.stat().st_size)
