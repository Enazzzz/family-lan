"""Show why Distant Horizons was not marked client-only."""
import zipfile
from pathlib import Path

jar = Path(r"C:\Users\Zanea\AppData\Roaming\ModrinthApp\profiles\Vanilla 26.3 (1)\mods\DistantHorizons-3.3.4-26.3-fabric-neoforge.jar")
with zipfile.ZipFile(jar) as archive:
	for name in archive.namelist():
		if name.endswith("mods.toml") or name.endswith(".mod.json"):
			data = archive.read(name)
			print("FILE", name, len(data))
			print(data[:800].decode("utf-8", "replace"))
			print("---")
