#!/usr/bin/env python3
"""Show the sign-change constructors Paper provides."""

import subprocess
from pathlib import Path

jars = ":".join(str(path) for path in Path("/opt/minecraft/libraries").rglob("*.jar"))
result = subprocess.run(
	["/usr/lib/jvm/java-25-openjdk-amd64/bin/javap", "-public", "-cp", jars, "org.bukkit.event.block.SignChangeEvent"],
	capture_output=True,
	text=True,
	check=False,
)
print(result.stdout or result.stderr)
