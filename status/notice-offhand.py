"""Warn anyone online, then the installer restarts the world."""
import json
import time
import urllib.request


def online() -> list[str]:
	"""Names currently on the server."""
	with urllib.request.urlopen("http://192.168.0.227:8090/api/status", timeout=5) as response:
		data = json.load(response)
	return data["minecraft"]["players"]["names"]


def main() -> None:
	"""Give the disconnect notice ten seconds when someone is playing."""
	names = online()
	print("online", names)
	if not names:
		return
	request = urllib.request.Request(
		"http://127.0.0.1:8094/chat",
		data=b"Restarting in 10 seconds. Offhand slot is back, with the Java slot frame.",
		method="POST",
	)
	with urllib.request.urlopen(request, timeout=5) as response:
		print(response.read().decode())
	time.sleep(10)


if __name__ == "__main__":
	main()
