#!/usr/bin/env python3
"""Print how a custom form response is read."""

import subprocess
from pathlib import Path

JAVAP = "/usr/lib/jvm/java-25-openjdk-amd64/bin/javap"


def main() -> None:
	"""Disassemble the response types."""
	flood = str(sorted(Path("/opt/minecraft/plugins").glob("floodgate*.jar"))[-1])
	for name in (
		"org.geysermc.cumulus.response.CustomFormResponse",
		"org.geysermc.cumulus.response.SimpleFormResponse",
		"org.bukkit.entity.Player",
	):
		print("====", name)
		classpath = flood
		if name.startswith("org.bukkit"):
			classpath = ":".join(str(path) for path in Path("/opt/minecraft/libraries").rglob("*.jar"))
		result = subprocess.run(
			[JAVAP, "-public", "-cp", classpath, name],
			capture_output=True,
			text=True,
			check=False,
		)
		text = result.stdout or result.stderr
		if name.endswith("Player"):
			for line in text.splitlines():
				if "Book" in line or "book" in line:
					print(line)
		else:
			print(text)


if __name__ == "__main__":
	main()
