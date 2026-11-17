"""List mods that are not marked client-only in the copied NeoForge pack."""
import re
import zipfile
from pathlib import Path

ROOT = Path(r"C:\Users\Zanea\AppData\Roaming\ModrinthApp\profiles\New FAST_\mods")


def main() -> None:
	for path in sorted(ROOT.glob("*.jar")):
		with zipfile.ZipFile(path) as jar:
			names = jar.namelist()
			tomls = [
				name
				for name in names
				if name.endswith("neoforge.mods.toml") or name.endswith("/mods.toml") or name == "META-INF/mods.toml"
			]
			tomls = [name for name in tomls if "jars/" not in name and name.count("/") <= 2]
			if not tomls:
				print(f"NO_TOML {path.name}")
				continue
			for name in tomls:
				text = jar.read(name).decode("utf-8", "replace")
				mods = re.findall(r'(?m)^modId\s*=\s*"([^"]+)"', text)
				flags = re.findall(r"(?m)^clientSideOnly\s*=\s*(\w+)", text)
				print(f"{path.name} | {name} | mods={mods} | clientSideOnly={flags}")


if __name__ == "__main__":
	main()
