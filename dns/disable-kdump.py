#!/usr/bin/env python3
"""Stop reserving 512 MB for kernel crash dumps."""

import subprocess
from pathlib import Path

GRUB_SNIPPET = Path("/etc/default/grub.d/kdump-tools.cfg")
KDUMP = Path("/etc/default/kdump-tools")
GRUB_TEXT = """# Crash dumps are off. On this 8 GB machine the crashkernel setting reserved 512 MB
# that the Minecraft server can use instead.
#GRUB_CMDLINE_LINUX_DEFAULT="$GRUB_CMDLINE_LINUX_DEFAULT crashkernel=2G-4G:320M,4G-32G:512M,32G-64G:1024M,64G-128G:2048M,128G-:4096M"
"""


def main() -> None:
	"""Disable kdump and drop crashkernel from the boot command line."""
	GRUB_SNIPPET.write_text(GRUB_TEXT, encoding="utf-8")
	kdump = KDUMP.read_text(encoding="utf-8")
	if "USE_KDUMP=1" not in kdump:
		raise SystemExit("USE_KDUMP=1 was not found")
	KDUMP.write_text(kdump.replace("USE_KDUMP=1", "USE_KDUMP=0", 1), encoding="utf-8")
	subprocess.run(["systemctl", "disable", "kdump-tools.service"], check=True)
	subprocess.run(["update-grub"], check=True)
	print("kdump disabled")


if __name__ == "__main__":
	main()
