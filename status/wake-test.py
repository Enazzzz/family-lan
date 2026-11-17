#!/usr/bin/env python3
"""Prove a resting world still ticks, then wakes with its rules restored."""

import time
from pathlib import Path

STATE = Path("/opt/minecraft/plugins/IdleGuard/state.txt")
LOG = Path("/opt/minecraft/logs/latest.log")
WAKE = Path("/opt/minecraft/plugins/IdleGuard/force-wake")


def read_state() -> dict[str, str]:
	"""Read the idle plugin's state file."""
	data: dict[str, str] = {}
	for line in STATE.read_text(encoding="utf-8").splitlines():
		if "=" not in line:
			continue
		key, value = line.split("=", 1)
		data[key] = value.strip()
	return data


def expect(label: str, ok: bool, detail: str) -> None:
	"""Print one check and stop the test on a failure."""
	print(("ok  " if ok else "FAIL") + f" {label}: {detail}")
	if not ok:
		raise SystemExit(1)


def port_open(names: tuple[str, ...], port_hex: str) -> bool:
	"""True when a socket table shows this local port listening."""
	for name in names:
		text = Path(f"/proc/net/{name}").read_text(encoding="utf-8")
		for line in text.splitlines()[1:]:
			local = line.split()[1]
			state = line.split()[3]
			# 0A is TCP listen. 07 is UDP. Either means the port is open.
			if local.upper().endswith(":" + port_hex) and state in {"0A", "07"}:
				return True
	return False


def main() -> None:
	"""Run the resting-world checks, wake it, and check the restored rules."""
	before = read_state()
	expect("resting before wake", before.get("idle") == "true", before.get("idle", "missing"))
	expect("time paused", before.get("rule.world.advance_time") == "false", before.get("rule.world.advance_time", "missing"))
	time.sleep(6)
	after = read_state()
	expect(
		"server still ticking",
		int(after["updated"]) > int(before["updated"]),
		f"{before['updated']} -> {after['updated']}",
	)
	expect("join port", port_open(("tcp", "tcp6"), "63DD"), "25565")
	expect("bedrock port", port_open(("udp", "udp6"), "4ABC"), "19132")
	WAKE.write_text("wake\n", encoding="utf-8")
	woke = before
	for _ in range(10):
		time.sleep(1)
		woke = read_state()
		if woke.get("idle") == "false" and woke.get("rule.world.advance_time") == "true":
			break
	expect("awake", woke.get("idle") == "false", woke.get("idle", "missing"))
	for world in ("world", "world_nether", "world_the_end"):
		expect(world + " time", woke.get(f"rule.{world}.advance_time") == "true", woke.get(f"rule.{world}.advance_time", "missing"))
		expect(world + " crops", woke.get(f"rule.{world}.random_tick_speed") == "3", woke.get(f"rule.{world}.random_tick_speed", "missing"))
		expect(world + " fire", woke.get(f"rule.{world}.fire_spread_radius_around_player") == "128", woke.get(f"rule.{world}.fire_spread_radius_around_player", "missing"))
		expect(world + " mobs", woke.get(f"rule.{world}.spawn_mobs") == "true", woke.get(f"rule.{world}.spawn_mobs", "missing"))
	# The power daemon notices the state file on its one-second loop.
	governor = ""
	turbo = ""
	for _ in range(6):
		governor = Path("/sys/devices/system/cpu/cpu0/cpufreq/scaling_governor").read_text(encoding="utf-8").strip()
		turbo = Path("/sys/devices/system/cpu/intel_pstate/no_turbo").read_text(encoding="utf-8").strip()
		if governor == "performance" and turbo == "0":
			break
		time.sleep(1)
	expect("cpu ready", governor == "performance" and turbo == "0", f"governor={governor} turbo_disabled={turbo}")
	warnings = [
		line for line in LOG.read_text(encoding="utf-8", errors="replace").splitlines()
		if "IdleGuard" in line and ("WARN" in line or "Could not" in line or "Rejected" in line)
	]
	expect("no idle warnings", not warnings, warnings[-1] if warnings else "none")


if __name__ == "__main__":
	main()
