"""Print the live gamerules that control mob drops and experience."""

import gzip
import pathlib

path = pathlib.Path("/opt/minecraft/world/level.dat")
raw = path.read_bytes()
if raw[:2] == b"\x1f\x8b":
	raw = gzip.decompress(raw)

keys = (
	b"doMobLoot",
	b"doEntityDrops",
	b"keepInventory",
	b"doTileDrops",
	b"doLimitedCrafting",
	b"doMobSpawning",
	b"doImmediateRespawn",
)
for key in keys:
	index = raw.find(key)
	if index < 0:
		print(key.decode(), "MISSING")
		continue
	print(key.decode(), raw[index:index + len(key) + 16])
