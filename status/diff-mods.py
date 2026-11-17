"""Compare mod files between the join that worked and the one that was refused."""
import gzip
import re
from pathlib import Path

OLD = Path(r"C:\Users\Zanea\AppData\Roaming\ModrinthApp\profiles\New FAST_\logs\debug-1.log.gz")
NEW = Path(r"C:\Users\Zanea\AppData\Roaming\ModrinthApp\profiles\New FAST_\logs\debug.log")
PATTERN = re.compile(r'Found mod file "([^"]+)"')


def names(text: str) -> set[str]:
	return set(PATTERN.findall(text))


def main() -> None:
	old = names(gzip.open(OLD, "rt", errors="replace").read())
	new = names(NEW.read_text(errors="replace"))
	print("REMOVED")
	for name in sorted(old - new):
		print(name)
	print("ADDED")
	for name in sorted(new - old):
		print(name)


if __name__ == "__main__":
	main()
