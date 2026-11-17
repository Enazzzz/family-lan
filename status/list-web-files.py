"""Find give-related text in the disc plugin's web files."""
import zipfile

JAR = "/opt/minecraft/plugins/peyajCustomDisc.jar"


def main() -> None:
	with zipfile.ZipFile(JAR) as packed:
		for name in packed.namelist():
			if name.endswith((".html", ".js", ".css")) or "secure/" in name or name.endswith(".kt"):
				print(name)


if __name__ == "__main__":
	main()
