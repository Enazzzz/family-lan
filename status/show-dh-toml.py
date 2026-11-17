"""Print the Distant Horizons NeoForge metadata."""
import zipfile
from pathlib import Path

jar = Path(r"C:\Users\Zanea\AppData\Roaming\ModrinthApp\profiles\Vanilla 26.3 (1)\mods\DistantHorizons-3.3.4-26.3-fabric-neoforge.jar")
with zipfile.ZipFile(jar) as archive:
	print(archive.read("META-INF/neoforge.mods.toml").decode("utf-8"))
