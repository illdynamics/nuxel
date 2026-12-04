# PERF11 — memory-leak investigation (deployed, validated)

Baseline: `5f120dd7` (`main`, v0.9.18-beta) rebased onto `1176635b` (`main`, v0.9.20-beta).
Branch: `cs/perf11-memory-leak-investigation`.
Released: `v0.9.21-beta`.

## Summary

PERF11 fixes concrete Recorder PWA resource-retention defects and ships an
opt-in, read-only memory/FD sampler. The three Recorder assets
(`index.html`, `js/recorder.js`, `sw.js`) were deployed live to the S10+ via scp
(no full deploy, no service restarts) and their served content and
`nuxel-recorder-v4-perf11` cache epoch verified. Nuxel Amp v0.3.0 remains
installed and its app-drawer icon now uses the owner
`assets/app-icons/nuxel-amp-applogo.png` artwork.

## Change scope
- `pwa/nuxel-apps/recorder/js/recorder.js` — per-playback ownership/teardown of
  session + recovery Blob URLs, waveform/audio listeners, RAF, AbortController;
  `pagehide` stop.
- `pwa/nuxel-apps/recorder/sw.js` — cache `nuxel-recorder-v4-perf11`; `activate`
  scoped to `nuxel-recorder-*` only.
- `pwa/nuxel-apps/recorder/tests/test-playback-lifetime.js` — new 100-cycle
  regression.
- `scripts/nuxel-memory-sample.py` — new read-only sampler (no daemon/unit).

No RadioD/modem/Wi-Fi/telephony/lock/auth/kernel/Amp-code change; no service
disabled, no forced GC/caps/cache-drops.

## Validation
- Offline: node --check, playback-lifetime, recorder-wav, py_compile, git
  diff --check — all PASS.
- Live: served hashes == installed hashes; SW cache epoch served; memory sampler
  captured 32 resident processes (MemAvailable ~5.98 GiB stable in idle window).
- systemd `--failed` = 0; cellular (rmnet/nuxclat) + Wi-Fi data plane UP.
- Owner-gated pattern/PIN, SMS, and voice remain **NOT TESTED**; 8–24 h
  endurance remains **pending**.

Status: **DEPLOYED_AND_VALIDATED_WITH_OWNER_GATES_PENDING**
