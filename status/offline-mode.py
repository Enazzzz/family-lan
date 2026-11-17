"""Turn off Mojang session checks and keep 3n4z on the same character."""

import hashlib
import json
import os
import pwd
import shutil
import uuid
from pathlib import Path

ROOT = Path("/opt/minecraft")
NAME = "3n4z"
ONLINE = "7d9c95a3-d743-4af5-a8d4-a70707efdc5b"
PLAYERS = ROOT / "world" / "players"


def offline_uuid(name: str) -> str:
	"""Return the UUID Minecraft uses when it does not ask Mojang."""
	digest = bytearray(hashlib.md5(f"OfflinePlayer:{name}".encode("utf-8")).digest())
	digest[6] = (digest[6] & 0x0F) | 0x30
	digest[8] = (digest[8] & 0x3F) | 0x80
	return str(uuid.UUID(bytes=bytes(digest)))


def copy_player(source_name: str, dest_name: str) -> None:
	"""Copy one player file when the offline copy is not already there."""
	source = PLAYERS / source_name
	dest = PLAYERS / dest_name
	if not source.is_file():
		print("missing", source)
		return
	if dest.is_file():
		print("kept existing", dest)
		return
	shutil.copy2(source, dest)
	owner = pwd.getpwnam("minecraft")
	os.chown(dest, owner.pw_uid, owner.pw_gid)
	print("copied", dest.name)


def disable_online_mode() -> None:
	"""Set online-mode to false in server.properties."""
	path = ROOT / "server.properties"
	lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
	out = []
	for line in lines:
		if line.startswith("online-mode="):
			out.append("online-mode=false\n")
		else:
			out.append(line)
	path.write_text("".join(out), encoding="utf-8")


def main() -> None:
	"""Copy the character, then stop requiring a live Mojang session."""
	offline = offline_uuid(NAME)
	print("offline", offline)
	copy_player(f"data/{ONLINE}.dat", f"data/{offline}.dat")
	copy_player(f"data/{ONLINE}.dat_old", f"data/{offline}.dat_old")
	copy_player(f"stats/{ONLINE}.json", f"stats/{offline}.json")
	copy_player(f"advancements/{ONLINE}.json", f"advancements/{offline}.json")
	cache_path = ROOT / "usercache.json"
	cache = json.loads(cache_path.read_text(encoding="utf-8"))
	for entry in cache:
		if entry.get("name") == NAME:
			entry["uuid"] = offline
	cache_path.write_text(json.dumps(cache, indent=2) + "\n", encoding="utf-8")
	disable_online_mode()
	print("online-mode false")


if __name__ == "__main__":
	main()
