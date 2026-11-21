# Live server inventory

Pulled from the house host. LAN-only; do not expose management secrets or SSH credentials in git.

## Host

- Ubuntu (`richese`), OpenJDK **25.0.5.1** (Java4Shell patch)
- Daily `family-update.timer` at 12:00 UTC: security packages, then Minecraft restart if Java changed or on Monday
- Root: `/opt/minecraft`
- systemd user: `minecraft`
- Service: `minecraft.service` (after `lan-ready.service`)

## Paper / JVM

- Paper **26.3**, API `26.3.build.244-stable`
- Launcher: `/opt/minecraft/paper.jar` → `versions/26.3/paper-26.3.jar`
- Protocol 777, world version 5023
- Heap: `-Xms5G -Xmx6G`, G1GC (Aikar-style flags in the unit file)
- World folder: `world` (LevelName `world`). Keep `world-throwaway` untouched.
- Restore procedure: [RESTORE.md](RESTORE.md). Drill unpacks to `world-restore-drill`. Live restore needs `FAMILY_RESTORE_LIVE=YES`.

## `server.properties` (high signal)

- `online-mode=false` (Floodgate)
- `allow-flight=true`
- `view-distance=10`, `simulation-distance=6`
- `difficulty=easy`, `gamemode=survival`, `max-players=20`
- Port `25565`, whitelist off, RCON off

## Bedrock

- Custom **Geyser-Spigot** from [`geyser-splitscreen`](https://github.com/Enazzzz/geyser-splitscreen)
- Geyser waits for Mojang discovery before loading encryption; Java stays up if WAN is down
- Floodgate username prefix `.`
- UDP/TCP **19132** (RakNet), UDP **19133** (NetherNet)
- Transport `both`, signaling `builtin`, auth `floodgate`
- Packs under `plugins/Geyser-Spigot/packs/` (music, offhand HUD, custom discs, VR body)
- `bedrock-lan.service` → `bedrockproxy` for PS5 LAN discover on UDP **7551**

## Family plugins (sources under `status/`)

FamilyAnvil, FamilyBackup, FamilyBook, FamilyDesk, FamilyRails, GiveGrass, GiveKilldozer, IdleGuard (90s empty pause), LagProtection, OnePlayerSleep, VrBody

## Other plugins

BlueMap (`:8100`), Chunky, Backuper, DeadChest, GSit, LuckPerms, Plan (`:8804`), SkinsRestorer, ViaVersion / ViaBackwards / ViaRewind, Vivecraft, peyajCustomDisc, spark

## House services

| Unit | Role |
|------|------|
| `lan-ready` | Wait for LAN IP |
| `lan-status` | Status page on `192.168.0.227:8090` |
| `bedrock-lan` | PS5 LAN list |
| `minecraft-power` | Idle CPU profile |
| `lan-shutdown` | Save + power off |
| `family-update.timer` | Daily security upgrades + Minecraft bounce |

Desk HTTP is localhost `:8094` (`POST /chat`, `POST /command`).
