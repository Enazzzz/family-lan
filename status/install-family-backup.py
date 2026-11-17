"""Turn off Backuper's own timer, install FamilyBackup, and restart."""
import os
import pwd
import shutil
import subprocess
import time
from pathlib import Path

SETUP = Path("/tmp/lan-setup")
PLUGINS = Path("/opt/minecraft/plugins")
CONFIG = PLUGINS / "Backuper" / "config.yml"
PAPER = "/opt/minecraft/libraries/io/papermc/paper/paper-api/26.3.build.244-stable/paper-api-26.3.build.244-stable.jar"


def own(path: Path) -> None:
	"""Give a server file to the minecraft user."""
	account = pwd.getpwnam("minecraft")
	os.chown(path, account.pw_uid, account.pw_gid)


def patch_config() -> None:
	"""Stop the always-on timer and let the retention plugin delete old zips."""
	lines = CONFIG.read_text(encoding="utf-8").splitlines()
	out = []
	seen_period = False
	seen_skip = False
	seen_count = False
	seen_weight = False
	for line in lines:
		stripped = line.strip()
		if not seen_period and stripped.startswith("autoBackup:"):
			out.append("  autoBackup: false")
			seen_period = True
		elif not seen_skip and stripped.startswith("skipDuplicateBackup:"):
			out.append("  skipDuplicateBackup: true")
			seen_skip = True
		elif not seen_count and stripped.startswith("maxBackupsNumber:"):
			out.append("    maxBackupsNumber: 0")
			seen_count = True
		elif not seen_weight and stripped.startswith("maxBackupsWeight:"):
			out.append("    maxBackupsWeight: 30720")
			seen_weight = True
		else:
			out.append(line)
	if not all((seen_period, seen_skip, seen_count, seen_weight)):
		raise SystemExit("backup config keys were missing")
	CONFIG.write_text("\n".join(out) + "\n", encoding="utf-8")
	own(CONFIG)


def main() -> None:
	"""Compile FamilyBackup, patch Backuper, and start the server."""
	classes = SETUP / "backup-classes"
	if classes.exists():
		shutil.rmtree(classes)
	classes.mkdir(parents=True)
	classpath = [PAPER, "/tmp/jetbrains-annotations.jar"]
	classpath.extend(str(path) for path in Path("/opt/minecraft/libraries/net/kyori").rglob("*.jar"))
	compiled = subprocess.run(
		["javac", "--release", "17", "-cp", ":".join(classpath), "-d", str(classes), str(SETUP / "FamilyBackup.java")],
		capture_output=True,
		text=True,
	)
	print(compiled.stdout)
	print(compiled.stderr)
	if compiled.returncode != 0:
		raise SystemExit(compiled.returncode)
	shutil.copy2(SETUP / "family-backup.yml", classes / "plugin.yml")
	jar_path = SETUP / "FamilyBackup.jar"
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
	target = PLUGINS / "FamilyBackup.jar"
	shutil.copy2(jar_path, target)
	own(target)
	patch_config()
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
		if "For help, type" in log and "FamilyBackup" in log:
			for line in log.splitlines():
				if "FamilyBackup" in line or "Backuper" in line or "Done (" in line or "ERROR" in line or "Exception" in line:
					print(line)
			return
		time.sleep(3)
	raise SystemExit("server did not finish starting")


if __name__ == "__main__":
	main()
