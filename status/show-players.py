#!/usr/bin/env python3
"""Print the player count from the local status page."""

import json
import urllib.request


def main() -> None:
	"""Show who the status page currently lists."""
	with urllib.request.urlopen("http://127.0.0.1:8090/api/status", timeout=5) as response:
		data = json.load(response)
	print(data["minecraft"]["players"])


if __name__ == "__main__":
	main()
