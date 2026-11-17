"""Print URL-looking strings from the disc plugin web server."""
import re
import zipfile

JAR = "/opt/minecraft/plugins/peyajCustomDisc.jar"


def strings(data: bytes) -> list[str]:
	return [match.decode("ascii", "ignore") for match in re.findall(rb"[\x20-\x7e]{6,}", data)]


def main() -> None:
	with zipfile.ZipFile(JAR) as packed:
		for name in (
			"com/peyaj/jukeboxweb/web/WebServer.class",
			"com/peyaj/jukeboxweb/PeyajCustomDisc.class",
		):
			print("==", name)
			for text in strings(packed.read(name)):
				if "/" in text or "give" in text.lower() or "command" in text.lower():
					print(text)


if __name__ == "__main__":
	main()
