"""Find HTTP routes in peyajCustomDisc that can hand a player a disc."""
import zipfile

JAR = "/opt/minecraft/plugins/peyajCustomDisc.jar"


def main() -> None:
	with zipfile.ZipFile(JAR) as packed:
		for name in packed.namelist():
			if not name.endswith(".class"):
				continue
			data = packed.read(name)
			if b"/api" in data or b"give" in data and b"disc" in data.lower():
				if b"javalin" in data or b"spark" in data or b"HttpHandler" in data or b"/give" in data or b"/api/" in data:
					print(name)


if __name__ == "__main__":
	main()
