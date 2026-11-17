#!/usr/bin/env python3
"""Install the boot units and enable every service the family server needs."""

import shutil
import subprocess
from pathlib import Path

SRC = Path("/tmp/lan-setup")
UNITS = ("lan-ready.service", "lan-status.service", "minecraft-power.service")
ENABLE = (
	"lan-ready.service",
	"dnsmasq.service",
	"minecraft.service",
	"lan-status.service",
	"minecraft-power.service",
)


def main() -> None:
	"""Copy the units into place and leave them enabled for the next boot."""
	wait = Path("/usr/local/sbin/wait-for-lan.py")
	shutil.copyfile(SRC / "wait-for-lan.py", wait)
	wait.chmod(0o755)
	for name in UNITS:
		shutil.copyfile(SRC / name, Path("/etc/systemd/system") / name)
	subprocess.run(["systemctl", "daemon-reload"], check=True)
	subprocess.run(["systemctl", "enable", *ENABLE], check=True)
	for name in ENABLE:
		result = subprocess.run(["systemctl", "is-enabled", name], capture_output=True, text=True, check=False)
		print(name, result.stdout.strip() or result.stderr.strip())


if __name__ == "__main__":
	main()
