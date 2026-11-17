"""Install the oldest Sodium 0.9.3 build that does not demand Iris 1.11.8."""
import io
import json
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

destination = Path(r"C:\Users\Zanea\AppData\Roaming\ModrinthApp\profiles\Vanilla 26.3 (1)\mods")
url = "https://api.modrinth.com/v2/project/sodium/version?" + urllib.parse.urlencode({
	"game_versions": json.dumps(["26.3"]),
	"loaders": json.dumps(["neoforge"]),
})
request = urllib.request.Request(url, headers={"User-Agent": "lan-bedrock-mod-port"})
with urllib.request.urlopen(request, timeout=30) as response:
	versions = json.loads(response.read().decode("utf-8"))

chosen = None
for version in reversed(versions):
	file_info = next(item for item in version["files"] if item.get("primary", True))
	with urllib.request.urlopen(file_info["url"], timeout=60) as response:
		data = response.read()
	with zipfile.ZipFile(io.BytesIO(data)) as archive:
		text = ""
		for name in archive.namelist():
			if name.endswith("mods.toml"):
				text = archive.read(name).decode("utf-8", "replace")
				break
	print(version["version_number"], "demands 1.11.8" if "1.11.8" in text else "ok")
	if version["version_number"].endswith("beta.1-neoforge"):
		chosen = (file_info["filename"], data, version["version_number"])
		break

if chosen is None:
	raise SystemExit("no usable sodium")
for old in destination.glob("sodium-neoforge-*.jar"):
	old.unlink()
	print("removed", old.name)
(destination / chosen[0]).write_bytes(chosen[1])
print("installed", chosen[0])
