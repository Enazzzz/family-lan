"""Install BaguetteLib and an Iris build new enough for this Sodium."""
import json
import urllib.parse
import urllib.request
from pathlib import Path

destination = Path(r"C:\Users\Zanea\AppData\Roaming\ModrinthApp\profiles\Vanilla 26.3 (1)\mods")
for slug in ("baguettelib", "iris"):
	url = "https://api.modrinth.com/v2/project/" + slug + "/version?" + urllib.parse.urlencode({
		"game_versions": json.dumps(["26.3"]),
		"loaders": json.dumps(["neoforge"]),
	})
	request = urllib.request.Request(url, headers={"User-Agent": "lan-bedrock-mod-port"})
	with urllib.request.urlopen(request, timeout=30) as response:
		versions = json.loads(response.read().decode("utf-8"))
	print(slug, [(item["version_number"], item["files"][0]["filename"]) for item in versions[:6]])
	chosen = versions[0]
	file_info = next(item for item in chosen["files"] if item.get("primary", True))
	target = destination / file_info["filename"]
	if slug == "iris":
		for old in destination.glob("iris-*.jar"):
			if old.name != file_info["filename"]:
				old.unlink()
				print("removed", old.name)
	if not target.exists():
		urllib.request.urlretrieve(file_info["url"], target)
	print("kept", file_info["filename"], chosen["version_number"])
