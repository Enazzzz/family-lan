#!/usr/bin/env python3
"""Show the power profile a few seconds after a wake."""

from pathlib import Path


def main() -> None:
	"""Print the published mode and the live CPU knobs."""
	print(Path("/run/minecraft-power/mode.txt").read_text(encoding="utf-8"))
	print("governor", Path("/sys/devices/system/cpu/cpu0/cpufreq/scaling_governor").read_text(encoding="utf-8").strip())
	print("turbo_disabled", Path("/sys/devices/system/cpu/intel_pstate/no_turbo").read_text(encoding="utf-8").strip())
	print("epp", Path("/sys/devices/system/cpu/cpu0/cpufreq/energy_performance_preference").read_text(encoding="utf-8").strip())


if __name__ == "__main__":
	main()
