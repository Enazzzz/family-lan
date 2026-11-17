#!/usr/bin/env python3
"""Compile IdleGuard and print only the compiler errors."""

import subprocess
from pathlib import Path


def main() -> None:
	"""Run javac with the library classpath and show the diagnostic lines."""
	jars = sorted(Path("/opt/minecraft/libraries").rglob("*.jar"))
	classpath = ":".join(str(path) for path in jars)
	result = subprocess.run(
		[
			"/usr/lib/jvm/java-25-openjdk-amd64/bin/javac",
			"-encoding",
			"UTF-8",
			"-cp",
			classpath,
			"-d",
			"/tmp/idle-build",
			"/tmp/lan-setup/IdleGuard.java",
		],
		capture_output=True,
		text=True,
		check=False,
	)
	print(result.stderr)
	print("exit", result.returncode)


if __name__ == "__main__":
	main()
