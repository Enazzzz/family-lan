#!/usr/bin/env python3
"""Print recent Minecraft log lines that name the worlds."""

import subprocess

log = subprocess.run(
	["journalctl", "-u", "minecraft", "--no-pager", "-n", "800"],
	capture_output=True,
	text=True,
).stdout
needles = (
	"world_nether",
	"world_the_nether",
	"world_the_end",
	"Preparing start",
	"Done (",
)
for line in log.splitlines():
	if any(needle in line for needle in needles):
		print(line)
