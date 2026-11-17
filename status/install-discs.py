"""Install peyajCustomDisc and bind its pack server to the LAN address."""
import os
import pwd
import shutil
import subprocess
import time
import zipfile
from pathlib import Path

JAR = Path("/tmp/lan-setup/peyajCustomDisc-Paper-2.6.jar")
PLUGINS = Path("/opt/minecraft/plugins")
CONFIG_DIR = PLUGINS / "peyajCustomDisc"
CONFIG = CONFIG_DIR / "config.yml"


def own(path: Path) -> None:
	"""Give a server file to the minecraft user."""
	account = pwd.getpwnam("minecraft")
	os.chown(path, account.pw_uid, account.pw_gid)


def main() -> None:
	"""Copy the jar, write the LAN web settings, and start the server."""
	if not JAR.is_file():
		raise SystemExit("jar missing")
	subprocess.run(["systemctl", "stop", "minecraft"], check=True)
	target = PLUGINS / "peyajCustomDisc.jar"
	shutil.copy2(JAR, target)
	own(target)
	CONFIG_DIR.mkdir(parents=True, exist_ok=True)
	# The default config is inside the jar. Patch the three LAN values before first boot.
	with zipfile.ZipFile(JAR) as packed:
		config = packed.read("config.yml").decode()
	config = config.replace("web-port: 8080", "web-port: 8092", 1)
	config = config.replace('admin-password: "changeme"', 'admin-password: "lan-discs-only"', 1)
	config = config.replace(
		'public-url: "http://localhost:8080"',
		'public-url: "http://192.168.0.227:8092"',
		1,
	)
	CONFIG.write_text(config)
	own(CONFIG_DIR)
	own(CONFIG)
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
		if "For help, type" in log and "peyajCustomDisc" in log:
			for line in log.splitlines():
				if "peyaj" in line.lower() or "Done (" in line or "ERROR" in line or "Exception" in line:
					print(line, flush=True)
			return
		time.sleep(3)
	raise SystemExit("server did not finish starting")


if __name__ == "__main__":
	main()
