"""Print recent server stall lines."""
from pathlib import Path
log = Path("/opt/minecraft/logs/latest.log").read_text(encoding="utf-8", errors="replace").splitlines()
keys = ("Can't keep up", "overloaded", "ms behind")
hits = [line for line in log if any(k in line for k in keys)]
print("stalls", len(hits))
for line in hits[-15:]:
    print(line)
