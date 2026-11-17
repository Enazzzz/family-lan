"""Check whether Reese's Sodium Options accepts Sodium beta 3."""
import zipfile
from pathlib import Path

folder = Path(r"C:\Users\Zanea\AppData\Roaming\ModrinthApp\profiles\Vanilla 26.3 (1)\mods")
for jar in folder.glob("reeses*.jar"):
	print(jar.name)
	with zipfile.ZipFile(jar) as archive:
		for name in archive.namelist():
			if name.endswith("mods.toml"):
				text = archive.read(name).decode("utf-8", "replace")
				for line in text.splitlines():
					if "sodium" in line.lower() or "version" in line.lower() or "modId" in line:
						print(line.strip())
