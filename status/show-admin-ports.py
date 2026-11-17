"""See whether a local admin console is already listening."""
import subprocess
from pathlib import Path

def main() -> None:
	props = Path("/opt/minecraft/server.properties").read_text(encoding="utf-8")
	for line in props.splitlines():
		if line.startswith(("enable-rcon", "rcon.port", "management-server", "enable-query")):
			print(line)
	print(subprocess.run(["ss", "-ltnp"], capture_output=True, text=True).stdout)

if __name__ == "__main__":
	main()
