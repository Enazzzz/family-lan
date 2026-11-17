#!/usr/bin/env python3
"""Find how much RAM the firmware kept, and whether the graphics chip took it."""

import subprocess


def main() -> None:
	"""Print graphics and stolen-memory lines from this boot."""
	log = subprocess.check_output(["journalctl", "-k", "-b", "--no-pager"], text=True, errors="replace")
	needles = ("stolen", "i915", "xe ", "framebuffer", "GTT", "DSM", "vga", "drm", "Memory:")
	for line in log.splitlines():
		lower = line.lower()
		if any(needle.lower() in lower for needle in needles):
			print(line)


if __name__ == "__main__":
	main()
