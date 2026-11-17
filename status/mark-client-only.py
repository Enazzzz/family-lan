"""Mark every mod client-only so this profile can join the Paper server."""
import re
import zipfile
from pathlib import Path

root = Path(r"C:\Users\Zanea\AppData\Roaming\ModrinthApp\profiles\Vanilla 26.3 (1)\mods")


def patch_text(text: str) -> str:
	"""Add clientSideOnly to each mod entry that does not already set it."""
	pieces = re.split(r"(?=\[\[mods\]\])", text)
	changed = False
	output = []
	for piece in pieces:
		if not piece.startswith("[[mods]]"):
			output.append(piece)
			continue
		header, _, rest = piece.partition("\n")
		next_header = re.search(r"\n\[", rest)
		body = rest if next_header is None else rest[: next_header.start()]
		tail = "" if next_header is None else rest[next_header.start() :]
		if re.search(r"clientSideOnly\s*=", body):
			output.append(piece)
			continue
		output.append(header + "\nclientSideOnly=true\n" + rest)
		changed = True
	if not changed:
		return text
	return "".join(output)


for jar_path in sorted(root.glob("*.jar")):
	with zipfile.ZipFile(jar_path) as archive:
		names = [
			name
			for name in archive.namelist()
			if name.endswith("neoforge.mods.toml") or name.endswith("mods.toml")
		]
		if not names:
			continue
		originals = {name: archive.read(name) for name in names}
		updated = {}
		for name, data in originals.items():
			text = data.decode("utf-8")
			patched = patch_text(text)
			if patched != text:
				updated[name] = patched.encode("utf-8")
		if not updated:
			continue
		temporary = jar_path.with_suffix(".jar.tmp")
		with zipfile.ZipFile(jar_path) as source, zipfile.ZipFile(temporary, "w") as target:
			for info in source.infolist():
				payload = updated.get(info.filename, source.read(info.filename))
				target.writestr(info, payload)
	temporary.replace(jar_path)
	print("patched", jar_path.name)
