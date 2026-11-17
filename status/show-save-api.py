#!/usr/bin/env python3
"""Print the save methods on the Paper World and Server types."""

import subprocess
from pathlib import Path


def main() -> None:
	"""Locate the API jar and show the public save methods."""
	matches = sorted(Path("/opt/minecraft/libraries").rglob("paper-api-*.jar"))
	if not matches:
		raise SystemExit("no paper api jar")
	api = matches[-1]
	print(api)
	javap = "/usr/lib/jvm/java-25-openjdk-amd64/bin/javap"
	for name in ("org.bukkit.World", "org.bukkit.Server"):
		result = subprocess.run([javap, "-public", "-cp", str(api), name], capture_output=True, text=True, check=False)
		print("---", name)
		for line in result.stdout.splitlines():
			if "save" in line.lower():
				print(line)


if __name__ == "__main__":
	main()
