"""Third pass: Paper build from jar, world name, services, BlueMap ports."""
import subprocess
import zipfile
from pathlib import Path


def run(cmd: list[str]) -> str:
	"""Run a command and return stdout text."""
	try:
		return subprocess.check_output(cmd, text=True, stderr=subprocess.STDOUT)
	except subprocess.CalledProcessError as err:
		return err.output or str(err)


def main() -> None:
	"""Print Paper version, world LevelName, and sibling services."""
	print("=== PAPER VERSION FROM JAR ===")
	jar = Path("/opt/minecraft/paper.jar")
	with zipfile.ZipFile(jar) as archive:
		for name in (
			"version.json",
			"META-INF/versions.list",
			"patch.properties",
			"META-INF/MANIFEST.MF",
		):
			try:
				print(f"--- {name} ---")
				print(archive.read(name).decode("utf-8", errors="replace")[:2000])
			except KeyError:
				print(name, "missing")
		# also look for paper-version or similar
		for info in archive.infolist():
			low = info.filename.lower()
			if "version" in low and info.file_size < 5000 and not info.is_dir():
				if info.filename.endswith((".json", ".properties", ".txt", ".MF")):
					print(f"--- {info.filename} ---")
					print(archive.read(info.filename).decode("utf-8", errors="replace")[:1500])

	print("\n=== PAPER API IN LIBRARIES ===")
	libs = Path("/opt/minecraft/libraries/io/papermc/paper/paper-api")
	if libs.exists():
		for path in sorted(libs.rglob("*")):
			print(path)

	print("\n=== WORLD NAME ===")
	# Prefer nbt2yaml / python nbt if available; else strings on level.dat
	level = Path("/opt/minecraft/world/level.dat")
	print("level.dat exists", level.exists(), "size", level.stat().st_size if level.exists() else 0)
	print(run(["bash", "-c", "python3 - <<'PY'\nfrom pathlib import Path\nimport gzip,re\ndata=gzip.open('/opt/minecraft/world/level.dat','rb').read()\n# LevelName is a short UTF string in NBT\nfor m in re.finditer(rb'LevelName\\x00.\\x00(.{1,64}?)\\x00', data):\n    try:\n        print('LevelName', m.group(1).decode('utf-8'))\n    except Exception as e:\n        print(e)\n# also try DataVersion\nfor key in (b'DataVersion', b'Version', b'Name'):\n    idx=data.find(key)\n    print(key, idx)\nprint('players', list(Path('/opt/minecraft/world/players').rglob('*.dat'))[:20] if Path('/opt/minecraft/world/players').exists() else 'no players dir')\nprint('dims', list(Path('/opt/minecraft/world').iterdir())[:40])\nPY"]))

	print("\n=== SERVICES FULL ===")
	print(run(["bash", "-c", "systemctl list-units --type=service --all --no-pager | grep -Ei 'minecraft|status|desk|bluemap|lan|geyser|house|proxy|flood|backuper|plan'"]))
	print(run(["bash", "-c", "ls /etc/systemd/system/*.service /etc/systemd/system/*.service.d 2>/dev/null | head -80"]))
	for unit in (
		"lan-ready.service",
		"lan-status.service",
		"house-status.service",
		"minecraft-status.service",
		"status-page.service",
		"family-status.service",
		"bedrockproxy.service",
		"bluemap.service",
	):
		path = Path(f"/etc/systemd/system/{unit}")
		if path.exists():
			print(f"--- {unit} ---")
			print(path.read_text(encoding="utf-8", errors="replace")[:2000])

	print("\n=== STATUS PAGE PROCESS ===")
	print(run(["bash", "-c", "ps -fp 443200; tr '\\0' ' ' </proc/443200/cmdline; echo; ls -la /proc/443200/cwd"]))

	print("\n=== BLUEMAP / PLAN PORT HINTS ===")
	for conf in Path("/opt/minecraft/plugins/BlueMap").rglob("*.conf"):
		text = conf.read_text(encoding="utf-8", errors="replace")
		if "port" in text.lower() or "webserver" in text.lower():
			print(f"--- {conf} ---")
			for line in text.splitlines():
				if any(k in line.lower() for k in ("port", "enabled", "webserver", "ip", "address")):
					print(line)
	plan = Path("/opt/minecraft/plugins/Plan")
	if plan.exists():
		for conf in plan.rglob("*.yml"):
			text = conf.read_text(encoding="utf-8", errors="replace")
			if "port" in text.lower():
				print(f"--- {conf} ---")
				for line in text.splitlines():
					if "port" in line.lower() or "address" in line.lower():
						print(line)

	print("\n=== GUEST / LOCATOR ===")
	print(run(["bash", "-c", "ls /opt/minecraft/plugins/FamilyDesk/; cat /opt/minecraft/plugins/FamilyDesk/*.yml 2>/dev/null; ls /tmp/lan-setup 2>/dev/null | head"]))
	gamerules = run(["bash", "-c", "grep -RIn 'locator' /opt/minecraft/world --include='*.yml' --include='*.json' 2>/dev/null | head"])
	print(gamerules)


if __name__ == "__main__":
	main()
