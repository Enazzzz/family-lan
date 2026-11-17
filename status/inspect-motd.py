#!/usr/bin/env python3
"""Print the MOTD and Plan storage settings, without dumping the rest of the configs."""

from pathlib import Path


def interesting(path: Path, needles: tuple[str, ...]) -> None:
	"""Print config lines that mention the MOTD or the database."""
	print("---", path)
	if not path.exists():
		print("missing")
		return
	for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
		lower = line.lower()
		if any(needle in lower for needle in needles):
			print(line)


def main() -> None:
	"""Show where the server message and the playtime database live."""
	interesting(
		Path("/opt/minecraft/plugins/Geyser-Spigot/config.yml"),
		("motd", "passthrough", "server-name"),
	)
	interesting(
		Path("/opt/minecraft/server.properties"),
		("motd",),
	)
	plan = Path("/opt/minecraft/plugins/Plan")
	interesting(plan / "config.yml", ("database", "type", "sqlite", "mysql", "file", "path"))
	if plan.exists():
		for path in sorted(plan.rglob("*")):
			if path.suffix.lower() in {".db", ".sqlite", ".mv.db", ".h2.db"} or "database" in path.name.lower():
				print("file", path, path.stat().st_size)


if __name__ == "__main__":
	main()
