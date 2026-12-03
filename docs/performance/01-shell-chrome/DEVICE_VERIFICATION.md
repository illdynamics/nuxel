# Physical verification (PERF-01, v0.9.10-beta)

## Deployed and rebooted (2026-12-03, S10+ beyond2lte)

Target verified: Fedora 43, kernel 4.14.253 aarch64 (Exynos 9820 / Cortex-A55),
systemd 258, gcc 15.3.1. `/etc/os-release` spoofs "Windows 10"; the real identity
was confirmed via `/etc/fedora-release`, `lscpu`, `systemd --version`.

### Deploy result

- Native binaries built on-device: nuxel-statusbar (79736 B), nuxel-navdock
  (78032 B), both `ELF 64-bit ARM aarch64`.
- Installed artifacts (sha256 recorded): statusbar, navdock, nuxel-shell-chrome.sh,
  nuxel-session.sh, nuxel-chrome-status, and Home frontend (index.html,
  navigation.js, sw.js, style.css, bridge-version.json).
- Old pre-PERF-01 supervisor stopped via authoritative TERM; old orphaned
  renderers (the OLD supervisor left them reparented to init) were terminated
  individually before replacement.
- Coherent rollback manifest captured at `/root/nuxel-perf01-rollback-20261203T025025`
  (original binaries + hashes + modes).

### Verify gate

`tools/performance/01-shell-chrome/verify.sh` PASS:

- supervisor instances = 1 (flock owner, not worker wrappers)
- topbar instances = 1
- navdock instances = 1
- lock watcher instances = 1
- lock-state present (fail-closed)

`nuxel-chrome-status` reports real renderer PIDs (not worker-shell PIDs):
supervisor_pid, topbar_pid, navdock_pid, lock_watch_pid all corroborated against
`/proc`.

### Reboot gate

Authorized `systemctl reboot` performed. After ~4 min the device returned on
Fedora 43 with `systemctl is-system-running = running` and **no TWRP marker**
(`/twres` absent). The new supervisor re-launched from `nuxel-session.sh` with
exactly one statusbar/navdock/lock-watcher and fail-closed lock state. No legacy
fallback resurrection observed.

## Remaining acceptance (owner-dependent)

- Screenshots side-by-side for owner visual confirmation (I cannot view images
  autonomously; stored at /tmp/nuxel-screens/ on device).
- 100 app transitions and 20 authenticated lock/unlock cycles with owner
  participation (device currently locked, fail-closed).
- Real telephony/hotspot/USB-tether/SMS/calls/audio physical checks.

These require owner physical participation and are NOT reported as PASS.
