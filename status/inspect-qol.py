#!/usr/bin/env python3
"""Show vanilla rules and Geyser options that affect coordinates and finding each other."""

from pathlib import Path


def lines_matching(path: Path, needles: tuple[str, ...]) -> None:
	"""Print config lines that mention a vanilla convenience setting."""
	print("---", path)
	if not path.exists():
		print("missing")
		return
	for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
		lower = line.lower()
		if any(needle in lower for needle in needles):
			print(line)


def main() -> None:
	"""Look for coordinates, the locator bar, and phantom spawning."""
	lines_matching(
		Path("/opt/minecraft/plugins/Geyser-Spigot/config.yml"),
		("coordinate", "locator", "emote", "offhand", "show-coords"),
	)


if __name__ == "__main__":
	main()
