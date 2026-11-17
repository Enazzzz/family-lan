"""Show whether the rest backup actually started."""
import subprocess
from pathlib import Path

log = subprocess.check_output(
	["journalctl", "-u", "minecraft", "--since", "2026-11-08 17:07:02", "--no-pager"],
	text=True,
)
for line in log.splitlines():
	if any(word in line for word in ("FamilyBackup", "incomplete", "Backup task", "Started", "local")):
		print(line)
folder = Path("/opt/minecraft/plugins/Backuper/Backups")
zips = sorted(folder.glob("*.zip"))
print("count", len(zips))
print("newest", zips[-1].name if zips else "none")
log = subprocess.check_output(
	["journalctl", "-u", "minecraft", "--since", "2026-11-08 17:06:00", "--no-pager"],
	text=True,
)
for line in log.splitlines():
	if any(word in line for word in ("FamilyBackup", "incomplete", "Backup task", "ERROR", "Exception")):
		print(line)
folder = Path("/opt/minecraft/plugins/Backuper/Backups")
zips = sorted(folder.glob("*.zip"))
print("count", len(zips))
print("newest", zips[-1].name if zips else "none")
