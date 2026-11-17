"""Add the two family songs to Bedrock's overworld music without dropping vanilla tracks."""

import json
import pathlib
import shutil
import zipfile

VANILLA = pathlib.Path("/tmp/lan-setup/sound_definitions.json")
SONGS = pathlib.Path("/opt/minecraft/family-music/assets/minecraft/sounds/music")
PACK = pathlib.Path("/tmp/lan-setup/family-music-bedrock")
ARCHIVE = pathlib.Path("/tmp/lan-setup/family-music-bedrock.mcpack")

# Nether, End, menu, and underwater stay on their own music.
SKIP = (
	"nether",
	"end",
	"menu",
	"credits",
	"water",
	"basalt",
	"crimson",
	"soul",
	"warped",
)

TRACKS = (
	{
		"name": "sounds/music/murcof_camino",
		"stream": True,
		"volume": 0.4,
		"weight": 1,
		"allow_concurrent_streaming": False,
	},
	{
		"name": "sounds/music/murcof_recuerdos",
		"stream": True,
		"volume": 0.4,
		"weight": 1,
		"allow_concurrent_streaming": False,
	},
	{
		"name": "sounds/music/murcof_rostro",
		"stream": True,
		"volume": 0.4,
		"weight": 1,
		"allow_concurrent_streaming": False,
	},
	{
		"name": "sounds/music/murcof_rios",
		"stream": True,
		"volume": 0.4,
		"weight": 1,
		"allow_concurrent_streaming": False,
	},
)


def overworld_event(name: str) -> bool:
	"""True when this music event can play while walking the overworld."""
	if not name.startswith("music."):
		return False
	return not any(word in name for word in SKIP)


def with_songs(entry: dict) -> dict:
	"""Copy a vanilla music event and append the two songs once."""
	sounds = list(entry.get("sounds", []))
	present = set()
	for sound in sounds:
		if isinstance(sound, dict):
			present.add(sound.get("name"))
		else:
			present.add(sound)
	for track in TRACKS:
		if track["name"] not in present:
			sounds.append(dict(track))
	updated = dict(entry)
	updated["sounds"] = sounds
	return updated


def build() -> None:
	"""Write the Bedrock pack Geyser serves to the PS5."""
	if PACK.exists():
		shutil.rmtree(PACK)
	sound_dir = PACK / "sounds" / "music"
	sound_dir.mkdir(parents=True)
	for source_name in ("murcof_camino.ogg", "murcof_recuerdos.ogg", "murcof_rostro.ogg", "murcof_rios.ogg"):
		shutil.copyfile(SONGS / source_name, sound_dir / source_name)

	vanilla = json.loads(VANILLA.read_text(encoding="utf-8"))
	chosen = {}
	for name, entry in vanilla["sound_definitions"].items():
		if overworld_event(name) and entry.get("sounds"):
			chosen[name] = with_songs(entry)

	definitions = {
		"format_version": "1.20.20",
		"sound_definitions": chosen,
	}
	(PACK / "sounds" / "sound_definitions.json").write_text(
		json.dumps(definitions, indent=2) + "\n",
		encoding="utf-8",
	)
	manifest = {
		"format_version": 2,
		"header": {
			"name": "Family Music",
			"description": "Adds family songs to overworld music.",
			"uuid": "a6e1c4d2-7b90-4e15-9c3a-2f8d6b1e0a44",
			"version": [1, 0, 1],
			"min_engine_version": [1, 16, 0],
		},
		"modules": [
			{
				"type": "resources",
				"uuid": "b7f2d5e3-8c01-4f26-ad4b-3a9e7c2f1b55",
				"version": [1, 0, 1],
			}
		],
	}
	(PACK / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

	if ARCHIVE.exists():
		ARCHIVE.unlink()
	with zipfile.ZipFile(ARCHIVE, "w", compression=zipfile.ZIP_DEFLATED) as archive:
		for path in PACK.rglob("*"):
			if path.is_file():
				archive.write(path, path.relative_to(PACK).as_posix())
	print("events", len(chosen))
	print("bytes", ARCHIVE.stat().st_size)


if __name__ == "__main__":
	build()
