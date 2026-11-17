#!/usr/bin/env python3
"""Build the Java and Bedrock packs for one obvious custom cube."""

import json
import shutil
import struct
import zipfile
import zlib
from pathlib import Path

OUT = Path("/tmp/lan-setup/packs")
JAVA = OUT / "java"
BEDROCK = OUT / "bedrock"


def chunk(tag: bytes, data: bytes) -> bytes:
	"""One PNG chunk with its checksum."""
	return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)


def png() -> bytes:
	"""A 16x16 magenta square with a yellow stripe, so it cannot be mistaken for flint."""
	rows = []
	for y in range(16):
		row = bytearray([0])
		for x in range(16):
			if 6 <= y <= 9:
				row.extend((255, 214, 0, 255))
			else:
				row.extend((214, 40, 214, 255))
		rows.append(bytes(row))
	raw = b"".join(rows)
	header = struct.pack(">IIBBBBB", 16, 16, 8, 6, 0, 0, 0)
	return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")


def write(path: Path, text: str) -> None:
	"""Write a text file and create its parent folder."""
	path.parent.mkdir(parents=True, exist_ok=True)
	path.write_text(text, encoding="utf-8")


def java_pack() -> None:
	"""A Java pack whose item model is a full-block cube."""
	texture = png()
	(JAVA / "assets" / "lan" / "textures" / "item").mkdir(parents=True, exist_ok=True)
	(JAVA / "assets" / "lan" / "textures" / "item" / "family_cube.png").write_bytes(texture)
	write(JAVA / "pack.mcmeta", json.dumps({
		"pack": {
			"description": "Family model test",
			"min_format": [97, 1],
			"max_format": [97, 1],
		}
	}, indent=2))
	write(JAVA / "assets" / "lan" / "items" / "family_cube.json", json.dumps({
		"model": {"type": "model", "model": "lan:item/family_cube"}
	}, indent=2))
	write(JAVA / "assets" / "lan" / "models" / "item" / "family_cube.json", json.dumps({
		"textures": {"all": "lan:item/family_cube"},
		"elements": [{
			"from": [0, 0, 0],
			"to": [16, 16, 16],
			"faces": {
				side: {"uv": [0, 0, 16, 16], "texture": "#all"}
				for side in ("down", "up", "north", "south", "west", "east")
			},
		}],
		"display": {
			"thirdperson_righthand": {"rotation": [0, 90, 0], "translation": [0, 3, 1], "scale": [0.45, 0.45, 0.45]},
			"firstperson_righthand": {"rotation": [0, 90, 0], "translation": [2, 3, 0], "scale": [0.5, 0.5, 0.5]},
			"gui": {"rotation": [30, 225, 0], "scale": [0.7, 0.7, 0.7]},
			"ground": {"scale": [0.4, 0.4, 0.4]},
			"fixed": {"scale": [0.6, 0.6, 0.6]},
		},
	}, indent=2))


def bedrock_pack() -> None:
	"""A Bedrock pack with a flat icon and a 3D cube for the held item."""
	texture = png()
	(BEDROCK / "textures" / "items").mkdir(parents=True, exist_ok=True)
	(BEDROCK / "textures" / "items" / "family_cube.png").write_bytes(texture)
	write(BEDROCK / "manifest.json", json.dumps({
		"format_version": 2,
		"header": {
			"name": "Family Cube",
			"description": "Shows a magenta cube instead of flint.",
			"uuid": "6f0c1a0e-7b2d-4f1a-9c33-2a6e5b8d4c11",
			"version": [1, 0, 0],
			"min_engine_version": [1, 21, 50],
		},
		"modules": [{
			"type": "resources",
			"uuid": "9c4e2b7a-1d55-4e88-a0f6-7b3c2d9e6a44",
			"version": [1, 0, 0],
		}],
	}, indent=2))
	write(BEDROCK / "textures" / "item_texture.json", json.dumps({
		"resource_pack_name": "family_cube",
		"texture_name": "atlas.items",
		"texture_data": {
			"geyser_mc:family_cube": {"textures": "textures/items/family_cube"}
		},
	}, indent=2))
	write(BEDROCK / "models" / "entity" / "family_cube.geo.json", json.dumps({
		"format_version": "1.16.0",
		"minecraft:geometry": [{
			"description": {
				"identifier": "geometry.family_cube",
				"texture_width": 16,
				"texture_height": 16,
				"visible_bounds_width": 3,
				"visible_bounds_height": 3,
				"visible_bounds_offset": [0, 0.5, 0],
			},
			"bones": [{
				"name": "cube",
				"pivot": [0, 8, 0],
				"cubes": [{
					"origin": [-8, 0, -8],
					"size": [16, 16, 16],
					"uv": [0, 0],
				}],
			}],
		}],
	}, indent=2))
	write(BEDROCK / "attachables" / "family_cube.json", json.dumps({
		"format_version": "1.10.0",
		"minecraft:attachable": {
			"description": {
				"identifier": "geyser_mc:family_cube",
				"materials": {"default": "entity_alphatest", "enchanted": "entity_alphatest"},
				"textures": {"default": "textures/items/family_cube", "enchanted": "textures/items/family_cube"},
				"geometry": {"default": "geometry.family_cube"},
				"render_controllers": ["controller.render.item_default"],
			}
		},
	}, indent=2))


def zip_tree(folder: Path, destination: Path) -> None:
	"""Zip a pack with paths relative to the pack root."""
	with zipfile.ZipFile(destination, "w", compression=zipfile.ZIP_DEFLATED) as archive:
		for path in sorted(folder.rglob("*")):
			if path.is_file():
				archive.write(path, path.relative_to(folder).as_posix())


def main() -> None:
	"""Write both packs."""
	if OUT.exists():
		shutil.rmtree(OUT)
	java_pack()
	bedrock_pack()
	zip_tree(JAVA, OUT / "family-model.zip")
	zip_tree(BEDROCK, OUT / "family-cube-bedrock.zip")
	print(OUT / "family-model.zip")
	print(OUT / "family-cube-bedrock.zip")


if __name__ == "__main__":
	main()
