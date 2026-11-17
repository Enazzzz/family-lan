"""Swap in the Geyser jar. Leaves the stock backup and player files alone."""
import os
import shutil
import subprocess
import time
from pathlib import Path

GEYSER_SRC = "/tmp/lan-setup/Geyser-Spigot.jar"
GEYSER_DST = "/opt/minecraft/plugins/Geyser-Spigot.jar"
GEYSER_BAK = "/opt/minecraft/plugins/Geyser-Spigot.jar.before-splitscreen"
LOG = Path("/opt/minecraft/logs/latest.log")


def main() -> None:
	"""Stop the world, install Geyser, and start it again."""
	subprocess.check_call(["systemctl", "stop", "minecraft"])
	for _ in range(40):
		state = subprocess.run(["systemctl", "is-active", "minecraft"], capture_output=True, text=True)
		if state.stdout.strip() != "active":
			break
		time.sleep(1)
	else:
		subprocess.check_call(["systemctl", "start", "minecraft"])
		raise SystemExit("minecraft did not stop")
	try:
		if not os.path.exists(GEYSER_BAK):
			shutil.copy2(GEYSER_DST, GEYSER_BAK)
		shutil.copy2(GEYSER_SRC, GEYSER_DST)
		shutil.chown(GEYSER_DST, "minecraft", "minecraft")
		print("installed", os.path.getsize(GEYSER_DST))
	finally:
		before = LOG.stat().st_size if LOG.exists() else 0
		subprocess.check_call(["systemctl", "start", "minecraft"])
		deadline = time.time() + 90
		while time.time() < deadline:
			time.sleep(2)
			active = subprocess.run(["systemctl", "is-active", "minecraft"], capture_output=True, text=True).stdout.strip()
			if active != "active" or not LOG.exists():
				continue
			# A fresh log is smaller than the old one after the restart truncates it.
			tail = LOG.read_text(encoding="utf-8", errors="replace")[-4000:]
			if "Done (" in tail:
				print("back")
				return
		print("started, still waiting")


if __name__ == "__main__":
	main()
