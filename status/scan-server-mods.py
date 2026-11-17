"""Find mods that refuse a non-NeoForge server."""
import zipfile
from pathlib import Path

root = Path(r"C:\Users\Zanea\AppData\Roaming\ModrinthApp\profiles\Vanilla 26.3 (1)\mods")
for jar in sorted(root.glob("*.jar")):
	with zipfile.ZipFile(jar) as archive:
		texts = []
		for name in archive.namelist():
			if name.endswith("neoforge.mods.toml") or name.endswith("mods.toml"):
				texts.append(archive.read(name).decode("utf-8", "replace"))
	if not texts:
		print("NO TOML", jar.name)
		continue
	text = "\n".join(texts)
	lower = text.lower()
	client_only = "clientSideOnly" in text or 'side="CLIENT"' in text or 'side = "CLIENT"' in text
	# A required NeoForge dependency with no CLIENT side forces the server handshake.
	blocks = False
	if "neoforge" in lower and "client" not in lower:
		blocks = True
	print(("BLOCK?" if not client_only else "client"), jar.name)
