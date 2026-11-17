"""Swap in the splitscreen Geyser jar while nobody is online, and start the server again."""
import json
import os
import shutil
import subprocess
import time
import urllib.request

SRC = "/tmp/lan-setup/Geyser-Spigot.jar"
DST = "/opt/minecraft/plugins/Geyser-Spigot.jar"
BAK = "/opt/minecraft/plugins/Geyser-Spigot.jar.before-splitscreen"


def players_online():
	"""Return how many people the status page says are in the world."""
	with urllib.request.urlopen("http://192.168.0.227:8090/api/status", timeout=5) as response:
		status = json.load(response)
	return status["minecraft"]["players"]["online"]


def main():
	online = players_online()
	if online:
		raise SystemExit("refusing to restart, players online: %s" % online)
	subprocess.check_call(["systemctl", "stop", "minecraft"])
	for _ in range(40):
		state = subprocess.run(["systemctl", "is-active", "minecraft"], capture_output=True, text=True)
		if state.stdout.strip() != "active":
			break
		time.sleep(1)
	# Keep the first backup, which is the Geyser jar that was already running.
	if not os.path.exists(BAK):
		shutil.copy2(DST, BAK)
	shutil.copy2(SRC, DST)
	shutil.chown(DST, "minecraft", "minecraft")
	subprocess.check_call(["systemctl", "start", "minecraft"])
	print("installed", os.path.getsize(DST))


if __name__ == "__main__":
	main()
