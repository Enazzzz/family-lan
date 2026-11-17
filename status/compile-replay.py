#!/usr/bin/env python3
"""Compile the Paper 26.3 version fix into a copy of AdvancedReplay."""

import shutil
import subprocess
from pathlib import Path

source = Path("/tmp/lan-setup/VersionUtil.java")
classes = Path("/tmp/lan-setup/replay-classes")
original = Path("/tmp/lan-setup/AdvancedReplay.jar")
fixed = Path("/tmp/lan-setup/AdvancedReplay-fixed.jar")
if classes.exists():
	shutil.rmtree(classes)
classes.mkdir(parents=True)
classpath = ":".join([
	"/opt/minecraft/libraries/io/papermc/paper/paper-api/26.3.build.244-stable/paper-api-26.3.build.244-stable.jar",
	"/opt/minecraft/libraries/net/kyori/adventure-api/5.2.0/adventure-api-5.2.0.jar",
	"/tmp/jetbrains-annotations.jar",
])
compiled = subprocess.run(
	[
		"javac",
		"--release",
		"17",
		"-cp",
		classpath,
		"-d",
		str(classes),
		str(source),
	],
	capture_output=True,
	text=True,
)
print(compiled.stdout)
print(compiled.stderr)
if compiled.returncode != 0:
	raise SystemExit(compiled.returncode)
shutil.copy2(original, fixed)
updated = subprocess.run(
	["jar", "uf", str(fixed), "me/jumper251/replay/utils/VersionUtil.class", "me/jumper251/replay/utils/VersionUtil$VersionEnum.class"],
	cwd=classes,
	capture_output=True,
	text=True,
)
print(updated.stdout)
print(updated.stderr)
if updated.returncode != 0:
	raise SystemExit(updated.returncode)
print("fixed", fixed.stat().st_size)
