"""Confirm the flight check is off and the server finished starting."""
from pathlib import Path

props = Path("/opt/minecraft/server.properties").read_text(encoding="utf-8")
for line in props.splitlines():
	if line.startswith("allow-flight"):
		print(line)

log = Path("/opt/minecraft/logs/latest.log").read_text(encoding="utf-8", errors="replace").splitlines()
print("lines", len(log))
for line in log[-40:]:
	print(line)
