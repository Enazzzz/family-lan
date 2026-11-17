"""Search Modrinth for Sinytra Connector and the mods whose slugs were wrong."""
import json
import urllib.parse
import urllib.request

queries = [
	"sinytra connector",
	"connector neoforge",
	"forgified fabric api",
	"sounds mod",
	"better grassify",
	"better beds",
	"better third person",
	"gpu tape",
	"kerria",
	"tia mod",
	"dark mode everywhere",
	"declutter ui",
	"rolling down in the deep",
	"vanillin",
	"flerovium",
	"velthoric",
]

for query in queries:
	for loader in ("fabric", "neoforge"):
		facets = json.dumps([["versions:26.3"], ["categories:" + loader], ["project_type:mod"]])
		url = "https://api.modrinth.com/v2/search?" + urllib.parse.urlencode({"query": query, "facets": facets, "limit": 2})
		request = urllib.request.Request(url, headers={"User-Agent": "lan-bedrock-mod-port"})
		with urllib.request.urlopen(request, timeout=30) as response:
			hits = json.loads(response.read().decode("utf-8"))["hits"]
		if not hits:
			print(f"NONE {loader} {query}")
			continue
		for hit in hits:
			print(f"HIT {loader} {query} -> {hit['slug']} {hit['title']}")
