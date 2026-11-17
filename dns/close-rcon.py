#!/usr/bin/env python3
"""Close the temporary admin console and stop browsers from caching blank tiles all day."""

from pathlib import Path

PROPS = Path("/opt/minecraft/server.properties")
WEB = Path("/opt/minecraft/plugins/BlueMap/webserver.conf")


def main() -> None:
	"""Turn RCON back off and shorten the map's cache time."""
	lines = []
	for line in PROPS.read_text(encoding="utf-8").splitlines():
		if line.startswith("enable-rcon="):
			lines.append("enable-rcon=false")
		elif line.startswith("rcon.password="):
			lines.append("rcon.password=")
		else:
			lines.append(line)
	PROPS.write_text("\n".join(lines) + "\n", encoding="utf-8")
	text = WEB.read_text(encoding="utf-8")
	text = text.replace(
		'"Cache-Control": "public, max-age=86400, stale-if-error=604800"',
		'"Cache-Control": "public, max-age=60"',
	)
	WEB.write_text(text, encoding="utf-8")
	password = Path("/tmp/rcon-password")
	if password.exists():
		password.unlink()
	print("rcon closed")


if __name__ == "__main__":
	main()
