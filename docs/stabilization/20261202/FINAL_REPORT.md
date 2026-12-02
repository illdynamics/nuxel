# NUXEL-STABILIZATION-01 — diagnostic checkpoint

Final mission status: **BLOCKED**.

This revision records investigation, a private rollback checkpoint and a read-only on-device probe. It does not contain production repairs. Mandatory stabilization has not been achieved.

The running kernel lacks nftables NAT hooks for IPv4 and IPv6; corrected actual-device nft -c probes fail with ENOENT. Existing LTE CLAT uses legacy IPv6 SNAT. The mission forbids kernel changes and a legacy-based replacement. A narrowly scoped exception for existing NAT was asked about, but no approval was received. Preserve the current path; do not silently substitute iptables or claim all-nftables operation.

## Recovery table

Candidate commits identify relevant history, not fresh physical proof. “Not changed” under build/deploy means no production work was attempted; these are not PASS results.

| Issue | Finding | Reference | Fixed | Built on device | Live deployed | Post-reboot verified |
|---|---|---|---|---|---|---|
| Pattern lock PIN-first flicker | Unknown-provider branch substitutes PIN; delay cause pending | 8a863049 candidate; fallback introduced 8a8e5bbb | No | Not changed | Not changed | NOT_RUN |
| Edge FX unlock animation | Unknown; morning handler still deployed | 8a863049 / 8914cb07 candidates | No | Not changed | Not changed | NOT_RUN |
| Phone not_native_or_unknown | Suspected preferred ID / trusted registry mismatch | Exact working revision unproven | No | Not changed | Not changed | NOT_RUN |
| Nuxel Amp initial lockscreen | Installed version correct; full integration unverified | 0a90b4a1 session-bus repair | No | Not changed | Not changed | NOT_RUN |
| Nuxel Amp visualization | Physical visibility unverified | 8cc47a4b widget introduction | No | Not changed | Not changed | NOT_RUN |
| Media hidden during authentication | Visibility predicate omits auth/display state | 8cc47a4b introduced widget | No | Not changed | Not changed | NOT_RUN |
| Mobile networking icon | Model unknown while mobile_data true; renderer requires registered | 08f5e001 candidate | No | Not changed | Not changed | NOT_RUN |
| Hotspot functionality | Boot NO_UPLINK; nft NAT kernel unsupported | 2e58d941 / c4de7fcc candidates | No | Not changed | Not changed | NOT_RUN |
| Hotspot blue/green icon | No live AP/client acceptance | e59eb572 candidate | No | Not changed | Not changed | NOT_RUN |
| Hotspot reboot persistence | Enabled but startup failed before uplink | 1cfe1736 candidate | No | Not changed | Not changed | NOT_RUN |
| Wi-Fi four-arc icon | Signal available; visual cause unproven | 82ba17dd candidate | No | Not changed | Not changed | NOT_RUN |
| nftables firewall | Conflicting hooks; non-atomic loader; NAT kernel absent | Recent repair commits not verified good | No | Not changed | Not changed | NOT_RUN |
| SSH | ZeroTier fresh sessions pass; USB listener present | Existing production | No | Not changed | Not changed | NOT_RUN |
| ZeroTier | Membership works; full trusted traffic not allowed | Existing production | No | Not changed | Not changed | NOT_RUN |
| USB tethering | No physical client test; nft NAT blocker | Unproven | No | Not changed | Not changed | NOT_RUN |
| Bluetooth tethering | No physical client test; nft NAT blocker | Unproven | No | Not changed | Not changed | NOT_RUN |
| Per-application firewall | Expression exists; effective distinct identities unproven | Unproven | No | Not changed | Not changed | NOT_RUN |
| Analogue headphone preservation | No production audio changed; listening unverified | 63aede16 / owner baseline | No | Not changed | Not changed | NOT_RUN |

## Final observed device state

```text
Nuxel version: repository v0.9.7-beta; aggregate installed version unverified
Kernel version: 4.14.253-gf7194c1d15ed-dirty
Nuxel Amp version: 0.2.7-1.noarch; RPM integrity PASS
Authentication primary method: pattern (persisted configuration)
PIN fallback: NOT_RUN
Edge FX: NOT_RUN
Native Phone: reported failure; identity mismatch identified, launch NOT_RUN
LTE: interface-bound IPv6 HTTPS PASS; registration acceptance NOT_RUN
SMS: NOT_RUN; no modem/SMS code changed
Telephony: NOT_RUN; no modem/bridge code changed
Wi-Fi: connected; interface-bound HTTPS PASS
Hotspot: enabled but failed at boot, NO_UPLINK
USB tethering: interface/SSH listener present; actual client NOT_RUN
Bluetooth tethering: NOT_RUN
SSH: repeated fresh ZeroTier connections PASS
ZeroTier: authorized private membership OK; unrestricted traffic policy FAIL
Firewall backend: active nftables filtering; legacy IPv6 CLAT SNAT remains
Per-application firewall: distinct-identity enforcement NOT_RUN
Analogue headphone audio: routes captured, unchanged; physical confirmation NOT_RUN
Initial lockscreen media player: NOT_RUN
Initial lockscreen visualization: NOT_RUN
Final reboot: NOT_RUN; pre-reboot gate not satisfied
```

## Validation and deployment

54 existing host unit tests passed (firewall, jack routing and lockscreen controls). Actual-device read-only probes verify expression support and Amp package integrity, and expose unsupported NAT. No production code was changed, compiled, deployed, reloaded or restarted. Probe execution on the handset is not a production build. No boot/partition writes, credential changes, media deletion or audio adjustments occurred.

All R01–R45 post-reboot tests are NOT_RUN, recorded individually in POST_REBOOT_TESTS.md. No owner confirmation was received or reused. No physical call/client/music test is claimed. No final reboot was attempted against the failed pre-reboot gate.

## Git state

```text
Repository: https://github.com/illdynamics/nuxel.git
Branch: feature/usb-c-audio
Remote: origin
Previous commit: f52296857b17ce0519d5ffe7eb5b4a260ee5ab4a
Final commit: identify this checkpoint with git log -1 -- docs/stabilization/20261202/FINAL_REPORT.md
Push result: pending at report creation; final response records actual outcome
Remote verification: pending at report creation
Working-tree exclusions: pre-existing amp2.md and restore.md retained untracked
```

The checkpoint does not represent a new deployed source revision. Pushing this branch also publishes existing ancestor commits f31d332b and f5229685, which were already present locally at mission start. Their production correctness is not newly certified.

## Evidence-based WoNQ sQore

Scores express completion confidence for this mission, not a claim that untested features are broken: 0 = no accepted recovery evidence; 25 = measured baseline only; 100 would require full repair, physical acceptance, reboot and Git completion. No recovery category reaches 100.

```text
Authentication stability: 0%
Edge FX restoration: 0%
Native Phone recovery: 0%
Nuxel Amp integration: 25%
Mobile networking icon: 0%
Wi-Fi icon: 0%
Hotspot functionality: 0%
Hotspot persistence: 0%
nftables correctness: 0%
Per-application firewall: 0%
SSH reliability: 25%
ZeroTier reliability: 25%
Tethering functionality: 0%
Audio regression protection: 25%
Build and deployment: 0%
Post-reboot verification: 0%
Overall stabilization confidence: 0%
```

## Remaining work

Resolve the explicit NAT/kernel constraint before claiming the requested firewall/tethering architecture. Repair atomic scoped firewall transactions, dynamic rule ownership, trusted-interface policy and verified app identities. Preserve live helper changes absent from Git. Complete authentication, Edge FX, trusted Phone identity, statusbar model and media state-machine repairs with on-device build/deployment and artifact verification. Exercise all physical tests with fresh owner/client participation, satisfy pre-reboot gate, reboot normally, repeat R01–R45, then commit/push the actual deployed repair revision. The current diagnostic checkpoint is not a substitute for any of those steps.
