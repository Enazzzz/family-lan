#!/usr/bin/env python3
"""Show the tail of the backup log."""

from pathlib import Path


def main() -> None:
	"""Print the last backup log lines."""
	path = Path("/opt/minecraft/plugins/Backuper/logs/local.log")
	if not path.exists():
		print("missing")
		return
	lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
	for line in lines[-20:]:
		print(line)


if __name__ == "__main__":
	main()
