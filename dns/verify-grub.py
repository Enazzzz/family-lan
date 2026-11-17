#!/usr/bin/env python3
"""Count leftover crashkernel arguments in the generated boot menu."""

from pathlib import Path


def main() -> None:
	"""Fail if any boot entry still reserves crashkernel memory."""
	text = Path("/boot/grub/grub.cfg").read_text(encoding="utf-8", errors="replace")
	count = text.count("crashkernel")
	print(f"crashkernel mentions {count}")
	if count:
		raise SystemExit(1)


if __name__ == "__main__":
	main()
