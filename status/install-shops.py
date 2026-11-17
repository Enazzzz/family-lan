#!/usr/bin/env python3
"""Install the shop plugins, the coin plugin, and both copies of the cube pack."""

import hashlib
import os
import pwd
import shutil
import subprocess
import time
import urllib.request
import zipfile
from pathlib import Path

SRC = Path("/tmp/lan-setup")
JARS = SRC / "jars"
PLUGINS = Path("/opt/minecraft/plugins")
JAVAC = Path("/usr/lib/jvm/java-25-openjdk-amd64/bin/javac")
ANNOTATIONS = Path("/tmp/jetbrains-annotations.jar")
ANNOTATIONS_URL = "https://repo1.maven.org/maven2/org/jetbrains/annotations/26.0.2/annotations-26.0.2.jar"
DOWNLOADS = {
	"VaultUnlocked.jar": "https://cdn.modrinth.com/data/ayRaM8J7/versions/qZgRzoYs/VaultUnlocked-2.20.3.jar",
	"ChestShop.jar": "https://hangarcdn.papermc.io/plugins/ChestShop/ChestShop/versions/3.13-pre-1/PAPER/ChestShop.jar",
	"AuctionHouse.jar": "https://hangarcdn.papermc.io/plugins/ElaineQheart/AuctionHousePlugin/versions/1.5.6/PAPER/AuctionHouse-1.5.6.jar",
}


def run(args: list[str]) -> None:
	"""Run one command and stop if it fails."""
	print("+", " ".join(args), flush=True)
	subprocess.run(args, check=True)


def players_online() -> str:
	"""Read the idle plugin's player count."""
	state = PLUGINS / "IdleGuard" / "state.txt"
	if not state.exists():
		return "missing"
	for line in state.read_text(encoding="utf-8").splitlines():
		if line.startswith("players="):
			return line.split("=", 1)[1].strip()
	return "missing"


def plugin_header(path: Path) -> str:
	"""The name Paper will use for this jar."""
	with zipfile.ZipFile(path) as jar:
		text = jar.read("plugin.yml").decode("utf-8", errors="replace")
	interesting = [line for line in text.splitlines() if line.startswith(("name:", "main:", "provides:"))]
	print(path.name, " | ".join(interesting), flush=True)
	return text


def patch_chestshop_config() -> None:
	"""Turn off the creation fee and name the server shop before the first boot."""
	with zipfile.ZipFile(JARS / "ChestShop.jar") as jar:
		name = "config.yml" if "config.yml" in jar.namelist() else None
		if name is None:
			print("ChestShop jar has no default config", flush=True)
			return
		text = jar.read(name).decode("utf-8")
	replacements = {
		"SHOP_CREATION_PRICE": "0.0",
		"SHOP_REFUND_PRICE": "0.0",
		"SHOP_CREATION_REQUIRES_PERMISSION": "false",
		"ADMIN_SHOP_NAME": '"Server"',
		"TURN_OFF_UPDATES": "true",
	}
	lines = []
	seen = set()
	for line in text.splitlines():
		key = line.split(":", 1)[0]
		if key in replacements:
			lines.append(f"{key}: {replacements[key]}")
			seen.add(key)
		else:
			lines.append(line)
	missing = [key for key in replacements if key not in seen]
	if missing:
		print("ChestShop config is missing", ", ".join(missing), flush=True)
	target = PLUGINS / "ChestShop" / "config.yml"
	target.parent.mkdir(parents=True, exist_ok=True)
	target.write_text("\n".join(lines) + "\n", encoding="utf-8")
	print("patched", target, flush=True)


def compile_coins(vault: Path) -> None:
	"""Compile the coin plugin against Paper and Vault."""
	if not ANNOTATIONS.exists():
		urllib.request.urlretrieve(ANNOTATIONS_URL, ANNOTATIONS)
	build = Path("/tmp/coins-build")
	if build.exists():
		shutil.rmtree(build)
	build.mkdir()
	libraries = sorted(Path("/opt/minecraft/libraries").rglob("*.jar"))
	classpath = ":".join(str(path) for path in libraries) + ":" + str(ANNOTATIONS) + ":" + str(vault)
	argfile = Path("/tmp/coins-javac.args")
	argfile.write_text(
		"-encoding\nUTF-8\n-cp\n" + classpath + "\n-d\n" + str(build) + "\n"
		+ str(SRC / "FamilyCoins.java") + "\n" + str(SRC / "FamilyEconomy.java") + "\n",
		encoding="utf-8",
	)
	run([str(JAVAC), "@" + str(argfile)])
	classes = sorted((build / "lan" / "coins").glob("*.class"))
	if not classes:
		raise SystemExit("compiler produced no classes")
	jar_path = PLUGINS / "FamilyCoins.jar"
	with zipfile.ZipFile(jar_path, "w") as jar:
		for path in classes:
			jar.write(path, f"lan/coins/{path.name}")
		jar.write(SRC / "coins-plugin.yml", "plugin.yml")


def install_packs() -> str:
	"""Build the packs and publish the Java one on the LAN."""
	run(["python3", str(SRC / "build-packs.py")])
	pack = SRC / "packs" / "family-model.zip"
	public = Path("/var/lib/family-pack")
	public.mkdir(parents=True, exist_ok=True)
	shutil.copyfile(pack, public / "family-model.zip")
	os.chmod(public / "family-model.zip", 0o644)
	os.chmod(public, 0o755)
	digest = hashlib.sha1(pack.read_bytes()).hexdigest()
	geyser = PLUGINS / "Geyser-Spigot"
	(geyser / "custom_mappings").mkdir(parents=True, exist_ok=True)
	(geyser / "packs").mkdir(parents=True, exist_ok=True)
	shutil.copyfile(SRC / "family-cube-mapping.json", geyser / "custom_mappings" / "family-cube.json")
	shutil.copyfile(SRC / "packs" / "family-cube-bedrock.zip", geyser / "packs" / "family-cube-bedrock.zip")
	return digest


def patch_properties(sha1: str) -> None:
	"""Point Java clients at the cube pack without requiring it."""
	path = Path("/opt/minecraft/server.properties")
	wanted = {
		"resource-pack": "http://192.168.0.227:8091/family-model.zip",
		"resource-pack-sha1": sha1,
		"resource-pack-prompt": "Accept to see the custom cube. Decline to see normal flint.",
		"require-resource-pack": "false",
	}
	lines = path.read_text(encoding="utf-8").splitlines()
	seen = set()
	updated = []
	for line in lines:
		key = line.split("=", 1)[0]
		if key in wanted:
			updated.append(key + "=" + wanted[key])
			seen.add(key)
		else:
			updated.append(line)
	for key, value in wanted.items():
		if key not in seen:
			updated.append(key + "=" + value)
	path.write_text("\n".join(updated) + "\n", encoding="utf-8")
	print("resource pack sha1", sha1, flush=True)


def own(path: Path) -> None:
	"""Give one file to the minecraft user."""
	owner = pwd.getpwnam("minecraft")
	os.chown(path, owner.pw_uid, owner.pw_gid)


def own_tree(folder: Path) -> None:
	"""Give a directory and everything in it to the minecraft user."""
	own(folder)
	for path in folder.rglob("*"):
		own(path)


def main() -> None:
	"""Download, build, and restart while the throwaway world is empty."""
	if players_online() != "0":
		raise SystemExit("someone is online")
	JARS.mkdir(parents=True, exist_ok=True)
	for name, url in DOWNLOADS.items():
		target = JARS / name
		if target.exists() and not zipfile.is_zipfile(target):
			target.unlink()
		if not target.exists() or target.stat().st_size < 1000:
			print("get", name, flush=True)
			request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
			with urllib.request.urlopen(request) as response:
				target.write_bytes(response.read())
		plugin_header(target)
	for name in DOWNLOADS:
		installed = PLUGINS / name
		shutil.copyfile(JARS / name, installed)
		os.chmod(installed, 0o644)
		own(installed)
	patch_chestshop_config()
	chest_dir = PLUGINS / "ChestShop"
	if chest_dir.exists():
		own_tree(chest_dir)
	compile_coins(JARS / "VaultUnlocked.jar")
	os.chmod(PLUGINS / "FamilyCoins.jar", 0o644)
	own(PLUGINS / "FamilyCoins.jar")
	sha1 = install_packs()
	for path in (
		PLUGINS / "Geyser-Spigot" / "custom_mappings",
		PLUGINS / "Geyser-Spigot" / "packs",
	):
		own_tree(path)
	patch_properties(sha1)
	shutil.copyfile(SRC / "family-pack.py", Path("/usr/local/sbin/family-pack.py"))
	os.chmod("/usr/local/sbin/family-pack.py", 0o755)
	shutil.copyfile(SRC / "family-pack.service", Path("/etc/systemd/system/family-pack.service"))
	if players_online() != "0":
		raise SystemExit("someone joined before restart")
	run(["systemctl", "daemon-reload"])
	run(["systemctl", "enable", "family-pack.service"])
	run(["systemctl", "restart", "family-pack.service"])
	run(["systemctl", "restart", "minecraft"])
	log = wait_for_plugins()
	if patch_live_chestshop():
		if players_online() != "0":
			raise SystemExit("someone joined before the shop config restart")
		run(["systemctl", "restart", "minecraft"])
		log = wait_for_plugins()
	print(relevant(log), flush=True)


def wait_for_plugins() -> str:
	"""Wait until this boot has finished loading the new plugins."""
	deadline = time.time() + 90
	while time.time() < deadline:
		log = subprocess.run(
			["journalctl", "-u", "minecraft", "--since", "3 min ago", "--no-pager"],
			capture_output=True,
			text=True,
			check=False,
		).stdout
		if "Done (" in log and "FamilyCoins" in log:
			return log
		time.sleep(2)
	raise SystemExit("minecraft did not finish starting")


def patch_live_chestshop() -> bool:
	"""Name the server shop once ChestShop has written its config."""
	path = PLUGINS / "ChestShop" / "config.yml"
	if not path.exists():
		print("ChestShop config was not created", flush=True)
		return False
	text = path.read_text(encoding="utf-8")
	updated = text
	for key, value in {
		"SHOP_CREATION_PRICE": "0.0",
		"SHOP_REFUND_PRICE": "0.0",
		"SHOP_CREATION_REQUIRES_PERMISSION": "false",
		"ADMIN_SHOP_NAME": '"Server"',
		"TURN_OFF_UPDATES": "true",
	}.items():
		lines = []
		found = False
		for line in updated.splitlines():
			if line.startswith(key + ":"):
				lines.append(f"{key}: {value}")
				found = True
			else:
				lines.append(line)
		if found:
			updated = "\n".join(lines) + "\n"
		else:
			print("config has no", key, flush=True)
	if updated == text:
		return False
	path.write_text(updated, encoding="utf-8")
	own(path)
	print("updated ChestShop config", flush=True)
	return True


def relevant(log: str) -> str:
	"""Keep the plugin load lines and the errors."""
	kept = []
	for line in log.splitlines():
		if any(word in line for word in ("FamilyCoins", "ChestShop", "AuctionHouse", "Vault", "ERROR", "Exception", "custom")):
			if "floodgate" in line.lower() and "Unsafe" in line:
				continue
			kept.append(line)
	return "\n".join(kept)


if __name__ == "__main__":
	main()
