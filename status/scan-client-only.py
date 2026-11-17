"""List mods that are not marked client-only, which blocks a Paper server."""
import re
import zipfile
from pathlib import Path

root = Path(r"C:\Users\Zanea\AppData\Roaming\ModrinthApp\profiles\Vanilla 26.3 (1)\mods")
for jar in sorted(root.glob("*.jar")):
	with zipfile.ZipFile(jar) as archive:
		text = ""
		for name in archive.namelist():
			if name.endswith("neoforge.mods.toml") or name.endswith("mods.toml"):
				text += archive.read(name).decode("utf-8", "replace") + "\n"
	mods = re.findall(r"\[\[mods\]\](.*?)(?=\[\[|\Z)", text, re.S)
	flags = []
	for block in mods:
		modid = re.search(r'modId\s*=\s*"([^"]+)"', block)
		client = re.search(r"clientSideOnly\s*=\s*(true|false)", block)
		flags.append((modid.group(1) if modid else "?", client.group(1) if client else "unset"))
	if any(flag != "true" for _, flag in flags):
		print(jar.name, flags)
