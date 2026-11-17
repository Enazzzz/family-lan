"""Print command-usage strings from the disc command class."""
import re
import zipfile

JAR = "/opt/minecraft/plugins/peyajCustomDisc.jar"


def main() -> None:
	with zipfile.ZipFile(JAR) as packed:
		data = packed.read("com/peyaj/jukeboxweb/command/JukeboxCommand.class")
	for match in re.findall(rb"[\x20-\x7e]{4,}", data):
		text = match.decode("ascii", "ignore")
		if any(word in text.lower() for word in ("give", "usage", "disc", "player", "args")):
			print(text)


if __name__ == "__main__":
	main()
