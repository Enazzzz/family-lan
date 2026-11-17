"""Show the anvil cost check inside AnvilMenu."""

import subprocess

cmd = [
    "javap", "-c", "-p",
    "-cp", "/opt/minecraft/versions/26.3/paper-26.3.jar",
    "net.minecraft.world.inventory.AnvilMenu",
]
out = subprocess.run(cmd, capture_output=True, text=True, check=False)
text = out.stdout
Path = __import__("pathlib").Path
Path("/tmp/lan-setup/AnvilMenu.javap").write_text(text, encoding="utf-8")
needles = ("maximumRepairCost", "cost", "Too", "40", "instabuild", "updateFromLegacy", "PrepareAnvil")
for i, line in enumerate(text.splitlines()):
    if any(n in line for n in needles):
        start = max(0, i - 2)
        end = min(len(text.splitlines()), i + 3)
print("lines", len(text.splitlines()))
lines = text.splitlines()
for i, line in enumerate(lines):
    if "maximumRepairCost" in line or "PrepareAnvil" in line or "updateFromLegacy" in line or "bypassEnchant" in line:
        print("\n".join(lines[max(0, i - 4): i + 8]))
        print("---")
