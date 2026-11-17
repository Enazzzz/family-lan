#!/usr/bin/env python3
"""Locate Intel graphics stolen memory and other reserved RAM."""

from pathlib import Path


def main() -> None:
	"""Print stolen-memory files and the reserved ranges in the memory map."""
	dri = Path("/sys/kernel/debug/dri")
	if dri.exists():
		for path in sorted(dri.rglob("*stolen*")):
			print(f"FILE {path}")
			try:
				print(path.read_text(encoding="utf-8", errors="replace")[:2000])
			except OSError as error:
				print(error)
	else:
		print("no debugfs dri")
	iomem = Path("/proc/iomem").read_text(encoding="utf-8", errors="replace")
	for line in iomem.splitlines():
		lower = line.lower()
		if "stolen" in lower or "system ram" in lower or "graphics" in lower or "video" in lower:
			print(line)


if __name__ == "__main__":
	main()
