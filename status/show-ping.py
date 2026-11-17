#!/usr/bin/env python3
"""Disassemble Geyser's ping passthrough far enough to see both MOTD lines."""

import subprocess
import zipfile
from pathlib import Path


def main() -> None:
	"""Print the methods that copy the Java server message."""
	jar = Path("/opt/minecraft/plugins/Geyser-Spigot.jar")
	javap = "/usr/lib/jvm/java-25-openjdk-amd64/bin/javap"
	classes = (
		"org.geysermc.geyser.platform.spigot.GeyserPaperPingPassthrough",
		"org.geysermc.geyser.network.BedrockPingHandler",
	)
	for name in classes:
		print("---", name)
		result = subprocess.run(
			[javap, "-c", "-p", "-cp", str(jar), name],
			capture_output=True,
			text=True,
			check=False,
		)
		lines = result.stdout.splitlines()
		if "BedrockPingHandler" not in name:
			continue
		for index, line in enumerate(lines):
			if 120 <= index <= 200:
				print(f"{index}: {line}")


if __name__ == "__main__":
	main()
