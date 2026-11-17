#!/usr/bin/env python3
"""Print which probe calls are deprecated."""

import subprocess
from pathlib import Path

args = Path("/tmp/probe-javac.args").read_text(encoding="utf-8")
out = Path("/tmp/probe-lint-args")
out.write_text("-Xlint:deprecation\n" + args, encoding="utf-8")
subprocess.run(
	["/usr/lib/jvm/java-25-openjdk-amd64/bin/javac", "@" + str(out)],
	check=False,
)
