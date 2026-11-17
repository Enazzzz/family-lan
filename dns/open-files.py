#!/usr/bin/env python3
"""Show Minecraft files the server process currently has open."""

from pathlib import Path


def main() -> None:
	"""Print open region and BlueMap files for the Java server."""
	pids = Path("/proc").glob("[0-9]*/cmdline")
	java_pid = None
	for cmdline in pids:
		try:
			text = cmdline.read_bytes().replace(b"\x00", b" ").decode("utf-8", "replace")
		except OSError:
			continue
		if "paper.jar" in text:
			java_pid = cmdline.parent.name
			break
	if java_pid is None:
		raise SystemExit("paper process not found")
	print(f"pid {java_pid}")
	fd_dir = Path("/proc") / java_pid / "fd"
	shown = 0
	for fd in fd_dir.iterdir():
		try:
			target = str(fd.readlink())
		except OSError:
			continue
		if "region" in target or "bluemap" in target or target.endswith(".mca"):
			print(target)
			shown += 1
	print(f"matches {shown}")


if __name__ == "__main__":
	main()
