#!/usr/bin/env python3
"""Show socket rows for the Minecraft ports."""

from pathlib import Path


def main() -> None:
	"""Print any socket row whose local port looks like 25565 or 19132."""
	for name in ("tcp", "tcp6", "udp", "udp6"):
		print(f"===== {name} =====")
		text = Path(f"/proc/net/{name}").read_text(encoding="utf-8", errors="replace")
		for line in text.splitlines():
			if ":63DD" in line.upper() or ":4ABC" in line.upper() or ":19132" in line:
				print(line)


if __name__ == "__main__":
	main()
