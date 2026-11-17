#!/usr/bin/env python3
"""Print the Floodgate methods a Bedrock form needs."""

import subprocess
import zipfile
from pathlib import Path

JAVAP = "/usr/lib/jvm/java-25-openjdk-amd64/bin/javap"
PLUGINS = Path("/opt/minecraft/plugins")


def plugin_name(path: Path) -> None:
	"""Show the name Paper uses for this jar."""
	with zipfile.ZipFile(path) as jar:
		print(path.name, jar.read("plugin.yml").decode("utf-8", errors="replace").splitlines()[0:8])


def main() -> None:
	"""Disassemble the form API."""
	flood = sorted(PLUGINS.glob("floodgate*.jar"))[-1]
	plugin_name(flood)
	classes = [
		"org.geysermc.floodgate.api.FloodgateApi",
		"org.geysermc.cumulus.form.SimpleForm",
		"org.geysermc.cumulus.form.CustomForm",
		"org.geysermc.cumulus.SimpleForm",
	]
	for name in classes:
		print("====", name)
		result = subprocess.run(
			[JAVAP, "-public", "-cp", str(flood), name],
			capture_output=True,
			text=True,
			check=False,
		)
		print(result.stdout or result.stderr)


if __name__ == "__main__":
	main()
