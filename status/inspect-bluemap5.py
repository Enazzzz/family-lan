"""Pull the BlueMap snippets that turn a tile index into world blocks."""
from pathlib import Path

text = Path("/opt/minecraft/bluemap/web/assets/index-CiYMyZas.js").read_text(encoding="utf-8", errors="ignore")
needles = ["tiles/", "tilePosition", "this.x *", "lodScale", "hires.tileSize", "translate"]
for needle in needles:
	start = 0
	found = 0
	while found < 2:
		index = text.find(needle, start)
		if index < 0:
			break
		print("----", needle, index)
		print(text[max(0, index - 180): index + 280].replace("\n", " "))
		print()
		start = index + len(needle)
		found += 1
