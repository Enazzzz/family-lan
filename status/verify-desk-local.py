"""Ask the desk for the player list and send one chat line."""

import urllib.error
import urllib.request

DESK = "http://127.0.0.1:8094"


def fetch(url: str, body: bytes | None = None) -> tuple[int, str]:
	"""Return the status code and text from one local request."""
	request = urllib.request.Request(url, data=body, method="POST" if body is not None else "GET")
	try:
		with urllib.request.urlopen(request, timeout=15) as response:
			return response.status, response.read().decode("utf-8", "replace")
	except urllib.error.HTTPError as error:
		return error.code, error.read().decode("utf-8", "replace")


def main() -> None:
	"""Print heat, list, and a chat reply."""
	print("HEAT", fetch(DESK + "/heat"))
	print("LIST", fetch(DESK + "/command", b"list"))
	print("CHAT", fetch(DESK + "/chat", "the walking map is on the status page".encode("utf-8")))


if __name__ == "__main__":
	main()
