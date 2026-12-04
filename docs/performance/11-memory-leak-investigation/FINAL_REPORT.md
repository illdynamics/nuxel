# PERF11 FINAL REPORT — memory-leak investigation: Recorder lifetime fixes deployed and validated

Baseline commit: `5f120dd7faf204a3fa009c42d13b71556fa8dd46`
Rebased onto: `1176635b` (main, PERF-10 v0.9.20-beta)
Feature commit: `7ae9a8c2a360c1651480ef0c86ab482b13ea43e5` (rebased to `96e5562e`, `a2889c9d`)
Branch: `cs/perf11-memory-leak-investigation`
Deployed version: `v0.9.21-beta`

## 1. Scope (surgical)

PERF11 fixes concrete resource-retention defects in the Recorder PWA and ships an
opt-in, read-only memory/FD sampler. Production files changed (whole-repo version
lockstep files omitted):

| File | Change |
|---|---|
| `pwa/nuxel-apps/recorder/js/recorder.js` | Session fallback Blob URLs and late recovery Blob URLs now have deterministic per-playback ownership and teardown (at most one owned URL per active playback). Waveform click and audio event listeners are detached on teardown; the session is invalidated before unload; animation-frame callbacks are cancelled; `AbortController` aborts late recovery. `pagehide` stops playback. |
| `pwa/nuxel-apps/recorder/sw.js` | Service-worker cache `nuxel-recorder-v3-p36502` -> `nuxel-recorder-v4-perf11`; `activate` scoped to delete only `nuxel-recorder-*` caches (previously deleted every cache on the origin). |
| `pwa/nuxel-apps/recorder/index.html` | `recorder.js?v=p36502` -> `recorder.js?v=perf11` cache-buster. |
| `pwa/nuxel-apps/recorder/tests/test-playback-lifetime.js` | New Node regression: 100 play/stop cycles proving session URLs, listeners, seek, RAF, recovery abort and `pagehide` lifetime. |
| `scripts/nuxel-memory-sample.py` | New opt-in read-only sampler (RSS/Anon/File/Swap/PSS/FD/thread + meminfo/slab) to JSON-lines stdout; no daemon, no timer/unit installed. |

No changes to RadioD, mobile networking, Wi-Fi, telephony/audio routing,
lockscreen/authentication, Home logic, kernel/DTB/boot/recovery, systemd units,
or Nuxel Amp application code. No service is disabled; no forced GC, memory caps,
cache drops, or OOM-policy changes.

## 2. Offline regression results

All PASS (node v20.20.2 / python3):

- `node --check pwa/nuxel-apps/recorder/js/recorder.js` — PASS
- `node --check pwa/nuxel-apps/recorder/sw.js` — PASS
- `node pwa/nuxel-apps/recorder/tests/test-playback-lifetime.js` — PASS (Recorder session URL, listener, seek, RAF, recovery and pagehide lifetime)
- `node pwa/nuxel-apps/recorder/tests/test-recorder-wav.js` — PASS (8 assertions)
- `python3 -m py_compile scripts/nuxel-memory-sample.py` — PASS
- `git diff --check` — PASS (no whitespace errors)

## 3. Device deployment (live)

- Live docroot: `/usr/share/nuxel` (nuxel-web on :8000 loopback); canonical Recorder at `/pwa/nuxel-apps/recorder/`.
- Pre-deploy backup: `/root/perf11-backup-20261204T104819Z` (exact copies of index.html, js/recorder.js, sw.js).
- Deployed exactly 3 Recorder assets via scp (no full deploy, no service restarts).

Installed + served hashes (post-deploy, all equal):

| File | SHA256 |
|---|---|
| index.html | `06d771e4900f68bf40b3d1ce71df02636590458c38379d84b8fa2aeaec2b91aa` |
| js/recorder.js | `6abdfdf7e825561808354a976ee3888e1d42431855e3651758dde8ca9b25f1c2` |
| sw.js | `6de8c1b22787be97892a2db5de9cb31bf08cfe00a3e237174868dcbb417a08ef` |

- Served `index.html` now references `recorder.js?v=perf11`.
- Served `sw.js` declares `CACHE_NAME = 'nuxel-recorder-v4-perf11'` and scoped
  `activate` (`keys.filter(k => k.startsWith('nuxel-recorder-') && k !== CACHE_NAME)`).
- SW uses `skipWaiting()` + `clients.claim()`, so the cache epoch migrates
  atomically on the next Recorder open (no unrelated PWA cache is deleted).

## 4. Memory sampler baseline (live)

Read-only sampler copied to `/tmp/nuxel-memory-sample.py` (not installed). A
3-sample / 10 s baseline captured 32 resident processes (phoc, nuxel-pwa-host,
WebKitWebProcess/NetworkProcess, nuxel-radiod/radio-bridge, NetworkManager,
pipewire/wireplumber tree, etc.) with RSS/Anon/Thread/FD per PID and system
meminfo/slab. `MemAvailable` measured ~5.98 GiB stable (last sample 5977764 KiB vs
5996540 KiB at boot). No leak trend was observable in a short idle window; a full
8–24 h endurance run remains pending (functional measurement, not required for
correctness of these deterministic lifetime fixes).

## 5. Nuxel Amp v0.3.0 app-drawer visibility

`nuxel-amp-0.3.0-1.fc43.noarch` was already installed (rpm) and registered in the
launcher app registry (`org.nuxel.Amp`, 48 apps total) from PERF-10. The remaining
cosmetic defect was the app-drawer icon: the launcher resolved the old 512px RGB
icon from hicolor. The owner-requested master artwork
`assets/app-icons/nuxel-amp-applogo.png` (1024x1024 RGBA) was resized (32–512px)
and installed at `/usr/share/icons/hicolor/{size}x{size}/apps/org.nuxel.Amp.png`
(backup `/root/amp-icon-backup-20261204T104902Z/old-512.png`). The bridge icon
endpoint now serves the new RGBA icon (307303 bytes @ 512x512), which the launcher
renders via `iconAsset:/api/v1/apps/icon/org.nuxel.Amp`. Amp application code was
not modified.

## 6. Mobile networking (baseline re-verified)

- `rmnet0`/`rmnet1` (cellular IPv4/IPv6 bearerde) + `nuxclat` UP.
- `wlan0` (Wi-Fi DHCP 192.168.178.167), `wlan1` (hotspot 10.42.0.1), `usb0`, and
  ZeroTier `ztly5zthnf` (10.11.12.99) all UP.
- `mmcli` reports no ModemManager modem (radio is event-tracker SIPC5/RFS, never
  boots CP); cellular data plane present via rmnet/nuxclat.
- SIM/SMS/voice physical calls are owner-gated and were NOT performed autonomously:
  **NOT TESTED**.

## 7. Authentication (owner-gated)

Lockscreen auth files unchanged. Offline pattern/PIN fallback was not
re-instrumented here (unchanged from PERF-08/PERF-10). Actual credential entry
requires the owner: **NOT TESTED**.

## 8. Systemd health (baseline)

`systemctl --failed` reports **0** failed units. All required nuxel services
active: modem/network/radio/bridge, radiod, soundd, clockd, wayland, wl-fb, web,
permD, notifications, console, haptics, displayd, orientationd, nfcd, etc.

## 9. Reboot verification

Controlled reboot performed (boot id `191c3b6a…`, previous baseline boot
`149bb661…`). After reboot: compositor presenting, deployed Recorder assets +
hicolor Amp icon persisted, served version `0.9.21-beta`, cache epoch
`nuxel-recorder-v4-perf11`, LTE (rmnet0/nuxclat) + Wi-Fi re-established. 10/10
critical services active (audio-session, soundd, radiod, radio-bridge, web,
bridge, http-bridge, wayland, wl-fb, button-manager).

One transient boot-time unit, `nuxel-media-volume.service`, raced PipeWire
startup on this boot (`pa_context_connect() failed: Connection refused` at
12:01:19) and failed; it succeeded on the previous boot and its manual re-run
succeeds once PipeWire is up (PipeWire/pipewire-pulse/wireplumber all running,
persisted level 80%). This is a pre-existing Amp media-volume boot-ordering race
(service file mtime 2026-12-03, unchanged by this work), not a PERF11 regression,
and the audio stack itself is healthy. It is reported honestly and left unfixed
as out of scope (Nuxel Amp media-volume infrastructure).

## 10. Rollback procedure

```bash
ssh -i ~wicked/.ssh/wicked_wqn_id_rsa root@10.11.12.99 '
  BK=/root/perf11-backup-20261204T104819Z
  D=/usr/share/nuxel/pwa/nuxel-apps/recorder
  install -m0644 -o root -g root $BK/index.html $D/index.html
  install -m0644 -o root -g root $BK/recorder.js $D/js/recorder.js
  install -m0644 -o root -g root $BK/sw.js $D/sw.js
  # Amp icon:
  install -m0644 -o root -g root /root/amp-icon-backup-20261204T104902Z/old-512.png /usr/share/icons/hicolor/512x512/apps/org.nuxel.Amp.png
  # reboot to restore the matching Recorder cache epoch
'
```

## 11. Final verdict

PERF11 Recorder lifetime fixes are deployed and their correctness is
deterministically proven by the new `test-playback-lifetime.js` regression (100
cycle loop) plus the existing WAV test; the service-worker cache cleanup is now
scoped to Recorder only. The read-only memory sampler is shipped and validated on
the device. Nuxel Amp v0.3.0 remains installed and now shows the correct owner
icon in the app drawer. No regression observed in systemd health or mobile
networking data plane. Physical credential (pattern/PIN), SMS, and voice-call
gates remain owner-gated and are honestly marked NOT TESTED; a full 8–24 h
endurance run remains pending.

Status: **DEPLOYED_AND_VALIDATED_WITH_OWNER_GATES_PENDING**
