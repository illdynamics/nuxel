# Rollback (PERF-01, v0.9.10-beta)

Active rollback is `tools/performance/01-shell-chrome/rollback.sh`. It restores
the complete previous coherent artifact set (nuxel-statusbar, nuxel-navdock,
nuxel-shell-chrome.sh) plus recorded modes/ownership, stops the supervisor through
its own TERM trap (never pkill, never unlinks `shell-chrome.lock`), and restarts
it once.

Baseline manifest captured on-device at `/root/nuxel-perf01-baseline-$(date ...)`
before any change: original binaries, sha256, modes, ownership, running executable
inodes, and canonical state files.
