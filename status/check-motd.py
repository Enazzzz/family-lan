#!/usr/bin/env python3
"""Show the server-list text Java and Bedrock are advertising."""

import json
import socket
import struct
import time
import urllib.request

MAGIC = bytes.fromhex("00ffff00fefefefefdfdfdfd12345678")


def raknet() -> str:
	"""Return the Bedrock unconnected-pong text."""
	packet = b"\x01" + struct.pack(">q", int(time.time() * 1000)) + MAGIC + struct.pack(">q", 123456)
	sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
	sock.settimeout(2)
	sock.sendto(packet, ("192.168.0.227", 19132))
	data, _ = sock.recvfrom(2048)
	magic_at = data.find(MAGIC)
	rest = data[magic_at + len(MAGIC):]
	length = struct.unpack(">H", rest[:2])[0]
	return rest[2:2 + length].decode("utf-8", "replace")


def main() -> None:
	"""Print the PS5 list text and the status page's week section."""
	identity = raknet()
	parts = identity.split(";")
	print("fields", len(parts))
	for index, part in enumerate(parts[:10]):
		print(index, repr(part))
	if len(parts) > 1:
		print("motd-codes", [hex(ord(char)) for char in parts[1]])
	with urllib.request.urlopen("http://192.168.0.227:8090/api/status", timeout=5) as response:
		data = json.loads(response.read().decode())
	people = (data.get("minecraft") or {}).get("players") or {}
	print("java", people.get("motd"))
	print("week", data.get("week"))
	page = urllib.request.urlopen("http://192.168.0.227:8090/", timeout=5).read()
	print("page-week", b"This week" in page and b"No one yet" in page and b"lan-status 3" in page)


if __name__ == "__main__":
	main()
