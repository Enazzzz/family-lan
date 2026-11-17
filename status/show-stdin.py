#!/usr/bin/env python3
"""See whether the running server still has a console we can type into."""

import subprocess
from pathlib import Path

pid = subprocess.run(
	["systemctl", "show", "minecraft", "-p", "MainPID", "--value"],
	capture_output=True,
	text=True,
	check=True,
).stdout.strip()
print("pid", pid)
fd0 = Path(f"/proc/{pid}/fd/0")
print("stdin", fd0.resolve())
props = Path("/opt/minecraft/server.properties").read_text(encoding="utf-8")
for line in props.splitlines():
	if line.startswith(("enable-rcon", "rcon.port", "broadcast-rcon")):
		print(line)
print("--- minecraft screen ---")
print(subprocess.run(["runuser", "-u", "minecraft", "--", "screen", "-ls"], capture_output=True, text=True).stdout)
print(subprocess.run(["runuser", "-u", "minecraft", "--", "tmux", "ls"], capture_output=True, text=True).stdout)
