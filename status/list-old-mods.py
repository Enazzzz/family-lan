"""Print mod ids from the 1.21.1 profile."""
import re
import zipfile
from pathlib import Path

root = Path(r"C:\Users\Zanea\AppData\Roaming\ModrinthApp\profiles\New FAST_\mods")
for jar in sorted(root.glob("*.jar")):
	modid = "?"
	with zipfile.ZipFile(jar) as archive:
		for name in archive.namelist():
			if name.endswith("neoforge.mods.toml") or name.endswith("mods.toml"):
				text = archive.read(name).decode("utf-8", "replace")
				match = re.search(r'modId\s*=\s*"([^"]+)"', text)
				if match:
					modid = match.group(1)
					break
	print(modid + "\t" + jar.name)
