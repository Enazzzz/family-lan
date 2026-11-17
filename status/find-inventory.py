"""Find backups that may still hold the inventory from before the replay."""
from pathlib import Path

ROOTS = [
	Path("/opt/minecraft/plugins/Backuper"),
	Path("/opt/minecraft/plugins/AdvancedReplay"),
	Path("/opt/minecraft/world/playerdata"),
	Path("/opt/minecraft/backups"),
	Path("/opt/minecraft"),
]


def main() -> None:
	uuid = "7d9c95a3-d743-4af5-a8d4-a70707efdc5b"
	for root in ROOTS:
		print("ROOT", root, root.exists())
	print("--- items.yml ---")
	items = Path("/opt/minecraft/plugins/AdvancedReplay/items.yml")
	if items.exists():
		print(items.read_text(errors="replace")[:2000])
	print("--- player files ---")
	pdata = Path("/opt/minecraft/world/playerdata")
	if pdata.exists():
		for path in pdata.glob(uuid + "*"):
			print(path.stat().st_mtime, path.stat().st_size, path)
	print("--- backup-like dirs ---")
	base = Path("/opt/minecraft")
	for path in base.iterdir():
		name = path.name.lower()
		if "back" in name or "replay" in name:
			print(path)


if __name__ == "__main__":
	main()
