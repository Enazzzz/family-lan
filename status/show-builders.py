#!/usr/bin/env python3
"""Print form builder methods."""

import subprocess
from pathlib import Path

JAVAP = "/usr/lib/jvm/java-25-openjdk-amd64/bin/javap"


def show(classpath: str, name: str) -> None:
	"""Disassemble one public class."""
	print("====", name)
	result = subprocess.run(
		[JAVAP, "-public", "-cp", classpath, name],
		capture_output=True,
		text=True,
		check=False,
	)
	print(result.stdout or result.stderr)


def main() -> None:
	"""Show builders and the book/anvil methods on a player."""
	flood = str(sorted(Path("/opt/minecraft/plugins").glob("floodgate*.jar"))[-1])
	show(flood, "org.geysermc.cumulus.form.SimpleForm$Builder")
	show(flood, "org.geysermc.cumulus.form.CustomForm$Builder")
	show(flood, "org.geysermc.cumulus.form.util.FormBuilder")
	jars = sorted(Path("/opt/minecraft/libraries").rglob("*.jar"))
	paper = ":".join(str(path) for path in jars)
	show(paper, "org.bukkit.entity.HumanEntity")


if __name__ == "__main__":
	main()
