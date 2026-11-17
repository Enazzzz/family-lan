"""See whether a real shutdown click reached the computer."""
import subprocess

print(subprocess.run(
	["journalctl", "-u", "lan-shutdown", "--since", "15 minutes ago", "--no-pager"],
	capture_output=True,
	text=True,
).stdout)
