# Networking tooling

Recovered networking diagnostics and carefully scoped policy helpers.

## Tools

- `nuxel-wifi-diag.sh` — Wi-Fi diagnostics.
- `nuxel-zerotier-trust.py` — computes narrowly scoped nftables exceptions for authorized ZeroTier interfaces; **dry-run by default** and applies only with explicit `--apply`.
- Other networking diagnostics and roadmap material are listed in the tooling inventory.

## Safety and dependencies

Do not run firewall, interface, DHCP/DNS, or routing helpers without a separate authorization and a reviewed rollback plan. The ZeroTier helper requires `zerotier-cli` and `nft`; no network change was made by the rescue.
