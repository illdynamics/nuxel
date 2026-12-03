# Automated test results (2026-12-03)

`python3 -m pytest tests/apps/nuxel-amp-multimedia -q` → **63 passed**
(plus the pre-existing `test_lock_controls_extended.py` 4 passed).

| Suite | Covers |
|---|---|
| test_media_volume_authority.py | 0–100 normal, boost gate, approval = +5%, cancel, 200 cap, invalid values, +6.02 dB mapping, persistence, revoke clamp |
| test_limiter_dsp.py | ceiling −1 dBFS exact, look-ahead latency, stereo link, NaN/inf, transient, transparency, no expander |
| test_lock_controls_security.py | capability allow-list, no arbitrary verbs, auth-required boost, NaN/inf rejection, QS disable pref, lock state, single-renderer lease |
| test_ui_wiring.py | lockscreen card/modes/off/wake hooks, QS card fields, swipe/Clear-All guard, OSD consent, key manager state machine, Amp icon/desktop |
| test_volume_policy.py | pre-existing consent policy tests |

Mocked/offline: all of the above. Nothing here is physical-hardware proof.
