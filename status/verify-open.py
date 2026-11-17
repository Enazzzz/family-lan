#!/usr/bin/env python3
"""Confirm joins are open and the replay plugin stayed enabled."""

import json
import subprocess
import urllib.request

with urllib.request.urlopen("http://192.168.0.227:8090/api/status", timeout=5) as response:
	data = json.load(response)
print("online", data["minecraft"]["players"]["online"], "idle", data["minecraft"].get("idle"))
properties = open("/opt/minecraft/server.properties", encoding="utf-8").read().splitlines()
print(next(line for line in properties if line.startswith("white-list=")))
log = subprocess.run(
	["journalctl", "-u", "minecraft", "--since", "2026-11-08 02:42:40", "--no-pager"],
	capture_output=True,
	text=True,
	check=False,
).stdout
for needle in ("permissions.yml", "FieldAccessException", "Finished (60ms)", "Task continuing", "Task running"):
	print(needle, sum(needle in line for line in log.splitlines()))
print(subprocess.run(["systemctl", "is-active", "minecraft", "minecraft-power"], capture_output=True, text=True).stdout)
