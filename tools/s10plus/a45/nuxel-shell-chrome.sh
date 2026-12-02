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

# Single owner.  The lock is a pid file because /run is per-boot and a crashed
# supervisor must not permanently prevent the next session from starting one.
# OWNER-REPORT DEFECT 2026-11-29: the pid file lives in /run and survives a
# compositor-only restart (owner of the old supervisor dead but pid recycled by
# any unrelated process).  kill -0 alone then accepted a FOREIGN pid, the new
# session's supervisor exited, and the top bar / nav dock / lock watcher were
# never started again — the "no top bar / old second top bar" state.  Verify
# the pid really is a shell-chrome supervisor, with a short settle window.
owner_is_ours() {
  pid="$1"
  [ "$pid" -gt 1 ] || return 1
  kill -0 "$pid" 2>/dev/null || return 1
  [ -r "/proc/$pid/cmdline" ] || return 1
  tr '\0' ' ' < "/proc/$pid/cmdline" 2>/dev/null | grep -q "nuxel-shell-chrome"
}
if [ -e "$OWNER" ]; then
  old=$(cat "$OWNER" 2>/dev/null || true)
  case "$old" in
    ''|*[!0-9]*) old=0 ;;
  esac
  if owner_is_ours "$old"; then
    echo "shell-chrome: already owned by pid $old" >&2
    exit 0
  fi
  echo "shell-chrome: stale owner $old; taking over" >&2
fi
echo $$ > "$OWNER"

log() { echo "$(date -u +%FT%TZ) $*" >> /run/nuxel-shell-chrome.log; }
state() {
  # Atomic small state contract for Home/bridge diagnostics.  This is not an
  # authority: lock state remains /run/nuxel/security/lock-state.json.
  tmp="$STATUS.$$"
  printf '{"schema_version":1,"supervisor_pid":%s,"navdock_pid":%s,"topbar_pid":%s,"lock_watch_pid":%s,"updated_at":"%s"}\n' \
    "$$" "${navdock_pid:-0}" "${topbar_pid:-0}" "${lock_watch_pid:-0}" \
    "$(date -u +%FT%TZ)" > "$tmp" 2>/dev/null && mv "$tmp" "$STATUS" 2>/dev/null || true
}

navdock_pid=0
topbar_pid=0
lock_watch_pid=0

start_navdock() {
  failures=0
  BIN=/usr/lib/nuxel/nuxel-navdock
  while :; do
    if [ ! -e "$BIN" ]; then
      log "navdock binary missing ($BIN)"
      sleep 30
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
        sleep 10
        continue
      fi
      log "navdock exec bit restored ($BIN)"
    fi
    # A deploy that replaces the binary does not kill the running old process.
    # Wait for the previous instance to finish so a respawn can never map two
    # docks, then start the new inode.
    for _ in 1 2 3 4 5; do
      pgrep -x nuxel-navdock >/dev/null 2>&1 || break
      sleep 2
    done
    started=$(date +%s)
    "$BIN" >>/run/nuxel-navdock.out 2>&1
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
    /usr/lib/nuxel/nuxel-security-state-rpc 10 >>/run/nuxel-lock-enforcement.log 2>&1 || true
    if [ "$failures" -ge 3 ]; then
      failures=0
      sleep 10
    else
      sleep 1
    fi
  done
}
# PWNAGE-110000: ONE native top bar (clock + Wi-Fi + cellular + battery).  It is
# the only top bar: the old /usr/lib/nuxel/nuxel-statusbar client does not exist
# on the image, so the icons silently disappeared.  Started here, before any app
# owns the glass, so it is the sole top surface and never starts twice.
start_topbar() {
  failures=0
  while :; do
    BIN=/usr/lib/nuxel/nuxel-statusbar
    if [ ! -x "$BIN" ]; then
      log "topbar binary missing (nuxel-statusbar)"
      sleep 30
      continue
    fi
    # One instance only: a respawn after a manual restart must wait for the
    # previous child to finish reporting, never run two overlay surfaces.
    for _ in 1 2 3 4 5; do
      pgrep -x nuxel-statusbar >/dev/null 2>&1 || break
      sleep 2
    done
    # A client the compositor cannot present (e.g. while the screen is locked
    # or the display is blanked) exits at once.  A fast-exit restart loop is
    # never useful: back off, and after three quick failures wait a full
    # minute before trying again.
    started=$(date +%s)
    "$BIN" >>/run/nuxel-topbar.out 2>&1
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
      sleep 60
    else
      sleep 2
    fi
  done
}
start_lock_watch() {
  failures=0
  while :; do
    if [ ! -x /usr/lib/nuxel/nuxel-foreign-toplevel ]; then
      log "lock-watch helper missing; lock is still fail-closed in Home/navdock"
      sleep 30
      continue
    fi
    /usr/lib/nuxel/nuxel-foreign-toplevel watch-lock \
      >>/run/nuxel-lock-enforcement.log 2>&1
    rc=$?
    failures=$((failures + 1))
    log "lock-watch exited rc=$rc failures=$failures; restarting"
    [ "$failures" -gt 3 ] && sleep 5 || sleep 1
  done
}

# A85: the nav dock starts BEFORE nuxel-session.sh has published the boot lock
# state (this supervisor is backgrounded right after that step), so its first
# ticks read a missing file and refuse to map.  Publish it here too, bounded and
# idempotent: the provider decides the value from the stored credential mode.
/usr/lib/nuxel/nuxel-security-state-rpc 40 >>/run/nuxel-lock-enforcement.log 2>&1 \
  || log "security boot state not published yet (provider warming); dock stays fail-closed"

start_topbar & topbar_pid=$!
start_navdock & navdock_pid=$!
start_lock_watch & lock_watch_pid=$!
state
log "shell-chrome ready topbar=$topbar_pid navdock=$navdock_pid lock_watch=$lock_watch_pid"

trap 'kill "$topbar_pid" "$navdock_pid" "$lock_watch_pid" 2>/dev/null; rm -f "$OWNER"; exit 0' TERM INT HUP
while :; do
  state
  sleep 10
done
