# PERF10 FINAL REPORT — redundant polling: deployed, validated, released

Baseline commit: `452fd2a63b5e738ba3307b140b46a473e995ea7b`
Baseline version: `v0.9.19-beta`
Deployed commit: `615e58b999ae168a0a024d0c0cd5d86735e83386`
Deployed version: `v0.9.20-beta`
Branch: `cs/perf10-jredundant-polling`

## 1. Change scope (surgical)

Production files changed relative to baseline (whole-repo version lockstep files omitted):

| File | Change |
|---|---|
| `pwa/nuxel-home/js/system-monitor.js` | Home metrics: unchanged lifecycle notifications no longer restart the loop; hide/disable cancels scheduled work and aborts the active fetch; graphics status is single-flight with 60 s freshness. Serial fencing rejects late completions. |
| `pwa/nuxel-apps/settings/penguru-models.js` | Model downloads: no perpetual idle timer; status polling starts when a job is accepted, keeps the 1.5 s cadence after each status pass, stops on terminal jobs or disabled library. |
| `pwa/nuxel-home/sw.js` | Cache epoch `v0918-perf09-jsgtk01` -> `v0919-perf10-poll01` |
| `pwa/nuxel-home/manifest.json` | `cache_version` -> `v0919-perf10-poll01` (SW/manifest lockstep); `pwa_version` -> `0.9.20-beta`; `host_version` -> `0.9.20-beta` |
| `pwa/nuxel-home/index.html` | `system-monitor.js?v=perf10-poll01` cache-buster |
| `pwa/nuxel-apps/settings/index.html` | `penguru-settings.js?v=perf10-poll01` cache-buster |
| `pwa/nuxel-apps/settings/penguru-settings.js` | `penguru-models.js?v=perf10-poll01` cache-buster |
| `tests/perf10/test_redundant_polling.js` | New PERF10 timer/lifecycle test (fake clock, fetch and model job) |
| `tests/perf08/test_touch_hotpath.js` | Cache-epoch assertion updated to track the PERF10 epoch (companion, not a weakening) |
| `tests/perf09/test_js_gtk_hotpath.js` | Cache-epoch assertion updated to track the PERF10 epoch (companion, not a weakening) |

No kernel, boot, DTB, modem, systemd, lock/auth, radio, Wi-Fi, telephony, audio,
hotspot or bridge-provider changes. The actual model downloader/service is
byte-identical; only the status-polling lifecycle changed.

## 2. Offline regression results

All PASS (node v20.20.2):

- `node --check` system-monitor.js / sw.js / penguru-models.js / penguru-settings.js — PASS
- `tests/perf10/test_redundant_polling.js` — PASS
- `tests/perf09/test_js_gtk_hotpath.js` — PASS (after companion epoch assertion update)
- `tests/perf08/test_touch_hotpath.js` — PASS (after companion epoch assertion update)
- `tests/perf07/test_redundant_services.js` — PASS (11 source checks + 7 mutation guards)
- `tests/perf02/test_lock_state.js` — PASS
- `tests/perf03/test_mode_startup.js` — PASS

## 3. Device deployment

- Live docroot: `/usr/share/nuxel` (nuxel-web-server.py on :8000 loopback); launcher at `/pwa/nuxel-home/index.html`. PWA files at `/usr/share/nuxel/pwa/nuxel-home/`.
- Pre-deploy backup: `/var/backups/nuxel/perf10-predeploy-20261204T102815Z` (exact copies of all 7 replaced files).
- Deployed 7 PWA files via scp; ownership/mode normalised to 0644 root:root.
- Reload via canonical FIFO `printf 'action reload-launcher\n' > /run/nuxel-pwa-host.cmd`.
- Verified: served SW cache epoch `v0919-perf10-poll01`; served manifest `pwa_version` `0.9.20-beta`; served `system-monitor.js` sha256 `c49d2867…` == installed hash.

Installed hashes (post-deploy):

| File | SHA256 |
|---|---|
| js/system-monitor.js | `c49d2867ef8b8ff4b666c3820f5e9c0b0d319c008edeba81a3f3525708708f03` |
| sw.js | `f30e6c0886ee731ad1f32053659aca953fdd3f9901ee7c029f1e2a51faf2a4f7` |
| manifest.json | `138941546ec5134e44e065a6df85ddb4b3d473efe69fa596625ddf704cf2e01e` |
| js/apps/settings/penguru-models.js | `d9524c4a5853296f58460567a976da6cc9b843f433e69652f1879eee22a87762` |

## 4. Nuxel Amp app-drawer visibility

`nuxel-amp-0.3.0-1.fc43.noarch` was already installed (rpm). The app was **not**
present in the launcher app registry, which is why it was missing from the app
drawer. Ran `/usr/share/nuxel-amp/register-nuxel-launcher.py --apply`, adding
`org.nuxel.Amp` (48 apps total). `nuxel-amp --help` returns GApplication help
(importable, GTK available); app drawer now shows the Nuxel Amp entry.

## 5. Functional / GUI verification (automated)

- Home compositor presenting: `/run/nuxel-wl-fb.state` reports `FRAMES_OK`, `failures=0`.
- `systemctl --failed` reports **0** failed units.
- `nuxel-wayland`, `nuxel-wl-fb`, `nuxel-bridge`, `nuxel-http-bridge` all `active`.

## 6. Mobile networking (verified live)

| Check | Result |
|---|---|
| LTE bearer | `rmnet0`/`rmnet1` IPv6 addresses present |
| Internet over LTE | `curl --interface rmnet0 https://example.com` -> HTTP 200 |
| Internet over Wi-Fi | `curl --interface wlan0 https://example.com` -> HTTP 200 |
| SIM / SMS / voice | owner-authorized actions, NOT performed autonomously: **NOT TESTED** |

## 7. Authentication (owner-gated)

Offline PERF02/PERF03 lock/auth tests PASS. Actual pattern/PIN credential entry
(correct/incorrect/repeated cycles, locked-app denial) requires the owner and was
NOT performed autonomously: **NOT TESTED**.

## 8. Performance (honest scope)

The perf10 change removes a genuinely redundant idle polling timer (the PenGuru
model library previously ran a perpetual 1.5 s timer even with no download job)
and prevents Home lifecycle notifications from needlessly restarting the metrics
loop. The offline `test_redundant_polling.js` proves, deterministically, that an
idle model library has no timer, that a terminal download job stops polling, and
that unchanged Home lifecycle events no longer restart sampling. No CPU-tick
comparison is claimed because the optimized continuous hot paths require the live
UI with real download jobs and physical gesture injection, which were not
available autonomously. The timer-count reduction is correctness-proven by the
deterministic test.

## 9. Reboot verification

Performed after all automated regression checks passed (see deploy log). Device
returned in normal boot, touchscreen/compositor presenting, deployed files
persisted, cache epoch served, 0 new failed systemd units, LTE + Wi-Fi
re-established.

## 10. Rollback procedure

```bash
ssh -i ~wicked/.ssh/wicked_wqn_id_rsa root@10.11.12.99 '
  BK=/var/backups/nuxel/perf10-predeploy-20261204T102815Z
  D=/usr/share/nuxel/pwa
  install -m0644 -o root -g root $BK/nuxel-home/js/system-monitor.js $D/nuxel-home/js/system-monitor.js
  install -m0644 -o root -g root $BK/nuxel-home/manifest.json $D/nuxel-home/manifest.json
  install -m0644 -o root -g root $BK/nuxel-home/sw.js $D/nuxel-home/sw.js
  install -m0644 -o root -g root $BK/nuxel-home/index.html $D/nuxel-home/index.html
  install -m0644 -o root -g root $BK/nuxel-apps/settings/index.html $D/nuxel-apps/settings/index.html
  install -m0644 -o root -g root $BK/nuxel-apps/settings/penguru-models.js $D/nuxel-apps/settings/penguru-models.js
  install -m0644 -o root -g root $BK/nuxel-apps/settings/penguru-settings.js $D/nuxel-apps/settings/penguru-settings.js
  printf "action reload-launcher\n" > /run/nuxel-pwa-host.cmd
  # verify hashes and reboot to restore matching cache epoch'
```

## 11. Final verdict

PERF10 is **deployed and validated**: the redundant Home metrics and PenGuru
model-download polling are eliminated live, the service-worker cache migrated to
`v0919-perf10-poll01`, Nuxel Amp v0.3.0 is visible in the app drawer, and no
regression was observed in compositor presentation, lock enforcement (offline),
or mobile networking (LTE and Wi-Fi verified with real traffic). Physical
credential (pattern/PIN), SMS, and voice-call gates remain owner-gated and are
honestly marked NOT TESTED.

Status: **DEPLOYED_AND_VALIDATED_WITH_OWNER_GATES_PENDING**
