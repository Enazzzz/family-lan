"""Install core parking and show which cores are still on."""
import shutil
import socket
import subprocess
import time
from pathlib import Path

SETUP = Path("/tmp/lan-setup")
for name in ("minecraft-power.py", "lan-status.py"):
	target = Path("/usr/local/sbin") / name
	shutil.copy2(SETUP / name, target)
	target.chmod(0o755)
subprocess.run(["systemctl", "restart", "minecraft-power", "lan-status"], check=True)
time.sleep(3)
print(Path("/run/minecraft-power/mode.txt").read_text())
root = Path("/sys/devices/system/cpu")
for index in range(8):
	online = root / f"cpu{index}" / "online"
	if online.exists():
		print(f"cpu{index}", online.read_text().strip())
	elif (root / f"cpu{index}").exists():
		print(f"cpu{index}", "always on")
try:
	with socket.create_connection(("127.0.0.1", 25565), timeout=3):
		print("join_port", "open")
except OSError as error:
	print("join_port", error)
log = subprocess.run(
	["journalctl", "-u", "minecraft-power", "-n", "8", "--no-pager"],
	capture_output=True,
	text=True,
	check=False,
)
print(log.stdout)
