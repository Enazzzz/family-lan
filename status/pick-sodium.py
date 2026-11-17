"""See which Sodium build still accepts Iris 1.11.7."""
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

usable = None
for version in versions:
	file_info = next(item for item in version["files"] if item.get("primary", True))
	with urllib.request.urlopen(file_info["url"], timeout=60) as response:
		data = response.read()
	text = ""
	with zipfile.ZipFile(io.BytesIO(data)) as archive:
		for name in archive.namelist():
			if name.endswith("mods.toml"):
				text = archive.read(name).decode("utf-8", "replace")
				break
	line = ""
	for raw in text.splitlines():
		if "iris" in raw.lower() or "1.11" in raw:
			line += raw.strip() + " | "
	print(version["version_number"], line)
	if usable is None and "1.11.8" not in text and "1.11.7" not in line:
		usable = (version, data, file_info["filename"])

# Prefer the newest sodium whose toml does not demand 1.11.8.
chosen = None
for version in versions:
	file_info = next(item for item in version["files"] if item.get("primary", True))
	with urllib.request.urlopen(file_info["url"], timeout=60) as response:
		data = response.read()
	with zipfile.ZipFile(io.BytesIO(data)) as archive:
		text = ""
		for name in archive.namelist():
			if name.endswith("mods.toml"):
				text = archive.read(name).decode("utf-8", "replace")
				break
	if "1.11.8" not in text:
		chosen = (file_info["filename"], data, version["version_number"])
		break

if chosen is None:
	print("no compatible sodium")
else:
	for old in destination.glob("sodium-neoforge-*.jar"):
		old.unlink()
		print("removed", old.name)
	(destination / chosen[0]).write_bytes(chosen[1])
	print("installed", chosen[0], chosen[2])
