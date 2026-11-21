#!/usr/bin/env python3
"""Apply Ubuntu security updates, then restart Minecraft when the JVM or world needs it.

Runs from a systemd timer. Waits until the world is empty, or warns House and
waits ten seconds if someone is still on after a long wait.
"""
import json
import subprocess
import time
import urllib.request
from pathlib import Path


JAVA_PACKAGES = (
	"openjdk-25-jre-headless",
	"openjdk-25-jdk-headless",
)
STATUS_URL = "http://192.168.0.227:8090/api/status"
DESK_CHAT = "http://127.0.0.1:8094/chat"
LOG = Path("/opt/minecraft/logs/latest.log")
EMPTY_WAIT_SECONDS = 6 * 60 * 60


def run(cmd: list[str], timeout: int = 600) -> str:
	"""Run a command and return stdout text."""
	try:
		return subprocess.check_output(cmd, text=True, stderr=subprocess.STDOUT, timeout=timeout)
	except subprocess.CalledProcessError as err:
		return err.output or str(err)


def java_version() -> str:
	"""Current `java -version` first line."""
	try:
		proc = subprocess.run(["java", "-version"], capture_output=True, text=True, timeout=20)
		text = (proc.stderr or proc.stdout).splitlines()
		return text[0] if text else ""
	except Exception:
		return ""


def online_names() -> list[str]:
	"""Names currently in the world."""
	try:
		with urllib.request.urlopen(STATUS_URL, timeout=5) as response:
			data = json.load(response)
		return data["minecraft"]["players"]["names"]
	except Exception:
		return []


def notice(body: bytes) -> None:
	"""Send a House chat line if the desk is up."""
	request = urllib.request.Request(DESK_CHAT, data=body, method="POST")
	try:
		with urllib.request.urlopen(request, timeout=5) as response:
			response.read()
	except Exception:
		pass


def wait_until_empty() -> None:
	"""Prefer an empty world. After EMPTY_WAIT_SECONDS, warn and continue."""
	deadline = time.time() + EMPTY_WAIT_SECONDS
	while time.time() < deadline:
		names = online_names()
		if not names:
			return
		time.sleep(60)
	names = online_names()
	if names:
		notice(b"Restarting in 10 seconds for a security update.")
		time.sleep(10)


def minecraft_ready(timeout: int = 100) -> bool:
	"""True when the latest log shows Done after a restart."""
	deadline = time.time() + timeout
	while time.time() < deadline:
		time.sleep(2)
		if run(["systemctl", "is-active", "minecraft"]).strip() != "active":
			continue
		if not LOG.exists():
			continue
		if "Done (" in LOG.read_text(encoding="utf-8", errors="replace")[-8000:]:
			return True
	return False


def main() -> None:
	"""Upgrade OpenJDK and security packages, then bounce Minecraft if needed."""
	before = java_version()
	print("java_before", before)
	print(run(["apt-get", "update"], timeout=180)[-1500:])
	print(run(["apt-get", "install", "-y", "--only-upgrade", *JAVA_PACKAGES], timeout=600)[-2000:])
	print(run(["unattended-upgrade", "-v"], timeout=600)[-2500:])
	after = java_version()
	print("java_after", after)

	need_restart = before != after
	# Weekly bounce even without a Java bump, so needrestart leftovers get picked up.
	weekday = time.gmtime().tm_wday
	hour = time.gmtime().tm_hour
	if weekday == 0 and 11 <= hour <= 13:
		need_restart = True
		print("weekly_restart")

	if not need_restart:
		print("no minecraft restart")
		return

	wait_until_empty()
	print(run(["systemctl", "restart", "minecraft"], timeout=30))
	print("minecraft_ready", minecraft_ready())
	time.sleep(3)
	run(["systemctl", "reset-failed", "bedrock-lan"])
	print(run(["systemctl", "restart", "bedrock-lan"], timeout=30))
	print("bedrock-lan", run(["systemctl", "is-active", "bedrock-lan"]).strip())


if __name__ == "__main__":
	main()
