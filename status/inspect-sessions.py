#!/usr/bin/env python3
"""Show recent Plan sessions and whether the status account can read them."""

import os
import sqlite3
import subprocess
from pathlib import Path


def main() -> None:
	"""Print directory access and the newest play sessions."""
	db = Path("/opt/minecraft/plugins/Plan/database.db")
	for path in (db, *db.parents):
		if path.as_posix() == "/":
			break
		mode = path.stat().st_mode & 0o777
		print(oct(mode), path)
		if path == Path("/opt"):
			break
	uri = "file:" + str(db) + "?mode=ro"
	con = sqlite3.connect(uri, uri=True)
	rows = con.execute(
		"""
		SELECT u.name, s.session_start, s.session_end, s.afk_time
		FROM plan_sessions s
		JOIN plan_users u ON u.id = s.user_id
		ORDER BY s.session_start DESC
		LIMIT 8
		"""
	).fetchall()
	print("rows", len(rows))
	for row in rows:
		print(row)
	probe = subprocess.run(
		["runuser", "-u", "status", "--", "python3", "-c", "print(open('/opt/minecraft/plugins/Plan/database.db','rb').read(16))"],
		capture_output=True,
		text=True,
		check=False,
	)
	print("status-read", probe.returncode, probe.stdout.strip(), probe.stderr.strip())


if __name__ == "__main__":
	main()
