"""Show the flight check settings and who is online."""
import json
import urllib.request
from pathlib import Path

props = Path("/opt/minecraft/server.properties").read_text(errors="replace").splitlines()
for line in props:
	if "flight" in line.lower() or line.startswith("gamemode") or line.startswith("force-gamemode") or line.startswith("difficulty"):
		print(line)

spigot = Path("/opt/minecraft/spigot.yml").read_text(errors="replace").splitlines()
print("--- spigot movement ---")
capture = False
for index, line in enumerate(spigot):
	if "moved-" in line or "allow-flight" in line:
		print(line)

paper = Path("/opt/minecraft/config/paper-global.yml").read_text(errors="replace").splitlines()
print("--- paper anticheat ---")
for index, line in enumerate(paper):
	if line.startswith("anticheat:") or (index and paper[index - 1].strip() == "anticheat:"):
		start = index
		break
else:
	start = None
if start is not None:
	for line in paper[start:start + 25]:
		if line and not line.startswith(" ") and not line.startswith("anticheat"):
			break
		print(line)

print("--- online ---")
try:
	with urllib.request.urlopen("http://192.168.0.227:8090/api/status", timeout=5) as response:
		data = json.load(response)
	players = data.get("players") or data.get("online") or data
	print(json.dumps(players if not isinstance(players, dict) else {k: players[k] for k in list(players)[:12]}, default=str)[:1500])
except Exception as error:
	print("status", type(error).__name__, error)

lag = Path("/opt/minecraft/plugins/LagProtection")
print("--- lagprotection ---", lag.is_dir())
if lag.is_dir():
	for path in lag.rglob("*"):
		if path.is_file() and path.stat().st_size < 20000:
			print(path)
			print(path.read_text(errors="replace")[:800])
