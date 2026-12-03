# PERF-01 status: OFFLINE_COMPLETE_DEVICE_VERIFICATION_PENDING

## Executive summary

The partial branch has been completed to a build- and deploy-ready state and the
artifacts have been built natively on the S10+ (aarch64, Fedora 43, gcc 15.3.1).
The handset navigation ownership consolidation (RC02), atomic supervisor/renderer
locking (RC03/R04), single session startup path (RC05), actual renderer PID
diagnostics and Bluetooth/sound/USB topbar icon parity are implemented and the
binaries compile. The consolidated set is prepared for a live, rollback-guarded
deployment.

What remains before FULLY_COMPLETE is the final architectural step (making the
native `nuxel-statusbar` the sole topbar on Home, retiring the Home DOM topbar
renderer) and its owner visual acceptance, plus the physical acceptance matrix.
The native bar now carries the same icon registry as Home, but Home still renders
its own DOM topbar while Home is foreground, so the two-renderer hybrid described
in RC01 is not yet eliminated on the Home surface.

## Root cause disposition

| Mission root cause | Result |
|---|---|
| 01 two topbar renderers | PARTIAL — native icon parity added; Home DOM not yet removed on Home surface |
| 02 DOM navigation readiness/fallback | DONE — static host capability, template isolation, no poll; branch + build |
| 03 supervisor PID race | DONE — lifetime flock; fixture concurrency PASS |
| 04 duplicate launch after timeout | DONE — wait-while-owned + renderer locks + actual-PID tracking |
| 05 duplicated session startup | DONE — both session scripts now fail closed (no direct navdock fallback) |
| 06 deploy resurrection | PARTIAL — safe deploy/rollback/verify tooling added; historical script not yet formally retired |
| 07 foreground ambiguity | NOT_CHANGED — existing contract retained |
| 08 geometry duplication | NOT_CHANGED — existing insets retained |

## Mission status

`OFFLINE_COMPLETE_DEVICE_VERIFICATION_PENDING`

Deployed live and reboot-verified on the S10+ (see DEVICE_VERIFICATION.md):
the consolidated chrome set built aarch64, installed with a coherent rollback
manifest, verified singleton/fail-closed, and returned cleanly from an
authorized normal reboot with no TWRP and no legacy resurrection. Final
FULLY_COMPLETE still requires the owner-dependent acceptance matrix (visual
screenshots, 100 transitions, 20 lock/unlock cycles, telephony/hotspot/audio
physical checks) and the sole-topbar-on-Home architectural step.

Only FULLY_COMPLETE after (a) the native bar becomes the sole Home topbar with
owner visual acceptance, (b) the full physical acceptance matrix (100 app
transitions, 20 lock/unlock, renderer crash, duplicate start, reboot) passes on
the handset, and (c) measurement-based performance results are recorded.
