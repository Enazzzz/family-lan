"""Show JamLib's network classes and which mods depend on it."""
import zipfile
from pathlib import Path

root = Path(r"C:\Users\Zanea\AppData\Roaming\ModrinthApp\profiles\Vanilla 26.3 (1)\mods")
jar = root / "jamlib-neoforge-2.3.1+26.3.x.jar"
with zipfile.ZipFile(jar) as archive:
	for name in archive.namelist():
		if not name.endswith(".class"):
			continue
		data = archive.read(name)
		if b"Payload" in data or b"payload" in data or b"network" in data.lower():
			print("CLASS", name)
			cur = []
			for byte in data:
				if 32 <= byte < 127:
					cur.append(chr(byte))
				else:
					if len(cur) >= 6:
						print(" ", "".join(cur))
					cur = []

print("--- dependents ---")
for other in sorted(root.glob("*.jar")):
	if other.name == jar.name:
		continue
	with zipfile.ZipFile(other) as archive:
		for name in archive.namelist():
			if name.endswith("mods.toml") and b"jamlib" in archive.read(name):
				print(other.name)
				break
