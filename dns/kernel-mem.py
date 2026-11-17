#!/usr/bin/env python3
"""Show why an 8 GB stick does not all appear as usable RAM."""

import subprocess


def main() -> None:
	"""Print the kernel memory summary from this boot."""
	log = subprocess.check_output(["journalctl", "-k", "-b", "--no-pager"], text=True, errors="replace")
	for line in log.splitlines():
		if "Memory:" in line or "BIOS-e820" in line or "reserved" in line.lower() and "memory" in line.lower():
			print(line)


if __name__ == "__main__":
	main()
