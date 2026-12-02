# Firewall ownership findings

Live boot owner: /etc/systemd/system/nuxel-firewall.service -> /usr/bin/nuxel-firewall.sh. Its SHA256 matches tools/s10plus/a33/nuxel-firewall.sh, not the stale configs/nftables copy. Another Python backend exists, but its source incorrectly asserts nftables absence on S10+ and reports no per-app support; do not activate it based on comments.

Observed nft tables: nuxel_app_firewall, nuxel_raw, nuxel_system, nuxel_log, nuxel_vpn_egress, nuxel_ifaces, nuxel_console_guard. Dynamic CLAT exceptions are inside nuxel_app_firewall; preserving only static templates would discard them. Existing IPv6 legacy NAT owns CLAT SNAT. firewalld/nftables units are inactive; no active competing firewalld established.

Input priorities -200 guard, -150 interface policy, -100 application policy and -50 log mean an accept in one chain does not bypass a later drop. ZeroTier trust must be integrated into every restrictive path using actual authorized membership, not zt* wildcards. Current membership is private and OK; exact interface is ztly5zthnf.

No consolidation deployed. Before mutation: prepare scoped atomic forward/rollback transactions, validate with nft -c, arm independent timed rollback BEFORE apply, verify fresh ZeroTier/USB SSH, then cancel timer. Existing loader does not meet these requirements.
