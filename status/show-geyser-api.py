#!/usr/bin/env python3
"""Print the Geyser ping event methods we can call from the Paper plugin."""

import subprocess
from pathlib import Path


def main() -> None:
	"""Disassemble the public ping event and the event bus."""
	jar = Path("/opt/minecraft/plugins/Geyser-Spigot.jar")
	javap = "/usr/lib/jvm/java-25-openjdk-amd64/bin/javap"
	names = (
		"org.geysermc.geyser.api.event.connection.GeyserBedrockPingEvent",
		"org.geysermc.geyser.api.GeyserApi",
		"org.geysermc.geyser.api.event.EventBus",
		"org.geysermc.geyser.api.event.EventRegistrar",
	)
	for name in names:
		print("---", name)
		result = subprocess.run([javap, "-public", "-cp", str(jar), name], capture_output=True, text=True, check=False)
		print(result.stdout or result.stderr)


if __name__ == "__main__":
	main()
