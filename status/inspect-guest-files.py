"""Show the two guest UUIDs and every file that belongs to them."""
import json
from pathlib import Path

ROOT = Path("/opt/minecraft")
IDS = (
	"00000000-0000-0000-0009-01fa199d6661",
	"00000000-0000-0000-001f-f973cafa8001",
)


def main() -> None:
	xuid = int("000901fa199d6661", 16)
	print("real-looking xuid", xuid)
	print("synthetic xuid", 9000000000000001)
	for folder in (ROOT / "world" / "players", ROOT / "plugins"):
		print("DIR", folder, folder.exists())
	for path in (ROOT / "world").rglob("*"):
		if not path.is_file():
			continue
		lower = path.name.lower()
		if any(item in lower for item in IDS):
			print("HIT", path, path.stat().st_size)
	flood = ROOT / "plugins" / "floodgate"
	if flood.exists():
		for path in flood.rglob("*"):
			if path.is_file() and path.stat().st_size < 1_000_000:
				print("FLOOD", path.relative_to(ROOT), path.stat().st_size)


if __name__ == "__main__":
	main()
