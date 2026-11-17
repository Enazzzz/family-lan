"""Drop the Windows G1 flags so the existing ZGC flag is the one that runs."""
import json
from pathlib import Path

path = Path(r"C:\Users\Zanea\AppData\Roaming\ModrinthApp\meta\versions\26.3-26.3.0.101\26.3-26.3.0.101.json")
data = json.loads(path.read_text(encoding="utf-8"))
rules = data["arguments"]["default-user-jvm"]
for rule in rules:
    if not isinstance(rule, dict):
        continue
    value = rule.get("value")
    if isinstance(value, list) and any(item == "-XX:+UseG1GC" for item in value):
        print("before", value)
        rule["value"] = [item for item in value if not item.startswith("-XX:+UseG1GC") and not item.startswith("-XX:G1") and item != "-XX:MaxGCPauseMillis=50"]
        print("after", rule["value"])
path.write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")
print("wrote", path)
