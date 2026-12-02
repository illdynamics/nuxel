# Per-application firewall limits

meta cgroup expression syntax is supported by the live kernel. This is not proof of working identities. /sys/fs/cgroup is cgroup2; no v1 net_cls mount was observed, net_cls hierarchy is 0, and nuxel-permd is inactive. Existing native launch paths and shared PWA processes need identity verification.

Observed output base policy is accept, with classid allow rules and no demonstrated blocked-app rule. Therefore a default-drop comment is false for the actual ruleset. Unknown/unclassified applications currently reach the accept policy; independent enforcement has not been demonstrated.

Distinct-identity allow/deny, policy changes, restarts, reload and reboot: NOT_RUN. Do not claim per-app isolation from successful nft -c. Dedicated UID or net_cls changes would require careful compatibility work rather than an experimental redesign. Trusted authorized ZeroTier should intentionally precede covered per-app restrictions, but full exception is not implemented yet.

## Continuation evidence, 2026-12-02 evening

No end-to-end application isolation claim. Current v2 mount does not establish a v1 net_cls identity hierarchy; expression acceptance alone is insufficient. Existing app-deny removes accepts while output defaults to accept, so reliable blocking remains unresolved. No global deny/accept workaround was introduced. Distinct-identity allow/deny and persistence acceptance BLOCKED/NOT_RUN.
