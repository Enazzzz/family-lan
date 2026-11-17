"""Find the Paper server jar that contains the anvil menu."""

from pathlib import Path

roots = [Path("/opt/minecraft"), Path("/opt/minecraft/libraries"), Path("/opt/minecraft/versions"), Path("/home/minecraft")]
for root in roots:
    if not root.exists():
        continue
    for jar in root.rglob("*.jar"):
        if jar.stat().st_size < 5_000_000:
            continue
        print(jar.stat().st_size, jar)
