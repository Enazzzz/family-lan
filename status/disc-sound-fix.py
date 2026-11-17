#!/usr/bin/env python3
"""Keep custom discs as ordinary mono sounds after the plugin rebuilds a pack."""
import json
import os
import pwd
import shutil
import zipfile
from pathlib import Path

ROOT = Path("/opt/minecraft/plugins/peyajCustomDisc")
SOUNDS = ROOT / "pack" / "assets" / "peyajcustomdisc" / "sounds.json"
ZIP = ROOT / "peyajCD-Java.zip"
MUSIC = Path("/opt/minecraft/family-music")


def own(path: Path) -> None:
	"""Give a rewritten pack file back to the minecraft user."""
	account = pwd.getpwnam("minecraft")
	os.chown(path, account.pw_uid, account.pw_gid)


def overlay_music() -> bool:
	"""Copy the extra overworld tracks into the pack the client already accepts."""
	if not MUSIC.exists():
		return False
	changed = False
	destination_root = ROOT / "pack"
	for source in MUSIC.rglob("*"):
		if not source.is_file():
			continue
		destination = destination_root / source.relative_to(MUSIC)
		destination.parent.mkdir(parents=True, exist_ok=True)
		data = source.read_bytes()
		if destination.exists() and destination.read_bytes() == data:
			continue
		destination.write_bytes(data)
		own(destination)
		changed = True
	return changed


def rebuild_pack() -> None:
	"""Write the zip the disc plugin sends on join."""
	temporary = ZIP.with_suffix(".zip.new")
	pack = ROOT / "pack"
	with zipfile.ZipFile(temporary, "w", compression=zipfile.ZIP_DEFLATED) as archive:
		for path in sorted(pack.rglob("*")):
			if path.is_file():
				archive.write(path, path.relative_to(pack).as_posix())
	temporary.replace(ZIP)
	own(ZIP)


def main() -> None:
	"""Keep disc sounds ordinary, keep the added music, and refresh the pack."""
	changed = False
	wrong = ROOT / "pack" / "minecraft"
	if wrong.exists():
		shutil.rmtree(wrong)
		changed = True
	changed = overlay_music() or changed
	if not SOUNDS.exists():
		if changed:
			rebuild_pack()
		return
	data = json.loads(SOUNDS.read_text(encoding="utf-8"))
	for key in list(data):
		if key.endswith("_stereo"):
			del data[key]
			changed = True
			continue
		for sound in data[key].get("sounds", []):
			if not isinstance(sound, dict):
				continue
			if sound.get("stream") is not False:
				sound["stream"] = False
				changed = True
			if "attenuation_distance" in sound:
				del sound["attenuation_distance"]
				changed = True
	if changed:
		SOUNDS.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
		own(SOUNDS)
		rebuild_pack()


if __name__ == "__main__":
	main()
