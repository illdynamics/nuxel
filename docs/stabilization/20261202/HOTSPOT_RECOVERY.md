# Hotspot investigation

nuxel-hotspot.service is enabled but failed during boot with 'no IPv4 default route to share' / NO_UPLINK. At observation, wlan0 and nuxclat default routes exist. This establishes startup timing failure, not successful client operation.

Live helper differs from repository: it excludes overlay uplinks and adds DHCP/DNS input exceptions. Preserve this uncommitted deployed work. Historical persistence candidates are 1cfe1736 and 2e58d941; interface-order fixes c4de7fcc/c279aa5f.

Tracked helper tries nftables NAT then falls back to dedicated legacy iptables chains. The running kernel rejects nftables NAT. Enabling this fallback as the final architecture would conflict with the mission. No hotspot restart, credentials change, client disruption or false client-count assertion performed.

All DHCP/DNS/internet client checks, association-based blue/green icon transitions and reboot restoration: NOT_RUN. Await scope decision on kernel/NAT incompatibility and actual client participation.

## Continuation evidence, 2026-12-02 evening

Still enabled but failed with NO_UPLINK at boot. Existing helper includes legacy NAT fallback and differs from tracked source; it was not overwritten. Current uplinks exist, but strict nftables NAT requirement cannot be satisfied by this kernel. No hotspot client, blue/green transition or reboot persistence PASS is claimed.
