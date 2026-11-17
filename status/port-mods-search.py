"""Search Modrinth for 26.3 builds whose first slug guess missed."""
import json
import urllib.parse
import urllib.request
from pathlib import Path

queries = [
	"better grassify",
	"blur",
	"compact f3 plus",
	"declutter",
	"drip sounds",
	"euphoria patcher",
	"gpu tape",
	"item physic",
	"kerria",
	"mezz",
	"roughly enough items",
	"skin layers",
	"sounds meep",
	"tia",
	"particle interactions",
	"presence footsteps",
	"modernfix",
	"krypton",
	"particular",
	"right click harvest",
	"rolling down",
	"wakes",
	"velthoric",
	"vanillin",
	"do a barrel roll",
	"highlighter",
	"flerovium",
	"forgified fabric",
	"dark mode everywhere",
	"better beds",
	"better third person",
	"athena",
	"fwa",
	"xaero minimap",
]

destination = Path(r"C:\Users\Zanea\AppData\Roaming\ModrinthApp\profiles\Vanilla 26.3 (1)\mods")

for query in queries:
	facets = json.dumps([["versions:26.3"], ["categories:neoforge"], ["project_type:mod"]])
	url = "https://api.modrinth.com/v2/search?" + urllib.parse.urlencode({"query": query, "facets": facets, "limit": 3})
	request = urllib.request.Request(url, headers={"User-Agent": "lan-bedrock-mod-port"})
	with urllib.request.urlopen(request, timeout=30) as response:
		hits = json.loads(response.read().decode("utf-8"))["hits"]
	if not hits:
		print("NONE", query)
		continue
	hit = hits[0]
	version_url = "https://api.modrinth.com/v2/project/" + hit["slug"] + "/version?" + urllib.parse.urlencode({
		"game_versions": json.dumps(["26.3"]),
		"loaders": json.dumps(["neoforge"]),
	})
	request = urllib.request.Request(version_url, headers={"User-Agent": "lan-bedrock-mod-port"})
	with urllib.request.urlopen(request, timeout=30) as response:
		versions = json.loads(response.read().decode("utf-8"))
	if not versions:
		print("NOFILE", query, hit["slug"])
		continue
	file_info = next(item for item in versions[0]["files"] if item.get("primary", True))
	target = destination / file_info["filename"]
	if not target.exists():
		urllib.request.urlretrieve(file_info["url"], target)
	print("GOT", query, "->", hit["slug"], file_info["filename"])
