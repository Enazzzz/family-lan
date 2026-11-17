"""Show backup zip sizes and the Backuper command names."""
import re
import zipfile
from pathlib import Path

BACKUPS = Path("/opt/minecraft/plugins/Backuper/Backups")
JAR = Path("/opt/minecraft/plugins/Backuper.jar")


def main() -> None:
	zips = sorted(BACKUPS.glob("*.zip"))
	total = 0
	for path in zips:
		size = path.stat().st_size
		total += size
	print("count", len(zips), "total_mb", total // (1024 * 1024))
	if zips:
		print("one_mb", zips[-1].stat().st_size // (1024 * 1024))
	with zipfile.ZipFile(JAR) as packed:
		for name in packed.namelist():
			if name.endswith("plugin.yml"):
				print(packed.read(name).decode("utf-8", "replace"))
			if name.endswith(".class") and "Command" in name:
				data = packed.read(name)
				for match in re.findall(rb"[\x20-\x7e]{6,}", data):
					text = match.decode("ascii", "ignore")
					if "backup" in text.lower() and ("/" in text or "usage" in text.lower()):
						print(name, text)


if __name__ == "__main__":
	main()
