"""Install the shutdown button and prove the request path without powering off."""
import shutil
import subprocess
import time
import urllib.request
from pathlib import Path

SETUP = Path("/tmp/lan-setup")
shutil.copy2(SETUP / "lan-status.py", Path("/usr/local/sbin/lan-status.py"))
Path("/usr/local/sbin/lan-status.py").chmod(0o755)
script = (SETUP / "lan-shutdown.sh").read_bytes().replace(b"\r\n", b"\n")
Path("/usr/local/sbin/lan-shutdown.sh").write_bytes(script)
Path("/usr/local/sbin/lan-shutdown.sh").chmod(0o755)
shutil.copy2(SETUP / "lan-shutdown.service", Path("/etc/systemd/system/lan-shutdown.service"))
shutil.copy2(SETUP / "lan-shutdown.path", Path("/etc/systemd/system/lan-shutdown.path"))
subprocess.run(["systemctl", "daemon-reload"], check=True)
subprocess.run(["systemctl", "enable", "--now", "lan-shutdown.path"], check=True)
subprocess.run(["systemctl", "restart", "lan-status"], check=True)
page = urllib.request.urlopen("http://127.0.0.1:8090/", timeout=5).read().decode("utf-8", "replace")
print("button", "Shut down" in page)
request = urllib.request.Request("http://127.0.0.1:8090/api/shutdown", data=b"check", method="POST")
print("post", urllib.request.urlopen(request, timeout=5).status)
seen = ""
for _ in range(10):
	time.sleep(1)
	log = subprocess.run(
		["journalctl", "-u", "lan-shutdown", "--since", "1 minute ago", "--no-pager"],
		capture_output=True,
		text=True,
		check=False,
	)
	seen = log.stdout
	if "shutdown check ok" in seen:
		break
print(seen)
print("minecraft", subprocess.run(["systemctl", "is-active", "minecraft"], capture_output=True, text=True).stdout.strip())
