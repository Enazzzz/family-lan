"""Find NeoForge 26.3 builds for the old pack and download the ones that exist."""
import json
import urllib.parse
import urllib.request
from pathlib import Path

slugs = [
	"advancement-plaques",
	"appleskin",
	"architectury-api",
	"asyncparticles",
	"athena",
	"badoptimizations",
	"balm",
	"better-animations-collection",
	"better-beds",
	"better-grassify",
	"better-third-person",
	"blur",
	"boat-item-view",
	"bridging-mod",
	"cloth-config",
	"clumps",
	"compact-f3",
	"compactf3plus",
	"creativecore",
	"dark-mode-everywhere",
	"dark-window-bar",
	"declutter-ui",
	"do-a-barrel-roll",
	"double-doors",
	"drip-sounds",
	"dynamic-fps",
	"entity-culling",
	"entityculling",
	"euphoria-patcher",
	"fast-item-frames",
	"ferrite-core",
	"flerovium",
	"forgified-fabric-api",
	"fzzy-config",
	"get-it-together-drops",
	"gnetum",
	"gpu-tape",
	"highlighter",
	"iceberg",
	"immediatelyfast",
	"immersivemc",
	"iris",
	"item-physic-lite",
	"ixeris",
	"jamlib",
	"kerria",
	"kleeslabs",
	"kotlin-for-forge",
	"krypton-fnp",
	"krypton",
	"lithium",
	"mezz",
	"midnightlib",
	"modernfix",
	"moreculling",
	"mouse-tweaks",
	"mru",
	"not-enough-animations",
	"particular",
	"presence-footsteps",
	"puzzles-lib",
	"resourceful-lib",
	"right-click-harvest",
	"rolling-down-in-the-deep",
	"roughly-enough-items",
	"rrls",
	"rsls",
	"skin-layers-3d",
	"sodium",
	"sounds",
	"spawn-animations",
	"subtle-effects",
	"tia",
	"vanillin",
	"velthoric",
	"vivecraft",
	"wakes",
	"wavey-capes",
	"xaeros-world-map",
	"yacl",
	"asynclogger",
	"eg-particle-interactions",
	"fwa",
	"reeses-sodium-options",
]

destination = Path(r"C:\Users\Zanea\AppData\Roaming\ModrinthApp\profiles\Vanilla 26.3 (1)\mods")
found = []
missing = []

for slug in slugs:
	query = urllib.parse.urlencode({
		"game_versions": json.dumps(["26.3"]),
		"loaders": json.dumps(["neoforge"]),
	})
	url = "https://api.modrinth.com/v2/project/" + slug + "/version?" + query
	request = urllib.request.Request(url, headers={"User-Agent": "lan-bedrock-mod-port"})
	try:
		with urllib.request.urlopen(request, timeout=30) as response:
			versions = json.loads(response.read().decode("utf-8"))
	except Exception as error:
		missing.append(slug + " (" + type(error).__name__ + ")")
		continue
	if not versions:
		missing.append(slug + " (no 26.3 build)")
		continue
	version = versions[0]
	file_info = next(item for item in version["files"] if item.get("primary", False))
	name = file_info["filename"]
	target = destination / name
	if not target.exists():
		urllib.request.urlretrieve(file_info["url"], target)
	found.append(slug + " -> " + name + " " + version["version_number"])

print("FOUND", len(found))
for line in found:
	print(line)
print("MISSING", len(missing))
for line in missing:
	print(line)
