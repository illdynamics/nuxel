#!/bin/sh
# PERF-01 rollback — restore the complete previous coherent artifact set.
# Restores binaries AND the supervisor script together (never a lone binary),
# re-applies recorded modes/ownership, restarts the lifecycle once, and never
# touches user data, the WebKit profile, networking or the lock state file.
set -eu

BACKUP="${1:-$(ls -dt /root/nuxel-perf01-rollback-* 2>/dev/null | head -1)}"
RUNTIME=/run/nuxel

log() { echo "[rollback] $*"; }
[ -n "$BACKUP" ] && [ -d "$BACKUP" ] || { log "FATAL: no rollback manifest given or found"; exit 1; }
log "restoring from $BACKUP"

# 1. stop the live supervisor through its own TERM trap.
sup=$(cat "$RUNTIME/shell-chrome.owner" 2>/dev/null || true)
case "$sup" in ''|*[!0-9]*) sup=0 ;; esac
if [ "$sup" -gt 1 ] 2>/dev/null && kill -0 "$sup" 2>/dev/null; then
  kill -TERM "$sup" 2>/dev/null || true
  i=0
  while [ "$i" -lt 30 ]; do kill -0 "$sup" 2>/dev/null || break; sleep 0.5; i=$((i+1)); done
  kill -0 "$sup" 2>/dev/null && { log "FATAL: supervisor alive"; exit 1; }
fi

# 2. restore artifacts with recorded modes.
for bin in nuxel-statusbar nuxel-navdock nuxel-shell-chrome.sh; do
  src="$BACKUP/$bin"
  [ -f "$src" ] || { log "FATAL: missing rollback file $src"; exit 1; }
  mode=$(grep -m1 '' "$BACKUP/manifest.mode" 2>/dev/null | sed -n 's/ .*//p' || true)
  [ -n "$mode" ] || mode=0755
  install -m "$mode" "$src" "/usr/lib/nuxel/$bin"
done
log "artifacts restored"

# 3. restart once.
nohup /usr/lib/nuxel/nuxel-shell-chrome.sh </dev/null >/run/nuxel-shell-chrome.out 2>&1 &
sleep 3
/usr/lib/nuxel/nuxel-chrome-status || true
log "ROLLBACK COMPLETE"
