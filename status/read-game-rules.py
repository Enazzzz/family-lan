"""Print every stored game rule in the three dimensions."""

import gzip
import pathlib

ROOT = pathlib.Path("/opt/minecraft/world/dimensions/minecraft")
WORLDS = ("overworld", "the_nether", "the_end")


def load(path: pathlib.Path) -> bytes:
	"""Read a data file, decompressing it when it is gzip."""
	raw = path.read_bytes()
	if raw[:2] == b"\x1f\x8b":
		return gzip.decompress(raw)
	return raw


def read_name(raw: bytes, index: int) -> tuple[str, int]:
	"""Read a big-endian NBT name."""
	length = int.from_bytes(raw[index:index + 2], "big")
	index += 2
	name = raw[index:index + length].decode("utf-8")
	return name, index + length


def parse(raw: bytes, index: int, tag_type: int) -> tuple[object, int]:
	"""Read one NBT payload and return the new index."""
	if tag_type == 0:
		return None, index
	if tag_type == 1:
		return raw[index], index + 1
	if tag_type == 2:
		return int.from_bytes(raw[index:index + 2], "big", signed=True), index + 2
	if tag_type == 3:
		return int.from_bytes(raw[index:index + 4], "big", signed=True), index + 4
	if tag_type == 4:
		return int.from_bytes(raw[index:index + 8], "big", signed=True), index + 8
	if tag_type in (5, 6):
		size = 4 if tag_type == 5 else 8
		return raw[index:index + size].hex(), index + size
	if tag_type == 7:
		length = int.from_bytes(raw[index:index + 4], "big")
		index += 4
		return raw[index:index + length].hex(), index + length
	if tag_type == 8:
		text, index = read_name(raw, index)
		return text, index
	if tag_type == 9:
		item_type = raw[index]
		length = int.from_bytes(raw[index + 1:index + 5], "big")
		index += 5
		items = []
		for _ in range(length):
			item, index = parse(raw, index, item_type)
			items.append(item)
		return items, index
	if tag_type == 10:
		values = {}
		while raw[index] != 0:
			child_type = raw[index]
			name, index = read_name(raw, index + 1)
			child, index = parse(raw, index, child_type)
			values[name] = child
		return values, index + 1
	if tag_type == 11:
		length = int.from_bytes(raw[index:index + 4], "big")
		index += 4
		return "ints", index + length * 4
	if tag_type == 12:
		length = int.from_bytes(raw[index:index + 4], "big")
		index += 4
		return "longs", index + length * 8
	raise ValueError(f"unknown tag {tag_type} at {index}")


for world in WORLDS:
	path = ROOT / world / "data" / "minecraft" / "game_rules.dat"
	print("---", world, path.exists(), "---")
	if not path.exists():
		continue
	raw = load(path)
	root_type = raw[0]
	root_name, index = read_name(raw, 1)
	tree, _ = parse(raw, index, root_type)
	data = tree.get("data", tree) if isinstance(tree, dict) else tree
	wanted = ("minecraft:mob_drops", "minecraft:entity_drops", "minecraft:block_drops", "minecraft:keep_inventory", "minecraft:mob_griefing")
	for name in wanted:
		print(name, data.get(name, "missing") if isinstance(data, dict) else data)
