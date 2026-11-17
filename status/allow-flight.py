"""Turn off the flight kick and restart so it applies."""
import subprocess
import time
import urllib.request
from pathlib import Path

PROPS = Path("/opt/minecraft/server.properties")
LOG = Path("/opt/minecraft/logs/latest.log")


def say(text: str) -> None:
	"""Tell anyone online that the server is about to restart."""
	request = urllib.request.Request(
		"http://127.0.0.1:8094/chat",
		data=text.encode("utf-8"),
		method="POST",
	)
	try:
		with urllib.request.urlopen(request, timeout=3) as response:
			print("chat", response.status)
	except Exception as error:
		print("chat skipped", type(error).__name__)


def main() -> None:
	"""Set allow-flight and bring the server back up."""
	original = PROPS.read_text(encoding="utf-8")
	if "allow-flight=false" not in original:
		raise SystemExit("allow-flight=false was not in server.properties")
	updated = original.replace("allow-flight=false", "allow-flight=true", 1)
	PROPS.write_text(updated, encoding="utf-8")
	print("allow-flight=true")
	say("Restarting for a few seconds. Bedrock was getting kicked for flying, and that check is going off.")
	# Leave the notice on screen long enough to read before anyone is kicked.
	time.sleep(10)
	before = LOG.stat().st_size
	subprocess.run(["systemctl", "restart", "minecraft"], check=True)
	deadline = time.time() + 90
	while time.time() < deadline:
		time.sleep(2)
		active = subprocess.run(
			["systemctl", "is-active", "minecraft"],
			capture_output=True,
			text=True,
		).stdout.strip()
		if active != "active" or not LOG.is_file() or LOG.stat().st_size <= before:
			continue
		tail = LOG.read_text(encoding="utf-8", errors="replace")[-8000:]
		if "Done (" in tail:
			print("back", active)
			for line in tail.splitlines():
				if "Done (" in line or "Flying is not enabled" in line:
					print(line)
			return
	raise SystemExit("minecraft did not finish starting")


if __name__ == "__main__":
	try:
		main()
	finally:
		active = subprocess.run(
			["systemctl", "is-active", "minecraft"],
			capture_output=True,
			text=True,
		).stdout.strip()
		print("final", active)
		if active != "active":
			subprocess.run(["systemctl", "start", "minecraft"], check=False)
			print("started after failure")
