"""Find the BlueMap tile-size math in the shipped web app."""
from pathlib import Path

web = Path("/opt/minecraft/bluemap/web")
for path in web.rglob("*.js"):
	text = path.read_text(encoding="utf-8", errors="ignore")
	if "lodFactor" in text or "tileSize" in text:
		print("JS", path, path.stat().st_size)
		index = text.find("lodFactor")
		print(text[max(0, index - 200): index + 400])
		print("---")
		break
else:
	print("no js match")
	for child in sorted(web.iterdir()):
		print("TOP", child.name)
