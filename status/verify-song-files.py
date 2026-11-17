"""Confirm both packs contain Rostro and Rios."""
import zipfile

java = zipfile.ZipFile("/opt/minecraft/plugins/peyajCustomDisc/peyajCD-Java.zip")
java_names = [name for name in java.namelist() if "murcof_" in name]
print("java", java_names)
bedrock = zipfile.ZipFile("/opt/minecraft/plugins/Geyser-Spigot/packs/family-music-bedrock.mcpack")
print("bedrock", [name for name in bedrock.namelist() if name.endswith(".ogg")])
