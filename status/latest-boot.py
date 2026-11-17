#!/usr/bin/env python3
"""Show the newest boot's pack and custom-item lines."""

import subprocess

log = subprocess.run(
	["journalctl", "-u", "minecraft", "--since", "01:20:20", "--no-pager"],
	capture_output=True,
	text=True,
	check=False,
).stdout
for line in log.splitlines():
	if "java[18439]" in line and any(word in line for word in ("WARN", "ERROR", "custom item", "Done (", "Family coins", "Economy provider", "AuctionHouse enabled")):
		print(line)
