"""Install the biome music list and rebuild the pack clients download."""
import os
import pwd
import runpy
import shutil

source = "/tmp/lan-setup/family-music-sounds.json"
destination = "/opt/minecraft/family-music/assets/minecraft/sounds.json"
shutil.copy(source, destination)
account = pwd.getpwnam("minecraft")
os.chown(destination, account.pw_uid, account.pw_gid)
runpy.run_path("/usr/local/sbin/disc-sound-fix.py", run_name="__main__")
print("music list installed")
