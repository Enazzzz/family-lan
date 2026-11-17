#!/usr/bin/env python3
"""Choose a CPU profile from whether anyone is in the Minecraft world.

Low power means the powersave governor, a power bias, and turbo off.
After the world has been resting for half an hour, the cores are also
capped at the chip's lowest frequency. The computer is never suspended:
DNS and the join port have to stay up or a PS5 on this network cannot get back in.
"""

import json
import socket
import subprocess
import time
from pathlib import Path

STATE_FILE = Path("/opt/minecraft/plugins/IdleGuard/state.txt")
MODE_FILE = Path("/run/minecraft-power/mode.txt")
CPU_ROOT = Path("/sys/devices/system/cpu")
GAME_HOST = "127.0.0.1"
GAME_PORT = 25565
# How long an empty server can go without an idle report before the CPU still drops.
EMPTY_FALLBACK_SECONDS = 180
# Rest this long, then hold the cores at the chip's lowest frequency.
DEEP_REST_SECONDS = 30 * 60
# Cores left running in deep rest. cpu0 cannot be switched off, and a second
# core keeps the join path from waiting behind the server's own bookkeeping.
DEEP_CORES = 2


def write_varint(value: int) -> bytes:
	"""Encode a Minecraft protocol integer."""
	out = bytearray()
	while True:
		byte = value & 0x7F
		value >>= 7
		if value:
			out.append(byte | 0x80)
		else:
			out.append(byte)
			return bytes(out)


def recv_exact(sock: socket.socket, size: int) -> bytes:
	"""Read an exact number of bytes or fail."""
	chunks = []
	got = 0
	while got < size:
		chunk = sock.recv(size - got)
		if not chunk:
			raise ConnectionError("short read")
		chunks.append(chunk)
		got += len(chunk)
	return b"".join(chunks)


def recv_varint(sock: socket.socket) -> int:
	"""Read one Minecraft protocol integer from a socket."""
	value = 0
	shift = 0
	for _ in range(5):
		byte = recv_exact(sock, 1)[0]
		value |= (byte & 0x7F) << shift
		if not byte & 0x80:
			return value
		shift += 7
	raise ValueError("varint too long")


def player_count() -> int | None:
	"""Return how many people the Java server currently lists, or None if it did not answer."""
	host = GAME_HOST.encode("utf-8")
	handshake = b"\x00" + write_varint(767) + write_varint(len(host)) + host
	handshake += GAME_PORT.to_bytes(2, "big") + write_varint(1)
	request = write_varint(len(handshake)) + handshake + write_varint(1) + b"\x00"
	try:
		with socket.create_connection((GAME_HOST, GAME_PORT), timeout=2) as sock:
			sock.settimeout(2)
			sock.sendall(request)
			length = recv_varint(sock)
			payload = recv_exact(sock, length)
	except (OSError, ValueError):
		return None
	# Packet id, then a length-prefixed JSON string.
	index = 0
	while index < len(payload) and payload[index] & 0x80:
		index += 1
	index += 1
	text_length = 0
	shift = 0
	while index < len(payload):
		byte = payload[index]
		index += 1
		text_length |= (byte & 0x7F) << shift
		if not byte & 0x80:
			break
		shift += 7
	try:
		status = json.loads(payload[index:index + text_length])
		return int(status["players"]["online"])
	except (json.JSONDecodeError, KeyError, TypeError, ValueError):
		return None


def service_state() -> str:
	"""Return systemd's active state for the Minecraft service."""
	result = subprocess.run(
		["systemctl", "is-active", "minecraft"],
		capture_output=True,
		text=True,
		check=False,
	)
	return result.stdout.strip() or "unknown"


def read_state() -> dict[str, str] | None:
	"""Read the idle plugin's state file when it is fresh enough to trust."""
	if not STATE_FILE.exists():
		return None
	data: dict[str, str] = {}
	for line in STATE_FILE.read_text(encoding="utf-8", errors="replace").splitlines():
		if "=" not in line:
			continue
		key, value = line.split("=", 1)
		data[key] = value.strip()
	try:
		updated = int(data.get("updated", "0"))
	except ValueError:
		return None
	if time.time() - updated > 20:
		return None
	return data


def decide(empty_for: float, loop: int) -> tuple[str, str, float]:
	"""Pick active or low power, and how long the server has looked empty.

	The plugin's state file is the fast signal. A server-list ping is only a
	backup, so a resting world is not poked every second.
	"""
	running = service_state()
	if running not in {"active", "activating", "reloading"}:
		return "low", "minecraft is stopped", empty_for
	state = read_state()
	players: int | None = None
	if state is not None and state.get("players", "").isdigit():
		players = int(state["players"])
	# Cross-check the join port every 10 seconds, and whenever the plugin is silent.
	if state is None or loop % 10 == 0:
		ping = player_count()
		if ping is not None:
			players = ping
	if players is not None and players > 0:
		return "active", "someone is online", 0
	if state is not None and state.get("idle") == "true":
		rested = rested_seconds(state)
		if rested >= DEEP_REST_SECONDS:
			return "deep", "resting for 30 minutes", empty_for
		return "low", "nobody online", empty_for
	if state is not None and state.get("idle") == "false":
		return "active", "world is running", 0
	if players == 0:
		empty_for += 1
		if empty_for >= EMPTY_FALLBACK_SECONDS:
			return "low", "nobody online", empty_for
		return "active", "waiting to confirm the world is empty", empty_for
	return "active", "player count unknown", 0


def rested_seconds(state: dict[str, str]) -> int:
	"""How long the world has already been in its paused state."""
	try:
		elapsed = int(state.get("empty_seconds", "0"))
		limit = int(state.get("limit", "90"))
	except ValueError:
		return 0
	return max(0, elapsed - limit)


def cpu_files(name: str) -> list[Path]:
	"""Every present CPU's copy of one cpufreq file."""
	return sorted(CPU_ROOT.glob(f"cpu[0-9]*/cpufreq/{name}"))


SEEN_ERRORS: set[tuple[str, str]] = set()


def write_text(path: Path, value: str) -> None:
	"""Write a sysfs knob once. Repeat failures are logged a single time."""
	try:
		current = path.read_text(encoding="utf-8").strip()
	except OSError:
		current = ""
	if current == value:
		return
	try:
		path.write_text(value, encoding="utf-8")
	except OSError as error:
		# A core that is switching off rejects the write. Try again next pass
		# once it is back, and only mention the failure once.
		key = (str(path), value)
		if key not in SEEN_ERRORS:
			SEEN_ERRORS.add(key)
			print(f"could not set {path} to {value}: {error}", flush=True)


def read_khz(name: str) -> str:
	"""Read one frequency from the first core."""
	path = CPU_ROOT / "cpu0" / "cpufreq" / name
	return path.read_text(encoding="utf-8").strip()


def cpu_indexes() -> list[int]:
	"""Every core number the kernel exposes."""
	indexes = []
	for path in CPU_ROOT.glob("cpu[0-9]*"):
		suffix = path.name.removeprefix("cpu")
		if suffix.isdigit():
			indexes.append(int(suffix))
	return sorted(indexes)


def set_online_count(keep: int) -> None:
	"""Leave the lowest numbered cores running and switch the rest off."""
	for index in cpu_indexes():
		online = CPU_ROOT / f"cpu{index}" / "online"
		if not online.exists():
			continue
		write_text(online, "1" if index < keep else "0")


def apply_mode(mode: str) -> None:
	"""Put every core into the requested profile."""
	turbo = CPU_ROOT / "intel_pstate" / "no_turbo"
	# Offlined cores have no frequency files, so wake them before tuning.
	if mode != "deep":
		set_online_count(len(cpu_indexes()))
	floor = read_khz("cpuinfo_min_freq")
	ceiling = read_khz("cpuinfo_max_freq")
	if mode in {"low", "deep"}:
		for path in cpu_files("scaling_governor"):
			write_text(path, "powersave")
		for path in cpu_files("energy_performance_preference"):
			write_text(path, "power")
		if turbo.exists():
			write_text(turbo, "1")
		# Deep rest pins the top speed to the chip's floor, which is 800 MHz
		# on this processor. Anything lower is rejected by the hardware.
		cap = floor if mode == "deep" else ceiling
		for path in cpu_files("scaling_max_freq"):
			write_text(path, cap)
		if mode == "deep":
			set_online_count(DEEP_CORES)
		return
	# Raise the cap before the performance governor, or the cores stay stuck
	# at the deep-rest floor. That governor also locks the energy preference.
	for path in cpu_files("scaling_max_freq"):
		write_text(path, ceiling)
	if turbo.exists():
		write_text(turbo, "0")
	for path in cpu_files("scaling_governor"):
		write_text(path, "performance")


def publish(mode: str, reason: str) -> None:
	"""Leave the decision where the status page can read it."""
	MODE_FILE.parent.mkdir(parents=True, exist_ok=True)
	temporary = MODE_FILE.with_suffix(".tmp")
	temporary.write_text(f"mode={mode}\nreason={reason}\n", encoding="utf-8")
	temporary.chmod(0o644)
	temporary.replace(MODE_FILE)


def main() -> None:
	"""Keep the CPU profile matched to the server until this process is stopped."""
	current = ""
	empty_for = 0.0
	loop = 0
	while True:
		mode, reason, empty_for = decide(empty_for, loop)
		loop += 1
		apply_mode(mode)
		publish(mode, reason)
		if mode != current:
			print(f"{mode}: {reason}", flush=True)
			current = mode
		time.sleep(1)


if __name__ == "__main__":
	main()
