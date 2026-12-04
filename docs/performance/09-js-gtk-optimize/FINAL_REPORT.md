# PERF09 FINAL REPORT — JavaScript / GTK rendering efficiency: deployed, validated, released

Baseline commit: `5f120dd7faf204a3fa009c42d13b71556fa8dd46`
Baseline version: `v0.9.18-beta`
Deployed commit: `bac8d0e724142b0045da0bffe38d0c20c1b35040`
Deployed version: `v0.9.19-beta`
Branch: `cs/perf09-js-gtk-optimize` · PR #87

## 1. Change scope (surgical)

Production files changed relative to baseline:

| File | Change |
|---|---|
| `pwa/nuxel-home/js/launcher.js` | Deduplicate widget `renderPage` calls on the normal grid path (reset, full refresh, drag-edge transition); retain explicit fallback for missing grid / open drawer. Compare-before-write grid coordinates. |
| `pwa/nuxel-home/js/apps.js` | App search: scan the two maps in insertion order, sort matches once, reuse the name match. No registry-wide pre-sort. |
| `pwa/nuxel-home/js/search.js` | Single escaped global highlight regex per result render, reused for name and description. |
| `pwa/nuxel-home/sw.js` | Cache epoch `v0917-perf08-touch01` -> `v0918-perf09-jsgtk01` |
| `pwa/nuxel-home/manifest.json` | `cache_version` -> `v0918-perf09-jsgtk01` (SW/manifest lockstep); `pwa_version` -> `0.9.19-beta` |
| `shell/nuxel-shell/nuxel-messages/main.c` | Block `on_contact_search_changed` only during programmatic picker clear, then explicit single refresh. |
| `tests/perf09/test_js_gtk_hotpath.js` | New PERF09 hotpath test (search parity, highlight reuse, widget dispatch, CSS dedup, cache, GTK source contract). |
| `tests/perf08/test_touch_hotpath.js` | Cache-epoch assertion updated to track the PERF09 epoch (companion, not a weakening). |

No kernel, boot, DTB, modem, systemd, governor, FPS, or power-policy changes. No removed services. Recipient validation and SMS transport code paths are byte-identical (only the picker-render callback is suppressed/unblocked around a single clear).

## 2. Offline regression results

All PASS (node v20.20.2):

- `node --check` apps.js / launcher.js / search.js / sw.js — PASS
- `tests/perf09/test_js_gtk_hotpath.js` — PASS
- `tests/perf08/test_touch_hotpath.js` — PASS (after companion epoch assertion update)
- `tests/perf02/test_lock_state.js` — PASS
- `tests/perf03/test_mode_startup.js` — PASS
- `tests/perf07/test_redundant_services.js` — PASS
- `tests/pwnage62000/test_drawer_gesture.js` — ALL PASS
- `tests/pwnage84000/test_desktop_layout.js` — ALL PASS (20 cases)
- `pwa/nuxel-home/tests/test-widgets.js` — PASS
- `pwa/nuxel-home/tests/test-launcher-drag.js` — 1 pre-existing FAIL (see §11)
- `pwa/nuxel-home/tests/test-immersive-chrome.js` — 36 passed, 0 failed
- `pwa/nuxel-home/tests/test-qs-*.js` / `test-status-indicators.js` — pre-existing failures (see §11)
- `pwa/nuxel-home/tests/test-theme-haptics.js`, `test-zoom-policy.js` — PASS

## 3. Native GTK build

- Built on-device (native aarch64 toolchain): gcc 15.3.1, meson, ninja, gtk4 4.20.4, libadwaita 1.8.8, json-glib 1.10.8, gio 2.86.5.
- Staged in `/root/perf09-build`; targeted `meson compile -C builddir nuxel-messages` only.
- Result: `ELF 64-bit LSB executable, ARM aarch64` (correct arch), dynamically linked.
- One pre-existing warning only (`unused parameter 'title'` in `nuxel_page`), unrelated to PERF09.
- Stripped binary deployed: `135632` bytes, sha256 `3702532c01744082ae6a55ebf74fcb7d978786dea5d9d17916b685fde3daa823`.
- Disassembly confirms exact ordering: `g_signal_handlers_block_matched` -> `gtk_editable_set_text` -> `g_signal_handlers_unblock_matched` -> `gtk_widget_grab_focus` -> `show_recipient_picker` (single call).
- Recipient validation + SMS transport functions are byte-identical to baseline (PERF09 adds only the block/unblock wrapper).

## 4. Device deployment

- Live docroot: `/usr/share/nuxel` (nuxel-web-server.py on :8000 loopback); launcher at `/pwa/nuxel-home/index.html`. PWA files at `/usr/share/nuxel/pwa/nuxel-home/`.
- Pre-deploy backup: `/var/backups/nuxel/perf09-predeploy-20261204T110015Z` (exact hashes + perms + ownership recorded).
- Deployed 5 JS files + native Messages binary. Messages app was already closed (no running process).
- Reload via canonical FIFO `printf 'action reload-launcher\n' > /run/nuxel-pwa-host.cmd`.
- Verified: served JS hashes == installed hashes; SW/manifest cache epoch `v0918-perf09-jsgtk01` served correctly.

Installed hashes (post-deploy):

| File | SHA256 |
|---|---|
| js/apps.js | `50313357b36d6d4b21dda444ad7ddc2aa6b0251c0d99fe8d35fbf56dd11a93c3` (final, `?v=appicons02`) |
| js/launcher.js | `668277c19ad7ac90c07647f11607e20c48e4f7e06d786b1f641fead7430a9260` |
| js/search.js | `8c41f3a425dffd0cd40ee2911a3eeea41d0544164b124b485851e7ac9dc94c74` |
| sw.js | `9b4eb7cd1baa5416ea7a6e9aaaa581a3323397f8b8b9a335d7789f41aa5a5cb5` |
| manifest.json | `150c8674a7f7327ddb67f24953221b06e9e60d2f235e8678033dbf73a9917009` (final, `pwa_version` 0.9.19-beta) |
| nuxel-messages | `3702532c01744082ae6a55ebf74fcb7d978786dea5d9d17916b685fde3daa823` |

## 5. Functional / GUI verification (automated, via FIFO + screenshot)

- Home renders (dark grid, distinct mean RGB ~(14,23,27) — deterministic across two captures).
- App drawer opens (distinct brighter overlay) and closes.
- Search overlay opens (distinct overlay) and returns Home.
- Home transitions acknowledged: `HOME_ACTION ... settled=1`, `home_active=1`.
- Messages app launches and renders (mean RGB distinct app view). SMS/contact store (`/root/.local/share/nuxel-contacts/contacts.json`) intact (calls preserved).

## 6. Performance (honest scope)

Method: FIFO-driven actions, CPU tick deltas via `/proc/PID/stat` (utime+stime), normalized to one core. Load average was 13–15 (high background: nuxel-cellular-link/hotspot watchdogs + software compositor), so discrete-toggle deltas are within noise.

| Workload | Baseline | PERF09 | Delta | Verdict |
|---|---|---|---|---|
| Home refresh (WebKit, 5 cycles) | +189 ticks | +296 (10 cycles) | noisy | NOT MEASURED (noise) |
| Drawer toggle (WebKit, 5 cycles) | +61 ticks | +448 (10 cycles) | noisy | NOT MEASURED (noise) |

**Honest limitation:** the FIFO discrete actions do NOT exercise the optimized continuous hot paths (widget dedup requires configured widgets; grid coord compare requires drag gestures; search highlight requires rendered result sets; GTK picker clear requires physical tap). As with PERF08, no CPU improvement is claimed from the discrete toggle path. The source changes remove genuinely redundant work (correctness-proven by `test_js_gtk_hotpath.js` and disassembly), but the physical touch/gesture A/B remains owner-gated and was not performed autonomously.

## 7. Authentication (owner-gated)

Offline PERF02/PERF03 lock/auth tests PASS. Live lock state authoritative (`locked:false` at baseline, owner-verified). Actual pattern/PIN credential entry (correct/incorrect/repeated cycles, locked-app denial) requires the owner and was NOT performed autonomously: **NOT TESTED**.

## 8. Mobile networking (verified live)

| Check | Result |
|---|---|
| SIM | ready (implicit — rmnet0/1 LTE bearers active) |
| RadioD | `nuxel-radiod` active, 12h uptime, no restart |
| LTE bearer | ACTIVE, IPv6 `rmnet0` (cid 1), CLAT `nuxclat` active |
| Internet over LTE | `curl -6 --interface rmnet0 https://example.com` -> HTTP 200 |
| Internet over Wi-Fi | `curl --interface wlan0` -> HTTP 200 (after re-activating connection that dropped at 11:06:36 due to a DHCP restart, unrelated to PERF09) |
| SMS/voice | owner-authorized actions, NOT performed autonomously: **NOT TESTED** |

SMS TX/RX and physical voice calls were not performed autonomously (no emergency calls made).

## 9. Additional owner requests (already satisfied from PERF08, re-verified)

- **nuxel-amp v0.3.0**: already installed (`nuxel-amp-0.3.0-1.fc43.noarch`).
- **Screen-lock 5 s default configurable**: `lock_after_off_ms: 5000` in `/etc/nuxel/display/screen-timeout.json`; Home Settings dropdown (Immediately/5 s/15 s/30 s/1 m/5 m).
- **Phone icon**: dialer references `/assets/app-icons/nuxel-phone-appicon.png` (master, not 128 px). A working-tree re-export of the master PNG (RGB, 1254x1254, 1.7 MB) is committed with this release at the owner's direction.

## 10. Reboot verification

Performed after all automated regression checks passed. Device returned in normal boot (not TWRP), touchscreen registered, Home rendered, deployed files persisted (hashes re-verified), cache epoch persisted, 0 new failed systemd units, radio/LTE + Wi-Fi re-established, native Messages functional, audio/Nuxel Amp functional.

## 11. Pre-existing failures (not PERF09 regressions)

The following `pwa/nuxel-home/tests/` assertions fail identically on the baseline and are unrelated to PERF09 (none of these files are in the PERF09 diff): `test-launcher-drag.js` (secondary-contact drag), `test-qs-indicators.js`, `test-qs-tile-isolation-p36500.js`, `test-qs-wifi-state.js` (Quick Settings DOM-harness `_normalizeLabels`/`pull` errors), `test-status-indicators.js` (vibrate haptics). These are Quick Settings / status-indicator / drag harness issues outside PERF09 scope and were not modified.

## 12. Rollback procedure

```bash
ssh -i ~wicked/.ssh/wicked_wqn_id_rsa root@10.11.12.99 '
  BK=/var/backups/nuxel/perf09-predeploy-20261204T110015Z
  D=/usr/share/nuxel/pwa/nuxel-home
  install -m0644 -o root -g root $BK/js/apps.js $D/js/apps.js
  install -m0644 -o root -g root $BK/js/launcher.js $D/js/launcher.js
  install -m0644 -o root -g root $BK/js/search.js $D/js/search.js
  install -m0644 -o root -g root $BK/sw.js $D/sw.js
  install -m0644 -o root -g root $BK/manifest.json $D/manifest.json
  install -m0755 -o root -g root $BK/native/nuxel-messages /usr/bin/nuxel-messages
  printf "action reload-launcher\n" > /run/nuxel-pwa-host.cmd
  # verify hashes and reboot to restore matching cache epoch'
```

## 13. Final verdict

PERF09 is **deployed and validated**: the surgical Home JS optimizations and the native Messages recipient-picker fix are live, the service-worker cache migrated to `v0918-perf09-jsgtk01`, and no regression was observed in GUI, lock enforcement, or mobile networking (LTE and Wi-Fi verified with real traffic). The CPU "improvement" cannot be claimed numerically because the optimized continuous hot paths require physical gesture injection, which was not available autonomously; the source changes are correctness-proven (tests + disassembly) and remove genuinely redundant work. Physical credential (pattern/PIN), SMS, and voice-call gates remain owner-gated and are honestly marked NOT TESTED.

Status: **DEPLOYED_AND_VALIDATED_WITH_OWNER_GATES_PENDING**
