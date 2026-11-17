"""Compile the one-time disc handoff and restart the server."""
import os
import pwd
import shutil
import subprocess
import time
from pathlib import Path

SETUP = Path("/tmp/lan-setup")
PLUGINS = Path("/opt/minecraft/plugins")
PAPER = "/opt/minecraft/libraries/io/papermc/paper/paper-api/26.3.build.244-stable/paper-api-26.3.build.244-stable.jar"


def own(path: Path) -> None:
	"""Give a server file to the minecraft user."""
	account = pwd.getpwnam("minecraft")
	os.chown(path, account.pw_uid, account.pw_gid)


def main() -> None:
	"""Build GiveKilldozer, install it, and start the server."""
	classes = SETUP / "give-classes"
	if classes.exists():
		shutil.rmtree(classes)
	classes.mkdir(parents=True)
	annotations = "/tmp/jetbrains-annotations.jar"
	adventure = "/opt/minecraft/libraries/net/kyori"
	classpath = [PAPER, annotations]
	classpath.extend(str(path) for path in Path(adventure).rglob("*.jar"))
	compiled = subprocess.run(
		["javac", "--release", "17", "-cp", ":".join(classpath), "-d", str(classes), str(SETUP / "GiveKilldozer.java")],
		capture_output=True,
		text=True,
	)
	print(compiled.stdout)
	print(compiled.stderr)
	if compiled.returncode != 0:
		raise SystemExit(compiled.returncode)
	shutil.copy2(SETUP / "give-killdozer.yml", classes / "plugin.yml")
	jar_path = SETUP / "GiveKilldozer.jar"
	packed = subprocess.run(
		["jar", "cf", str(jar_path), "plugin.yml", "lan"],
		cwd=classes,
		capture_output=True,
		text=True,
	)
	print(packed.stderr)
	if packed.returncode != 0:
		raise SystemExit(packed.returncode)
	subprocess.run(["systemctl", "stop", "minecraft"], check=True)
	target = PLUGINS / "GiveKilldozer.jar"
	shutil.copy2(jar_path, target)
	own(target)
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
		if "For help, type" in log and "GiveKilldozer" in log:
			for line in log.splitlines():
				if "GiveKilldozer" in line or "Done (" in line or "ERROR" in line or "Exception" in line:
					print(line)
			return
		time.sleep(3)
	raise SystemExit("server did not finish starting")


if __name__ == "__main__":
	main()
