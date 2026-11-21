# Status / house tooling

Working copy of plugins and install scripts used on the Ubuntu host.

## Plugin sources

| File | Role |
|------|------|
| `FamilyAnvil.java` | Raise anvil cap; sync cost 39 for Java client |
| `FamilyRails.java` | Chest/hopper/furnace cart chunk loading + portal teleport |
| `FamilyDesk.java` | Local desk HTTP + House chat |
| `FamilyBackup.java` | Triggers Backuper while people play |
| `FamilyBook.java` | Family book helpers |
| `IdleGuard.java` | Pause world sim when empty |
| `GiveGrass.java` / `GiveKilldozer.java` | Fun give commands |
| `VrBody.java` | VR body mapping bridge |

Matching `*.yml` files are Bukkit `plugin.yml` descriptors. `compile-*.py` / `install-*.py` build and deploy on the host.

## Packs

- `offhand-hud/` — Bedrock resource pack source (Java offhand slot frame + stack count)
- Built `.mcpack` files are gitignored; zip from this folder when deploying

## Systemd units in this folder

`lan-status.service`, `bedrock-lan.service`, `minecraft-power.service`, `lan-shutdown.service`, `family-pack.service`, `family-update.timer`, disc-sound helpers

`family-restore.py` lists/drills/restores Backuper zips. Install as `/usr/local/sbin/family-restore.py`. See [docs/RESTORE.md](../docs/RESTORE.md).

## Status page

`lan-status.py` is the read-only page on `:8090`.
