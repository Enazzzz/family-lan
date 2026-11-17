"""Find a Complementary Unbound build that matches Minecraft 26.3."""
import json
import urllib.parse
import urllib.request

for slug in ("complementary-unbound", "complementary-reimagined", "euphoria-patches"):
	url = "https://api.modrinth.com/v2/project/" + slug + "/version?" + urllib.parse.urlencode({
		"game_versions": json.dumps(["26.3"]),
	})
	request = urllib.request.Request(url, headers={"User-Agent": "lan-bedrock-shader"})
	try:
		with urllib.request.urlopen(request, timeout=30) as response:
			versions = json.loads(response.read().decode("utf-8"))
	except Exception as error:
		print(slug, type(error).__name__)
		continue
	print(slug, len(versions))
	for version in versions[:4]:
		print(" ", version["version_number"], version["files"][0]["filename"], version["game_versions"][:6])
