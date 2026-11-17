"""List anvil-related classes inside the Paper server jar."""

import zipfile

jar = "/opt/minecraft/versions/26.3/paper-26.3.jar"
with zipfile.ZipFile(jar) as zf:
    for name in zf.namelist():
        lower = name.lower()
        if "anvil" in lower and name.endswith(".class"):
            print(name)
