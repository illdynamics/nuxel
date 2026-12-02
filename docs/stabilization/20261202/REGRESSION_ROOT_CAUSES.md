# Findings and uncertainty

Confirmed by actual kernel/configuration:

1. CONFIG_NFT_CHAIN_NAT_IPV4 and CONFIG_NFT_CHAIN_NAT_IPV6 are unset. Valid nft -c probes fail with ENOENT for ip/ip6/inet NAT. Kernel filtering works; this is not absence of nftables.
2. Legacy IPv6 SNAT is currently used for the working LTE CLAT path. Removing it would endanger protected LTE.
3. nuxel_ifaces input runs at -150 and drops client-interface traffic before nuxel_app_firewall at -100 can evaluate its service exceptions. A separate earlier accept-only guard does not override subsequent drops.
4. Final input policy lacks active DHCP/DNS tethering exceptions at capture time. ZeroTier's earlier full accept is narrowed by a later wildcard TCP-only rule. Authorized membership itself is OK.
5. The live loader deletes tables in separate commands before loading its replacement; rollback reloads a full snapshot without replacing its objects. Neither is the requested atomic, scoped transaction.
6. Hotspot boot failed explicitly with NO_UPLINK; enabled state is still persisted. Its live helper differs from tracked source, including scoped input-hole code. No blanket restoration is safe.
7. Lockscreen auth explicitly substitutes PIN for an unknown provider response. This predates the reported regression; the cause of the delayed status response remains unmeasured.
8. The media visibility predicate checks only whether the lockscreen is displayed, not the auth panel or display power; its asynchronous status response also lacks a visibility recheck.
9. Phone's preferred launcher identity org.nuxel.Dialer differs from the trusted launch-table key nuxel-dialer. This is a source-level defect candidate; live launch-path reproduction is outstanding.
10. Mobile canonical model has mobile=unknown, mobile_data=true and signal=1; the native topbar regards only mobile=registered as connected. Do not invent a signal value.

Edge FX and Wi-Fi visual failure causes are not established. No evidence that nftables filters D-Bus or Unix sockets. No production fix was applied in this checkpoint.

## Continuation evidence, 2026-12-02 evening

Confirmed and repaired in this continuation: unknown-auth fallback to PIN; media predicate missing auth/display state and asynchronous recheck; Phone preferred-ID mismatch; non-atomic firewall delete/load and unsafe snapshot merge; incomplete authorized ZeroTier trust; missing read-only PS-status forwarding and quoted busctl keys; CS/PS registration conflation. Initial CLAT preservation reversed ordering on reload; corrected and retested. Auth provider latency, missing valid LTE signal, Edge FX visibility, hotspot client/persistence and per-app isolation remain unresolved.
