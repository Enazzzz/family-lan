"""Turn the Murcof remasters into overworld music and put them in the client pack."""
import os
import pwd
import shutil
import subprocess
from pathlib import Path

SETUP = Path("/tmp/lan-setup")
MUSIC = Path("/opt/minecraft/family-music")
FFMPEG = next(Path("/opt/minecraft/plugins/peyajCustomDisc/bin").rglob("ffmpeg"))
TRACKS = {
	"camino.mp3": "murcof_camino.ogg",
	"recuerdos.mp3": "murcof_recuerdos.ogg",
	"rostro.mp3": "murcof_rostro.ogg",
	"rios.mp3": "murcof_rios.ogg",
}


def own(path: Path) -> None:
	"""Give a music file to the minecraft user."""
	account = pwd.getpwnam("minecraft")
	os.chown(path, account.pw_uid, account.pw_gid)
	if path.is_dir():
		path.chmod(0o755)
	else:
		path.chmod(0o644)


def main() -> None:
	"""Convert the family remasters to stereo ogg and refresh the join pack."""
	sounds = MUSIC / "assets" / "minecraft" / "sounds" / "music"
	sounds.mkdir(parents=True, exist_ok=True)
	shutil.copy2(SETUP / "family-music-sounds.json", MUSIC / "assets" / "minecraft" / "sounds.json")
	ffmpeg = Path("/tmp/lan-setup/ffmpeg")
	probe = Path("/tmp/lan-setup/ffprobe")
	shutil.copy2(FFMPEG, ffmpeg)
	shutil.copy2(FFMPEG.parent / "ffprobe", probe)
	ffmpeg.chmod(0o755)
	probe.chmod(0o755)
	for source_name, ogg_name in TRACKS.items():
		source = SETUP / source_name
		target = sounds / ogg_name
		# An earlier install already converted this song.
		if not source.exists() and target.exists():
			print("keep", ogg_name)
			continue
		subprocess.run(
			[str(ffmpeg), "-y", "-i", str(source), "-vn", "-ac", "2", "-ar", "44100", "-c:a", "libvorbis", "-q:a", "5", str(target)],
			check=True,
		)
		info = subprocess.run(
			[str(probe), "-v", "error", "-show_entries", "stream=channels,duration", "-of", "default=nw=1", str(target)],
			capture_output=True,
			text=True,
			check=True,
		)
		print(ogg_name, info.stdout.strip())
	for path in [MUSIC, *MUSIC.rglob("*")]:
		own(path)
	script = (SETUP / "disc-sound-fix.py").read_bytes().replace(b"\r\n", b"\n")
	fixer = Path("/usr/local/sbin/disc-sound-fix.py")
	fixer.write_bytes(script)
	fixer.chmod(0o755)
	subprocess.run(["python3", str(fixer)], check=True)
	print("pack", (Path("/opt/minecraft/plugins/peyajCustomDisc/peyajCD-Java.zip")).stat().st_size)


if __name__ == "__main__":
	main()
