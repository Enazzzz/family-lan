#!/usr/bin/env python3
"""Restore a Backuper zip without touching world-throwaway.

Default is a drill: unpack into /opt/minecraft/world-restore-drill while
the live world keeps running. Live restore is a separate flag and will
stop Minecraft.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
import zipfile
from pathlib import Path


MINECRAFT = Path("/opt/minecraft")
WORLD = MINECRAFT / "world"
THROWAWAY = MINECRAFT / "world-throwaway"
DRILL = MINECRAFT / "world-restore-drill"
BACKUPS = MINECRAFT / "plugins" / "Backuper" / "Backups"
STATUS_URL = "http://192.168.0.227:8090/api/status"
DESK_CHAT = "http://127.0.0.1:8094/chat"
LOG = MINECRAFT / "logs" / "latest.log"


def backups() -> list[Path]:
	"""Newest zip first."""
	if not BACKUPS.exists():
		return []
	files = [path for path in BACKUPS.glob("*.zip") if path.is_file()]
	files.sort(key=lambda path: path.stat().st_mtime, reverse=True)
	return files


def pick_zip(name: str | None) -> Path:
	"""Newest zip, or the named file in the Backups folder."""
	files = backups()
	if not files:
		raise SystemExit("no backup zips in " + str(BACKUPS))
	if not name:
		return files[0]
	path = BACKUPS / name
	if not path.is_file():
		raise SystemExit("no zip named " + name)
	return path


def list_zips() -> None:
	"""Print zip names, ages, and sizes."""
	now = time.time()
	files = backups()
	print("count", len(files))
	for path in files:
		age = int(now - path.stat().st_mtime)
		print(f"{path.name}\t{path.stat().st_size}\t{age}s")


def online_names() -> list[str]:
	"""Names currently in the world."""
	try:
		with urllib.request.urlopen(STATUS_URL, timeout=5) as response:
			data = json.load(response)
		return data["minecraft"]["players"]["names"]
	except Exception:
		return []


def notice(body: bytes) -> None:
	"""House chat if the desk is up."""
	request = urllib.request.Request(DESK_CHAT, data=body, method="POST")
	try:
		with urllib.request.urlopen(request, timeout=5) as response:
			response.read()
	except Exception:
		pass


def safe_members(archive: zipfile.ZipFile) -> list[zipfile.ZipInfo]:
	"""World folder entries only. Reject zip-slip paths."""
	kept: list[zipfile.ZipInfo] = []
	for info in archive.infolist():
		name = info.filename.replace("\\", "/")
		if name.endswith("/"):
			continue
		if not name.startswith("world/"):
			continue
		rel = name[len("world/") :]
		if not rel or rel.startswith("/") or ".." in Path(rel).parts:
			raise SystemExit("refusing zip path " + info.filename)
		info.filename = "world/" + rel
		kept.append(info)
	if not any(info.filename == "world/level.dat" for info in kept):
		raise SystemExit("zip has no world/level.dat")
	return kept


def unpack(archive_path: Path, dest: Path) -> int:
	"""Extract world/ into dest. dest is the world folder, not its parent."""
	if dest.resolve() == THROWAWAY.resolve():
		raise SystemExit("refusing to write world-throwaway")
	if dest.resolve() == WORLD.resolve() and dest.exists():
		raise SystemExit("refusing to unpack onto a live world folder; move it first")
	if dest.exists():
		shutil.rmtree(dest)
	dest.mkdir(parents=True)
	count = 0
	with zipfile.ZipFile(archive_path) as archive:
		for info in safe_members(archive):
			rel = info.filename[len("world/") :]
			target = dest / rel
			target.parent.mkdir(parents=True, exist_ok=True)
			with archive.open(info) as src, open(target, "wb") as out:
				shutil.copyfileobj(src, out)
			count += 1
	level = dest / "level.dat"
	if not level.is_file() or level.stat().st_size < 16:
		raise SystemExit("restore missing level.dat")
	shutil.chown(dest, "minecraft", "minecraft")
	for path in dest.rglob("*"):
		try:
			shutil.chown(path, "minecraft", "minecraft")
		except OSError:
			pass
	return count


def systemctl(*args: str) -> str:
	"""Run systemctl and return stdout."""
	return subprocess.check_output(["systemctl", *args], text=True, stderr=subprocess.STDOUT).strip()


def wait_ready(timeout: int = 100) -> bool:
	"""True when the latest log shows Done."""
	deadline = time.time() + timeout
	while time.time() < deadline:
		time.sleep(2)
		if systemctl("is-active", "minecraft") != "active":
			continue
		if not LOG.exists():
			continue
		if "Done (" in LOG.read_text(encoding="utf-8", errors="replace")[-8000:]:
			return True
	return False


def drill(zip_path: Path) -> None:
	"""Unpack into world-restore-drill. Live world and throwaway stay put."""
	print("zip", zip_path.name, zip_path.stat().st_size)
	print("dest", DRILL)
	count = unpack(zip_path, DRILL)
	size = sum(p.stat().st_size for p in DRILL.rglob("*") if p.is_file())
	print("files", count, "bytes", size)
	print("level.dat", (DRILL / "level.dat").stat().st_size)
	print("drill_ok")


def live(zip_path: Path) -> None:
	"""Stop Minecraft, move world aside, unpack, start again."""
	if os.environ.get("FAMILY_RESTORE_LIVE") != "YES":
		raise SystemExit("set FAMILY_RESTORE_LIVE=YES to restore onto the live world")
	names = online_names()
	print("online", names)
	if names:
		notice(b"Restarting in 10 seconds to restore a backup.")
		time.sleep(10)
	print("zip", zip_path.name)
	subprocess.check_call(["systemctl", "stop", "minecraft"])
	for _ in range(40):
		if systemctl("is-active", "minecraft") != "active":
			break
		time.sleep(1)
	else:
		subprocess.check_call(["systemctl", "start", "minecraft"])
		raise SystemExit("minecraft did not stop")
	stamp = time.strftime("world-before-restore-%Y%m%d-%H%M%S")
	aside = MINECRAFT / stamp
	if WORLD.exists():
		WORLD.rename(aside)
		print("moved live world to", aside.name)
	try:
		count = unpack(zip_path, WORLD)
		print("files", count)
	except Exception:
		if WORLD.exists():
			shutil.rmtree(WORLD)
		if aside.exists():
			aside.rename(WORLD)
			print("restored previous world after unpack failure")
		subprocess.check_call(["systemctl", "start", "minecraft"])
		raise
	subprocess.check_call(["systemctl", "start", "minecraft"])
	print("minecraft_ready", wait_ready())
	print("throwaway_untouched", THROWAWAY.exists())
	print("previous_world", aside if aside.exists() else "none")


def main() -> None:
	"""CLI for list / drill / live."""
	parser = argparse.ArgumentParser(description="Restore a Family LAN Backuper zip.")
	parser.add_argument("action", choices=("list", "drill", "live"))
	parser.add_argument("--zip", dest="zip_name", default=None, help="Zip file name in the Backups folder")
	args = parser.parse_args()
	if args.action == "list":
		list_zips()
		return
	zip_path = pick_zip(args.zip_name)
	if args.action == "drill":
		drill(zip_path)
		return
	if args.action == "live":
		live(zip_path)
		return
	raise SystemExit("unknown action")


if __name__ == "__main__":
	main()
