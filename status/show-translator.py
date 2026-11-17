#!/usr/bin/env python3
"""Show how Geyser turns a Java chat line into plain text."""

import subprocess
from pathlib import Path


def main() -> None:
	"""Print the constants in the plain-text converter."""
	jar = Path("/opt/minecraft/plugins/Geyser-Spigot.jar")
	javap = "/usr/lib/jvm/java-25-openjdk-amd64/bin/javap"
	name = "org.geysermc.geyser.translator.text.MessageTranslator"
	result = subprocess.run([javap, "-c", "-p", "-cp", str(jar), name], capture_output=True, text=True, check=False)
	start = None
	for index, line in enumerate(result.stdout.splitlines()):
		if "convertToPlainTextLenient" in line:
			start = index
		if start is not None and start <= index <= start + 80:
			print(f"{index}: {line}")


if __name__ == "__main__":
	main()
