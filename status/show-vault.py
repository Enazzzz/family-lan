#!/usr/bin/env python3
"""Show which Vault economy methods are still abstract."""

import subprocess

JAVAP = "/usr/lib/jvm/java-25-openjdk-amd64/bin/javap"
JAR = "/tmp/lan-setup/jars/VaultUnlocked.jar"


def show(name: str) -> None:
	"""Disassemble one Vault class."""
	print("====", name)
	result = subprocess.run([JAVAP, "-public", "-cp", JAR, name], capture_output=True, text=True, check=False)
	print(result.stdout or result.stderr)


def main() -> None:
	"""Print Economy and AbstractEconomy."""
	show("net.milkbowl.vault.economy.AbstractEconomy")
	show("net.milkbowl.vault.economy.Economy")


if __name__ == "__main__":
	main()
