"""Print the custom disc files peyajCustomDisc has saved."""
from pathlib import Path

ROOT = Path("/opt/minecraft/plugins/peyajCustomDisc")


def main() -> None:
	print("exists", ROOT.is_dir())
	if not ROOT.is_dir():
		return
	for path in sorted(ROOT.rglob("*")):
		if not path.is_file():
			continue
		if "bin" in path.parts:
			continue
		if path.suffix.lower() not in {".yml", ".yaml", ".json", ".ogg", ".txt", ".properties"} and "disc" not in path.name.lower():
			continue
		print(f"{path.stat().st_size:8} {path.relative_to(ROOT)}")


if __name__ == "__main__":
	main()
