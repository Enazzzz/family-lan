"""Confirm the restart, the guest files, and the desk name."""
import json
import urllib.request
from pathlib import Path

LOG = Path("/opt/minecraft/logs/latest.log").read_text(encoding="utf-8", errors="replace").splitlines()
start = 0
for index, line in enumerate(LOG):
	if "FamilyRails] Enabling" in line:
		start = index
print("--- log from FamilyRails ---")
for line in LOG[start:]:
	if any(word in line for word in ("ERROR", "Exception", "Done (", "Unicorn", "Geyser", "FamilyRails", "FamilyDesk", "For help")):
		print(line)

players = Path("/opt/minecraft/world/players")
for folder in ("data", "stats", "advancements"):
	for path in sorted((players / folder).glob("*unicorn*")) + sorted((players / folder).glob("*01fa199d6661*")) + sorted((players / folder).glob("*f973cafa8001*")):
		print("FILE", path.name, path.stat().st_size)

name = Path("/opt/minecraft/plugins/FamilyDesk/splitscreen-name.txt").read_text(encoding="utf-8").strip()
print("NAME", name)
with urllib.request.urlopen("http://127.0.0.1:8094/splitscreen", timeout=5) as response:
	print("DESK", response.read().decode())
with urllib.request.urlopen("http://192.168.0.227:8090/api/splitscreen", timeout=5) as response:
	print("SITE", response.status, response.read().decode())
with urllib.request.urlopen("http://192.168.0.227:8090/api/status", timeout=5) as response:
	status = json.load(response)
print("PLAYERS", status["minecraft"]["players"])
print("STATE", status["minecraft"]["state"], status["minecraft"]["detail"])
