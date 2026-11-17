#!/usr/bin/env python3
"""Make every backup cycle write a zip, and limit Plan to the home network."""

from pathlib import Path

BACKUP = Path("/opt/minecraft/plugins/Backuper/config.yml")
PLAN = Path("/opt/minecraft/plugins/Plan/config.yml")


def main() -> None:
	"""Update the two configs the server has already loaded once."""
	backup = BACKUP.read_text(encoding="utf-8")
	backup = backup.replace("skipDuplicateBackup: true", "skipDuplicateBackup: false", 1)
	BACKUP.write_text(backup, encoding="utf-8")

	plan = PLAN.read_text(encoding="utf-8")
	old = "IP_whitelist:\n            Enabled: false"
	new = "IP_whitelist:\n            Enabled: true"
	if old not in plan:
		raise SystemExit("plan whitelist block was not found")
	plan = plan.replace(old, new, 1)
	if '- "127.0.0.1"' not in plan:
		plan = plan.replace('- "192.168.0.0/16"', '- "192.168.0.0/16"\n              - "127.0.0.1"', 1)
	PLAN.write_text(plan, encoding="utf-8")
	print("configs updated")


if __name__ == "__main__":
	main()
