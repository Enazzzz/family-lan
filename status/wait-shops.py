#!/usr/bin/env python3
"""Wait for the prompt restart and print the lines that matter."""

import subprocess
import time


def main() -> None:
	"""Poll the Minecraft log until this boot says Done."""
	deadline = time.time() + 90
	log = ""
	while time.time() < deadline:
		log = subprocess.run(
			["journalctl", "-u", "minecraft", "--since", "2 min ago", "--no-pager"],
			capture_output=True,
			text=True,
			check=False,
		).stdout
		if "Done (" in log and "Family coins are ready" in log:
			break
		time.sleep(2)
	else:
		raise SystemExit("not done")
	for line in log.splitlines():
		if any(word in line for word in (
			"Family coins",
			"Economy provider",
			"AuctionHouse enabled",
			"Enabling ChestShop",
			"Registered 2 custom",
			"custom item",
			"resource pack",
			"Failed to parse",
			"ERROR",
			"Exception",
		)):
			if "geolocation" in line or "Unsafe" in line:
				continue
			print(line)


if __name__ == "__main__":
	main()
