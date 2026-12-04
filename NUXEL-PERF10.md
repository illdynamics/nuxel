# PERF10 — redundant polling (deployed, validated, released)

Baseline: `452fd2a63b5e738ba3307b140b46a473e995ea7b` (`main`, v0.9.19-beta).
Branch: `cs/perf10-jredundant-polling`.
Released: `v0.9.20-beta`.

## Summary

PERF10 removes two classes of redundant polling without behavior change:

1. **Home metrics** (`pwa/nuxel-home/js/system-monitor.js`): unchanged lifecycle
   notifications (`visibilitychange`, `app:lifecycle`, `nuxel:overlay-changed`)
   no longer restart the sample loop; only an actual configuration change
   resamples. Hide/disable now cancels scheduled work and aborts the in-flight
   fetch. Graphics-label refresh is single-flight (a `gpuLabelPending` guard) and
   keeps the existing 2.5 s timeout + 60 s freshness window across re-entry.
   Serial fencing still rejects late completions from a superseded request.

2. **PenGuru model downloads** (`pwa/nuxel-apps/settings/penguru-models.js`):
   the perpetual 1.5 s idle timer is removed. Status polling now starts only when
   a download job is accepted, re-arms after each completed status pass, and stops
   on terminal states (`ready`, `error`, `quarantined`, `cancelled`) or when the
   library is disabled. The actual downloader/service is byte-identical.

## Cache and version

- Service worker and manifest cache epochs advance together to
  `v0919-perf10-poll01`.
- `pwa_version` -> `0.9.20-beta`.
- Whole-repo version lockstep `0.9.19-beta` -> `0.9.20-beta`.

## Nuxel Amp app drawer

`nuxel-amp-0.3.0-1.fc43.noarch` was already installed, but `org.nuxel.Amp` was
not in `/etc/nuxel/app-registry/app_registry.json`, so it did not appear in the
app drawer. Ran `register-nuxel-launcher.py --apply` to add it (48 apps total).

## Verification

- Offline: `tests/perf10/test_redundant_polling.js` PASS; PERF02/03/07/08/09 PASS;
  `node --check` on all modified JS PASS.
- Live S10+: served cache/hash parity (`v0919-perf10-poll01`), compositor
  `FRAMES_OK failures=0`, 0 failed systemd units, LTE + Wi-Fi real traffic
  (HTTP 200 both), controlled normal reboot.
- Owner-gated (NOT TESTED autonomously): physical credential (pattern/PIN),
  SMS TX/RX, voice calls.

See `docs/performance/10-jredundant-polling/FINAL_REPORT.md` and
`docs/releases/v0.9.20-beta.md`.
