"""Make Distant Horizons a real client-only mod instead of a quoted true."""
import zipfile
from pathlib import Path

jar_path = Path(r"C:\Users\Zanea\AppData\Roaming\ModrinthApp\profiles\Vanilla 26.3 (1)\mods\DistantHorizons-3.3.4-26.3-fabric-neoforge.jar")
name = "META-INF/neoforge.mods.toml"
temporary = jar_path.with_suffix(".jar.tmp")
with zipfile.ZipFile(jar_path) as source, zipfile.ZipFile(temporary, "w") as target:
	for info in source.infolist():
		payload = source.read(info.filename)
		if info.filename == name:
			text = payload.decode("utf-8")
			text = text.replace('clientSideOnly = "true"', "clientSideOnly = true")
			text = text.replace('side = "BOTH"', 'side = "CLIENT"')
			payload = text.encode("utf-8")
		target.writestr(info, payload)
temporary.replace(jar_path)
print("distant horizons updated")
