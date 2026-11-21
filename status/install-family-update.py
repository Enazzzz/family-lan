"""Install unattended-upgrades and the daily family-update timer."""
import shutil
import subprocess
from pathlib import Path


def run(cmd: list[str], timeout: int = 300) -> str:
	"""Run a command and return stdout text."""
	try:
		return subprocess.check_output(cmd, text=True, stderr=subprocess.STDOUT, timeout=timeout)
	except subprocess.CalledProcessError as err:
		return err.output or str(err)


def main() -> None:
	"""Copy scripts, enable unattended-upgrades, and start the timer."""
	print(run(["apt-get", "update"], timeout=180)[-800:])
	print(run(["apt-get", "install", "-y", "unattended-upgrades"], timeout=300)[-1500:])

	auto = Path("/etc/apt/apt.conf.d/20auto-upgrades")
	auto.write_text(
		'APT::Periodic::Update-Package-Lists "1";\n'
		'APT::Periodic::Unattended-Upgrade "1";\n'
		'APT::Periodic::Download-Upgradeable-Packages "1";\n'
		'APT::Periodic::AutocleanInterval "7";\n',
		encoding="utf-8",
	)
	# Do not reboot the whole host; Minecraft is restarted by family-update.py.
	override = Path("/etc/apt/apt.conf.d/51family-no-reboot")
	override.write_text('Unattended-Upgrade::Automatic-Reboot "false";\n', encoding="utf-8")

	shutil.copy2("/tmp/lan-setup/family-update.py", "/usr/local/sbin/family-update.py")
	Path("/usr/local/sbin/family-update.py").chmod(0o755)
	shutil.copy2("/tmp/lan-setup/family-update.service", "/etc/systemd/system/family-update.service")
	shutil.copy2("/tmp/lan-setup/family-update.timer", "/etc/systemd/system/family-update.timer")

	# Give bedrock-lan more time after Minecraft/Geyser start.
	unit = Path("/etc/systemd/system/bedrock-lan.service")
	text = unit.read_text(encoding="utf-8")
	if "RestartSec" not in text:
		text = text.replace("Restart=on-failure\n", "Restart=on-failure\nRestartSec=15\n")
		unit.write_text(text, encoding="utf-8")

	print(run(["systemctl", "daemon-reload"]))
	print(run(["systemctl", "enable", "--now", "family-update.timer"]))
	print(run(["systemctl", "list-timers", "family-update.timer", "--no-pager"]))
	print("installed")


if __name__ == "__main__":
	main()
