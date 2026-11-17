"""Find anticheat plugins, flight settings, and recent kick lines."""
from pathlib import Path

plugins = Path("/opt/minecraft/plugins")
print("PLUGINS")
for path in sorted(plugins.glob("*.jar")):
	print(path.name, path.stat().st_size)

configs = [
	Path("/opt/minecraft/spigot.yml"),
	Path("/opt/minecraft/config/paper-global.yml"),
	Path("/opt/minecraft/config/paper-world-defaults.yml"),
	Path("/opt/minecraft/server.properties"),
]
needles = ("moved", "flight", "anticheat", "kick", "allow-flight")
for path in configs:
	print("FILE", path, path.is_file())
	if not path.is_file():
		continue
	for line in path.read_text(errors="replace").splitlines():
		low = line.lower()
		if any(word in low for word in needles):
			print(" ", line)

log = Path("/opt/minecraft/logs/latest.log")
print("LOG", log.is_file())
if log.is_file():
	hits = []
	for line in log.read_text(errors="replace").splitlines():
		low = line.lower()
		if "flying" in low or "moved too" in low or "moved wrongly" in low or "anticheat" in low or "vulcan" in low or "grim" in low:
			hits.append(line)
	print("HITS", len(hits))
	for line in hits[-30:]:
		print(line)
