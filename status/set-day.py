#!/usr/bin/env python3
"""Attach a tiny agent that sets the overworld time to day."""

import shutil
import subprocess
import time
import zipfile
from pathlib import Path

SRC = Path("/tmp/lan-setup")
JAVAC = "/usr/lib/jvm/java-25-openjdk-amd64/bin/javac"
JAVA = "/usr/lib/jvm/java-25-openjdk-amd64/bin/java"
BUILD = Path("/tmp/time-agent-build")


def main() -> None:
	"""Compile, attach, and wait for the server to log the change."""
	pid = subprocess.run(
		["systemctl", "show", "minecraft", "-p", "MainPID", "--value"],
		capture_output=True,
		text=True,
		check=True,
	).stdout.strip()
	if pid in ("", "0"):
		raise SystemExit("minecraft is not running")
	if BUILD.exists():
		shutil.rmtree(BUILD)
	BUILD.mkdir()
	libraries = ":".join(str(path) for path in Path("/opt/minecraft/libraries").rglob("*.jar"))
	subprocess.run(
		[JAVAC, "-encoding", "UTF-8", "-cp", libraries, "-d", str(BUILD), str(SRC / "TimeAgent.java")],
		check=True,
	)
	agent = Path("/tmp/time-agent.jar")
	with zipfile.ZipFile(agent, "w") as jar:
		jar.write(BUILD / "lan" / "time" / "TimeAgent.class", "lan/time/TimeAgent.class")
		jar.writestr("META-INF/MANIFEST.MF", "Agent-Class: lan.time.TimeAgent\nCan-Redefine-Classes: false\n")
	subprocess.run(
		[JAVAC, "--add-modules", "jdk.attach", "-encoding", "UTF-8", "-d", str(BUILD), str(SRC / "Attach.java")],
		check=True,
	)
	subprocess.run(
		[JAVA, "--add-modules", "jdk.attach", "-cp", str(BUILD), "lan.time.Attach", pid, str(agent)],
		check=True,
	)
	deadline = time.time() + 15
	while time.time() < deadline:
		log = subprocess.run(
			["journalctl", "-u", "minecraft", "--since", "1 min ago", "--no-pager"],
			capture_output=True,
			text=True,
			check=False,
		).stdout
		hits = [line for line in log.splitlines() if "Set the time to" in line or "time to day" in line.lower()]
		if hits:
			print("\n".join(hits[-4:]))
			return
		time.sleep(1)
	raise SystemExit("the time command did not show up in the log")


if __name__ == "__main__":
	main()
