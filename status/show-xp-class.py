"""Print the Geyser experience-orb class strings and the spawn translator name."""

import zipfile

JAR = "/opt/minecraft/plugins/Geyser-Spigot.jar"

with zipfile.ZipFile(JAR) as archive:
	names = archive.namelist()
	for name in names:
		lower = name.lower()
		if "exporb" in lower or "experienceorb" in lower or "spawnexp" in lower:
			print("FILE", name)
	data = archive.read("org/geysermc/geyser/entity/type/ExpOrbEntity.class")
	text = "".join(chr(byte) if 32 <= byte < 127 else "\n" for byte in data)
	words = [line.strip() for line in text.splitlines() if len(line.strip()) > 3]
	for word in words:
		print(word)
