"""Compile FamilyAnvil against the server's libraries and pack the jar."""

import subprocess
from pathlib import Path

API = ":".join(str(path) for path in sorted(Path("/opt/minecraft/libraries").rglob("*.jar")))
JAVAC = "/usr/lib/jvm/java-25-openjdk-amd64/bin/javac"
BUILD = Path("/tmp/lan-setup/anvil-build")
SOURCE = Path("/tmp/lan-setup/FamilyAnvil.java")
PLUGIN = Path("/tmp/lan-setup/family-anvil.yml")
JAR = Path("/tmp/lan-setup/FamilyAnvil.jar")


def main() -> None:
	"""Compile for Java 17 and write a plugin jar."""
	if BUILD.exists():
		for path in BUILD.rglob("*"):
			if path.is_file():
				path.unlink()
	BUILD.mkdir(parents=True, exist_ok=True)
	compiled = subprocess.run(
		[JAVAC, "--release", "17", "-encoding", "UTF-8", "-cp", API, "-d", str(BUILD), str(SOURCE)],
		capture_output=True,
		text=True,
		check=False,
	)
	print(compiled.stderr)
	if compiled.returncode != 0:
		raise SystemExit(compiled.returncode)
	(BUILD / "plugin.yml").write_text(PLUGIN.read_text(encoding="utf-8"), encoding="utf-8")
	subprocess.run(["jar", "cf", str(JAR), "-C", str(BUILD), "."], check=True)
	print("jar", JAR, JAR.stat().st_size)


if __name__ == "__main__":
	main()
