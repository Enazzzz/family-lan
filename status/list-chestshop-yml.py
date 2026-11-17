#!/usr/bin/env python3
"""List config files inside the ChestShop jar."""

import zipfile
from pathlib import Path

with zipfile.ZipFile("/tmp/lan-setup/jars/ChestShop.jar") as jar:
	for name in jar.namelist():
		if name.endswith((".yml", ".yaml")):
			print(name)
