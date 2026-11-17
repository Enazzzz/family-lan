"""Show how the disc plugin notices a new resource pack."""
import re
import zipfile

jar = zipfile.ZipFile("/opt/minecraft/plugins/peyajCustomDisc.jar")
for name in (
	"com/peyaj/jukeboxweb/pack/PackUpdater.class",
	"com/peyaj/jukeboxweb/pack/PackGenerator.class",
):
	text = jar.read(name).decode("latin1")
	strings = re.findall(r"[\x20-\x7e]{6,}", text)
	print("FILE", name)
	for item in strings:
		print(" ", item)
