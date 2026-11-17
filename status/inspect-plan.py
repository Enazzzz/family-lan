#!/usr/bin/env python3
"""Show Plan's tables and whether its web API can list recent players."""

import sqlite3
import urllib.request
from pathlib import Path


def main() -> None:
	"""Print the session schema and a few API status codes."""
	db = Path("/opt/minecraft/plugins/Plan/database.db")
	print("mode", oct(db.stat().st_mode & 0o777))
	uri = "file:" + str(db) + "?mode=ro"
	con = sqlite3.connect(uri, uri=True)
	tables = [row[0] for row in con.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY 1")]
	print("tables", ", ".join(tables))
	for name in tables:
		if "session" in name or name.endswith("users") or "user" == name:
			cols = [row[1] for row in con.execute(f"PRAGMA table_info({name})")]
			print(name, ",".join(cols))
	for path in ("/", "/v1/players", "/server", "/players"):
		url = "http://127.0.0.1:8804" + path
		try:
			with urllib.request.urlopen(url, timeout=3) as response:
				body = response.read(120)
				print(path, response.status, body[:80])
		except Exception as error:
			print(path, type(error).__name__, error)


if __name__ == "__main__":
	main()
