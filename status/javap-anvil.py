"""Print the public AnvilInventory methods from the server libraries."""

import subprocess
from pathlib import Path

jars = list(Path("/opt/minecraft/libraries").rglob("paper-api-*.jar"))
print("jars", jars)
if not jars:
	raise SystemExit(1)
subprocess.run(["javap", "-public", "-cp", str(jars[0]), "org.bukkit.inventory.AnvilInventory"], check=True)
