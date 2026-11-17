"""Install the corrected music overlay and rebuild the pack."""
from pathlib import Path
import runpy

script = Path("/tmp/lan-setup/disc-sound-fix.py").read_bytes().replace(b"\r\n", b"\n")
target = Path("/usr/local/sbin/disc-sound-fix.py")
target.write_bytes(script)
target.chmod(0o755)
runpy.run_path(str(target), run_name="__main__")
