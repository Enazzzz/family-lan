"""Install the rails plugin, the desk, and the splitscreen Geyser jar when the world is empty."""
import json
import os
import shutil
import subprocess
import time
import urllib.request

GEYSER_SRC = "/tmp/lan-setup/Geyser-Spigot.jar"
GEYSER_DST = "/opt/minecraft/plugins/Geyser-Spigot.jar"
GEYSER_BAK = "/opt/minecraft/plugins/Geyser-Spigot.jar.before-splitscreen"
RAILS_SRC = "/tmp/lan-setup/FamilyRails.jar"
RAILS_DST = "/opt/minecraft/plugins/FamilyRails.jar"
DESK_SRC = "/tmp/lan-setup/FamilyDesk.jar"
DESK_DST = "/opt/minecraft/plugins/FamilyDesk.jar"
STATUS_SRC = "/tmp/lan-setup/lan-status.py"
STATUS_DST = "/usr/local/sbin/lan-status.py"


def players_online():
	"""Return how many people the status page says are in the world."""
	with urllib.request.urlopen("http://192.168.0.227:8090/api/status", timeout=5) as response:
		status = json.load(response)
	return status["minecraft"]["players"]["online"]


OLD = "00000000-0000-0000-001f-f973cafa8001"
NEW = "00000000-0000-0000-0009-01fa199d6661"
PLAYERS = "/opt/minecraft/world/players"


def move_guest_data():
	"""Give .UnicornKiddy the inventory that was saved under .unicornkiddy."""
	pairs = (
		("data", OLD + ".dat", NEW + ".dat"),
		("stats", OLD + ".json", NEW + ".json"),
		("advancements", OLD + ".json", NEW + ".json"),
	)
	for folder, source_name, dest_name in pairs:
		source = os.path.join(PLAYERS, folder, source_name)
		dest = os.path.join(PLAYERS, folder, dest_name)
		if not os.path.exists(source):
			print("missing", source)
			continue
		if os.path.exists(dest):
			kept = dest + ".before-name-move"
			if not os.path.exists(kept):
				shutil.copy2(dest, kept)
		shutil.copy2(source, dest)
		shutil.chown(dest, "minecraft", "minecraft")
		aside = source + ".moved-to-unicornkiddy"
		if not os.path.exists(aside):
			os.replace(source, aside)
		print("moved", source_name, "onto", dest_name)
	cache = "/opt/minecraft/usercache.json"
	if os.path.exists(cache):
		with open(cache, encoding="utf-8") as handle:
			entries = json.load(handle)
		kept = [entry for entry in entries if entry.get("name") != ".unicornkiddy"]
		with open(cache, "w", encoding="utf-8") as handle:
			json.dump(kept, handle, indent=2)
			handle.write("\n")
		shutil.chown(cache, "minecraft", "minecraft")
		print("usercache", len(entries), "to", len(kept))


def install(src, dst):
	"""Copy a plugin jar into place and give it to the minecraft user."""
	shutil.copy2(src, dst)
	shutil.chown(dst, "minecraft", "minecraft")
	print("installed", dst, os.path.getsize(dst))


def main():
	"""Stop the world, move the guest, and start it again. The user asked for this restart."""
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
		move_guest_data()
		install(GEYSER_SRC, GEYSER_DST)
		install(RAILS_SRC, RAILS_DST)
		install(DESK_SRC, DESK_DST)
		shutil.copy2(STATUS_SRC, STATUS_DST)
		os.chmod(STATUS_DST, 0o755)
		subprocess.check_call(["systemctl", "restart", "lan-status"])
	finally:
		subprocess.check_call(["systemctl", "start", "minecraft"])
		print("started")


if __name__ == "__main__":
	main()
