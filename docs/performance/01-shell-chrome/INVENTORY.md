# Partial inventory

| Path | Classification | Evidence |
|---|---|---|
| tools/s10plus/a45/nuxel-navdock.c | KEEP | Native navigation renderer, unchanged art/actions |
| tools/s10plus/a45/nuxel-statusbar.c | CONSOLIDATE | Native renderer currently hides on Home and starts in strip mode for native foreground |
| tools/s10plus/a45/nuxel-shell-chrome.sh | KEEP / CONSOLIDATE | Canonical supervisor, previously PID-file check and bounded duplicate wait |
| pwa/nuxel-home/index.html and js/navigation.js | DESKTOP_VM_ONLY for system nav | Handset now excludes browser template and removes readiness reconciliation |
| pwa/nuxel-home/js/status-bar.js and css/status-bar.css | CONSOLIDATE | Home DOM appearance and model publisher still active; retain until parity |
| pwa/nuxel-home/js/host-bridge.js | KEEP | Documented handset host channel; browser/VM has no channel |
| tools/s10plus/a45/nuxel-session.sh, release/s10plus/gpu/nuxel-session.sh | CONSOLIDATE | Both call supervisor; both still have direct navdock fallback |
| images/s10plus/build-phone-rootfs-inside-fedora.sh | KEEP | Installs both native renderers and supervisor, includes util-linux |
| tools/s10plus/a45/deploy-uifix-20261130b.sh | REVIEW / HISTORICAL_ONLY candidate | Kills processes and removes owner PID file, unsafe for live upgrade |
| pwa/nuxel-home/sw.js | KEEP | Versioned cache migration |

Not a complete recursive inventory. Code search returned no matches even for known identifiers. Actual installed binaries, GPU integrity manifest, GTK secondary windows, and all historical deploy paths remain to be audited locally.

| tools/s10plus/a45/nuxel-chrome-status | KEEP | New read-only diagnostic (real renderer PIDs, human + JSON) |
| tools/performance/01-shell-chrome/{deploy,rollback,verify}.sh | KEEP | Mission build/deploy/rollback/verify tooling |
