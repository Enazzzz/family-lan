"""Print the Bedrock disc pack manifest and whether it already defines music."""

import zipfile

PACK = "/opt/minecraft/plugins/Geyser-Spigot/packs/peyajCD-Bedrock.mcpack"

with zipfile.ZipFile(PACK) as archive:
	names = archive.namelist()
	print("count", len(names))
	for name in names:
		if name.endswith((".json", ".mcpack")) or "sound" in name.lower() or "manifest" in name.lower():
			print(name)
	manifest = next(name for name in names if name.endswith("manifest.json"))
	print("---MANIFEST---")
	print(archive.read(manifest).decode("utf-8")[:2000])
