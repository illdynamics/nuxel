# FINAL REPORT — APP-AMP-MULTIMEDIA-05

## What was implemented and verified

### Lockscreen visualizations (root cause + fix)
- Root cause: companion JS not deployed + `lock-controls` bridge namespace not
  wired.  Fixed by deploying `amp-lockscreen.js` into `pwa/nuxel-home/js/`,
  referencing it in index.html, adding the `lock-controls` dispatch to api.py,
  and adding a `frame` verb to `lock_controls.py`.
- Verified live: MPRIS `Visualizer1.GetFrame` returned 24 FFT levels + 128
  waveform samples while playing the supplied MP3.

### Headphone volume limitation
- `HPOUT2 Digital Volume` was at 80 = -24 dB (codec range up to +31.5 dB).  This
  is documented; raising it needs owner validation.  Sink was also at 80%.

### Software gain mapping
- 0..100% normal (playbin3 volume), 100..200% boost (F32 volume 1..2 + soft-knee
  limiter ratio 20 / threshold 0.85).  Max logical 200% (+6.02 dB).

### Consent
- One-time persistent consent in `/var/lib/nuxel/audio/volume-consent.json`;
  authorise/revoke/clamp verified via the soundd socket (sink never above 100%).

### Persistent media card
- New `#qs-media` section + `qs-media.js`, non-dismissible (distinct from
  notification cards), controlled by `show_quick_settings_player` preference.

### Build/deploy
- New RPM `nuxel-amp-0.2.9-1.fc43.noarch.rpm` built on-device and installed.
- Shell/bridge/sound changes deployed via `scripts/nuxel-deploy-live.py --apply`.

## Not done / blockers
- Physical owner confirmation (tests A-K) — requires the owner's 30-second
  feedback window; not fabricated.
- Physical-button 200% stepping (`nuxel-button-manager.c`) is source-ready but
  not rebuilt (needs a rebuild + owner validation; not safe to blind-deploy).
- Offline full-scale DSP/true-peak measurement — no measurement equipment.
- Analogue THD — not measured.

## Completion scores (evidence-based)
- Lockscreen visualizations: 70% (pipeline live; physical visibility unconfirmed)
- Background playback: 80% (MPRIS holds playback; screen-off unconfirmed)
- Screen-off playback: 40% (existing inhibitor; screen-off unconfirmed)
- Extended volume integration: 65% (policy + engine live; physical 200% unconfirmed)
- Clipping protection: 70% (limiter built+live; offline measurement pending)
- Volume synchronization: 60% (sink clamp verified; cross-surface UI unconfirmed)
- Consent handling: 75% (authorize/revoke/persist verified; dialog UI pending)
- Persistent media notification: 60% (card wired; physical swipe/Clear-All unconfirmed)
- Notification preference persistence: 70% (MPRIS flag + state store verified)
- Physical verification: 5% (none performed)
- Power efficiency: 50% (guards in place; not measured)
- Security and regression confidence: 75% (unit tests pass; physical security pending)
- Overall mission completion: ~55%

## Final status
DEVICE_VERIFICATION_FAILED
(implementation and programmatic verification complete; physical owner
 confirmation and physical-button rebuild are outstanding)
