#!/usr/bin/env python3
"""Read the five resting rules out of each dimension's saved game_rules.dat."""

import gzip
import struct
from pathlib import Path

WANTED = (
	"minecraft:advance_time",
	"minecraft:advance_weather",
	"minecraft:spawn_mobs",
	"minecraft:random_tick_speed",
	"minecraft:fire_spread_radius_around_player",
)


class Reader:
	"""Cursor over one uncompressed NBT blob."""

	def __init__(self, data: bytes) -> None:
		self.data = data
		self.index = 0

	def unsigned(self) -> int:
		"""Read one byte."""
		value = self.data[self.index]
		self.index += 1
		return value

	def short(self) -> int:
		"""Read a big-endian short."""
		value = struct.unpack(">h", self.data[self.index:self.index + 2])[0]
		self.index += 2
		return value

	def integer(self) -> int:
		"""Read a big-endian int."""
		value = struct.unpack(">i", self.data[self.index:self.index + 4])[0]
		self.index += 4
		return value

	def long(self) -> int:
		"""Read a big-endian long."""
		value = struct.unpack(">q", self.data[self.index:self.index + 8])[0]
		self.index += 8
		return value

	def text(self) -> str:
		"""Read a big-endian length-prefixed string."""
		length = struct.unpack(">H", self.data[self.index:self.index + 2])[0]
		self.index += 2
		value = self.data[self.index:self.index + length].decode()
		self.index += length
		return value


def payload(reader: Reader, kind: int):
	"""Read one NBT payload. Lists and compounds are walked so the cursor stays aligned."""
	if kind == 1:
		return reader.unsigned()
	if kind == 2:
		return reader.short()
	if kind == 3:
		return reader.integer()
	if kind == 4:
		return reader.long()
	if kind == 5:
		reader.index += 4
		return None
	if kind == 6:
		reader.index += 8
		return None
	if kind == 7:
		count = reader.integer()
		reader.index += count
		return None
	if kind == 8:
		return reader.text()
	if kind == 9:
		subtype = reader.unsigned()
		count = reader.integer()
		return [payload(reader, subtype) for _ in range(count)]
	if kind == 10:
		return compound(reader)
	if kind == 11:
		count = reader.integer()
		return [reader.integer() for _ in range(count)]
	if kind == 12:
		count = reader.integer()
		return [reader.long() for _ in range(count)]
	raise SystemExit(f"unknown nbt type {kind}")


def compound(reader: Reader) -> dict:
	"""Read an NBT compound until its end tag."""
	values = {}
	while True:
		kind = reader.unsigned()
		if kind == 0:
			return values
		name = reader.text()
		values[name] = payload(reader, kind)


def main() -> None:
	"""Print the resting rules stored for the overworld, nether, and end."""
	root = Path("/opt/minecraft/world/dimensions/minecraft")
	for path in sorted(root.glob("*/data/minecraft/game_rules.dat")):
		data = gzip.decompress(path.read_bytes())
		reader = Reader(data)
		kind = reader.unsigned()
		if kind != 10:
			raise SystemExit(f"{path} is not a compound")
		reader.text()
		tree = compound(reader)
		rules = tree.get("data") or {}
		print(path.parent.parent.parent.name)
		for key in WANTED:
			print(f"  {key}={rules.get(key)!r}")


if __name__ == "__main__":
	main()
