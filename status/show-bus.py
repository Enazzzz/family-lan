#!/usr/bin/env python3
"""Print the subscribe methods on Geyser's event bus."""

import subprocess
import zipfile
from pathlib import Path


def main() -> None:
	"""Find and disassemble the bus that plugins register with."""
	jar = Path("/opt/minecraft/plugins/Geyser-Spigot.jar")
	javap = "/usr/lib/jvm/java-25-openjdk-amd64/bin/javap"
	with zipfile.ZipFile(jar) as archive:
		names = [name for name in archive.namelist() if name.startswith("org/geysermc/event/bus/") and name.endswith(".class")]
	print("\n".join(names))
	for name in names:
		classname = name[:-6].replace("/", ".")
		result = subprocess.run([javap, "-public", "-cp", str(jar), classname], capture_output=True, text=True, check=False)
		if "subscribe" in result.stdout:
			print("---", classname)
			for line in result.stdout.splitlines():
				if "subscribe" in line or "interface" in line or "class " in line:
					print(line)


if __name__ == "__main__":
	main()
