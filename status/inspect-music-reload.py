"""See who is online and whether the disc plugin caches the pack."""
import json
import urllib.request
import zipfile

with urllib.request.urlopen("http://192.168.0.227:8090/api/status", timeout=5) as response:
	data = json.load(response)
players = data["minecraft"]["players"]
print("online", players["online"], players["names"])

jar = zipfile.ZipFile("/opt/minecraft/plugins/peyajCustomDisc.jar")
hits = []
for name in jar.namelist():
	if not name.endswith(".class"):
		continue
	text = jar.read(name).decode("latin1")
	if "peyajCD-Java" in text or "getPackHash" in text or "resourcePack" in text:
		hits.append(name)
print("classes", len(hits))
for name in hits[:20]:
	print(name)
