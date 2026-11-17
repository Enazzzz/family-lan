#!/usr/bin/env python3
"""Name the Bedrock server Family World. The changing lines come from Minecraft."""

from pathlib import Path


def main() -> None:
	"""Replace only the server-list name, leaving the rest of Geyser's config alone."""
	path = Path("/opt/minecraft/plugins/Geyser-Spigot/config.yml")
	lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
	for index, line in enumerate(lines):
		if line.strip() != "server-name: Geyser":
			continue
		indent = line[:len(line) - len(line.lstrip(" \t"))]
		newline = "\n" if line.endswith("\n") else ""
		lines[index] = indent + "server-name: Family World" + newline
		path.write_text("".join(lines), encoding="utf-8")
		print("server-name set")
		return
	if any(line.strip() == "server-name: Family World" for line in lines):
		print("server-name already set")
		return
	raise SystemExit("server-name line was not found")


if __name__ == "__main__":
	main()
