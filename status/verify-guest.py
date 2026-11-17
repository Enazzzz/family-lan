"""Confirm the guest command loaded and the world finished starting."""
import json
import urllib.request
from pathlib import Path

lines = Path("/opt/minecraft/logs/latest.log").read_text(encoding="utf-8", errors="replace").splitlines()
start = 0
for index, line in enumerate(lines):
	if "FamilyDesk] Enabling FamilyDesk v1.1.0" in line:
		start = index
print("--- from FamilyDesk 1.1.0 ---")
for line in lines[start:]:
	if any(word in line for word in ("ERROR", "Exception", "Done (", "FamilyDesk", "Geyser-Spigot] Done", "guest", "For help")):
		print(line)
guest = Path("/opt/minecraft/plugins/FamilyDesk/bedrock-guest.txt")
print("GUEST FILE", guest.exists(), guest.read_text(encoding="utf-8") if guest.exists() else "absent")
with urllib.request.urlopen("http://192.168.0.227:8090/api/status", timeout=5) as response:
	status = json.load(response)
print("STATE", status["minecraft"]["state"], status["minecraft"]["detail"])
print("PLAYERS", status["minecraft"]["players"]["names"])
