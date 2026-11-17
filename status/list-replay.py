"""List AdvancedReplay files so a saved inventory can be found."""
from pathlib import Path

ROOT = Path("/opt/minecraft/plugins/AdvancedReplay")


def main() -> None:
	print("exists", ROOT.exists())
	if not ROOT.exists():
		return
	for path in sorted(ROOT.rglob("*")):
		if path.is_file():
			print(f"{path.stat().st_size:10} {path}")


if __name__ == "__main__":
	main()
