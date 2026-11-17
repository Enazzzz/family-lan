#!/usr/bin/env python3
"""List the top entries in the downloaded ProtocolLib jar."""

import zipfile
from pathlib import Path

path = Path("/tmp/lan-setup/ProtocolLib.jar")
print("size", path.stat().st_size)
with zipfile.ZipFile(path) as archive:
	for name in archive.namelist():
		if name.count("/") < 2 and (name.endswith(".yml") or name.endswith(".yaml") or "/" not in name):
			print(name)
