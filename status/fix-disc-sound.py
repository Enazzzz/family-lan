"""Make custom discs ordinary mono sounds instead of streams."""
import os
import pwd
import shutil
import zipfile
from pathlib import Path

ROOT = Path("/opt/minecraft/plugins/peyajCustomDisc")
SOUNDS = ROOT / "pack" / "assets" / "peyajcustomdisc" / "sounds.json"
ZIP = ROOT / "peyajCD-Java.zip"
JAR = Path("/opt/minecraft/plugins/peyajCustomDisc.jar")
CLASS = "com/peyaj/jukeboxweb/pack/PackGenerator.class"
# ldc_w of the "stream" constant, then iconst_1.
STREAM_TRUE = bytes.fromhex("13016504")
STREAM_FALSE = bytes.fromhex("13016503")


def own(path: Path) -> None:
	"""Give a server file back to the minecraft user."""
	account = pwd.getpwnam("minecraft")
	os.chown(path, account.pw_uid, account.pw_gid)


def patch_sounds() -> None:
	"""Turn streaming off. The jukebox sound is already a one-channel file."""
	text = SOUNDS.read_text(encoding="utf-8")
	if '"stream" : true' not in text:
		raise SystemExit("sounds.json has no streamed disc")
	SOUNDS.write_text(text.replace('"stream" : true', '"stream" : false'), encoding="utf-8")
	own(SOUNDS)


def rebuild_zip() -> None:
	"""Replace the pack clients download, keeping the same layout."""
	with zipfile.ZipFile(ZIP) as archive:
		names = archive.namelist()
	print("zip entries", len(names))
	temporary = ZIP.with_suffix(".zip.new")
	pack = ROOT / "pack"
	with zipfile.ZipFile(temporary, "w", compression=zipfile.ZIP_DEFLATED) as archive:
		for path in sorted(pack.rglob("*")):
			if path.is_file():
				archive.write(path, path.relative_to(pack).as_posix())
	temporary.replace(ZIP)
	own(ZIP)
	with zipfile.ZipFile(ZIP) as archive:
		print(archive.read("assets/peyajcustomdisc/sounds.json").decode("utf-8"))


def patch_jar() -> None:
	"""Make later pack rebuilds write stream false too."""
	temporary = JAR.with_suffix(".jar.new")
	changed = 0
	with zipfile.ZipFile(JAR) as source, zipfile.ZipFile(temporary, "w") as target:
		for info in source.infolist():
			data = source.read(info.filename)
			if info.filename == CLASS:
				changed = data.count(STREAM_TRUE)
				if changed != 4:
					raise SystemExit(f"expected 4 stream flags, found {changed}")
				data = data.replace(STREAM_TRUE, STREAM_FALSE)
			target.writestr(info, data)
	temporary.replace(JAR)
	own(JAR)
	print("patched stream flags", changed)


def main() -> None:
	"""Apply the sound change to the current pack and to future ones."""
	patch_sounds()
	rebuild_zip()
	patch_jar()


if __name__ == "__main__":
	main()
