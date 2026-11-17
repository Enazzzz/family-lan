#!/usr/bin/env python3
"""Wait for Paper to finish booting, then ask BlueMap to render."""

import socket
import struct
import time
from pathlib import Path

LOG = Path("/opt/minecraft/logs/latest.log")
PASSWORD = Path("/tmp/rcon-password").read_text(encoding="utf-8").strip()
START_SIZE = int(Path("/tmp/log-size").read_text(encoding="utf-8").strip())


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


def rcon(command: str) -> str:
	"""Log in and run one server command."""
	with socket.create_connection(("127.0.0.1", 25575), timeout=10) as sock:
		sock.sendall(packet(1, 3, PASSWORD))
		request_id, _kind, _body = recv_packet(sock)
		if request_id == -1:
			raise RuntimeError("RCON login failed")
		sock.sendall(packet(2, 2, command))
		_request_id, _kind, body = recv_packet(sock)
		return body


def wait_until_ready() -> None:
	"""Wait until this boot has printed Done."""
	for _ in range(90):
		if LOG.exists() and LOG.stat().st_size > START_SIZE:
			fresh = LOG.read_bytes()[START_SIZE:].decode("utf-8", "replace")
			if "Done (" in fresh:
				time.sleep(3)
				return
		time.sleep(1)
	raise RuntimeError("server did not finish starting")


def main() -> None:
	"""Start a full map update and print BlueMap's reply."""
	print(rcon("bluemap"))


if __name__ == "__main__":
	main()
