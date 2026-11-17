#!/usr/bin/env python3
"""Second-pass checks: DNS override, Bedrock ping, page, and join port.

Run on the Minecraft host. It only reads and sends discovery packets.
"""

import json
import socket
import struct
import time
import urllib.error
import urllib.request
from pathlib import Path

PAGE = "http://192.168.0.227:8090"
DNS = "192.168.0.227"
MAGIC = bytes.fromhex("00ffff00fefefefefdfdfdfd12345678")
GAME_PORT = 25565


def dns_a(name: str) -> list[str]:
	"""Ask the LAN resolver for one A record and return the addresses."""
	tid = b"\xab\xcd"
	header = tid + b"\x01\x00\x00\x01\x00\x00\x00\x00\x00\x00"
	labels = b"".join(bytes([len(part)]) + part.encode() for part in name.split(".")) + b"\x00"
	message = header + labels + b"\x00\x01\x00\x01"
	sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
	sock.settimeout(2)
	sock.sendto(message, (DNS, 53))
	data, _ = sock.recvfrom(512)
	if data[:2] != tid:
		raise SystemExit(f"dns {name}: unexpected reply")
	answers = struct.unpack(">H", data[6:8])[0]
	offset = 12
	while data[offset] != 0:
		offset += data[offset] + 1
	offset += 5
	found = []
	for _ in range(answers):
		if data[offset] & 0xC0 == 0xC0:
			offset += 2
		else:
			while data[offset] != 0:
				offset += data[offset] + 1
			offset += 1
		kind, _cls, _ttl, length = struct.unpack(">HHIH", data[offset:offset + 10])
		offset += 10
		body = data[offset:offset + length]
		offset += length
		if kind == 1 and length == 4:
			found.append(".".join(str(byte) for byte in body))
	return found


def raknet_pong() -> str:
	"""Send a Bedrock unconnected ping and return the server's identity string."""
	packet = b"\x01" + struct.pack(">q", int(time.time() * 1000)) + MAGIC + struct.pack(">q", 123456)
	sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
	sock.settimeout(2)
	sock.sendto(packet, (DNS, 19132))
	data, _ = sock.recvfrom(2048)
	if not data or data[0] != 0x1C:
		raise SystemExit(f"raknet: expected pong, got {data[:1].hex() if data else 'nothing'}")
	magic_at = data.find(MAGIC)
	if magic_at < 0:
		raise SystemExit("raknet: pong had no magic")
	rest = data[magic_at + len(MAGIC):]
	length = struct.unpack(">H", rest[:2])[0]
	return rest[2:2 + length].decode("utf-8", "replace")


def time_wait() -> int:
	"""Count short-lived leftovers aimed at the Java join port."""
	target = f"{GAME_PORT:04X}"
	count = 0
	for name in ("tcp", "tcp6"):
		path = Path("/proc/net") / name
		try:
			lines = path.read_text(encoding="utf-8").splitlines()[1:]
		except OSError:
			continue
		for line in lines:
			parts = line.split()
			if len(parts) < 4 or parts[3] != "06":
				continue
			local_port = parts[1].rsplit(":", 1)[-1]
			remote_port = parts[2].rsplit(":", 1)[-1]
			if local_port.upper() == target or remote_port.upper() == target:
				count += 1
	return count


def http(path: str, method: str = "GET") -> tuple[int, bytes]:
	"""Fetch one path from the status page."""
	request = urllib.request.Request(PAGE + path, method=method)
	try:
		with urllib.request.urlopen(request, timeout=5) as response:
			return response.status, response.read()
	except urllib.error.HTTPError as error:
		return error.code, error.read()


def main() -> None:
	"""Print one line per check. A failed check stops the run."""
	for name in ("mco.lbsg.net", "play.lbsg.net"):
		addresses = dns_a(name)
		if addresses != ["192.168.0.227"]:
			raise SystemExit(f"FAIL dns {name}: {addresses}")
		print(f"ok dns {name}")
	identity = raknet_pong()
	if "MCPE" not in identity and ";" not in identity:
		raise SystemExit(f"FAIL raknet: {identity!r}")
	print(f"ok raknet {identity.split(';')[0]}")
	before = time_wait()
	for _ in range(8):
		status, _body = http("/api/status")
		if status != 200:
			raise SystemExit(f"FAIL api burst: {status}")
	time.sleep(1)
	after = time_wait()
	print(f"ok api burst time_wait {before} -> {after}")
	if after - before > 3:
		raise SystemExit("FAIL status page opened too many join-port connections")
	status, page = http("/")
	if status != 200 or b"lan-status 2" not in page:
		raise SystemExit(f"FAIL page marker: {status}")
	print("ok page marker")
	status, _body = http("/nope")
	if status != 404:
		raise SystemExit(f"FAIL missing path: {status}")
	print("ok missing path")
	status, _body = http("/", "POST")
	if status != 405:
		raise SystemExit(f"FAIL post: {status}")
	print("ok post rejected")
	status, body = http("/api/status")
	data = json.loads(body)
	game = data.get("minecraft") or {}
	print(
		"ok snapshot",
		"state=" + str(game.get("state")),
		"idle=" + str(game.get("idle")),
		"online=" + str((game.get("players") or {}).get("online")),
		"rss=" + str((game.get("process") or {}).get("rss")),
	)


if __name__ == "__main__":
	main()
