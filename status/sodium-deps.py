"""Read Sodium's Iris requirement on each 26.3 NeoForge beta."""
import json
import urllib.parse
import urllib.request

url = "https://api.modrinth.com/v2/project/sodium/version?" + urllib.parse.urlencode({
	"game_versions": json.dumps(["26.3"]),
	"loaders": json.dumps(["neoforge"]),
})
request = urllib.request.Request(url, headers={"User-Agent": "lan-bedrock-mod-port"})
with urllib.request.urlopen(request, timeout=30) as response:
	versions = json.loads(response.read().decode("utf-8"))
for version in versions:
	deps = [dep for dep in version.get("dependencies", []) if "iris" in dep.get("project_id", "") or "iris" in dep.get("version_id", "") or dep.get("dependency_type")]
	interesting = []
	for dep in version.get("dependencies", []):
		interesting.append(dep.get("project_id") or dep.get("file_name") or dep)
	print(version["version_number"])
	for dep in version.get("dependencies", []):
		print(" ", dep)
