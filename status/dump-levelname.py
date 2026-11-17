"""Print the world LevelName and the bedrock-lan unit."""
import gzip
import struct
from pathlib import Path


def main() -> None:
	"""Read LevelName from level.dat."""
	data = gzip.open("/opt/minecraft/world/level.dat", "rb").read()
	key = b"LevelName"
	i = data.find(key)
	print("idx", i)
	if i >= 0:
		strlen = struct.unpack(">H", data[i + len(key):i + len(key) + 2])[0]
		name = data[i + len(key) + 2:i + len(key) + 2 + strlen]
		print("LevelName", name.decode("utf-8", errors="replace"))
	print("--- bedrock-lan ---")
	print(Path("/etc/systemd/system/bedrock-lan.service").read_text(encoding="utf-8", errors="replace")[:2000])
	print("--- minecraft-power ---")
	print(Path("/etc/systemd/system/minecraft-power.service").read_text(encoding="utf-8", errors="replace")[:1500])


if __name__ == "__main__":
	main()
