# PERF15 — Nuxel Performance Center: Final Report

**Verdict: PASS** (read-only native app + launcher artwork; no production runtime change)

## Identity

- Branch: `cs/perf15-nuxel-performance-center-app`
- Candidate commit: `7f5d1213` (feat(perf15): add read-only native Nuxel Performance Center)
- Base reviewed: `origin/main` at `d9e08c3d` (v0.9.24-beta)
- Deployed version: `v0.9.25-beta`
- Device: Samsung Galaxy S10+ (SM-G975F) over ZeroTier `root@10.11.12.99`

## What was shipped

- `apps/nuxel-performance-center/nuxel-performance-center` — native GTK4 /
  Python-GObject executable, installed as `/usr/bin/nuxel-performance-center`.
- `shell/config/org.nuxel.PerformanceCenter.desktop` — desktop entry.
- Registry/launcher/bridge wiring for `org.nuxel.PerformanceCenter`.
- Launcher artwork refresh for PenGuru Squad, PenguInterface and Nuxel Amp:
  `nuxel-pengurusquad-applogo.png`, `nuxel-penguinterface-applogo.png`,
  `nuxel-amp-applogo.png` (and the Amp RPM build now sources `nuxel-amp-applogo.png`).
- Whole-repo version lockstep `0.9.24-beta -> 0.9.25-beta` (36 files).

## Offline gate

- `python3 tests/perf15/test_performance_center.py` → **5 tests, OK**
- `python3 -m py_compile apps/nuxel-performance-center/nuxel-performance-center` → OK
- `node --check pwa/nuxel-home/js/apps.js` → OK
- `bash -n images/s10plus/build-phone-rootfs-inside-fedora.sh` → OK
- `tests/pwnage54000/test_app_contracts.py` → PenguInterface icon checks PASS
  (one unrelated pre-existing clock-alarm assertion fails identically on main).

## Live deployment

- Payload: `nuxel-0.9.25-beta-live-deploy.tar.gz` (34,166,808 bytes), SHA-256
  `fa57116bbc13820f98f7edc1e6b1cc9845dbcc4745665c4eeffd41884734d32a`.
- `scripts/nuxel-deploy-live.py --apply` (ZeroTier 10.11.12.99) →
  `DEPLOY_COMPLETE stamp=20261204T123947Z targets=749`.
- On-device verification (post-install, pre-reboot):
  - `/usr/bin/nuxel-performance-center` present (0o755, 10,580 bytes), SHA-256
    `af83c589902ccf077bbb34946d23eaacf1897fb1b30b7042755ce0e5c31efe51`
    (byte-identical to the repository source).
  - `org.nuxel.PerformanceCenter.desktop` installed under `/usr/share/applications/`.
  - `assets/app-icons/128/nuxel-performance-center-appicon.png` refreshed
    under `/usr/share/nuxel/assets/app-icons/128/` and copied to
    `/usr/share/icons/hicolor/128x128/apps/org.nuxel.PerformanceCenter.png`.
  - `org.nuxel.PerformanceCenter` present in `/etc/nuxel/app-registry/app_registry.json`
    (SHA-256 `e51c8df6…`, identical repo↔device).
  - `host_version: 0.9.25-beta` in `/etc/nuxel/bridge-version.json`.
  - Penguru/PenguInterface/Amp artwork refreshed on-device.

## Reboot and post-reboot verification

- Forced reboot (`reboot -f`) after a clean install; kernel boot ID changed,
  `who -b` shows a fresh boot at 13:43:50 CET.
- Post-reboot: **0 failed units**; `nuxel-bridge`, `nuxel-http-bridge`,
  `nuxel-soundd`, `nuxel-clockd` and `nuxel-metrics.socket` all `active`.
- Registry JSON still valid; GTK4 GI import OK; Performance Center executable
  still present and byte-identical.
- On-device parser smoke (CPU/Mem/Net/read_text) all OK.

## Acceptance status

Offline + live + reboot gates green. Owner-gated physical checks (credential
entry, SMS, voice, two-way audio, physical touch, active Wi-Fi/hotspot,
performance soak) remain **NOT_TESTED** and are not claimed without evidence.

## Rollback

Installer kept a rollback tree at
`/var/lib/nuxel/live-deploy/rollback-20261204T123947Z`. Revert by removing
`/usr/bin/nuxel-performance-center`, the desktop entry, and the
`org.nuxel.PerformanceCenter` registry/launcher/bridge entry. No kernel, boot,
firmware, radio, lock-policy or systemd-unit change was made.
