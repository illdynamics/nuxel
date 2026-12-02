# NUXEL-STABILIZATION-01 — deployed partial recovery

Final mission status: **REGRESSION_RECOVERY_INCOMPLETE**.

This continuation contains actual on-device build/deployment and live checks. It is not a stable baseline certification. The final reboot was NOT_RUN: mandatory pre-reboot physical checks, hotspot, tethering and per-app gates remain unsatisfied. No owner confirmation was fabricated.

## Recovery matrix

Reference commits below are source-history candidates, not fresh physical proof. Every post-reboot item is NOT_RUN.

| Issue | Root cause/finding | Reference | Fixed | Built/validated on device | Live deployed | Post-reboot |
|---|---|---|---|---|---|---|
| Pattern lock PIN-first flicker | Unknown-provider branch rendered PIN | 8a8e5bbb introducing fallback; no fresh known-good proof | Targeted fix; physical pending | GJS validated | Yes | NOT_RUN |
| Edge FX unlock animation | Cause not established; live enabled/wave/unlock | 8a863049 candidate | No | Unchanged | Unchanged | NOT_RUN |
| Phone not_native_or_unknown | Preferred ID differed from trusted launcher key | Working reference unproven | Launch path passes | GJS validated | Yes | NOT_RUN |
| Amp initial lockscreen | Full player acceptance pending | 0a90b4a1 session-bus repair | Partial | GJS validated | Yes | NOT_RUN |
| Amp visualization | Physical visibility unverified | 8cc47a4b | Unverified | GJS validated | Yes | NOT_RUN |
| Media hidden during authentication | Predicate omitted auth/display; late responses repainted | 8cc47a4b | DOM tests pass | GJS validated | Yes | NOT_RUN |
| Mobile icon | CS/PS conflation; absent status method; quoted keys; missing valid signal | 08f5e001 candidate | Registration fixed; strength unresolved | Native make + Python/GJS | Yes | NOT_RUN |
| Hotspot functionality | Boot NO_UPLINK; nft NAT hooks unavailable | 2e58d941 candidate | No | Unchanged | Unchanged | NOT_RUN |
| Hotspot blue/green icon | No actual AP/client verification | e59eb572 candidate | Unverified | Unchanged | Unchanged | NOT_RUN |
| Hotspot persistence | Boot starts before usable upstream | 1cfe1736 candidate | No | Unchanged | Unchanged | NOT_RUN |
| Wi-Fi four arcs | Actual quality available; visual failure unproven | 82ba17dd candidate | Unverified | Unchanged | Unchanged | NOT_RUN |
| nftables firewall | Delete/load gap; merged rollback; missing trust | 4705305a partial introducing loader defect | Atomic reload/trust fixed; NAT unresolved | bash -n / nft -c | Yes | NOT_RUN |
| SSH | Management preserved | Existing production | Fresh connections pass | As above | Yes | NOT_RUN |
| ZeroTier | Later chains narrowed earlier acceptance | Existing production | Authorized input/output TCP/UDP pass | Python compiled | Yes | NOT_RUN |
| USB tethering | No physical client; NAT constraint | Unproven | No | Unchanged | Unchanged | NOT_RUN |
| Bluetooth tethering | No PAN client; NAT constraint | Unproven | No | Unchanged | Unchanged | NOT_RUN |
| Per-app firewall | No verified distinct identities; deny removes accepts with accept policy | Unproven | No | Unchanged | Unchanged | NOT_RUN |
| Analogue headphone preservation | No audio changed; headphones absent | 63aede16 / owner baseline | Physical blocked | Audio unchanged | Audio unchanged | NOT_RUN |

## Final observed device state

```text
Nuxel version: repository v0.9.7-beta; aggregate installed version unverified
Kernel version: 4.14.253-gf7194c1d15ed-dirty (unchanged)
Nuxel Amp version: 0.2.7-1.noarch (preserved)
Authentication primary method: pattern, observed in loaded Home
PIN fallback: simulated tests PASS; physical NOT_RUN
Edge FX: enabled/wave/unlock=true; physical NOT_RUN
Native Phone: corrected normal launcher path starts native process
LTE: PS REGISTERED_HOME; interface-bound IPv6 HTTPS 200
SMS: physical NOT_RUN; implementation unchanged
Telephony: no active calls at bridge restart; physical NOT_RUN
Wi-Fi: connected/internet; HTTPS 200; measured strength available
Hotspot: enabled but failed with NO_UPLINK
USB tethering: physical client NOT_RUN
Bluetooth tethering: physical client NOT_RUN
SSH: repeated new ZeroTier connections PASS
ZeroTier: authorized interface TCP/UDP echo PASS; persistence NOT_RUN
Firewall backend: nftables filtering; pre-existing legacy LTE NAT preserved
Per-application firewall: unresolved; no enforcement PASS
Analogue headphone audio: hardware reports absent; physical BLOCKED
Initial lockscreen media player: visibility DOM tests PASS; physical NOT_RUN
Initial lockscreen visualization: hidden rendering guarded; physical NOT_RUN
Final reboot: NOT_RUN; pre-reboot gate not satisfied
```

## Build and verification

Native Radio1 bridge compiled on handset with -Wall -Wextra -Werror. Built/installed/running binary hashes match. Python and JavaScript validated on handset before installation; 11 source/artifact comparisons match in DEPLOYED_HASHES.json. Corrected Home is loaded. Final real-device firewall reload test passes invalid-transaction preservation, repeated identical policy, CLAT retention and unrelated table retention. Fresh SSH and LTE/Wi-Fi HTTPS pass after changes. ZeroTier actual TCP/UDP echo on non-management ports passes.

Host tests: 32 firewall, 12 jack, 10 lock-controls, four new Python tests, new authentication/media DOM test, network-state test and existing v086 lockscreen test pass. Ten DOM cycles are simulated, not ten physical unlocks. Initial test invocation errors and corrected runs are recorded in PRE_REBOOT_TESTS.md. All R01–R45 remain NOT_RUN after reboot because no final reboot occurred.

Physical attempt auth-a1: dedicated note created; empty for the 30-second response window, UNCONFIRMED. No unrelated Notes read. Headphones were requested because the provider reports them absent. No call placed or audio test falsely certified. No kernel, firmware, boot partition, modem startup or audio routing changes.

## Git state

```text
Repository: https://github.com/illdynamics/nuxel.git
Branch: feature/usb-c-audio
Remote: origin
Previous commit: 4b6c72f4fd15601b5d5a5e835b157998d76d52ac
Final commit: this report's commit (git log -1 -- docs/stabilization/20261202/FINAL_REPORT.md)
Push result: recorded by final execution response
Remote verification: recorded by final execution response
Excluded owner files: amp2.md, restore.md, assets/nuxel-amp-applogo.png
```

## Evidence-based WoNQ sQore

These measure mission acceptance evidence, not estimated probability that a feature works. No unverified category is 100%.

```text
Authentication stability: 50%
Edge FX restoration: 10%
Native Phone recovery: 60%
Nuxel Amp integration: 35%
Mobile networking icon: 35%
Wi-Fi icon: 25%
Hotspot functionality: 0%
Hotspot persistence: 0%
nftables correctness: 50%
Per-application firewall: 0%
SSH reliability: 70%
ZeroTier reliability: 65%
Tethering functionality: 0%
Audio regression protection: 25%
Build and deployment: 90%
Post-reboot verification: 0%
Overall stabilization confidence: 25%
```

## Remaining blockers and work

The running kernel has no nftables IPv4/IPv6 NAT hooks. No kernel changes are authorized, and no scoped exception to the strict NAT requirement was received. Preserve working LTE translation; do not silently substitute a legacy tethering architecture. Repair remaining hotspot timing/client behavior, reliable application identity/deny enforcement, real signal readback and any demonstrated Edge FX visual defect. Complete actual headphone, media, unlock and tethering-client tests. Satisfy the pre-reboot gate, reboot normally into Nuxel, repeat all applicable R01–R45 tests, and commit/push subsequent repairs. This partial deployment does not satisfy the final reboot directive.
