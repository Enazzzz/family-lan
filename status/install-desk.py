"""Install FamilyDesk and the updated status page, then start Minecraft again."""

import json
import os
import shutil
import subprocess
import time
import urllib.request

STATUS = "http://192.168.0.227:8090/api/status"
JAR_SRC = "/tmp/lan-setup/FamilyDesk.jar"
JAR_DST = "/opt/minecraft/plugins/FamilyDesk.jar"
PAGE_SRC = "/tmp/lan-setup/lan-status.py"
PAGE_DST = "/usr/local/sbin/lan-status.py"


def players_online() -> int:
	"""Return how many people the status page says are in the world."""
	with urllib.request.urlopen(STATUS, timeout=5) as response:
		status = json.load(response)
	return int(status["minecraft"]["players"]["online"] or 0)


def main() -> None:
	"""Swap the plugin and the page in while the world is empty."""
	online = players_online()
	if online:
		raise SystemExit("refusing to restart, players online: %s" % online)
	subprocess.check_call(["systemctl", "stop", "minecraft"])
	for _ in range(40):
		state = subprocess.run(["systemctl", "is-active", "minecraft"], capture_output=True, text=True)
		if state.stdout.strip() != "active":
			break
		time.sleep(1)
	shutil.copy2(JAR_SRC, JAR_DST)
	shutil.chown(JAR_DST, "minecraft", "minecraft")
	shutil.copy2(PAGE_SRC, PAGE_DST)
	os.chmod(PAGE_DST, 0o755)
	subprocess.check_call(["systemctl", "restart", "lan-status"])
	subprocess.check_call(["systemctl", "start", "minecraft"])
	print("installed", os.path.getsize(JAR_DST))


if __name__ == "__main__":
	main()
