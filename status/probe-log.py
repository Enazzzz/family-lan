#!/usr/bin/env python3
"""Show who joined during the Bedrock probe and which tests they ran."""

import subprocess

def main() -> None:
	"""Print probe clicks and the Bedrock device lines from this boot."""
	log = subprocess.run(
		["journalctl", "-u", "minecraft", "--since", "40 min ago", "--no-pager"],
		capture_output=True,
		text=True,
		check=False,
	)
	needles = ("BedrockProbe", "Floodgate", "logged in", "UUID of player", "device", "DeviceOs", "PS5", "Win10", "Android", "joined")
	for line in log.stdout.splitlines():
		if any(needle.lower() in line.lower() for needle in needles):
			print(line)


if __name__ == "__main__":
	main()
