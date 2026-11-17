"""Find how the installed Geyser build talks about experience orbs."""

import zipfile

JAR = "/opt/minecraft/plugins/Geyser-Spigot.jar"

with zipfile.ZipFile(JAR) as archive:
	names = [name for name in archive.namelist() if "xp" in name.lower() or "experience" in name.lower() or "ExpOrb" in name or "exp_orb" in name.lower()]
	for name in names:
		print(name)
