#!/usr/bin/env python3
"""Confirm the VR plugins stayed up and Geyser accepted the body items."""

import subprocess

log = subprocess.run(
	["journalctl", "-u", "minecraft", "--since", "2026-11-08 03:21:30", "--no-pager"],
	capture_output=True,
	text=True,
	check=False,
).stdout
needles = ("VrBody", "Vivecraft", "custom item", "vr_head", "vr_left", "vr_right", "ERROR", "Exception", "Done (")
for line in log.splitlines():
	if any(needle in line for needle in needles):
		print(line)
