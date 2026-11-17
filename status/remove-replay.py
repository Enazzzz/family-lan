"""Stop loading the replay plugins and start the server again."""
import shutil
import subprocess
import time
from pathlib import Path

PLUGINS = Path("/opt/minecraft/plugins")
ASIDE = Path("/opt/minecraft/plugins-removed")
NAMES = ("AdvancedReplay.jar", "FamilyReplay.jar", "ProtocolLib.jar")


def main() -> None:
	"""Move the replay jars out of the plugin folder and boot."""
	ASIDE.mkdir(parents=True, exist_ok=True)
	subprocess.run(["systemctl", "stop", "minecraft"], check=True)
	for name in NAMES:
		source = PLUGINS / name
		if source.is_file():
			shutil.move(source, ASIDE / name)
			print("moved", name)
		else:
			print("missing", name)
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
		if "For help, type" in log:
			for line in log.splitlines():
				if "Done (" in line or "ERROR" in line or "Replay" in line or "Exception" in line:
					print(line)
			if "AdvancedReplay" in log or "FamilyReplay" in log:
				raise SystemExit("replay plugin still loaded")
			return
		time.sleep(3)
	raise SystemExit("server did not finish starting")


if __name__ == "__main__":
	main()
