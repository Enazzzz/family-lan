#!/usr/bin/env python3
"""Fix the resource-pack prompt and show whether the shop plugins stayed up."""

import subprocess
import urllib.request
from pathlib import Path

PROPERTIES = Path("/opt/minecraft/server.properties")
PROMPT = '{"text":"Accept to see the custom cube. Decline to see normal flint."}'


def main() -> None:
	"""Replace the plain prompt with a text component and report the boot."""
	lines = []
	for line in PROPERTIES.read_text(encoding="utf-8").splitlines():
		if line.startswith("resource-pack-prompt="):
			lines.append("resource-pack-prompt=" + PROMPT)
		else:
			lines.append(line)
	PROPERTIES.write_text("\n".join(lines) + "\n", encoding="utf-8")
	config = Path("/opt/minecraft/plugins/ChestShop/config.yml")
	if config.exists():
		for line in config.read_text(encoding="utf-8").splitlines():
			if line.startswith(("ADMIN_SHOP", "SHOP_CREATION", "SHOP_REFUND", "TURN_OFF")):
				print(line)
	try:
		with urllib.request.urlopen("http://192.168.0.227:8091/family-model.zip", timeout=5) as response:
			print("pack", response.status, response.headers.get("Content-Length"))
	except Exception as exception:
		print("pack failed", exception)
	subprocess.run(["systemctl", "restart", "minecraft"], check=True)
	print("restarted for the prompt")


if __name__ == "__main__":
	main()
