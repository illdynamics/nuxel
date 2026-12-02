# Test results

## Automated (PASS)
- `tests/hardware/usb-c-audio/test_lock_controls.py` — 7/7 PASS (backward compat).
- `tests/apps/nuxel-amp-multimedia/test_volume_policy.py` — 5/5 PASS (consent
  clamp/authorize/persist/revoke/invalid).
- `tests/apps/nuxel-amp-multimedia/test_lock_controls_extended.py` — 4/4 PASS
  (status metadata/flags, frame payload, next/prev, play-pause).
- Python AST parse and Node syntax check on all modified source.

## Live programmatic (PASS)
- nuxel-amp 0.2.9 RPM built and installed; new `analysis_pcm.py`, `codec_probe.py`,
  boost+limiter engine, Media1 MPRIS interface, icon all present on device.
- soundd restart clean; `nuxel_volume_policy` + `lock_controls` import clean.
- Consent actions + `set-volume 130` verified via the soundd socket (sink clamped
  to 100, boost 30 logical, no double amplification).
- MPRIS bus live; `GetFrame` returned live audio-reactive data while playing.

## Physical / owner-confirmation (NOT_RUN / PENDING)
- All physical acceptance tests (A-K) require the owner's 30-second feedback
  window; none were fabricated.  Documented in PHYSICAL_VERIFICATION.md.

## Distinguish
Mocked tests (FakeBus, temp consent files) are clearly marked; hardware checks are
live-device only.
