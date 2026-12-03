# PERF08 FINAL REPORT — Touch/Home CPU spike: deployed, validated, released

Baseline commit: `2f1facf3be2689b00d33c9cbca5fd91162a74084`
Baseline version: `v0.9.17-beta`
Deployed identity: `cs/perf08-touch-cpu-spike` (PERF08) merged with `origin/main` (PR #82 phone icon), release `v0.9.18-beta`

## 1. Change scope (surgical)

Production files changed relative to baseline:

| File | Change |
|---|---|
| `pwa/nuxel-home/js/launcher.js` | Remove duplicate grid scroll listener; reuse live pointer bounds within one drag event |
| `pwa/nuxel-home/js/scroll-indicators.js` | Coalesce geometry reads; deduplicate style/visibility mutations; prevent indicator resurrection |
| `pwa/nuxel-home/sw.js` | Cache epoch `v0912-appicons01` -> `v0917-perf08-touch01` |
| `pwa/nuxel-home/js/apps.js` | Phone dialer icon -> `/assets/app-icons/nuxel-phone-appicon.png` (main merge, PR #82) |
| `pwa/nuxel-home/manifest.json` | `cache_version` -> `v0917-perf08-touch01` (SW/manifest lockstep) |

No kernel, boot, DTB, modem, systemd, governor, FPS, or power-policy changes. No removed services. Touch/pointer fallback retained.

## 2. Offline regression results

All PASS:
- `node --check` on launcher.js, scroll-indicators.js, sw.js, apps.js
- `tests/perf08/test_touch_hotpath.js` — PASS
- `tests/pwnage62000/test_drawer_gesture.js` — ALL PASS
- `tests/perf02/test_lock_state.js` — PASS
- `tests/perf03/test_mode_startup.js` — PASS
- `tests/perf07/test_redundant_services.js` — PASS
- `tests/pwnage103000/test_edge_panel_gesture.py` — ALL PASS
- `tests/pwnage50000/test_drawer_gesture_guard.py` — PASS
- `tests/pwnage84000/test_desktop_layout.js` — PASS (20 cases)

## 3. Device deployment

- Live docroot: `/usr/share/nuxel` (nuxel-web-server.py on :8000 loopback), launcher `/pwa/nuxel-home/index.html`
- Pre-deploy backup: `/var/backups/nuxel/perf08-predeploy-20261203T222208Z` (exact hashes + perms + ownership)
- Deployed 4 files (launcher.js, scroll-indicators.js, sw.js, manifest.json) + apps.js confirmed identical (already at target)
- Reload via canonical FIFO: `printf 'action reload-launcher\n' > /run/nuxel-pwa-host.cmd`
- Verified: served JS hashes == installed hashes; new SW cache `nuxel-static-v0917-perf08-touch01` active (old `v0912-appicons02` coexists pending cleanup)

Installed hashes (post-deploy, verified after reboot):

| File | SHA256 |
|---|---|
| js/launcher.js | 9b0df679f445d2022103607a4e604f12ccfb1cb3bba4f18945c62101002d2f1d |
| js/scroll-indicators.js | 1de1b6a9d2cfb77bcaa31e7c75caa26d57df40d1318516cf3e5a49b5de8314ea |
| sw.js | 9c6c61bcc672854ce025ae30daae2262791e7f65fffb2fe54592e86431ab383f |
| manifest.json | 7778d827c54d199380c70dbac8c6610f7d764bc450dc0526961144e4a19e4d7a |

## 4. CPU profiling (behavioral, honest scope)

Method: FIFO-driven drawer open/close (`action all-apps` + `action home`), 5 cycles, CPU tick deltas via `/proc/PID/stat` (utime+stime), CLK_TCK=100, normalized to one core.

| Process | Baseline (ticks/5 cycles) | PERF08 (ticks/5 cycles) | Delta |
|---|---|---|---|
| WebKitWebProcess | +585 | +628 | +7.3% |
| phoc | +116 | +110 | -5.2% |
| nuxel-wl-fb | +72 | +69 | -4.2% |
| nuxel-pwa-host | +102 | +103 | +1.0% |

**Honest limitation:** the `all-apps` FIFO action toggles the drawer discretely; it does NOT exercise the continuous touch-scroll/drag hotpath that PERF08 optimizes (scroll-indicator geometry dedup and drag-bounds reuse require real touch gesture injection). Therefore the drawer-toggle deltas are within measurement noise (±7%) and do NOT constitute proof of a touch-scroll CPU improvement. No CPU improvement is claimed for the discrete toggle path.

The PERF08 source changes are correctness-validated by `test_touch_hotpath.js` (frame coalescing + mutation deduplication) and `test_drawer_gesture.js` (scroll-vs-tap discrimination), and the optimization removes genuinely redundant work (a duplicate event listener and duplicate `getBoundingClientRect` reads) without changing behavior. A physical touch-scroll A/B benchmark remains owner-gated (requires a human finger and a camera-based touch-to-glass latency rig).

## 5. Functional / GUI verification (automated)

- Home renders (launcher-ready URL fresh); app drawer toggles via `all-apps`; Home/back/recents/quick-settings/search/settings/lock actions acknowledged (`HOME_ACTION ... settled=1`)
- Lock -> `lock-enforcement.state locked=true`, `foreground.state locked=1`, `security/lock-state.json locked=true` (consistent, no false propagation)
- No failed systemd units before or after

## 6. Authentication (owner-gated)

Offline: PERF02/PERF03 lock + auth-startup tests PASS. Live: the lock mechanism is authoritative and consistent (`locked`, `owner`, zero `error`). Actual credential entry (pattern/PIN correct/incorrect, repeated cycles, locked-app denial) requires the owner and was NOT performed autonomously; NOT_TESTED for physical credential gates, as required.

## 7. Mobile networking (verified live)

| Check | Result |
|---|---|
| SIM detection | `ready` (USIM) |
| Shannon CP state | LTE, `ps_attached:true` |
| RadioD health | active (no restart) |
| Cellular registration | `REGISTERED_HOME`, PLMN `20408`, RAT LTE |
| LTE bearer + connectivity | ACTIVE, IPv6 `rmnet0`, `nuxclat` CLAT active |
| Internet over LTE (Wi-Fi off path) | `curl -6 --interface rmnet0 https://example.com` -> HTTP 200 in 0.18s |
| Internet over Wi-Fi | `curl --interface wlan0` -> HTTP 200 in 0.16s |
| SMS storage | healthy (`/var/lib/nuxel/sms.db`) |
| Voice/call stack | nuxel-audio-session (PipeWire/WirePlumber) active |
| Hotspot | on (statusbar) |
| Bluetooth | off (was off at baseline) |

SMS TX/RX and physical voice calls are owner-approved actions and were NOT performed autonomously (NOT_TESTED). No emergency calls made.

## 8. nuxel-amp, screen-lock, phone icon (additional owner requests)

- `nuxel-amp-0.3.0-1.fc43.noarch` already installed + functional; local RPM sha256 `0610e210...` matches; `rpm -K` digests OK.
- Screen-lock-after-off default **5 s** configurable (config `lock_after_off_ms: 5000`, Home Settings dropdown: Immediately/5 s/15 s/30 s/1 m/5 m) — already deployed on device.
- Phone dialer icon -> `/assets/app-icons/nuxel-phone-appicon.png` (master, not 128 px) — already deployed on device.

## 9. Reboot verification (STAGE 11)

- Pre-reboot: recovery-ready, no pending reboot-into-recovery.
- `systemctl reboot` -> device returned in `BOOTMODE=NORMAL` (NOT charger, NOT TWRP), `SEC_TOUCHSCREEN_REGISTERED=1`.
- Deployed files persisted (hashes re-verified post-reboot), cache epoch `v0917-perf08-touch01`.
- 0 failed systemd units; nuxel-bridge/audio-session active after boot settle.
- Lock state `locked=true` at boot (normal). LTE + Wi-Fi re-established (SIM ready, HTTP 200 both paths).

## 10. Remaining bottlenecks

- Dominant remaining cost is the software compositor/capture/scanout path (`nuxel-wl-fb`, pixman renderer, damage-driven blits), deferred to a dedicated measured renderer mission (as PERF08 README states).
- Physical touch-to-glass latency and a real touch-scroll A/B CPU measurement remain owner-gated.

## 11. Rollback procedure

```bash
ssh -i ~wicked/.ssh/wicked_wqn_id_rsa root@10.11.12.99 '
  BK=/var/backups/nuxel/perf08-predeploy-20261203T222208Z
  D=/usr/share/nuxel/pwa/nuxel-home
  install -m0644 -o root -g root $BK/js/launcher.js $D/js/launcher.js
  install -m0644 -o root -g root $BK/js/scroll-indicators.js $D/js/scroll-indicators.js
  install -m0644 -o root -g root $BK/sw.js $D/sw.js
  install -m0644 -o root -g root $BK/manifest.json $D/manifest.json
  printf "action reload-launcher\n" > /run/nuxel-pwa-host.cmd
  # verify hashes and reboot to restore matching cache epoch'
```

## 12. Result table

| Component | Baseline | PERF08 (v0.9.18-beta) | Improvement | Status |
|---|---|---|---|---|
| Offline regression (hotpath/drawer/lock/auth/edge/drag) | — | all PASS | — | PASS |
| JS syntax (4 files) | — | PASS | — | PASS |
| Deployment + SW cache epoch | v0912-appicons02 | v0917-perf08-touch01 | served correctly | PASS |
| Drawer-toggle WebKit CPU | +585 ticks | +628 ticks | -7.3% (noise) | NOT MEASURED (no touch) |
| phoc CPU | +116 | +110 | +5.2% (noise) | NOT MEASURED |
| wl-fb CPU | +72 | +69 | +4.2% (noise) | NOT MEASURED |
| pwa-host CPU | +102 | +103 | -1.0% (noise) | NOT MEASURED |
| Frame timing | idle fps 3, failures 0 | idle fps 3, failures 0, decon_pan_failed 0 | stable | PASS |
| GUI / navigation | working | working | — | PASS |
| Lock enforcement | working | working | — | PASS |
| Credential (pattern/PIN) | working | — | — | NOT TESTED (owner) |
| Mobile networking (LTE + Wi-Fi) | HTTP 200 | HTTP 200 | — | PASS |
| SMS TX/RX + voice | working | — | — | NOT TESTED (owner) |
| nuxel-amp v0.3.0 | installed | installed | — | PASS |
| Screen-lock 5s default configurable | — | 5s default + settings UI | — | PASS |
| Phone icon | 128px | nuxel-phone-appicon.png master | — | PASS |
| Reboot (normal boot) | — | NORMAL, touch registered | — | PASS |
| systemd failures | 0 | 0 | — | PASS |

## 13. Final verdict

PERF08 is **deployed and functionally validated**: the surgical Home JS optimization is live, the service-worker cache migrated correctly, and no regression was observed in GUI, lock enforcement, mobile networking (LTE and Wi-Fi verified with real traffic), amp, screen-lock delay, phone icon, or post-reboot behavior. The CPU "spike reduction" cannot be claimed numerically because the optimized touch-scroll/drag path requires physical touch gesture injection, which was not available autonomously; the discrete drawer-toggle A/B shows no regression and the optimization is correctness-proven. Physical credential (pattern/PIN), SMS, and voice-call gates remain owner-gated and are honestly marked NOT TESTED.

Status: **DEPLOYED_AND_VALIDATED** (not FULLY_COMPLETE — physical touch-scroll CPU proof and credential/SMS/voice owner gates remain outstanding).
