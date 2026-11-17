"""Tell the Bedrock player, wait, then reload Geyser so the new songs load."""
import json
import time
import urllib.request


def post(path: str, text: str) -> str:
	"""Send a desk chat line or console command."""
	request = urllib.request.Request(
		"http://127.0.0.1:8094" + path,
		data=text.encode("utf-8"),
		method="POST",
	)
	with urllib.request.urlopen(request, timeout=8) as response:
		return response.read().decode("utf-8", "replace")


def online() -> list[str]:
	"""Names currently on the server."""
	with urllib.request.urlopen("http://192.168.0.227:8090/api/status", timeout=5) as response:
		data = json.load(response)
	return data["minecraft"]["players"]["names"]


def main() -> None:
	"""Give the disconnect notice ten seconds, then load the new pack."""
	names = online()
	print("online", names)
	if names:
		print(post(
			"/chat",
			"Rostro and Rios are in the world music. You will be disconnected in 10 seconds so the PlayStation can load them. Fully quit Minecraft after that, then open it again.",
		))
		time.sleep(10)
	print(post("/command", "geyser reload"))
	time.sleep(3)
	print("after", online())


if __name__ == "__main__":
	main()
