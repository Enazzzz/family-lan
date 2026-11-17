"""Print the frequencies this CPU will actually accept."""
from pathlib import Path

root = Path("/sys/devices/system/cpu")
cpu = root / "cpu0" / "cpufreq"
for name in (
	"scaling_driver",
	"scaling_governor",
	"scaling_available_governors",
	"cpuinfo_min_freq",
	"cpuinfo_max_freq",
	"scaling_min_freq",
	"scaling_max_freq",
	"scaling_cur_freq",
	"energy_performance_preference",
	"energy_performance_available_preferences",
):
	path = cpu / name
	if path.exists():
		print(name, path.read_text().strip())
pstate = root / "intel_pstate"
if pstate.exists():
	for path in sorted(pstate.iterdir()):
		if path.is_file():
			try:
				print("intel_pstate/" + path.name, path.read_text().strip())
			except OSError as error:
				print("intel_pstate/" + path.name, error)
print("model", Path("/proc/cpuinfo").read_text().split("model name")[1].split("\n")[0])
