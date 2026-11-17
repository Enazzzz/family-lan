#!/usr/bin/env python3
"""Find the jar that actually contains the Bukkit API."""

import zipfile
from pathlib import Path


def search(path: Path) -> None:
	"""Print a jar if it contains GameRule or a nested library that does."""
	if not path.is_file() or path.suffix != ".jar":
		return
	try:
		with zipfile.ZipFile(path) as archive:
			names = archive.namelist()
	except zipfile.BadZipFile:
		return
	if "org/bukkit/GameRule.class" in names:
		print(f"API {path}")
		return
	nested = [name for name in names if name.endswith(".jar") and ("bukkit" in name.lower() or "paper" in name.lower())]
	if nested:
		print(f"NESTED {path}")
		for name in nested[:12]:
			print(f"  {name}")


def main() -> None:
	"""Look through the server directory for the API jar."""
	root = Path("/opt/minecraft")
	for path in [root / "paper.jar", *sorted(root.rglob("*.jar"))]:
		search(path)


if __name__ == "__main__":
	main()
