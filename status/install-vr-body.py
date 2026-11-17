#!/usr/bin/env python3
"""Install Vivecraft's server plugin, VrBody, and the Bedrock body pack."""

import json
import os
import pwd
import shutil
import subprocess
import time
import urllib.request
import zipfile
from pathlib import Path

MINECRAFT = Path("/opt/minecraft")
PLUGINS = MINECRAFT / "plugins"
GEYSER = PLUGINS / "Geyser-Spigot"
SETUP = Path("/tmp/lan-setup")
STATUS_URL = "http://192.168.0.227:8090/api/status"
VSE_URL = "https://github.com/Vivecraft/Vivecraft-Spigot-Extension/releases/download/1.3.17-0/Vivecraft-Spigot-Extension-1.3.17-0.jar"


def run(command: list[str]) -> None:
	"""Run a command and stop if it fails."""
	subprocess.run(command, check=True)


def own(path: Path) -> None:
	"""Give a server file to the minecraft user."""
	account = pwd.getpwnam("minecraft")
	os.chown(path, account.pw_uid, account.pw_gid)
	if path.is_dir():
		for child in path.rglob("*"):
			os.chown(child, account.pw_uid, account.pw_gid)


def players_online() -> str:
	"""Read the live player count from the status page."""
	with urllib.request.urlopen(STATUS_URL, timeout=5) as response:
		data = json.load(response)
	return str(data["minecraft"]["players"]["online"])


def plugin_name(path: Path) -> str:
	"""Read the plugin name from plugin.yml or paper-plugin.yml."""
	with zipfile.ZipFile(path) as archive:
		names = set(archive.namelist())
		for entry in ("plugin.yml", "paper-plugin.yml"):
			if entry in names:
				text = archive.read(entry).decode("utf-8", errors="replace")
				for line in text.splitlines():
					if line.startswith("name:"):
						return line.split(":", 1)[1].strip()
	raise SystemExit(f"no plugin name in {path.name}")


def download_vivecraft() -> Path:
	"""Download the 26.3 Vivecraft server plugin."""
	destination = SETUP / "Vivecraft-Spigot-Extension.jar"
	request = urllib.request.Request(VSE_URL, headers={"User-Agent": "Mozilla/5.0"})
	with urllib.request.urlopen(request, timeout=120) as response:
		destination.write_bytes(response.read())
	if not zipfile.is_zipfile(destination):
		destination.unlink(missing_ok=True)
		raise SystemExit("Vivecraft download was not a jar")
	print("vivecraft", plugin_name(destination), destination.stat().st_size, flush=True)
	return destination


def compile_body(vivecraft: Path) -> Path:
	"""Build VrBody against Paper, Floodgate, and Vivecraft."""
	classes = SETUP / "vr-body-classes"
	if classes.exists():
		shutil.rmtree(classes)
	classes.mkdir(parents=True)
	jars = [
		"/opt/minecraft/libraries/io/papermc/paper/paper-api/26.3.build.244-stable/paper-api-26.3.build.244-stable.jar",
		"/tmp/jetbrains-annotations.jar",
		"/opt/minecraft/libraries/net/md-5/bungeecord-chat/1.21-R0.2-deprecated+build.21/bungeecord-chat-1.21-R0.2-deprecated+build.21.jar",
		str(PLUGINS / "floodgate-spigot.jar"),
		str(vivecraft),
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
	pack = subprocess.run(
		["jar", "cf", str(jar_path), "plugin.yml", "lan"],
		cwd=classes,
		capture_output=True,
		text=True,
	)
	print(pack.stdout)
	print(pack.stderr)
	if pack.returncode != 0:
		raise SystemExit(pack.returncode)
	print("built", jar_path.stat().st_size, flush=True)
	return jar_path


def install_files(vivecraft: Path, body: Path) -> None:
	"""Copy the plugins, the Bedrock pack, and the item mapping into place."""
	for source, name in ((vivecraft, "Vivecraft-Spigot-Extension.jar"), (body, "VrBody.jar")):
		target = PLUGINS / name
		shutil.copy2(source, target)
		own(target)
	pack = GEYSER / "packs" / "vr-body-bedrock.zip"
	shutil.copy2(SETUP / "vr-body-bedrock.zip", pack)
	mapping = GEYSER / "custom_mappings" / "vr-body.json"
	shutil.copy2(SETUP / "vr-body-mapping.json", mapping)
	own(GEYSER / "packs")
	own(GEYSER / "custom_mappings")
	print("installed pack and mapping", flush=True)


def wait_for_boot(started_at: str) -> str:
	"""Return the log for the boot that began at started_at."""
	deadline = time.time() + 150
	while time.time() < deadline:
		log = subprocess.run(
			["journalctl", "-u", "minecraft", "--since", started_at, "--no-pager"],
			capture_output=True,
			text=True,
			check=False,
		).stdout
		if "Done (" in log and "Starting minecraft server" in log:
			return log
		time.sleep(2)
	raise SystemExit("minecraft did not finish starting")


def main() -> None:
	"""Install both plugins and the Bedrock pack, then restart if the server is empty."""
	if players_online() != "0":
		raise SystemExit("someone is online")
	vivecraft = download_vivecraft()
	if plugin_name(vivecraft) != "Vivecraft-Spigot-Extension":
		raise SystemExit("Vivecraft plugin name does not match VrBody's dependency")
	body = compile_body(vivecraft)
	if players_online() != "0":
		raise SystemExit("someone joined before the restart")
	run(["systemctl", "stop", "minecraft"])
	install_files(vivecraft, body)
	started_at = time.strftime("%Y-%m-%d %H:%M:%S")
	run(["systemctl", "start", "minecraft"])
	log = wait_for_boot(started_at)
	for line in log.splitlines():
		if any(needle in line for needle in ("Vivecraft", "VrBody", "custom item", "Registered", "ERROR", "Exception", "Done (")):
			print(line, flush=True)


if __name__ == "__main__":
	main()
