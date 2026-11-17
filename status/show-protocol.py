#!/usr/bin/env python3
"""Print the ProtocolLib paper plugin header."""

import zipfile
from pathlib import Path

with zipfile.ZipFile("/tmp/lan-setup/ProtocolLib.jar") as archive:
	text = archive.read("paper-plugin.yml").decode("utf-8", errors="replace")
print("\n".join(text.splitlines()[:40]))
