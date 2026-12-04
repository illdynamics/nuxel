# PERF15 — Nuxel Performance Center

Read-only native GTK4 / Python-GObject application installed as
`/usr/bin/nuxel-performance-center`.

## Offline gate

```sh
python3 tests/perf15/test_performance_center.py
python3 -m py_compile apps/nuxel-performance-center/nuxel-performance-center
node --check pwa/nuxel-home/js/apps.js
bash -n images/s10plus/build-phone-rootfs-inside-fedora.sh
```

## Device gate

Verify GTK4 GI import, normal-launch from Nuxel Home as the real session user,
correct icon, scrolling, Refresh (two snapshots one second apart), absence of
the unavailable nodes, and window cancellation. Compare pre/post boot, unit
failures, unlock, LTE/Wi-Fi/SMS/calls and idle CPU/RSS; do not claim device pass
without evidence.

No speedup is claimed: a closed application has no periodic work; one-shot
sampling has finite cost. See `FINAL_REPORT.md` for the acceptance record.
