#!/usr/bin/env python3
"""Rebuild VrBody with the headset-free test command and restart the server."""

import os
import pwd
import shutil
import subprocess
import time
from pathlib import Path

PLUGINS = Path("/opt/minecraft/plugins")
SETUP = Path("/tmp/lan-setup")
VIVECRAFT = PLUGINS / "Vivecraft-Spigot-Extension.jar"


def own(path: Path) -> None:
	"""Give a server file to the minecraft user."""
	account = pwd.getpwnam("minecraft")
	os.chown(path, account.pw_uid, account.pw_gid)


def main() -> None:
	"""Compile VrBody against the installed Vivecraft jar and start the server again."""
	classes = SETUP / "vr-body-classes"
	if classes.exists():
		shutil.rmtree(classes)
	classes.mkdir(parents=True)
	jars = [
		"/opt/minecraft/libraries/io/papermc/paper/paper-api/26.3.build.244-stable/paper-api-26.3.build.244-stable.jar",
		"/tmp/jetbrains-annotations.jar",
		"/opt/minecraft/libraries/net/md-5/bungeecord-chat/1.21-R0.2-deprecated+build.21/bungeecord-chat-1.21-R0.2-deprecated+build.21.jar",
		str(PLUGINS / "floodgate-spigot.jar"),
		str(VIVECRAFT),
	]
	libraries = Path("/opt/minecraft/libraries")
	jars.extend(str(path) for path in (libraries / "net" / "kyori").rglob("*.jar"))
	jars.extend(str(path) for path in (libraries / "com" / "google" / "guava").rglob("*.jar"))
	compiled = subprocess.run(
		["javac", "--release", "17", "-cp", ":".join(jars), "-d", str(classes), str(SETUP / "VrBody.java")],
		capture_output=True,
		text=True,
	)
	print(compiled.stdout)
	print(compiled.stderr)
	if compiled.returncode != 0:
		raise SystemExit(compiled.returncode)
	shutil.copy2(SETUP / "vr-body-plugin.yml", classes / "plugin.yml")
	jar_path = SETUP / "VrBody.jar"
	packed = subprocess.run(
		["jar", "cf", str(jar_path), "plugin.yml", "lan"],
		cwd=classes,
		capture_output=True,
		text=True,
	)
	print(packed.stdout)
	print(packed.stderr)
	if packed.returncode != 0:
		raise SystemExit(packed.returncode)
	subprocess.run(["systemctl", "stop", "minecraft"], check=True)
	target = PLUGINS / "VrBody.jar"
	shutil.copy2(jar_path, target)
	own(target)
	mapping = PLUGINS / "Geyser-Spigot" / "custom_mappings" / "vr-body.json"
	shutil.copy2(SETUP / "vr-body-mapping.json", mapping)
	own(mapping)
	started_at = time.strftime("%Y-%m-%d %H:%M:%S")
	subprocess.run(["systemctl", "start", "minecraft"], check=True)
	deadline = time.time() + 150
	while time.time() < deadline:
		log = subprocess.run(
			["journalctl", "-u", "minecraft", "--since", started_at, "--no-pager"],
			capture_output=True,
			text=True,
			check=False,
		).stdout
		if "VR bodies follow" in log and "For help, type" in log:
			for line in log.splitlines():
				if "VrBody" in line or "Done (" in line or "ERROR" in line or "Exception" in line:
					print(line, flush=True)
			return
		time.sleep(2)
	raise SystemExit("minecraft did not finish starting")


if __name__ == "__main__":
	main()
