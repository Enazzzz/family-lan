"""Install the Bedrock music pack where Geyser will serve it."""

import json
import pathlib
import shutil
import zipfile

ARCHIVE = pathlib.Path("/tmp/lan-setup/family-music-bedrock.mcpack")
TARGET = pathlib.Path("/opt/minecraft/plugins/Geyser-Spigot/packs/family-music-bedrock.mcpack")


def verify() -> None:
	"""Fail if a biome list lost its vanilla tracks or the two songs."""
	with zipfile.ZipFile(ARCHIVE) as archive:
		data = json.loads(archive.read("sounds/sound_definitions.json"))
	forest = data["sound_definitions"]["music.overworld.forest"]["sounds"]
	names = [sound["name"] for sound in forest]
	if "sounds/music/game/calm2" not in names:
		raise SystemExit("forest list lost a vanilla track")
	for song in ("murcof_camino", "murcof_recuerdos", "murcof_rostro", "murcof_rios"):
		if "sounds/music/" + song not in names:
			raise SystemExit("forest list is missing " + song)
	print("forest tracks", len(names))


def install() -> None:
	"""Copy the pack into Geyser's pack folder."""
	shutil.copyfile(ARCHIVE, TARGET)
	print("installed", TARGET, TARGET.stat().st_size)


if __name__ == "__main__":
	verify()
	install()
