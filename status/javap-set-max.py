"""Show CraftAnvilView.setMaximumRepairCost bytecode."""

import subprocess

out = subprocess.run(
    ["javap", "-c", "-p", "-cp", "/opt/minecraft/versions/26.3/paper-26.3.jar", "org.bukkit.craftbukkit.inventory.view.CraftAnvilView"],
    capture_output=True,
    text=True,
    check=False,
)
lines = out.stdout.splitlines()
for i, line in enumerate(lines):
    if "setMaximumRepairCost" in line or "maximumRepairCost" in line:
        print("\n".join(lines[i:i + 25]))
        print("---")
