#!/usr/bin/env python3
"""Print the newest agent failure from the Minecraft log."""

import subprocess

log = subprocess.run(
	["journalctl", "-u", "minecraft", "--since", "5 min ago", "--no-pager"],
	capture_output=True,
	text=True,
	check=False,
).stdout
lines = log.splitlines()
for index, line in enumerate(lines):
	if "TimeAgent" in line or "agent" in line.lower() or "Bukkit is not" in line or "Exception" in line:
		print("\n".join(lines[max(0, index - 2):index + 8]))
		print("---")
