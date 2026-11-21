# Restore a world backup

Backups are local zips under `/opt/minecraft/plugins/Backuper/Backups`, named `dd-MM-yyyy HH-mm-ss.zip`. FamilyBackup asks Backuper to write them. The zip root is the `world/` folder (overworld plus nether/end dimensions).

`world-throwaway` is never used for restore. Leave it alone.

## List copies

On the host:

```bash
sudo python3 /usr/local/sbin/family-restore.py list
```

Newest is first. The status page also shows the latest zip.

## Drill (practice, safe)

Minecraft stays up. The live `world` folder is not moved. Unpack goes to `/opt/minecraft/world-restore-drill`.

```bash
sudo python3 /usr/local/sbin/family-restore.py drill
# or a named zip:
sudo python3 /usr/local/sbin/family-restore.py drill --zip '21-11-2026 06-10-42.zip'
```

Success prints `drill_ok` and a file count. You can delete `world-restore-drill` afterward; it is only a check.

## Live restore (real)

This stops Minecraft, renames `world` to `world-before-restore-TIMESTAMP`, unpacks the zip into `world`, and starts Minecraft again. If unpack fails, the previous `world` is moved back.

Nobody should be building. If someone is online, House chat warns and waits 10 seconds.

```bash
sudo FAMILY_RESTORE_LIVE=YES python3 /usr/local/sbin/family-restore.py live
# named zip:
sudo FAMILY_RESTORE_LIVE=YES python3 /usr/local/sbin/family-restore.py live --zip '18-11-2026 07-01-42.zip'
```

After it is back:

- Status page `:8090` should show the world up.
- `world-throwaway` must still exist.
- `world-before-restore-*` is the copy from before the restore. Delete it only when you are sure the restored world is right.

Do not run live restore as a test. Use `drill`.
