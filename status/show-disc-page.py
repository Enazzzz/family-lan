"""Print the disc creator page so the give action is visible."""
import zipfile

JAR = "/opt/minecraft/plugins/peyajCustomDisc.jar"


def main() -> None:
	with zipfile.ZipFile(JAR) as packed:
		text = packed.read("secure/index.html").decode("utf-8", "replace")
	for line in text.splitlines():
		lower = line.lower()
		if "give" in lower or "player" in lower or "api/disc" in lower:
			print(line.strip()[:240])


if __name__ == "__main__":
	main()
