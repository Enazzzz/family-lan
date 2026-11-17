"""Install the guest-login jars and start the server again. Does not touch player files."""
import os
import shutil
import subprocess
import time

GEYSER_SRC = "/tmp/lan-setup/Geyser-Spigot.jar"
GEYSER_DST = "/opt/minecraft/plugins/Geyser-Spigot.jar"
GEYSER_BAK = "/opt/minecraft/plugins/Geyser-Spigot.jar.before-splitscreen"
DESK_SRC = "/tmp/lan-setup/FamilyDesk.jar"
DESK_DST = "/opt/minecraft/plugins/FamilyDesk.jar"


def install(src, dst):
	"""Copy a plugin jar and give it to the minecraft user."""
	shutil.copy2(src, dst)
	shutil.chown(dst, "minecraft", "minecraft")
	print("installed", dst, os.path.getsize(dst))


def main():
	"""Stop the world, swap the two jars, and start it again."""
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
		install(GEYSER_SRC, GEYSER_DST)
		install(DESK_SRC, DESK_DST)
	finally:
		subprocess.check_call(["systemctl", "start", "minecraft"])
		print("started")


if __name__ == "__main__":
	main()
