"""Print the Backuper config and how many zip files exist."""
from pathlib import Path

CONFIG = Path("/opt/minecraft/plugins/Backuper/config.yml")
BACKUPS = Path("/opt/minecraft/plugins/Backuper/Backups")


def main() -> None:
	print(CONFIG.read_text(encoding="utf-8"))
	zips = sorted(BACKUPS.glob("*.zip")) if BACKUPS.is_dir() else []
	print("--- count", len(zips))
	if zips:
		print("oldest", zips[0].name)
		print("newest", zips[-1].name)


if __name__ == "__main__":
	main()
