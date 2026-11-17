#!/usr/bin/env python3
"""Confirm the world went back to rest and the newest backup contains the world."""

import zipfile
from pathlib import Path


def main() -> None:
	"""Print the idle rules, CPU profile, warnings, and whether the newest zip has level.dat."""
	state = Path("/opt/minecraft/plugins/IdleGuard/state.txt").read_text(encoding="utf-8")
	print(state)
	print("governor", Path("/sys/devices/system/cpu/cpu0/cpufreq/scaling_governor").read_text(encoding="utf-8").strip())
	print("turbo_disabled", Path("/sys/devices/system/cpu/intel_pstate/no_turbo").read_text(encoding="utf-8").strip())
	print("mode", Path("/run/minecraft-power/mode.txt").read_text(encoding="utf-8").strip())
	log = Path("/opt/minecraft/logs/latest.log").read_text(encoding="utf-8", errors="replace").splitlines()
	warnings = [line for line in log if "IdleGuard" in line and ("WARN" in line or "Could not" in line)]
	print("warnings", len(warnings))
	for line in warnings:
		print(line)
	backups = sorted(Path("/opt/minecraft/plugins/Backuper/Backups").glob("*.zip"), key=lambda path: path.stat().st_mtime)
	newest = backups[-1]
	with zipfile.ZipFile(newest) as archive:
		names = archive.namelist()
	print("backup", newest.name, "entries", len(names), "level", any(name.endswith("level.dat") for name in names))


if __name__ == "__main__":
	main()
