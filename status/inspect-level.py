#!/usr/bin/env python3
"""Show how advance_time is stored in each level.dat, skipping backup zips."""

import gzip
from pathlib import Path


def main() -> None:
	"""Print a short slice around each saved advance_time rule."""
	root = Path("/opt/minecraft")
	for path in sorted(root.rglob("level.dat")):
		text = str(path)
		if "ackup" in text:
			continue
		data = gzip.open(path, "rb").read()
		index = data.find(b"advance_time")
		snippet = data[index:index + 40] if index >= 0 else b""
		print(path)
		print(" ", "missing" if index < 0 else snippet)


if __name__ == "__main__":
	main()
