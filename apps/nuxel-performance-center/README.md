# PERF15 — Nuxel Performance Center

Native GTK4 / Python-GObject, installed as `/usr/bin/nuxel-performance-center`. Existing Fedora rootfs already includes GTK4 and python3-gobject. The launcher uses the existing real-session-user path (not root). The GNOME monitor, metrics socket, tuning service and security registry are unchanged.

Tap Refresh to take two snapshots one second apart. No periodic polling, daemon, boot dependency, network requests, privileged actions, settings writes, or process control. Inactive/unmapped/closed windows cancel the pending timer. Aggregate CPU excludes guest double-counting; RAM uses MemAvailable; network uses counter deltas (not a connectivity test). Missing sources and reset counters are unavailable. GPU is optional and device-specific; temperatures assume Linux millidegrees; root filesystem is not total flash capacity. No kernel changes.

## Offline and device gates

- `python3 tests/perf15/test_performance_center.py`
- `python3 -m py_compile apps/nuxel-performance-center/nuxel-performance-center`
- `python3 tools/s10plus/a33/verify-app-registry.py` (record baseline failures separately)
- `node --check pwa/nuxel-home/js/apps.js`
- `bash -n images/s10plus/build-phone-rootfs-inside-fedora.sh`
- Verify target GTK4 GI import, launch via normal Nuxel Home, user uid, icon, scrolling, refresh, absent nodes and cancellation. Compare pre/post boot, unit failures, unlock, LTE/WiFi/SMS/calls and idle CPU/RSS; do not claim device pass without evidence.
- No speedup is claimed. Closed application has no periodic work; one-shot sampling has finite cost. Boot timing/failed-unit analysis remain in the existing diagnostics tooling rather than this UI.

## Live deploy

Use a clean checkout and confirm the actual installed branch/baseline. Install only the new executable, desktop and icon; merge only the PERF15 registry entry, launcher block and bridge session-user allowlist into live versions (do not overwrite newer concurrent PERF changes). Verify hashes and retain backups outside the repository. Use normal deployment scripts to plan the exact files and refresh the launcher/bridge only if needed, outside a call. No radio, lock, boot image, kernel or unit changes. If a necessary file diverges, stop and reconcile surgically. Roll back only PERF15 files and its registration; preserve other live changes. Do not reboot until a known-good rollback and local recovery route are available. No secrets or personal diagnostic output committed.
