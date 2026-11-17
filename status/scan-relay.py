"""Print relay.go lines that mention logging or candidate rewriting."""

from pathlib import Path

text = Path("/tmp/lan-setup/relay.go").read_text(encoding="utf-8")
needles = ("log.", "candidate", "advertise", "rewrite", "error", "127.0.0.1")
for number, line in enumerate(text.splitlines(), 1):
	low = line.lower()
	if any(needle in low for needle in needles):
		print(f"{number}:{line}")
