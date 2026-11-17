"""Confirm Geyser loaded the family music pack after the reload."""
from pathlib import Path

lines = Path("/opt/minecraft/logs/latest.log").read_text(encoding="utf-8", errors="replace").splitlines()
for line in lines[-80:]:
	low = line.lower()
	if any(word in low for word in ("pack", "family", "rostro", "geyser", "lavee", "done", "joined")):
		print(line)
