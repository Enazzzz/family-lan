#!/usr/bin/env python3
"""Confirm the new boot is up, the locator bar stayed off, and the test plugins are gone."""

import gzip
import subprocess
import time
from pathlib import Path

world = Path("/opt/minecraft/world")


def locator_values() -> list[str]:
	"""Read the saved locator value in each dimension."""
	found = []
	for path in sorted((world / "dimensions").rglob("game_rules.dat")):
		data = gzip.decompress(path.read_bytes())
		index = data.find(b"minecraft:locator_bar")
		value = data[index + len(b"minecraft:locator_bar")] if index >= 0 else -1
		found.append(f"{path.parent.parent.parent.name}={value}")
	return found


def main() -> None:
	"""Wait for Done, then print the checks."""
	deadline = time.time() + 90
	log = ""
	while time.time() < deadline:
		log = subprocess.run(
			["journalctl", "-u", "minecraft", "--since", "2 min ago", "--no-pager"],
			capture_output=True,
			text=True,
			check=False,
		).stdout
		if "Done (" in log and "Preparing level \"world\"" in log:
			break
		time.sleep(2)
	else:
		raise SystemExit("not done")
	print("locator", " ".join(locator_values()))
	props = Path("/opt/minecraft/server.properties").read_text(encoding="utf-8")
	for line in props.splitlines():
		if line.startswith("resource-pack"):
			print(line)
	jars = sorted(path.name for path in Path("/opt/minecraft/plugins").glob("*.jar"))
	print("jars", ", ".join(jars))
	level = gzip.decompress((world / "level.dat").read_bytes())
	for name in (b"SpawnX", b"SpawnY", b"SpawnZ"):
		index = level.find(name)
		print(name.decode(), "at", index)


if __name__ == "__main__":
	main()
