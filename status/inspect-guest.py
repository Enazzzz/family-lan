"""Find player files for the splitscreen guest under either name casing."""
import json
from pathlib import Path

ROOT = Path("/opt/minecraft")
NEEDLES = ("unicornkiddy", "unicorn")


def show(path: Path) -> None:
	print("FILE", path, path.stat().st_size)


def main() -> None:
	cache = ROOT / "usercache.json"
	if cache.is_file():
		for entry in json.loads(cache.read_text(encoding="utf-8")):
			name = str(entry.get("name", ""))
			if any(needle in name.lower() for needle in NEEDLES):
				print("CACHE", name, entry.get("uuid"))
	for folder in (
		ROOT / "world" / "playerdata",
		ROOT / "world" / "players" / "data",
		ROOT / "world" / "stats",
		ROOT / "world" / "advancements",
		ROOT / "plugins" / "floodgate",
	):
		if not folder.exists():
			print("MISSING", folder)
			continue
		for path in folder.rglob("*"):
			if not path.is_file():
				continue
			lower = path.name.lower()
			if "unicorn" in lower or lower.endswith(".json") and "player" in lower:
				show(path)
	# Floodgate stores names inside small text or json files. Scan those only.
	flood = ROOT / "plugins" / "floodgate"
	if flood.exists():
		for path in flood.rglob("*"):
			if not path.is_file() or path.stat().st_size > 2_000_000:
				continue
			if path.suffix.lower() not in {".json", ".yml", ".yaml", ".txt", ".dat"}:
				continue
			try:
				text = path.read_text(encoding="utf-8", errors="ignore")
			except OSError:
				continue
			if "unicorn" in text.lower():
				print("MENTION", path)


if __name__ == "__main__":
	main()
