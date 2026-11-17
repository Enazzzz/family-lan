# Family LAN Minecraft

Home-LAN Paper world so PS5 Bedrock (and Java) can play together without a Realm.

## Repos

| Repo | What |
|------|------|
| **this one** (`family-lan`) | Paper plugins, status page, systemd units, DNS helpers, Bedrock resource-pack sources |
| [`geyser-splitscreen`](https://github.com/Enazzzz/geyser-splitscreen) | Geyser fork (splitscreen, Java-like offhand, minecart/anvil/HUD patches) |

The Mojang Bedrock dedicated-server binary and its stock packs are **not** in git. The live world lives on the house Ubuntu host only.

## Layout

```
docs/           Server inventory and ops notes
status/         Plugin sources, install scripts, systemd units, pack sources
dns/            LAN DNS helpers
geyser-splitscreen/   Local checkout of the Geyser fork (ignored here; own remote)
```

## Live stack (short)

- Host: Ubuntu at `192.168.0.227`
- Paper **26.3** build **244**, Java **25**, heap 5–6G G1
- Geyser + Floodgate (prefix `.`), Bedrock `19132` / NetherNet `19133`
- Status page `:8090`, desk `:8094`, BlueMap `:8100`
- See [docs/SERVER.md](docs/SERVER.md)

## Build notes

- Family plugins compile on the host against Paper API (`status/compile-*.py`, `status/install-*.py`).
- Geyser: build in the `geyser-splitscreen` repo with `./gradlew :spigot:shadowJar`.
