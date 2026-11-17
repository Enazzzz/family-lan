"""Download a few missed mods by their real Modrinth slugs, and drop wrong search hits."""
import json
import urllib.parse
import urllib.request
from pathlib import Path

destination = Path(r"C:\Users\Zanea\AppData\Roaming\ModrinthApp\profiles\Vanilla 26.3 (1)\mods")
for name in [
	"elytrahud3-1.3.1+26.3-neoforge.jar",
	"XaeroPlus-2.37.2+neoforge-26.3-WM1.47.2-MM26.6.2.jar",
	"athena-4.7.4.jar",
]:
	path = destination / name
	if path.exists():
		path.unlink()
		print("removed", name)

slugs = [
	"do-a-barrel-roll",
	"presence-footsteps",
	"sounds",
	"bettergrass",
	"euphoria-patches",
	"euphoria_patcher",
	"kerria",
	"tia",
	"velthoric",
	"dark-mode-everywhere",
	"betterbeds",
	"betterthirdperson",
	"rolling-down-in-the-deep",
	"gputape",
	"krypton-fnp",
	"forgified-fabric-api",
	"flerovium",
	"fwa",
	"declutterui",
	"vanillin",
	"wakes",
	"particular",
	"xaeros-minimap",
]
for slug in slugs:
	url = "https://api.modrinth.com/v2/project/" + slug + "/version?" + urllib.parse.urlencode({
		"game_versions": json.dumps(["26.3"]),
		"loaders": json.dumps(["neoforge"]),
	})
	request = urllib.request.Request(url, headers={"User-Agent": "lan-bedrock-mod-port"})
	try:
		with urllib.request.urlopen(request, timeout=30) as response:
			versions = json.loads(response.read().decode("utf-8"))
	except Exception as error:
		print("MISS", slug, type(error).__name__)
		continue
	if not versions:
		print("MISS", slug, "no build")
		continue
	file_info = next(item for item in versions[0]["files"] if item.get("primary", True))
	target = destination / file_info["filename"]
	if not target.exists():
		urllib.request.urlretrieve(file_info["url"], target)
	print("GOT", slug, file_info["filename"])
