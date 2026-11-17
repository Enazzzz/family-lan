"""Find Backuper command words."""
import zipfile
from pathlib import Path

jar = Path("/opt/minecraft/plugins/Backuper.jar")
needles = []
with zipfile.ZipFile(jar) as archive:
	for name in archive.namelist():
		if not name.endswith(".class"):
			continue
		if "command" not in name.lower() and "Command" not in name:
			continue
		data = archive.read(name)
		text = []
		current = []
		for byte in data:
			if 32 <= byte < 127:
				current.append(chr(byte))
			else:
				if len(current) >= 4:
					text.append("".join(current))
				current = []
		if len(current) >= 4:
			text.append("".join(current))
		interesting = [item for item in text if any(word in item.lower() for word in ("backup", "start", "usage", "literal"))]
		if interesting:
			print(name)
			for item in interesting:
				print(" ", item)
