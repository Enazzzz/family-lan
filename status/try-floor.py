"""Prove the cores accept an 800 MHz cap, then let the profile daemon take over again."""
import subprocess
import time
from pathlib import Path

cpu = Path("/sys/devices/system/cpu")
subprocess.run(["systemctl", "stop", "minecraft-power"], check=True)
try:
	for path in cpu.glob("cpu[0-9]*/cpufreq/scaling_max_freq"):
		path.write_text("800000", encoding="utf-8")
	time.sleep(3)
	freqs = []
	for path in sorted(cpu.glob("cpu[0-9]*/cpufreq/scaling_cur_freq")):
		freqs.append(int(path.read_text().strip()))
	print("capped_max", (cpu / "cpu0/cpufreq/scaling_max_freq").read_text().strip())
	print("cur", freqs)
finally:
	subprocess.run(["systemctl", "start", "minecraft-power"], check=True)
time.sleep(2)
print("restored_max", (cpu / "cpu0/cpufreq/scaling_max_freq").read_text().strip())
print(Path("/run/minecraft-power/mode.txt").read_text())
