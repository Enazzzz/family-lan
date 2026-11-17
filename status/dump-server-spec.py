"""Dump the live Minecraft server inventory for a family-LAN writeup."""
import json
import os
import subprocess
from pathlib import Path


def run(cmd: list[str]) -> str:
	"""Run a command and return stdout, or the error text."""
	try:
		return subprocess.check_output(cmd, text=True, stderr=subprocess.STDOUT)
	except subprocess.CalledProcessError as err:
		return err.output or str(err)
	except FileNotFoundError as err:
		return str(err)


def section(title: str) -> None:
	"""Print a section header."""
	print(f"\n=== {title} ===")


def main() -> None:
	"""Collect host, JVM, jars, and config fingerprints."""
	section("HOST")
	print(run(["uname", "-a"]).strip())
	print(run(["java", "-version"]).strip())

	section("SYSTEMD")
	print(run(["systemctl", "cat", "minecraft"]).strip())
	print(run([
		"systemctl", "show", "minecraft",
		"-p", "FragmentPath", "-p", "ExecStart", "-p", "WorkingDirectory",
		"-p", "Environment", "-p", "EnvironmentFiles", "-p", "ActiveState",
		"--no-pager",
	]).strip())

	root = Path("/opt/minecraft")
	section("ROOT LISTING")
	for path in sorted(root.iterdir()):
		kind = "d" if path.is_dir() else "f"
		size = path.stat().st_size if path.is_file() else "-"
		print(f"{kind}\t{size}\t{path.name}")

	section("VERSION JARS")
	for path in sorted((root / "versions").rglob("*.jar")):
		print(f"{path.stat().st_size}\t{path}")

	section("PLUGIN JARS")
	plugins = root / "plugins"
	for path in sorted(plugins.glob("*.jar")):
		print(f"{path.stat().st_size}\t{path.name}")

	section("GEYSER PACKS")
	packs = plugins / "Geyser-Spigot" / "packs"
	if packs.exists():
		for path in sorted(packs.iterdir()):
			print(f"{path.stat().st_size}\t{path.name}")

	section("SERVER PROPERTIES")
	props = root / "server.properties"
	if props.exists():
		print(props.read_text(encoding="utf-8", errors="replace"))

	section("SPIGOT YML KEYS")
	spigot = root / "spigot.yml"
	if spigot.exists():
		print(spigot.read_text(encoding="utf-8", errors="replace")[:8000])

	section("PAPER GLOBAL")
	for name in ("config/paper-global.yml", "config/paper-world-defaults.yml", "paper.yml"):
		path = root / name
		if path.exists():
			print(f"--- {name} ---")
			print(path.read_text(encoding="utf-8", errors="replace")[:12000])

	section("BUKKIT")
	bukkit = root / "bukkit.yml"
	if bukkit.exists():
		print(bukkit.read_text(encoding="utf-8", errors="replace")[:4000])

	section("GEYSER CONFIG")
	geyser = plugins / "Geyser-Spigot" / "config.yml"
	if geyser.exists():
		print(geyser.read_text(encoding="utf-8", errors="replace")[:12000])

	section("FLOODGATE CONFIG")
	flood = plugins / "floodgate" / "config.yml"
	if flood.exists():
		print(flood.read_text(encoding="utf-8", errors="replace")[:6000])

	section("WORLD LEVEL DATAPACKS")
	world = root / "world"
	print("world exists", world.exists())
	datapacks = world / "datapacks"
	if datapacks.exists():
		for path in sorted(datapacks.iterdir()):
			print(path.name)
	# Also check for level.dat via NBT is heavy; list player count dirs
	for name in ("playerdata", "stats", "advancements", "DIM-1", "DIM1", "session.lock"):
		path = world / name
		print(name, "exists" if path.exists() else "missing")

	section("STATUS PAGE / DESK")
	for unit in ("minecraft-status", "family-status", "desk", "house-desk"):
		out = run(["systemctl", "cat", unit])
		if "No files" not in out and "could not" not in out.lower():
			print(f"--- {unit} ---")
			print(out[:4000])
	# Listen ports of interest
	print(run(["ss", "-ulnp"]).strip())
	print("---")
	print(run(["ss", "-tlnp"]).strip())

	section("HEAP / START SCRIPT")
	for name in ("start.sh", "run.sh", "launch.sh", "user_jvm_args.txt"):
		path = root / name
		if path.exists():
			print(f"--- {name} ---")
			print(path.read_text(encoding="utf-8", errors="replace"))

	section("OPS / WHITELIST / BANNED")
	for name in ("ops.json", "whitelist.json", "banned-players.json", "banned-ips.json"):
		path = root / name
		if path.exists():
			print(f"--- {name} ---")
			print(path.read_text(encoding="utf-8", errors="replace")[:3000])

	section("PLUGIN LIST")
	print(run(["ls", "-la", str(plugins)]).strip())

	section("FAMILY PLUGIN CONFIGS")
	for path in sorted(plugins.rglob("*.yml")):
		rel = str(path.relative_to(plugins))
		if any(key in rel.lower() for key in ("family", "anvil", "rails", "guest", "idle", "heatmap", "bluemap")):
			print(f"--- {rel} ---")
			print(path.read_text(encoding="utf-8", errors="replace")[:4000])


if __name__ == "__main__":
	main()
