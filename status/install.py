#!/usr/bin/env python3
"""Install the idle plugin, the CPU profile daemon, and the LAN status page."""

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
	"""Run one command and stop the install if it fails."""
	print("+", " ".join(args), flush=True)
	subprocess.run(args, check=True)


def ensure_user() -> None:
	"""Create the unprivileged account the status page runs as."""
	try:
		pwd.getpwnam("status")
	except KeyError:
		run([
			"useradd",
			"--system",
			"--home",
			"/var/lib/lan-status",
			"--create-home",
			"--shell",
			"/usr/sbin/nologin",
			"status",
		])


def build_plugin() -> None:
	"""Compile IdleGuard against the running Paper jar and put it in the plugins folder."""
	if not JAVAC.exists():
		run(["apt-get", "install", "-y", "openjdk-25-jdk-headless"])
	build = Path("/tmp/idle-build")
	if build.exists():
		shutil.rmtree(build)
	build.mkdir()
	annotations = Path("/tmp/jetbrains-annotations.jar")
	if not annotations.exists():
		urllib.request.urlretrieve(ANNOTATIONS_URL, annotations)
	jars = sorted(Path("/opt/minecraft/libraries").rglob("*.jar"))
	geyser = sorted(Path("/opt/minecraft/plugins").glob("Geyser-Spigot*.jar"))
	classpath = ":".join(str(path) for path in jars) + ":" + str(annotations)
	if geyser:
		classpath += ":" + str(geyser[-1])
	argfile = Path("/tmp/idle-javac.args")
	argfile.write_text(
		"-encoding\nUTF-8\n-cp\n" + classpath + "\n-d\n" + str(build) + "\n"
		+ str(SRC / "IdleGuard.java") + "\n" + str(SRC / "DeathNote.java") + "\n",
		encoding="utf-8",
	)
	run([str(JAVAC), "@" + str(argfile)])
	classes = sorted((build / "lan" / "idle").glob("*.class"))
	if not classes:
		raise SystemExit("compiler produced no classes")
	jar_path = Path("/opt/minecraft/plugins/IdleGuard.jar")
	with zipfile.ZipFile(jar_path, "w") as jar:
		for path in classes:
			jar.write(path, f"lan/idle/{path.name}")
		jar.write(SRC / "plugin.yml", "plugin.yml")
		jar.write(SRC / "config.yml", "config.yml")
	owner = pwd.getpwnam("minecraft")
	os.chown(jar_path, owner.pw_uid, owner.pw_gid)
	print(f"installed {jar_path}", flush=True)


def install_services() -> None:
	"""Copy the daemons into place and start them."""
	for name in ("lan-status.py", "minecraft-power.py"):
		target = Path("/usr/local/sbin") / name
		shutil.copyfile(SRC / name, target)
		target.chmod(0o755)
	for name in ("lan-status.service", "minecraft-power.service"):
		shutil.copyfile(SRC / name, Path("/etc/systemd/system") / name)
	run(["systemctl", "daemon-reload"])
	run(["systemctl", "enable", "lan-status.service", "minecraft-power.service"])
	# enable --now does not reload a service that is already running.
	run(["systemctl", "restart", "lan-status.service", "minecraft-power.service"])
	run(["systemctl", "restart", "minecraft.service"])


def main() -> None:
	"""Build, install, and restart Minecraft so the idle plugin loads."""
	os.environ["DEBIAN_FRONTEND"] = "noninteractive"
	ensure_user()
	build_plugin()
	if os.environ.get("BUILD_ONLY") == "1":
		print("built without restart")
		return
	install_services()


if __name__ == "__main__":
	main()
