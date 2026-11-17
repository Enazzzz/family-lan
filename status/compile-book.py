"""Compile FamilyBook against the server's Paper API and pack the jar."""

import subprocess
from pathlib import Path

API = ":".join([
	"/opt/minecraft/libraries/io/papermc/paper/paper-api/26.3.build.244-stable/paper-api-26.3.build.244-stable.jar",
	"/opt/minecraft/libraries/net/kyori/adventure-api/5.2.0/adventure-api-5.2.0.jar",
	"/opt/minecraft/libraries/net/kyori/adventure-key/5.2.0/adventure-key-5.2.0.jar",
])
JAVAC = "/usr/lib/jvm/java-25-openjdk-amd64/bin/javac"
BUILD = Path("/tmp/lan-setup/book-build")
SOURCE = Path("/tmp/lan-setup/FamilyBook.java")
PLUGIN = Path("/tmp/lan-setup/family-book.yml")
JAR = Path("/tmp/lan-setup/FamilyBook.jar")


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
