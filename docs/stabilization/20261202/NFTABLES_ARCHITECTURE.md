# Measured nftables capability and blocker

Filtering is supported: CONFIG_NF_TABLES=y, CONFIG_NF_TABLES_INET=y, nft list ruleset succeeds, and meta cgroup/meta skuid filter expressions pass nft -c.

NAT is not supported by this running kernel: CONFIG_NFT_CHAIN_NAT_IPV4 and CONFIG_NFT_CHAIN_NAT_IPV6 are unset. Correctly terminated ip, ip6 and inet NAT probe transactions each fail with ENOENT. Initial exploratory probes had syntax errors; they were corrected and are not used as capability evidence. Reproducible corrected evidence is CAPABILITY_PROBES.json and tests/stabilization/20261202/probe_device.py.

A userspace nft upgrade or an iptables-nft frontend cannot supply these missing kernel hooks. Current iptables is explicitly legacy; existing CLAT IPv6 SNAT uses it. No kernel changes/flashes are authorized and no legacy-based replacement architecture is allowed. Consequently all-nftables NAT/tethering cannot be declared complete in this scope.

Preserve current LTE translation. Requested scoped exception for existing legacy NAT is pending; silence does not authorize it. No filter or NAT rule was applied by this mission.
