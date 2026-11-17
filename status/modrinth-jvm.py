"""Show the Vanilla 26.3 profile JVM settings stored by Modrinth."""
import sqlite3

db = sqlite3.connect(r"C:\Users\Zanea\AppData\Roaming\ModrinthApp\app.db")
tables = db.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
print("tables", tables)
for name in ("instances", "instance_launch_overrides", "settings"):
    cols = db.execute(f"PRAGMA table_info({name})").fetchall()
    print(name, " ".join(col[1] for col in cols))
print("--- instances ---")
for row in db.execute("SELECT id, name, path FROM instances"):
    print(row)
print("--- overrides ---")
for row in db.execute("SELECT * FROM instance_launch_overrides"):
    print(row)
print("--- global args ---")
print(db.execute("SELECT extra_launch_args, mc_memory_max FROM settings").fetchone())
