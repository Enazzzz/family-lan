#!/usr/bin/env python3
"""Keep 192.168.0.227 across reboots, and retry DNS if it loses the race with Wi-Fi."""

import shutil
import subprocess
import time
from pathlib import Path

NETPLAN = Path("/etc/netplan/00-installer-config.yaml")
BACKUP = Path("/etc/netplan/00-installer-config.yaml.bak")
DROPIN_DIR = Path("/etc/systemd/system/dnsmasq.service.d")
DROPIN = DROPIN_DIR / "retry.conf"

STATIC = """      dhcp4: false
      addresses:
        - 192.168.0.227/24
      routes:
        - to: default
          via: 192.168.0.1
      nameservers:
        addresses:
          - 192.168.0.1
"""

DROPIN_TEXT = """[Unit]
StartLimitIntervalSec=300
StartLimitBurst=30

[Service]
# Wi-Fi can come up a moment after the first attempt. Keep trying.
Restart=on-failure
RestartSec=5
"""


def run(cmd: list[str]) -> None:
	"""Run a command and raise if it fails."""
	subprocess.run(cmd, check=True)


def pin_address() -> None:
	"""Switch the Wi-Fi from DHCP to the address the PS5 already uses."""
	text = NETPLAN.read_text(encoding="utf-8")
	old = "      dhcp4: true\n"
	if old not in text:
		raise SystemExit("dhcp4 line not found; left the network config alone")
	if not BACKUP.exists():
		shutil.copy(NETPLAN, BACKUP)
	NETPLAN.write_text(text.replace(old, STATIC, 1), encoding="utf-8")
	try:
		run(["netplan", "generate"])
	except subprocess.CalledProcessError:
		shutil.copy(BACKUP, NETPLAN)
		raise
	# Put the old config back automatically if this session cannot confirm the link.
	run([
		"systemd-run",
		"--unit=netplan-revert",
		"--on-active=120s",
		"/bin/bash",
		"-c",
		"cp /etc/netplan/00-installer-config.yaml.bak /etc/netplan/00-installer-config.yaml && netplan apply",
	])
	run(["netplan", "apply"])
	time.sleep(4)
	addr = subprocess.check_output(["ip", "-4", "addr", "show", "dev", "wlo1"], text=True)
	if "192.168.0.227" not in addr:
		raise SystemExit("192.168.0.227 disappeared after netplan apply")
	run(["ping", "-c", "1", "-W", "3", "192.168.0.1"])
	run(["systemctl", "stop", "netplan-revert.timer"])
	print("address pinned")


def retry_dns() -> None:
	"""Restart dnsmasq for a few minutes if the LAN address is not ready yet."""
	DROPIN_DIR.mkdir(parents=True, exist_ok=True)
	DROPIN.write_text(DROPIN_TEXT, encoding="utf-8")
	run(["systemctl", "daemon-reload"])
	run(["systemctl", "restart", "dnsmasq"])
	run(["systemctl", "is-active", "dnsmasq"])
	print("dns retry enabled")


def main() -> None:
	"""Pin the LAN address, then make DNS survive a slow Wi-Fi start."""
	pin_address()
	retry_dns()


if __name__ == "__main__":
	main()
