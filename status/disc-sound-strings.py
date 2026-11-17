"""Find how peyajCustomDisc plays a disc."""
import zipfile
from pathlib import Path

jar = Path("/opt/minecraft/plugins/peyajCustomDisc.jar")
needles = ("playsound", "sound", "jukebox", "record", "category", "ogg", "resource")
with zipfile.ZipFile(jar) as archive:
	for name in archive.namelist():
		if not name.endswith(".class"):
			continue
		if "peyaj" not in name and "jukebox" not in name:
			continue
		data = archive.read(name)
		current = []
		words = []
		for byte in data:
			if 32 <= byte < 127:
				current.append(chr(byte))
			else:
				if len(current) >= 4:
					words.append("".join(current))
				current = []
		if current and len(current) >= 4:
			words.append("".join(current))
		hits = [word for word in words if any(needle in word.lower() for needle in needles)]
		if hits:
			print(name)
			for word in hits:
				print(" ", word)
