#!/usr/bin/env python3
"""Block until the server's LAN address exists."""

import subprocess
import sys
import time


def address_ready() -> bool:
	"""Return True once wlo1 has the pinned LAN address."""
	out = subprocess.check_output(["ip", "-4", "addr", "show", "dev", "wlo1"], text=True)
	return "192.168.0.227" in out


def main() -> None:
	"""Poll until the address exists. The service retries this if Wi-Fi is still associating."""
	for _ in range(80):
		if address_ready():
			return
		time.sleep(1)
	sys.exit(1)


if __name__ == "__main__":
	main()
