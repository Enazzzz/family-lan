#!/usr/bin/env python3
"""Point the Lifeboat names at this host and start dnsmasq on the LAN address only."""

import subprocess
from pathlib import Path

CONF = """# Lifeboat featured-server names point at this machine. Everything else goes to the router.
# Bind only the LAN address so systemd-resolved can keep 127.0.0.53.
bind-interfaces
listen-address=192.168.0.227
except-interface=lo
no-resolv
no-hosts
server=192.168.0.1
address=/mco.lbsg.net/192.168.0.227
address=/play.lbsg.net/192.168.0.227
"""

def main() -> None:
	"""Write the override and restart dnsmasq."""
	path = Path("/etc/dnsmasq.d/lifeboat.conf")
	path.write_text(CONF, encoding="utf-8")
	subprocess.run(["systemctl", "restart", "dnsmasq"], check=True)
	active = subprocess.run(["systemctl", "is-active", "dnsmasq"], capture_output=True, text=True)
	print(active.stdout.strip() or active.stderr.strip())

if __name__ == "__main__":
	main()
