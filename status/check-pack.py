#!/usr/bin/env python3
"""Show Geyser mapping messages and the Java pack contents."""

import subprocess
import zipfile
from pathlib import Path

log = subprocess.run(
	["journalctl", "-u", "minecraft", "--since", "01:20:20", "--no-pager"],
	capture_output=True,
	text=True,
	check=False,
).stdout
for line in log.splitlines():
	lower = line.lower()
	if "family" in lower or "mapping" in lower or "pack" in lower and "geyser" in lower:
		print(line)
print("--- zip ---")
with zipfile.ZipFile("/var/lib/family-pack/family-model.zip") as archive:
	for info in archive.infolist():
		print(info.file_size, info.filename)
