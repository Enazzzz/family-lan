"""Locate the Java player's data file and any Backuper copies."""
from pathlib import Path

UUID = "7d9c95a3-d743-4af5-a8d4-a70707efdc5b"


def main() -> None:
	base = Path("/opt/minecraft")
	print("--- backuper ---")
	backuper = base / "plugins" / "Backuper"
	for path in sorted(backuper.rglob("*"))[:80]:
		if path.is_file():
			print(path.stat().st_size, path)
	print("--- uuid hits ---")
	count = 0
	for path in base.rglob("*" + UUID + "*"):
		print(path.stat().st_mtime, path.stat().st_size, path)
		count += 1
		if count > 40:
			break
	print("hits", count)


if __name__ == "__main__":
	main()
