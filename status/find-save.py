#!/usr/bin/env python3
"""Find the CraftWorld save implementation and print its bytecode summary."""

import subprocess
import zipfile
from pathlib import Path


def main() -> None:
	"""Search Paper jars for CraftWorld and disassemble its save methods."""
	javap = "/usr/lib/jvm/java-25-openjdk-amd64/bin/javap"
	needles = (
		"org/bukkit/craftbukkit/CraftWorld.class",
		"org/bukkit/craftbukkit/world/CraftWorld.class",
	)
	for jar in sorted(Path("/opt/minecraft").rglob("*.jar")):
		if "paper-api" in jar.name:
			continue
		try:
			with zipfile.ZipFile(jar) as archive:
				names = archive.namelist()
		except (OSError, zipfile.BadZipFile):
			continue
		hits = [name for name in needles if name in names]
		if not hits:
			continue
		print("jar", jar)
		for name in hits:
			classname = name[:-6].replace("/", ".")
			result = subprocess.run(
				[javap, "-c", "-p", "-cp", str(jar), classname],
				capture_output=True,
				text=True,
				check=False,
			)
			lines = result.stdout.splitlines()
			printing = False
			kept = 0
			for line in lines:
				if "save(" in line and ("void" in line or "boolean" in line):
					printing = True
					kept = 0
				if printing:
					print(line)
					kept += 1
					if kept > 40:
						printing = False
						print("...")


if __name__ == "__main__":
	main()
