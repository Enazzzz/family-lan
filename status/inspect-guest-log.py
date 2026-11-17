"""Show recent log lines that mention either guest name."""
from pathlib import Path

LOG = Path("/opt/minecraft/logs/latest.log")
text = LOG.read_text(encoding="utf-8", errors="replace")
lines = [line for line in text.splitlines() if "unicorn" in line.lower()]
print("matches", len(lines))
for line in lines[-40:]:
	print(line)
