"""Give the game the CPU while people are on, and keep that behavior."""

import os
import pathlib
import subprocess

PID = "135521"
CONF = pathlib.Path("/opt/minecraft/plugins/BlueMap/plugin.conf")

def thread_name(tid: str) -> str:
	"""Read a thread's name. A vanished thread is ignored."""
	path = pathlib.Path("/proc") / PID / "task" / tid / "comm"
	try:
		return path.read_text().strip()
	except OSError:
		return ""

def lower_map_threads() -> None:
	"""Drop every BlueMap thread to the lowest scheduling priority."""
	task_dir = pathlib.Path("/proc") / PID / "task"
	for tid_path in task_dir.iterdir():
		name = thread_name(tid_path.name)
		if not name.startswith("BlueMap"):
			continue
		subprocess.run(["renice", "-n", "19", "-p", tid_path.name], check=False)
		print("reniced", tid_path.name, name)

def pause_when_someone_is_on() -> None:
	"""Stop map renders while any player is online, after the next reload."""
	text = CONF.read_text()
	old = "player-render-limit: -1"
	new = "player-render-limit: 1"
	if old not in text:
		print("limit already set")
		return
	CONF.write_text(text.replace(old, new, 1))
	print("player-render-limit set to 1")

if __name__ == "__main__":
	lower_map_threads()
	pause_when_someone_is_on()
