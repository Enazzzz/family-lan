#!/usr/bin/env python3
"""Compile the Bedrock boundary test and restart Minecraft when nobody is on."""

import os
import pwd
import shutil
import subprocess
import urllib.request
import zipfile
from pathlib import Path

ANNOTATIONS_URL = "https://repo1.maven.org/maven2/org/jetbrains/annotations/26.0.2/annotations-26.0.2.jar"
SRC = Path("/tmp/lan-setup")
JAVAC = Path("/usr/lib/jvm/java-25-openjdk-amd64/bin/javac")


def run(args: list[str]) -> None:
	"""Run one command and stop if it fails."""
	print("+", " ".join(args), flush=True)
	subprocess.run(args, check=True)


def players_online() -> str:
	"""Read the idle plugin's player count."""
	state = Path("/opt/minecraft/plugins/IdleGuard/state.txt")
	if not state.exists():
		return "missing"
	for line in state.read_text(encoding="utf-8").splitlines():
		if line.startswith("players="):
			return line.split("=", 1)[1].strip()
	return "missing"


def main() -> None:
	"""Build the jar, install it, and start Minecraft again."""
	online = players_online()
	if online != "0":
		raise SystemExit(f"someone is online / players {online}")
	build = Path("/tmp/probe-build")
	if build.exists():
		shutil.rmtree(build)
	build.mkdir()
	annotations = Path("/tmp/jetbrains-annotations.jar")
	if not annotations.exists():
		urllib.request.urlretrieve(ANNOTATIONS_URL, annotations)
	jars = sorted(Path("/opt/minecraft/libraries").rglob("*.jar"))
	flood = sorted(Path("/opt/minecraft/plugins").glob("floodgate*.jar"))[-1]
	classpath = ":".join(str(path) for path in jars) + ":" + str(annotations) + ":" + str(flood)
	argfile = Path("/tmp/probe-javac.args")
	argfile.write_text(
		"-encoding\nUTF-8\n-cp\n" + classpath + "\n-d\n" + str(build) + "\n" + str(SRC / "BedrockProbe.java") + "\n",
		encoding="utf-8",
	)
	run([str(JAVAC), "@" + str(argfile)])
	classes = sorted((build / "lan" / "probe").glob("*.class"))
	if not classes:
		raise SystemExit("compiler produced no classes")
	jar_path = Path("/opt/minecraft/plugins/BedrockProbe.jar")
	with zipfile.ZipFile(jar_path, "w") as jar:
		for path in classes:
			jar.write(path, f"lan/probe/{path.name}")
		jar.write(SRC / "probe-plugin.yml", "plugin.yml")
	owner = pwd.getpwnam("minecraft")
	os.chown(jar_path, owner.pw_uid, owner.pw_gid)
	os.chmod(jar_path, 0o644)
	print(f"installed {jar_path}", flush=True)
	if players_online() != "0":
		raise SystemExit("someone joined before restart")
	run(["systemctl", "restart", "minecraft"])


if __name__ == "__main__":
	main()
