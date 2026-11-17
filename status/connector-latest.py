"""See the newest game version Sinytra Connector and Forgified Fabric API actually support."""
import json
import urllib.request

for slug in ("connector", "forgified-fabric-api", "bettergrassify", "sounds"):
	url = "https://api.modrinth.com/v2/project/" + slug + "/version"
	request = urllib.request.Request(url, headers={"User-Agent": "lan-bedrock-mod-port"})
	try:
		with urllib.request.urlopen(request, timeout=30) as response:
			versions = json.loads(response.read().decode("utf-8"))
	except Exception as error:
		print(slug, type(error).__name__)
		continue
	if not versions:
		print(slug, "empty")
		continue
	newest = versions[0]
	print(slug, newest["version_number"], newest["game_versions"], newest["loaders"])
