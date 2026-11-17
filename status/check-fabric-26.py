"""Look up Fabric 26.3 builds and a NeoForge connector for the mods that had no NeoForge jar."""
import json
import urllib.parse
import urllib.request

slugs = {
	"presence-footsteps": "Presence Footsteps",
	"sounds": "Sounds",
	"better-grassify": "Better Grassify",
	"bettergrass": "Better Grassify alt",
	"better-beds": "Better Beds",
	"betterbeds": "Better Beds alt",
	"better-third-person": "Better Third Person",
	"betterthirdperson": "Better Third Person alt",
	"do-a-barrel-roll": "Do a Barrel Roll",
	"dark-mode-everywhere": "Dark Mode Everywhere",
	"darkmodeeverywhere": "Dark Mode Everywhere alt",
	"gpu-tape": "GPUTape",
	"gputape": "GPUTape alt",
	"krypton": "Krypton",
	"krypton-fnp": "Krypton FNP",
	"kerria": "Kerria",
	"tia": "Tia",
	"velthoric": "Velthoric",
	"vanillin": "Vanillin",
	"flerovium": "Flerovium",
	"fwa": "FWA",
	"declutter": "Declutter",
	"declutterui": "Declutter UI",
	"rolling-down-in-the-deep": "Rolling Down in the Deep",
	"connector": "Sinytra Connector",
	"forgified-fabric-api": "Forgified Fabric API",
	"fabric-api": "Fabric API",
}

for slug, label in slugs.items():
	for loader in ("fabric", "neoforge"):
		url = "https://api.modrinth.com/v2/project/" + slug + "/version?" + urllib.parse.urlencode({
			"game_versions": json.dumps(["26.3"]),
			"loaders": json.dumps([loader]),
		})
		request = urllib.request.Request(url, headers={"User-Agent": "lan-bedrock-mod-port"})
		try:
			with urllib.request.urlopen(request, timeout=30) as response:
				versions = json.loads(response.read().decode("utf-8"))
		except Exception as error:
			print(f"MISS {label} {loader} {type(error).__name__}")
			continue
		if not versions:
			print(f"NONE {label} {loader}")
			continue
		file_info = next(item for item in versions[0]["files"] if item.get("primary", True))
		print(f"GOT {label} {loader} {versions[0]['version_number']} {file_info['filename']}")
