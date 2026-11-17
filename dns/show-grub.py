#!/usr/bin/env python3
"""Show the grub and kdump files that reserve the crashkernel RAM."""

from pathlib import Path


def dump(path: Path) -> None:
	"""Print one config file if it exists."""
	print(f"\n===== {path} =====")
	if not path.exists():
		print("missing")
		return
	print(path.read_text(encoding="utf-8", errors="replace"))


def main() -> None:
	"""Print the boot configs before any change."""
	dump(Path("/etc/default/grub"))
	grub_d = Path("/etc/default/grub.d")
	if grub_d.exists():
		for path in sorted(grub_d.iterdir()):
			dump(path)
	dump(Path("/etc/default/kdump-tools"))


if __name__ == "__main__":
	main()
