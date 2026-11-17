"""Show how the Minecraft service accepts console commands."""
import subprocess
from pathlib import Path

def main() -> None:
	unit = Path("/etc/systemd/system/minecraft.service")
	print(unit.read_text() if unit.exists() else "no unit")
	props = subprocess.run(
		["systemctl", "show", "minecraft", "-p", "StandardInput", "-p", "StandardInputFile", "-p", "MainPID"],
		capture_output=True,
		text=True,
		check=False,
	)
	print(props.stdout)

if __name__ == "__main__":
	main()
