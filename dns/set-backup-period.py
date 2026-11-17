#!/usr/bin/env python3
"""Set the backup interval. Pass minutes as the only argument."""

import sys
from pathlib import Path

PATH = Path("/opt/minecraft/plugins/Backuper/config.yml")


def main() -> None:
	"""Replace the schedule and, when asked, forget the last backup time."""
	minutes = sys.argv[1]
	text = PATH.read_text(encoding="utf-8")
	# The period line is indented. Replace whatever number is there.
	lines = []
	for line in text.splitlines():
		if line.strip().startswith("autoBackupPeriod:"):
			indent = line.split("autoBackupPeriod:")[0]
			lines.append(f"{indent}autoBackupPeriod: {minutes}")
		elif minutes == "1" and line.strip().startswith("lastBackup:"):
			lines.append("lastBackup: 0")
		else:
			lines.append(line)
	PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
	print(f"period {minutes}")


if __name__ == "__main__":
	main()
