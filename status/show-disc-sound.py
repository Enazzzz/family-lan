"""Disassemble getPackHash."""
import subprocess

result = subprocess.run(
	["javap", "-c", "-p", "-classpath", "/opt/minecraft/plugins/peyajCustomDisc.jar", "com.peyaj.jukeboxweb.pack.PackGenerator"],
	capture_output=True,
	text=True,
)
lines = result.stdout.splitlines()
for index, line in enumerate(lines):
	if "getPackHash" in line or "sha1" in line.lower() or "SHA-1" in line or "MessageDigest" in line:
		print(f"{index}: {line}")
