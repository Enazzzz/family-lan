#!/usr/bin/env python3
"""Show where the Minecraft world stores its chunks."""

from pathlib import Path

ROOT = Path("/opt/minecraft")


def main() -> None:
	"""Print the server root and any chunk files."""
	for path in sorted(ROOT.iterdir()):
		kind = "dir" if path.is_dir() else "file"
		print(f"{kind}\t{path.name}")
	print("---level---")
	for path in ROOT.rglob("level.dat"):
		print(path)
	print("---mca---")
	count = 0
	for path in ROOT.rglob("*.mca"):
		print(path)
		count += 1
		if count >= 30:
			print("...")
			break
	print(f"shown {count}")


if __name__ == "__main__":
	main()
