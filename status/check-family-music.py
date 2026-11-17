"""Confirm the music files are inside the pack clients download."""
import zipfile
from pathlib import Path

archive = zipfile.ZipFile("/opt/minecraft/plugins/peyajCustomDisc/peyajCD-Java.zip")
for name in archive.namelist():
	if "murcof" in name or name.endswith("minecraft/sounds.json"):
		print(name, archive.getinfo(name).file_size)
print(archive.read("assets/minecraft/sounds.json").decode())
