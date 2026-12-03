# FINAL REPORT — APP-AMP-MULTIMEDIA-05 (v0.9.9-beta)

Status: **OFFLINE_COMPLETE_DEVICE_VERIFICATION_PENDING**

## What was implemented and verified

- **Lockscreen media card**: always shown for an Amp session; modes
  Spectrum/Peak/Mirror/Scope/Off persisted; frame lease + release-display.
  `GetFrame` on device → `available=True, levels=24, wave=128`.
- **Canonical 0–200% media volume**: one stdlib authority; player, bridge,
  QS slider, lockscreen and the physical keys all use it. 200% = +6.02 dB,
  sink stays at the ≤100% part (no double gain).
- **Consent**: locked + volume-up at 100% holds 100% and shows "Extended volume
  needs unlock" (verified); unlocked shows the one-time OSD; approval is +5%,
  not 200%; revoke clamps to 100%.
- **Hardware keys**: injected `volume-up/down` through the live button manager
  drive 100→95→100 through the canonical store.
- **Persistent QS card**: artwork/title/artist/album/progress/times/capability
  controls; swipe + Clear All exempt; permanent disable reads `state.json`.
- **Desktop**: Amp moved onto the visible desktop (root cause: page 2 vs page 1);
  owner icon shipped at all hicolor sizes and in the live payload.
- **Packaging**: `nuxel-amp-0.9.9-1.fc43.noarch.rpm` + source tarball built on
  the handset; version probe reports `v0.9.9-beta`.

## Root causes found

See ROOT_CAUSES.md. The most important: consent/viz defaults were opt-out and
the "limiter" was an expander; the volume had no shared authority.

## Remaining blockers (honest)

1. **Audio-reactive lockscreen rendering is not confirmed.** Frames are emitted,
   but on this GStreamer 1.26 build the playbin3 audio-filter PCM tap delivered
   silent buffers, so the 24 bands stayed at −60 dB. The shipped 0.2.9 chain
   plays audio; the visualizer source needs a follow-up (see ROOT_CAUSES and
   LOCKSCREEN_VISUALIZATIONS.md).
2. **Physical owner confirmations** (lock/unlock, swipe/Clear All, screen-off,
   clean loudness, unplug) require the owner at the phone. A scoped note
   "NUXEL AMP MULTIMEDIA TEST" lists the steps; responses are recorded in
   PHYSICAL_VERIFICATION.md as they arrive. None are fabricated.
3. **Headphones**: `madera-extcon HEADPHONE=0` at test time, so the headphone
   path/unplug test could not be exercised.

## Scores
| Area | % | Basis |
|---|---|---|
| Lockscreen visualizations | 55 | card+framing verified; live bars not |
| Background playback | 80 | MPRIS Playing, position advances |
| Screen-off playback | 0 | not run |
| Extended volume integration | 70 | authority+keys+player sync verified |
| Clipping protection | 60 | offline limiter exact ceiling; native stage stock |
| Volume synchronization | 75 | shared state restored 100% into player |
| Consent handling | 75 | locked gate PASS; approval pending |
| Persistent media notification | 45 | code/mocks; physical pending |
| Notification preference persistence | 40 | code/mocks |
| Physical verification | 20 | A/D partial only |
| Power efficiency | 30 | lease design; no measurement |
| Security & regressions | 75 | 63 tests incl. security |
| **Overall** | **50** | |
