"""Second pass: Paper build string, related services, Geyser ports, world name."""
import json
import subprocess
from pathlib import Path


def run(cmd: list[str]) -> str:
	"""Run a command and return stdout text."""
	try:
		return subprocess.check_output(cmd, text=True, stderr=subprocess.STDOUT)
	except subprocess.CalledProcessError as err:
		return err.output or str(err)


def main() -> None:
	"""Print the leftover inventory pieces."""
	print("=== LATEST LOG HEAD ===")
	log = Path("/opt/minecraft/logs/latest.log")
	if log.exists():
		lines = log.read_text(encoding="utf-8", errors="replace").splitlines()
		for line in lines[:80]:
			print(line)
		print("--- matching ---")
		for line in lines:
			low = line.lower()
			if any(key in low for key in (
				"this server is running",
				"paper version",
				"starting minecraft",
				"geyser",
				"floodgate",
				"done (",
				"listening on",
				"familyanvil",
				"familyrails",
				"idleguard",
			)):
				print(line)

	print("\n=== PAPER.JAR LINK ===")
	print(run(["ls", "-la", "/opt/minecraft/paper.jar"]))
	print(run(["ls", "-la", "/opt/minecraft/versions/26.3/"]))
	print(run(["readlink", "-f", "/opt/minecraft/paper.jar"]))

	print("\n=== SERVICES ===")
	print(run(["bash", "-c", "systemctl list-units --type=service --all | grep -Ei 'minecraft|status|desk|bluemap|lan|geyser|house|proxy|flood'"]))
	for unit in (
		"minecraft.service",
		"lan-ready.service",
		"minecraft-status.service",
		"family-status.service",
		"house-status.service",
		"status.service",
		"desk.service",
		"house-desk.service",
		"bluemap.service",
	):
		out = run(["systemctl", "cat", unit])
		if "No files" not in out and "could not be found" not in out.lower():
			print(f"--- {unit} ---")
			print(out[:2500])

	print("\n=== GEYSER KEYS ===")
	geyser = Path("/opt/minecraft/plugins/Geyser-Spigot/config.yml")
	if geyser.exists():
		for line in geyser.read_text(encoding="utf-8", errors="replace").splitlines():
			key = line.split(":")[0].strip() if ":" in line else ""
			if any(token in line.lower() for token in (
				"bedrock",
				"port",
				"address",
				"clone-remote",
				"auth-type",
				"floodgate",
				"remote",
				"passthrough",
				"enable-integrated",
				"nethernet",
				"motd",
				"max-players",
				"server-name",
				"use-direct",
				"compression",
				"mtu",
			)) or key in ("port", "address", "auth-type", "type"):
				print(line)

	print("\n=== FLOODGATE KEYS ===")
	flood = Path("/opt/minecraft/plugins/floodgate/config.yml")
	if flood.exists():
		for line in flood.read_text(encoding="utf-8", errors="replace").splitlines():
			if any(token in line.lower() for token in (
				"username-prefix",
				"replace-spaces",
				"disconnect",
				"player-link",
				"enable-proxy",
				"uuid",
			)):
				print(line)

	print("\n=== WORLD ===")
	world = Path("/opt/minecraft/world")
	print("levelname", (Path("/opt/minecraft/server.properties").read_text().split("level-name=")[-1].splitlines()[0] if (Path("/opt/minecraft/server.properties")).exists() else "?"))
	# World display name from level.dat is binary; print folder sizes and paper-world.yml if present
	for path in sorted(world.glob("paper-world.yml")):
		print(path.read_text(encoding="utf-8", errors="replace")[:3000])
	print("datapacks", list((world / "datapacks").iterdir()) if (world / "datapacks").exists() else "none")
	print(run(["du", "-sh", "/opt/minecraft/world", "/opt/minecraft/world-throwaway", "/opt/minecraft"]))

	print("\n=== FAMILY PLUGIN YMLS ===")
	plugins = Path("/opt/minecraft/plugins")
	for path in sorted(plugins.rglob("plugin.yml")):
		text = path.read_text(encoding="utf-8", errors="replace")
		if any(name in text for name in ("Family", "IdleGuard", "GiveGrass", "GiveKilldozer", "OnePlayerSleep", "LagProtection", "VrBody")):
			print(f"--- {path} ---")
			print(text[:1500])

	print("\n=== LISTENING ===")
	print(run(["ss", "-ulnp"]))
	print(run(["ss", "-tlnp"]))


if __name__ == "__main__":
	main()
