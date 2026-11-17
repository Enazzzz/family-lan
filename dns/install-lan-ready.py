#!/usr/bin/env python3
"""Start Minecraft and DNS only after the LAN address is configured."""

import subprocess
from pathlib import Path

WAIT = Path("/usr/local/sbin/wait-for-lan.py")
UNIT = Path("/etc/systemd/system/lan-ready.service")
DNS_DROPIN = Path("/etc/systemd/system/dnsmasq.service.d/after-lan.conf")
MC_DROPIN_DIR = Path("/etc/systemd/system/minecraft.service.d")
MC_DROPIN = MC_DROPIN_DIR / "after-lan.conf"

UNIT_TEXT = """[Unit]
Description=Wait until the LAN address is configured
After=network.target
Before=dnsmasq.service minecraft.service lan-status.service minecraft-power.service
StartLimitIntervalSec=300
StartLimitBurst=30

[Service]
Type=oneshot
ExecStart=/usr/bin/python3 /usr/local/sbin/wait-for-lan.py
RemainAfterExit=yes
TimeoutStartSec=90
# A failed wait must not end the boot. Wi-Fi can associate after the first try.
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
"""

AFTER = """[Unit]
After=lan-ready.service
Requires=lan-ready.service
"""


def main() -> None:
	"""Install the wait service and order both startup units behind it."""
	WAIT.write_text(Path("/tmp/wait-for-lan.py").read_text(encoding="utf-8"), encoding="utf-8")
	WAIT.chmod(0o755)
	UNIT.write_text(UNIT_TEXT, encoding="utf-8")
	DNS_DROPIN.parent.mkdir(parents=True, exist_ok=True)
	DNS_DROPIN.write_text(AFTER, encoding="utf-8")
	MC_DROPIN_DIR.mkdir(parents=True, exist_ok=True)
	MC_DROPIN.write_text(AFTER, encoding="utf-8")
	subprocess.run(["systemctl", "daemon-reload"], check=True)
	subprocess.run(["systemctl", "enable", "lan-ready.service"], check=True)
	print("lan-ready enabled")


if __name__ == "__main__":
	main()
