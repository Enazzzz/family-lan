#!/usr/bin/env python3
"""Serve the Java model pack to computers on the home network."""

import functools
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

DIRECTORY = "/var/lib/family-pack"
ADDRESS = ("192.168.0.227", 8091)


def main() -> None:
	"""Bind the pack folder to the LAN address only."""
	handler = functools.partial(SimpleHTTPRequestHandler, directory=DIRECTORY)
	server = ThreadingHTTPServer(ADDRESS, handler)
	server.serve_forever()


if __name__ == "__main__":
	main()
