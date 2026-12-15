# PWN GNSS FINAL — next gates (2026-12-15)

Baseline e9070eb2, PR #127. Latest supplied run reports safe rail OFF, inactive LHD, no ROM or application response, no fix. Estimate 65% implementation, not hardware completion. New source-only changes: partial HTTP policy updates preserve omitted keys; single atomic settings policy request; GPS quick tile toggles GNSS preference and enables master on explicit ON, leaves network preference unchanged on OFF; unknown provider labels rejected in strict GNSS/no-source mode; persisted policy requires JSON booleans; missing enforcement acknowledgment no longer treated as success. These changes do not initialize hardware or prove live policy enforcement. Run tests before deployment.

## Priority gates
1. Coordinate shared SSP ownership; verify live kernel, rollback and health. Recover matched stock gpsd/libwrappergps acquisition and solution contract offline. Obtain separate scoped approval for bounded S1 ROM probe and S2 verified firmware application start. Do not synthesize ESW:READY, bypass reset gating, or flash without explicit approval.
2. Finish native single-owner receiver, cancellation, bounded retry, proven fix decoder and trusted provider; publish through supported GeoClue/portal interface. No direct stock gpsd on binary ttyBCM; no Android runtime in production.
3. Fix provider configuration lifecycle: current helper executable does not elevate privileges and boot oneshot alone cannot apply runtime policy or reload active GeoClue. Install root-owned helper and unit through actual image packaging; use narrowly scoped privileged service, boot ordering and change reconciliation, verify installed config precedence and effective service reload. Do not broaden sudo or grant bridge writes to /etc. Fail closed if policy not applied. Validate native/Flatpak client revocation and no network location in strict mode. Separate assistance preference from availability (not yet implemented); only expose additional Wi-Fi/IP/cell controls after actual source support and enforcement.
4. Make policy canonical; remove independent raw GPS rail restore/runtime paths once native lifecycle owns it. GPS Quick Settings OFF must stop receiver and clear satellite leases/fixes, preserve network location, ON must request native lifecycle without bypassing safety gates. Preserve master OFF and individual preferences across reboot, test toggles during active requests, confirm Settings and tile reflect backend readback. Do not claim a saved preference equals powered or working hardware. Audit existing QS tests and UI refresh race, packaging/service worker caches, permissions and permission checks.
5. On the handset install GNOME Maps via Software (org.gnome.Maps if available), use current-position action in foreground in both GNOME Maps and Nuxel Maps; include Nuxel Weather. Verify real satellite-origin fix, accuracy, age, physical movement, repeated acquisition, network-only and all-off negative tests, GNSS-only with assistance/network positioning disabled and internet unavailable. Reboot three times with GNSS on and off, confirm service lifecycle, policy and no stale coordinates; test suspend/resume and regressions. Preserve remote recovery and keep exact coordinates private.
6. Record results in PWN-GNSS-FINAL-RESULTS.md and current-state doc; push branch and update PR, no merge/version bump without approval.

## Status 2026-12-15 (session 2)

Gate 3 (provider configuration lifecycle) is now implemented, packaged and
**live-verified**: `nuxel-geoclue-source-config.path` triggers the root helper
when the unprivileged bridge replaces the policy file, the helper edits only
`[ip]`/`[wifi] enable=`, verifies effective readback and try-restarts a running
GeoClue; `LocationSetSourcePolicy` returns `source_policy_enforced: true` from
readback on network↔gnss-only transitions on the handset. Policy was restored
to master-off; rail 0; MCU still in reset state.

Still open: gate 1 (S1/S2 owner approval + ME2PE acquisition/solution protocol
recovery — matching `gpsd`, `lhd`, `libwrappergps` extracted owner-locally;
position engine/ME2PE decoding lives in gpsd, unrecovered), gates 2/4 (native
receiver daemon + provider still blocked by gate 1), gates 5/6 (application,
offline-sky and reboot acceptance). No hardware trial, no fix.


## Session 3 offline review — after 7f090ec8 (2026-12-15)

The attached second run's final log reports 95 passing tests and verified on-device IP/Wi-Fi config switches; the state document's 94 is an earlier checkpoint. The matching gpsd/libwrappergps/lhd artifacts are now owner-local. MCU still shut down/resetting; no physical fix or maps test. Approximate implementation estimate 70%, not hardware completion.

New hardening: both config readers must return unknown for missing, mixed, duplicate or invalid enable values; bridge invokes the helper only in read-only check mode; root helper queues GeoClue try-restart nonblocking to avoid waiting on the service that GeoClue Requires/After. Queued restart is not confirmation of runtime enforcement. Settings preserve unsaved per-field edits through polling, submit only changed fields, disable controls while saving and discard stale status responses from before a save. Added targeted regression tests. Run in complete checkout before deploying; no new handset test in this offline review.

Priority: use the recovered vendor artifacts to trace whether ME2PE contains complete solutions or raw measurements requiring a host position engine. Do not equate discovered symbols with a verified decoder. Coordinate S1/S2 separately with SSP agent and owner, confirm ROM/app identity expectations separately from actual firmware execution. Verify provider restart completion and third-party client revocation with live D-Bus/process evidence; configuration readback alone is insufficient. Verify full GPS lifecycle, source settings, real Nuxel Maps and GNOME Maps and repeated boot/offline acceptance. No speculative additional toggles, no automatic trial authorization or boot flash.
