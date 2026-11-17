"""Ask the LAN announcer if it is advertising a world."""

import hashlib
import hmac
import socket

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes


def key() -> bytes:
	"""Return the discovery key from the little-endian constant."""
	return hashlib.sha256((0xDEADBEEF).to_bytes(8, "little")).digest()


def encrypt(plain: bytes) -> bytes:
	"""AES-256-ECB with PKCS7 padding."""
	pad = 16 - (len(plain) % 16)
	buf = plain + bytes([pad]) * pad
	cipher = Cipher(algorithms.AES(key()), modes.ECB())
	worker = cipher.encryptor()
	return worker.update(buf) + worker.finalize()


def decrypt(data: bytes) -> bytes:
	"""Undo the discovery padding."""
	cipher = Cipher(algorithms.AES(key()), modes.ECB())
	worker = cipher.decryptor()
	buf = worker.update(data) + worker.finalize()
	pad = buf[-1]
	return buf[:-pad]


def request() -> bytes:
	"""Build a discovery request from sender 1."""
	plain = bytes([20, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0])
	tag = hmac.new(key(), plain, hashlib.sha256).digest()
	return tag + encrypt(plain)


def main() -> None:
	"""Send one request to the announcer and print the reply type."""
	sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
	sock.settimeout(2)
	sock.sendto(request(), ("127.0.0.1", 7551))
	try:
		data, addr = sock.recvfrom(4096)
	except TimeoutError:
		print("no reply")
		return
	plain = decrypt(data[32:])
	packet_id = int.from_bytes(plain[2:4], "little")
	print("reply", addr, "bytes", len(data), "id", packet_id)


if __name__ == "__main__":
	main()
