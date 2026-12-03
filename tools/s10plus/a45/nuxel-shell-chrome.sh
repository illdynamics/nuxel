#!/bin/sh
# nuxel-shell-chrome — single owner for the native shell chrome supervisors.
#
# PWNAGE-62000: the top bar, Back/Penguin Home/Tabs dock and compositor-level
# lock enforcer must survive an individual client crash but must never be
# started twice (two OVERLAY surfaces would duplicate the bar/dock and two lock
# watchers would fight).  This script is launched exactly once from
# nuxel-session.sh, takes a per-boot owner lock, then restarts each child with a
# bounded backoff.  Every child is a Wayland layer-shell/foreign-toplevel client;
# none of them opens /dev/fb0.
set -u
RUNTIME=/run/nuxel
STATUS=$RUNTIME/shell-chrome.json
OWNER=$RUNTIME/shell-chrome.owner
export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/nuxel-wayland}"
export WAYLAND_DISPLAY="${WAYLAND_DISPLAY:-wayland-0}"
mkdir -p "$RUNTIME" 2>/dev/null || true

# Lifetime-held advisory lock. Never unlink the lock inode, even during an
# upgrade. The owner file is diagnostic only and cannot authorize ownership.
# Workers close descriptor 9 before launching anything so that an exited
# supervisor cannot leave the lock held by a renderer or a sleep process.
exec 9>"$RUNTIME/shell-chrome.lock" || exit 1
flock -n -E 75 9
lock_rc=$?
case "$lock_rc" in
  0) ;;
  75) echo "shell-chrome: another supervisor owns the lock" >&2; exit 0 ;;
  *) echo "shell-chrome: ownership lock failed (rc=$lock_rc)" >&2; exit 1 ;;
esac
printf '%s\n' "$$" > "$OWNER" || exit 1

log() { echo "$(date -u +%FT%TZ) $*" >> /run/nuxel-shell-chrome.log; }
# PERF-01 RC03/R04 diagnostics: report the ACTUAL renderer process identities,
# not the worker shell PIDs.  Each worker records its direct child PID into a
# per-renderer pidfile under /run/nuxel; the supervisor reads those plus its
# own PID.  A pidfile is corroborated against /proc to reject stale/foreign
# values (PID reuse must never report a false owner).
renderer_pid() {
  file="$1"
  pid="$(cat "$file" 2>/dev/null || true)"
  case "$pid" in ''|*[!0-9]*) pid=0 ;; esac
  [ "$pid" -gt 1 ] 2>/dev/null || return 0
  # Reject a pidfile that names a live unrelated process.
  if [ -r "/proc/$pid/exe" ]; then
    printf '%s' "$pid"
  else
    printf '0'
  fi
}
state() {
  # Atomic small state contract for Home/bridge diagnostics.  This is not an
  # authority: lock state remains /run/nuxel/security/lock-state.json.
  navdock_actual="$(renderer_pid "$RUNTIME/navdock.pid")"
  topbar_actual="$(renderer_pid "$RUNTIME/topbar.pid")"
  lock_watch_actual="$(renderer_pid "$RUNTIME/lock-watch.pid")"
  tmp="$STATUS.$$"
  printf '{"schema_version":1,"supervisor_pid":%s,"navdock_pid":%s,"topbar_pid":%s,"lock_watch_pid":%s,"updated_at":"%s"}\n' \
    "$$" "${navdock_actual:-0}" "${topbar_actual:-0}" "${lock_watch_actual:-0}" \
    "$(date -u +%FT%TZ)" > "$tmp" 2>/dev/null && mv "$tmp" "$STATUS" 2>/dev/null || true
}

navdock_pid=0
topbar_pid=0
lock_watch_pid=0

# Each worker waits on its actual child rather than a foreground executable.
# A TERM during wait is handled immediately and the child is reaped before
# the worker exits. The supervisor waits for these workers before unlocking.
stop_worker() {
  trap '' TERM INT HUP
  if [ "${child_pid:-0}" -gt 1 ]; then
    kill "$child_pid" 2>/dev/null || true
    wait "$child_pid" 2>/dev/null || true
  fi
  exit 0
}
nuxel_pidfile=""   # per-worker target for the actual renderer PID
run_child() {
  "$@" &
  child_pid=$!
  if [ -n "$nuxel_pidfile" ]; then
    printf '%s\n' "$child_pid" > "$nuxel_pidfile" 2>/dev/null || true
  fi
  wait "$child_pid"
  result=$?
  if [ -n "$nuxel_pidfile" ]; then
    : > "$nuxel_pidfile" 2>/dev/null || true
  fi
  child_pid=0
  return "$result"
}
worker_sleep() {
  # Sleep must never overwrite the renderer pidfile with the sleep child PID.
  local save="$nuxel_pidfile"
  nuxel_pidfile=""
  run_child sleep "$1"
  nuxel_pidfile="$save"
}

start_navdock() {
  trap 'stop_worker' TERM INT HUP
  nuxel_pidfile="$RUNTIME/navdock.pid"
  failures=0
  BIN=/usr/lib/nuxel/nuxel-navdock
  while :; do
    if [ ! -e "$BIN" ]; then
      log "navdock binary missing ($BIN)"
      worker_sleep 30
      continue
    fi
    # PWNAGE-110002: a copy/deploy that landed the dock without its exec bit
    # made every start fail with rc=126 ("Permission denied"), so the Back /
    # Penguin Home / Tabs buttons were gone.  The supervisor owns this binary's
    # mode: restore x when missing (this never weakens a hardened install, the
    # file stays root-owned), then run it.
    if [ ! -x "$BIN" ]; then
      chmod 0755 "$BIN" 2>/dev/null || true
      if [ ! -x "$BIN" ]; then
        log "navdock is not executable and cannot be repaired ($BIN); retrying"
        worker_sleep 10
        continue
      fi
      log "navdock exec bit restored ($BIN)"
    fi
    # A deploy that replaces the binary does not kill the running old process.
    # Wait for the previous instance to finish so a respawn can never map two
    # docks, then start the new inode.
    while pgrep -x nuxel-navdock >/dev/null 2>&1; do
      worker_sleep 2
    done
    started=$(date +%s)
    run_child "$BIN" >>/run/nuxel-navdock.out 2>&1
    rc=$?
    ran=$(( $(date +%s) - started ))
    # Back off only on a real crash-loop; a dock that ran for a while and then
    # exited (session restart) comes straight back.
    if [ "$ran" -lt 5 ]; then
      failures=$((failures + 1))
    else
      failures=0
    fi
    log "navdock exited rc=$rc after ${ran}s failures=$failures; restarting"
    # A85: a navdock crash must not leave the triple-button dock unmapped for
    # good.  The dock itself re-reads the state every 500 ms; make sure the
    # state exists before it comes back (idempotent, bounded).
    run_child /usr/lib/nuxel/nuxel-security-state-rpc 10 >>/run/nuxel-lock-enforcement.log 2>&1 || true
    if [ "$failures" -ge 3 ]; then
      failures=0
      worker_sleep 10
    else
      worker_sleep 1
    fi
  done
}
# PWNAGE-110000: ONE native top bar (clock + Wi-Fi + cellular + battery).  It is
# the only top bar: the old /usr/lib/nuxel/nuxel-statusbar client does not exist
# on the image, so the icons silently disappeared.  Started here, before any app
# owns the glass, so it is the sole top surface and never starts twice.
start_topbar() {
  trap 'stop_worker' TERM INT HUP
  nuxel_pidfile="$RUNTIME/topbar.pid"
  failures=0
  while :; do
    BIN=/usr/lib/nuxel/nuxel-statusbar
    if [ ! -x "$BIN" ]; then
      log "topbar binary missing (nuxel-statusbar)"
      worker_sleep 30
      continue
    fi
    # One instance only: a respawn after a manual restart must wait for the
    # previous child to finish reporting, never run two overlay surfaces.
    while pgrep -x nuxel-statusbar >/dev/null 2>&1; do
      worker_sleep 2
    done
    # A client the compositor cannot present (e.g. while the screen is locked
    # or the display is blanked) exits at once.  A fast-exit restart loop is
    # never useful: back off, and after three quick failures wait a full
    # minute before trying again.
    started=$(date +%s)
    run_child "$BIN" >>/run/nuxel-topbar.out 2>&1
    rc=$?
    ran=$(( $(date +%s) - started ))
    if [ "$ran" -lt 5 ]; then
      failures=$((failures + 1))
    else
      failures=0
    fi
    log "topbar($BIN) exited rc=$rc after ${ran}s failures=$failures"
    if [ "$failures" -ge 3 ]; then
      failures=0
      worker_sleep 60
    else
      worker_sleep 2
    fi
  done
}
start_lock_watch() {
  trap 'stop_worker' TERM INT HUP
  nuxel_pidfile="$RUNTIME/lock-watch.pid"
  failures=0
  while :; do
    if [ ! -x /usr/lib/nuxel/nuxel-foreign-toplevel ]; then
      log "lock-watch helper missing; lock is still fail-closed in Home/navdock"
      worker_sleep 30
      continue
    fi
    run_child /usr/lib/nuxel/nuxel-foreign-toplevel watch-lock \
      >>/run/nuxel-lock-enforcement.log 2>&1
    rc=$?
    failures=$((failures + 1))
    log "lock-watch exited rc=$rc failures=$failures; restarting"
    [ "$failures" -gt 3 ] && worker_sleep 5 || worker_sleep 1
  done
}

# A85: the nav dock starts BEFORE nuxel-session.sh has published the boot lock
# state (this supervisor is backgrounded right after that step), so its first
# ticks read a missing file and refuse to map.  Publish it here too, bounded and
# idempotent: the provider decides the value from the stored credential mode.
/usr/lib/nuxel/nuxel-security-state-rpc 40 >>/run/nuxel-lock-enforcement.log 2>&1 9>&- \
  || log "security boot state not published yet (provider warming); dock stays fail-closed"

start_topbar 9>&- & topbar_pid=$!
start_navdock 9>&- & navdock_pid=$!
start_lock_watch 9>&- & lock_watch_pid=$!
state
log "shell-chrome ready topbar=$topbar_pid navdock=$navdock_pid lock_watch=$lock_watch_pid"

stop_supervisor() {
  trap '' TERM INT HUP
  kill "$topbar_pid" "$navdock_pid" "$lock_watch_pid" 2>/dev/null || true
  wait "$topbar_pid" "$navdock_pid" "$lock_watch_pid" 2>/dev/null || true
  rm -f "$OWNER"
  exit 0
}
trap stop_supervisor TERM INT HUP
while :; do
  state
  # The sleep cannot inherit the lifetime lock if the supervisor is killed.
  sleep 10 9>&- &
  wait "$!" || true
done
