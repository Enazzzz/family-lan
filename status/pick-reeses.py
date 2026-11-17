"""Find a Reese's Sodium Options build that matches Sodium beta 3."""
import io
import json
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

destination = Path(r"C:\Users\Zanea\AppData\Roaming\ModrinthApp\profiles\Vanilla 26.3 (1)\mods")
url = "https://api.modrinth.com/v2/project/reeses-sodium-options/version?" + urllib.parse.urlencode({
	"game_versions": json.dumps(["26.3"]),
	"loaders": json.dumps(["neoforge"]),
})
request = urllib.request.Request(url, headers={"User-Agent": "lan-bedrock-mod-port"})
with urllib.request.urlopen(request, timeout=30) as response:
	versions = json.loads(response.read().decode("utf-8"))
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
	range_line = ""
	for line in text.splitlines():
		if "0.9" in line or "beta" in line:
			range_line = line.strip()
	print(version["version_number"], range_line)
	if "beta.3" in text or "beta.4" not in text and "0.9.3" in text:
		for old in destination.glob("reeses*.jar"):
			old.unlink()
		(destination / file_info["filename"]).write_bytes(data)
		print("installed", file_info["filename"])
		break
