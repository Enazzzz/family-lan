"""Install Distant Horizons 3.3.3, the last build that does not double-draw glass under Iris."""
import json
import urllib.parse
import urllib.request
from pathlib import Path

destination = Path(r"C:\Users\Zanea\AppData\Roaming\ModrinthApp\profiles\Vanilla 26.3 (1)\mods")
url = "https://api.modrinth.com/v2/project/distanthorizons/version?" + urllib.parse.urlencode({
	"game_versions": json.dumps(["26.3"]),
	"loaders": json.dumps(["neoforge"]),
})
request = urllib.request.Request(url, headers={"User-Agent": "lan-bedrock-mod-port"})
with urllib.request.urlopen(request, timeout=30) as response:
	versions = json.loads(response.read().decode("utf-8"))
for version in versions:
	print(version["version_number"], version["files"][0]["filename"])
chosen = next(version for version in versions if version["version_number"].startswith("3.3.3"))
file_info = next(item for item in chosen["files"] if item.get("primary", True))
for old in destination.glob("DistantHorizons-*.jar"):
	old.unlink()
	print("removed", old.name)
target = destination / file_info["filename"]
urllib.request.urlretrieve(file_info["url"], target)
print("installed", target.name)
