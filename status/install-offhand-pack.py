"""Zip the offhand HUD pack into Geyser's packs folder. Does not recopy player data."""
import shutil
import zipfile
from pathlib import Path


SRC = Path("/tmp/lan-setup/offhand-hud")
DST = Path("/opt/minecraft/plugins/Geyser-Spigot/packs/family-offhand.mcpack")


def main() -> None:
	"""Write family-offhand.mcpack from the staged folder."""
	if DST.exists():
		DST.unlink()
	with zipfile.ZipFile(DST, "w", zipfile.ZIP_DEFLATED) as archive:
		for path in SRC.rglob("*"):
			if path.is_file():
				archive.write(path, path.relative_to(SRC).as_posix())
	shutil.chown(DST, "minecraft", "minecraft")
	print("packed", DST, DST.stat().st_size)


if __name__ == "__main__":
	main()
