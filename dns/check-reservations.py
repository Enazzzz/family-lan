#!/usr/bin/env python3
"""Show kernel reservations that could be reduced without touching the firmware."""

from pathlib import Path


def main() -> None:
	"""Print the boot command line and the memory counters that hide RAM."""
	print("CMDLINE")
	print(Path("/proc/cmdline").read_text(encoding="utf-8", errors="replace"))
	print("MEMINFO")
	wanted = (
		"MemTotal",
		"MemFree",
		"MemAvailable",
		"HugePages_Total",
		"Hugetlb",
		"PageTables",
		"KernelStack",
		"SUnreclaim",
		"SReclaimable",
		"CommitLimit",
		"Committed_AS",
	)
	for line in Path("/proc/meminfo").read_text(encoding="utf-8", errors="replace").splitlines():
		if line.split(":", 1)[0] in wanted:
			print(line)


if __name__ == "__main__":
	main()
