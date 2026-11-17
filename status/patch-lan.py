"""Patch bedrockproxy so the LAN card carries Geyser's live join nonce."""

from pathlib import Path

root = Path("/tmp/lan-setup/bedrockproxy-0.3.1")
main = root / "main.go"
lan = root / "netherproxy" / "lan.go"

main_text = main.read_text(encoding="utf-8")
old_struct = """\tGameType   int32  `json:"gameType"`
}"""
new_struct = """\tGameType   int32  `json:"gameType"`
\tNonce      string `json:"nonce"`
}"""
if old_struct not in main_text:
	raise SystemExit("status struct not found")
main_text = main_text.replace(old_struct, new_struct, 1)

old_return = """\t\tConnectionType:        4,
\t}, nil
}"""
new_return = """\t\tNonce:                 status.Nonce,
\t\tConnectionType:        4,
\t}, nil
}"""
if old_return not in main_text:
	raise SystemExit("server data return not found")
main_text = main_text.replace(old_return, new_return, 1)

old_log = """\t\t\tlog.Printf("lan discovery bridge up: %s (network ID %s, experimental, trusted LAN only)", lanDiscover, bridge.NetworkID())
\t\t}"""
new_log = """\t\t\tlog.Printf("lan discovery bridge up: %s (network ID %s, experimental, trusted LAN only)", lanDiscover, bridge.NetworkID())
\t\t\tgo func() {
\t\t\t\tticker := time.NewTicker(2 * time.Second)
\t\t\t\tdefer ticker.Stop()
\t\t\t\tvar previous string
\t\t\t\tfor {
\t\t\t\t\tselect {
\t\t\t\t\tcase <-ctx.Done():
\t\t\t\t\t\treturn
\t\t\t\t\tcase <-ticker.C:
\t\t\t\t\t\tfresh, err := lanServerData(remote, lanAuth, lanProtocol, lanVersion)
\t\t\t\t\t\tif err != nil {
\t\t\t\t\t\t\tlog.Printf("lan refresh: %v", err)
\t\t\t\t\t\t\tcontinue
\t\t\t\t\t\t}
\t\t\t\t\t\tbridge.SetData(fresh)
\t\t\t\t\t\tif fresh.Nonce != previous {
\t\t\t\t\t\t\tprevious = fresh.Nonce
\t\t\t\t\t\t\tlog.Printf("lan nonce updated (%d hex chars)", len(fresh.Nonce))
\t\t\t\t\t\t}
\t\t\t\t\t}
\t\t\t\t}
\t\t\t}()
\t\t}"""
if old_log not in main_text:
	raise SystemExit("bridge log not found")
main_text = main_text.replace(old_log, new_log, 1)
main.write_text(main_text, encoding="utf-8")

lan_text = lan.read_text(encoding="utf-8")
old_notify = """func (b *LANBridge) NotifySignal(s *nethernet.Signal) bool {"""
new_notify = """// SetData replaces the world card, including the join nonce.
func (b *LANBridge) SetData(data discovery.ServerData) {
	b.listener.ServerData(&data)
}

func (b *LANBridge) NotifySignal(s *nethernet.Signal) bool {"""
if old_notify not in lan_text:
	raise SystemExit("notify func not found")
lan_text = lan_text.replace(old_notify, new_notify, 1)
old_offer = """\tcase nethernet.SignalTypeOffer:"""
new_offer = """\tcase nethernet.SignalTypeOffer:
\t\tlog.Printf("lan offer from network %s connection %d", s.NetworkID, s.ConnectionID)"""
if old_offer not in lan_text:
	raise SystemExit("offer case not found")
lan_text = lan_text.replace(old_offer, new_offer, 1)
if "\"log\"" not in lan_text:
	lan_text = lan_text.replace("\t\"fmt\"\n", "\t\"fmt\"\n\t\"log\"\n", 1)
lan.write_text(lan_text, encoding="utf-8")
print("patched")
