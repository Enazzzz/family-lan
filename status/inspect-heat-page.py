"""Confirm the live heat page includes the nether map folder."""
import urllib.request

with urllib.request.urlopen("http://192.168.0.227:8090/heat", timeout=5) as response:
	text = response.read().decode("utf-8", "replace")
print("mapIds", "mapIds" in text)
print("folder", "world_the_nether" in text)
