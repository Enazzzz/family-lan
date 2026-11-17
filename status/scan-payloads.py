"""Find mods that register a network payload without marking it optional."""
import zipfile
from pathlib import Path

root = Path(r"C:\Users\Zanea\AppData\Roaming\ModrinthApp\profiles\Vanilla 26.3 (1)\mods")
for jar in sorted(root.glob("*.jar")):
	with zipfile.ZipFile(jar) as archive:
		payload = False
		optional = False
		for name in archive.namelist():
			if not name.endswith(".class"):
				continue
			data = archive.read(name)
			if b"PayloadRegistrar" in data or b"RegisterPayloadHandlersEvent" in data:
				payload = True
				if b"optional" in data:
					optional = True
		if payload and not optional:
			print("REQUIRED", jar.name)
		elif payload:
			print("optional", jar.name)
