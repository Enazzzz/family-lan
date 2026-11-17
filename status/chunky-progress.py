#!/usr/bin/env python3
"""Show the latest Chunky progress lines and how much memory is free."""

import subprocess

log = subprocess.run(
	["journalctl", "-u", "minecraft", "--since", "2 min ago", "--no-pager"],
	capture_output=True,
	text=True,
	check=False,
).stdout
chunky = [line for line in log.splitlines() if "[Chunky]" in line]
print("\n".join(chunky[-12:]))
print(subprocess.run(["free", "-h"], capture_output=True, text=True).stdout)
