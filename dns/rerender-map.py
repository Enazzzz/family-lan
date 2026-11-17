#!/usr/bin/env python3
"""Tell BlueMap to render chunks even when light data is missing, then start that render."""

import secrets
import socket
import struct
import time
from pathlib import Path

PROPS = Path("/opt/minecraft/server.properties")
MAPS = Path("/opt/minecraft/plugins/BlueMap/maps")
LOG = Path("/opt/minecraft/logs/latest.log")
LIGHT = "ignore-missing-light-data: true\n"


def patch_maps() -> None:
	"""Allow a render of spawn chunks that were generated without a player visit."""
	for path in sorted(MAPS.glob("*.conf")):
		text = path.read_text(encoding="utf-8")
		if "ignore-missing-light-data:" in text:
			text = text.replace("ignore-missing-light-data: false", LIGHT.strip())
			path.write_text(text, encoding="utf-8")
			print(f"updated {path.name}")
			continue
		path.write_text(text.rstrip() + "\n\n" + LIGHT, encoding="utf-8")
		print(f"added light override to {path.name}")


def enable_rcon() -> str:
	"""Turn on the local admin console and return its password."""
	password = secrets.token_hex(16)
	lines = PROPS.read_text(encoding="utf-8").splitlines()
	out = []
	for line in lines:
		if line.startswith("enable-rcon="):
			out.append("enable-rcon=true")
		elif line.startswith("rcon.password="):
			out.append(f"rcon.password={password}")
		else:
			out.append(line)
	PROPS.write_text("\n".join(out) + "\n", encoding="utf-8")
	return password


def packet(request_id: int, kind: int, payload: str) -> bytes:
	"""Build one RCON packet."""
	body = struct.pack("<ii", request_id, kind) + payload.encode("utf-8") + b"\x00\x00"
	return struct.pack("<i", len(body)) + body


def recv_packet(sock: socket.socket) -> tuple[int, int, str]:
	"""Read one RCON packet."""
	header = sock.recv(4)
	if len(header) < 4:
		raise RuntimeError("RCON connection closed")
	length = struct.unpack("<i", header)[0]
	data = b""
	while len(data) < length:
		chunk = sock.recv(length - len(data))
		if not chunk:
			raise RuntimeError("RCON connection closed")
		data += chunk
	request_id, kind = struct.unpack("<ii", data[:8])
	return request_id, kind, data[8:-2].decode("utf-8", "replace")


def rcon(password: str, command: str) -> str:
	"""Log in and run one server command."""
	with socket.create_connection(("127.0.0.1", 25575), timeout=10) as sock:
		sock.sendall(packet(1, 3, password))
		request_id, _kind, _body = recv_packet(sock)
		if request_id == -1:
			raise RuntimeError("RCON login failed")
		sock.sendall(packet(2, 2, command))
		_request_id, _kind, body = recv_packet(sock)
		return body


def wait_until_ready() -> None:
	"""Wait until Paper has finished starting."""
	for _ in range(60):
		if LOG.exists() and "Done (" in LOG.read_text(encoding="utf-8", errors="replace"):
			time.sleep(2)
			return
		time.sleep(1)
	raise RuntimeError("server did not finish starting")


def main() -> None:
	"""Patch the map configs. The caller restarts the server and then sends the command."""
	patch_maps()
	password = enable_rcon()
	Path("/tmp/rcon-password").write_text(password, encoding="utf-8")
	Path("/tmp/rcon-password").chmod(0o600)
	size = LOG.stat().st_size if LOG.exists() else 0
	Path("/tmp/log-size").write_text(str(size), encoding="utf-8")
	print("configs ready")


if __name__ == "__main__":
	main()
