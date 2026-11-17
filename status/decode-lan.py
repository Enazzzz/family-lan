"""Decode one LAN discovery reply and print the advertised nonce."""

import hashlib
import hmac
import socket

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes


def key() -> bytes:
	"""Discovery key from the little-endian constant."""
	return hashlib.sha256((0xDEADBEEF).to_bytes(8, "little")).digest()


def encrypt(plain: bytes) -> bytes:
	"""AES-256-ECB with PKCS7 padding."""
	pad = 16 - (len(plain) % 16)
	buf = plain + bytes([pad]) * pad
	worker = Cipher(algorithms.AES(key()), modes.ECB()).encryptor()
	return worker.update(buf) + worker.finalize()


def decrypt(data: bytes) -> bytes:
	"""Undo discovery padding."""
	worker = Cipher(algorithms.AES(key()), modes.ECB()).decryptor()
	buf = worker.update(data) + worker.finalize()
	pad = buf[-1]
	return buf[:-pad]


def request() -> bytes:
	"""Discovery request from sender 1."""
	plain = bytes([20, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0])
	tag = hmac.new(key(), plain, hashlib.sha256).digest()
	return tag + encrypt(plain)


def take_varuint(data: bytes, index: int) -> tuple[int, int]:
	"""Read one unsigned varint."""
	value = 0
	shift = 0
	while True:
		byte = data[index]
		index += 1
		value |= (byte & 0x7F) << shift
		if byte & 0x80 == 0:
			return value, index
		shift += 7


def take_string(data: bytes, index: int) -> tuple[str, int]:
	"""Read one length-prefixed string."""
	length, index = take_varuint(data, index)
	text = data[index:index + length].decode("utf-8")
	return text, index + length


def main() -> None:
	"""Print the level name and nonce from the announcer."""
	sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
	sock.settimeout(2)
	sock.sendto(request(), ("127.0.0.1", 7551))
	packet, _addr = sock.recvfrom(4096)
	plain = decrypt(packet[32:])
	body = plain[20:]
	length = int.from_bytes(body[:4], "little")
	encoded = bytes.fromhex(body[4:4 + length].decode())
	index = 1
	name, index = take_string(encoded, index)
	_protocol, index = take_varuint(index and 0 or 0, 0) if False else take_varuint(encoded, index)
	version, index = take_string(encoded, index)
	level, index = take_string(encoded, index)
	for _ in range(3):
		_, index = take_varuint(encoded, index)
	index += 4
	nonce, index = take_string(encoded, index)
	print("name", name)
	print("version", version)
	print("level", level)
	print("nonce", nonce)


if __name__ == "__main__":
	main()
