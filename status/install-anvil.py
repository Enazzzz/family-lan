"""Install FamilyAnvil and restart. Leaves player files and other plugins alone."""

import os
import shutil
import subprocess
import time
from pathlib import Path

SRC = "/tmp/lan-setup/FamilyAnvil.jar"
DST = "/opt/minecraft/plugins/FamilyAnvil.jar"
LOG = Path("/opt/minecraft/logs/latest.log")


def main() -> None:
	"""Stop the world, install the anvil plugin, and start it again."""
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
		shutil.copy2(SRC, DST)
		shutil.chown(DST, "minecraft", "minecraft")
		print("installed", os.path.getsize(DST))
	finally:
		subprocess.check_call(["systemctl", "start", "minecraft"])
		deadline = time.time() + 90
		while time.time() < deadline:
			time.sleep(2)
			active = subprocess.run(["systemctl", "is-active", "minecraft"], capture_output=True, text=True).stdout.strip()
			if active != "active" or not LOG.exists():
				continue
			tail = LOG.read_text(encoding="utf-8", errors="replace")[-8000:]
			if "Done (" in tail:
				print("back")
				return
		raise SystemExit("minecraft did not finish starting")


if __name__ == "__main__":
	main()
