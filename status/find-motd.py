#!/usr/bin/env python3
"""Find how Geyser copies the Java server message into the Bedrock list."""

import zipfile
from pathlib import Path


def main() -> None:
	"""Print class names that mention the secondary MOTD."""
	jars = list(Path("/opt/minecraft/plugins").glob("Geyser*.jar"))
	print("jars", [path.name for path in jars])
	for jar in jars:
		with zipfile.ZipFile(jar) as archive:
			for name in archive.namelist():
				if not name.endswith(".class"):
					continue
				data = archive.read(name)
				if b"SubMotd" in data or b"subMotd" in data or b"passthroughMotd" in data or b"Passthrough" in data and b"Motd" in data:
					print(name)


if __name__ == "__main__":
	main()
