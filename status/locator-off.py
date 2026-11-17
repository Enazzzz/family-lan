#!/usr/bin/env python3
"""Turn the vanilla locator bar off in every dimension, then start Minecraft again.

The server must be stopped first so a later save cannot write the old value back.
"""

import gzip
import os
import pwd
import shutil
import struct
import subprocess
import time
from pathlib import Path

NAME = b"minecraft:locator_bar"
ROOT = Path("/opt/minecraft/world/dimensions/minecraft")


def files() -> list[Path]:
	"""The saved rule file for the overworld, nether, and end."""
	found = sorted(ROOT.glob("*/data/minecraft/game_rules.dat"))
	if len(found) != 3:
		raise SystemExit(f"expected 3 rule files, found {len(found)}")
	return found


def turn_off(data: bytearray) -> bytearray:
	"""Set locator_bar to false. Leave every other rule byte alone."""
	index = data.find(NAME)
	if index < 0:
		raise SystemExit("locator_bar is not in this file")
	type_at = index - 3
	length = struct.unpack(">H", data[index - 2:index])[0]
	value_at = index + len(NAME)
	if data[type_at] != 1 or length != len(NAME):
		raise SystemExit("locator_bar is not stored as a single byte")
	if data[value_at] not in (0, 1):
		raise SystemExit(f"unexpected locator_bar value {data[value_at]}")
	data[value_at] = 0
	return data


def main() -> None:
	"""Stop, patch the three saved worlds, and start again."""
	state = Path("/opt/minecraft/plugins/IdleGuard/state.txt").read_text(encoding="utf-8")
	for line in state.splitlines():
		if line.startswith("players=") and line.split("=", 1)[1].strip() != "0":
			raise SystemExit("someone is online")
	subprocess.run(["systemctl", "stop", "minecraft"], check=True)
	owner = pwd.getpwnam("minecraft")
	for path in files():
		raw = bytearray(gzip.decompress(path.read_bytes()))
		updated = gzip.compress(bytes(turn_off(raw)))
		backup = path.with_suffix(".dat.bak")
		shutil.copy2(path, backup)
		path.write_bytes(updated)
		path.chmod(0o644)
		os.chown(path, owner.pw_uid, owner.pw_gid)
		os.chown(backup, owner.pw_uid, owner.pw_gid)
		print("off", path.parent.parent.parent.name)
	subprocess.run(["systemctl", "start", "minecraft"], check=True)
	deadline = time.time() + 90
	while time.time() < deadline:
		log = subprocess.run(
			["journalctl", "-u", "minecraft", "--since", "2 min ago", "--no-pager"],
			capture_output=True,
			text=True,
			check=False,
		)
		if "Done (" in log.stdout:
			print("started")
			return
		time.sleep(2)
	raise SystemExit("minecraft did not finish starting")


if __name__ == "__main__":
	main()
