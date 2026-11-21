"""Install family-restore.py onto the host."""
import shutil
from pathlib import Path

SRC = Path("/tmp/lan-setup/family-restore.py")
DST = Path("/usr/local/sbin/family-restore.py")


def main() -> None:
	"""Copy the restore script to sbin."""
	shutil.copy2(SRC, DST)
	DST.chmod(0o755)
	print("installed", DST)


if __name__ == "__main__":
	main()
