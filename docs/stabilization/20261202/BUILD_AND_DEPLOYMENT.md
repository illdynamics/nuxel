# Build/deployment ledger

No production component changed, built, installed, restarted or reloaded. No host build substituted for an on-handset build. Amp 0.2.7 package integrity verified on handset without reinstalling it.

New probe_device.py was streamed to handset python3 and executed there. It uses nft -c, rpm queries, findmnt and systemctl queries only, with bounded timeouts. Its output is committed as sanitized capability evidence. No running artifact corresponds to a repair in this checkpoint.

Live/source comparisons: auth.js, edge-lighting.js and api.py match; hotspot helper differs and must not be overwritten. Firewall executable matches tools copy and differs from configs copy. Further native statusbar/process hash verification remains pending.
