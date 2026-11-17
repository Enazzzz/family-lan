#!/usr/bin/env python3
"""Make dnsmasq retry if Wi-Fi is not ready on the first boot attempt."""

import subprocess
from pathlib import Path

DROPIN_DIR = Path("/etc/systemd/system/dnsmasq.service.d")
DROPIN = DROPIN_DIR / "retry.conf"
TEXT = """[Unit]
StartLimitIntervalSec=300
StartLimitBurst=30

[Service]
# Wi-Fi can come up a moment after the first attempt. Keep trying.
Restart=on-failure
RestartSec=5
"""


def main() -> None:
	"""Install the retry policy and confirm dnsmasq is still running."""
	DROPIN_DIR.mkdir(parents=True, exist_ok=True)
	DROPIN.write_text(TEXT, encoding="utf-8")
	subprocess.run(["systemctl", "daemon-reload"], check=True)
	subprocess.run(["systemctl", "restart", "dnsmasq"], check=True)
	active = subprocess.run(["systemctl", "is-active", "dnsmasq"], capture_output=True, text=True, check=True)
	print(active.stdout.strip())


if __name__ == "__main__":
	main()
