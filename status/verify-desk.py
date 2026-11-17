"""Confirm the desk is up and that a harmless command comes back."""

import json
import subprocess
import urllib.request

DESK = "http://127.0.0.1:8094"
SITE = "http://127.0.0.1:8090"


def fetch(url: str, body: bytes | None = None) -> tuple[int, str]:
	"""Return the status code and text from one local request."""
	request = urllib.request.Request(url, data=body, method="POST" if body is not None else "GET")
	try:
		with urllib.request.urlopen(request, timeout=15) as response:
			return response.status, response.read().decode("utf-8", "replace")
	except urllib.error.HTTPError as error:
		return error.code, error.read().decode("utf-8", "replace")


def main() -> None:
	"""Print the plugin log line and the results of heat, chat, and list."""
	import urllib.error
	log = subprocess.run(
		["journalctl", "-u", "minecraft", "-n", "80", "--no-pager", "-o", "cat"],
		capture_output=True,
		text=True,
	)
	for line in log.stdout.splitlines():
		if "FamilyDesk" in line or "Done (" in line or "desk" in line.lower():
			print("LOG", line)
	print("SITE", fetch(SITE + "/api/status")[0])
	print("HEATPAGE", fetch(SITE + "/heat")[0])
	print("DESKPAGE", fetch(SITE + "/desk")[0])
	code, body = fetch(DESK + "/heat")
	print("PLUGINHEAT", code, body[:300])
	code, body = fetch(DESK + "/command", b"list")
	print("LIST", code, body)
	code, body = fetch(DESK + "/chat", b"the walking map is on the status page")
	print("CHAT", code, body)


if __name__ == "__main__":
	main()
