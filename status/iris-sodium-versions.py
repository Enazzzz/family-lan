"""Find a Sodium and Iris pair that accept each other on 26.3."""
import json
import urllib.request

for slug in ("iris", "sodium"):
	url = "https://api.modrinth.com/v2/project/" + slug + "/version"
	request = urllib.request.Request(url, headers={"User-Agent": "lan-bedrock-mod-port"})
	with urllib.request.urlopen(request, timeout=40) as response:
		versions = json.loads(response.read().decode("utf-8"))
	print("==", slug)
	for version in versions[:15]:
		if "26.3" not in version["game_versions"] and "neoforge" not in version["loaders"]:
			continue
		if "26.3" not in "".join(version["game_versions"]):
			continue
		print(version["version_number"], version["game_versions"], version["loaders"], version["files"][0]["filename"])
