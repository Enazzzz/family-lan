#!/usr/bin/env python3
"""Inspect pause, CPU power, and ports before changing the idle behavior."""

from pathlib import Path


def show(path: Path, limit: int = 40) -> None:
	"""Print a small text file, or say that it is missing."""
	print(f"\n===== {path} =====")
	if not path.exists():
		print("missing")
		return
	lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
	for line in lines[:limit]:
		print(line)
	if len(lines) > limit:
		print(f"... {len(lines) - limit} more lines")


def main() -> None:
	"""Print the settings that decide whether idle power saving is safe."""
	props = Path("/opt/minecraft/server.properties")
	print("===== pause and query =====")
	for line in props.read_text(encoding="utf-8", errors="replace").splitlines():
		if any(key in line for key in ("pause", "query", "white-list", "motd", "server-port", "network-compression")):
			print(line)
	cpu = Path("/sys/devices/system/cpu/cpu0/cpufreq")
	show(cpu / "scaling_governor")
	show(cpu / "scaling_available_governors")
	show(cpu / "energy_performance_preference")
	show(cpu / "energy_performance_available_preferences")
	show(cpu / "scaling_cur_freq")
	show(cpu / "scaling_min_freq")
	show(cpu / "scaling_max_freq")
	show(Path("/sys/devices/system/cpu/intel_pstate/status"))
	show(Path("/sys/devices/system/cpu/intel_pstate/no_turbo"))
	print("\n===== thermal =====")
	for zone in sorted(Path("/sys/class/thermal").glob("thermal_zone*")):
		kind = (zone / "type").read_text(encoding="utf-8", errors="replace").strip()
		temp = (zone / "temp").read_text(encoding="utf-8", errors="replace").strip()
		print(f"{zone.name} {kind} {temp}")


if __name__ == "__main__":
	main()
