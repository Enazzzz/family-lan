"""Find jukebox config keys compiled into the plugin."""
import zipfile
from pathlib import Path

jar = Path("/opt/minecraft/plugins/peyajCustomDisc.jar")
with zipfile.ZipFile(jar) as archive:
	for name in archive.namelist():
		if not name.endswith(".class") or "peyaj" not in name:
			continue
		data = archive.read(name)
		if b"jukebox." in data:
			print(name)
			cur = []
			for byte in data:
				if 32 <= byte < 127:
					cur.append(chr(byte))
				else:
					if cur and "jukebox" in "".join(cur):
						print(" ", "".join(cur))
					cur = []
