"""Find how this Paper build still enforces the anvil cost cap."""

import subprocess
import zipfile
from pathlib import Path

roots = list(Path("/opt/minecraft").glob("*.jar"))
libs = list(Path("/opt/minecraft/libraries").rglob("paper-*.jar"))
print("roots", [str(p) for p in roots])
needles = ("maximumRepairCost", "setMaximumRepairCost", "Too Expensive", "too_expensive")
for jar in roots + libs:
    if jar.stat().st_size > 80_000_000:
        continue
    try:
        with zipfile.ZipFile(jar) as zf:
            names = [n for n in zf.namelist() if n.endswith(".class") and "nvil" in n]
    except zipfile.BadZipFile:
        continue
    if not names:
        continue
    print("jar", jar, "anvil classes", len(names))
    for name in names:
        if "Anvil" in name or "anvil" in name:
            print(" ", name)
