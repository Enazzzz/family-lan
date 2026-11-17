"""Disassemble the Paper anvil cost check."""

import subprocess

JAR = "/opt/minecraft/versions/26.3/paper-26.3.jar:/opt/minecraft/libraries/io/papermc/paper/paper-api/26.3.build.244-stable/paper-api-26.3.build.244-stable.jar"
classes = [
    "org.bukkit.craftbukkit.inventory.view.CraftAnvilView",
    "org.bukkit.craftbukkit.inventory.CraftInventoryAnvil",
    "org.bukkit.event.inventory.PrepareAnvilEvent",
]
for name in classes:
    print("====", name)
    subprocess.run(["javap", "-public", "-cp", JAR, name], check=False)
