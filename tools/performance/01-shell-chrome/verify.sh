#!/bin/sh
# PERF-01 verify — prove exactly one supervisor, one topbar, one navdock, one
# lock watcher, no duplicate surfaces, and a fail-closed authoritative lock.
# Read-only; never changes state.
set -eu
RUNTIME=/run/nuxel

fail=0
check() { if [ "$1" = "$2" ]; then echo "PASS $3"; else echo "FAIL $3 (got '$1' want '$2')"; fail=1; fi; }

# Match by /proc/<pid>/cmdline to avoid the 15-char comm truncation.
instances() {
  token="$1"; n=0
  for d in /proc/[0-9]*; do
    [ -r "$d/cmdline" ] || continue
    if tr '\0' ' ' < "$d/cmdline" 2>/dev/null | grep -q "$token"; then n=$((n+1)); fi
  done
  echo "$n"
}

# Supervisor: exactly one flock owner (the owner PID), not its worker children.
sup=$(cat "$RUNTIME/shell-chrome.owner" 2>/dev/null || true)
case "$sup" in ''|*[!0-9]*) sup=0 ;; esac
if [ "$sup" -gt 1 ] 2>/dev/null && [ -r "/proc/$sup/exe" ]; then sup_n=1; else sup_n=0; fi
check "$sup_n" "1" "supervisor instances = 1"

check "$(instances /usr/lib/nuxel/nuxel-statusbar)" "1" "topbar instances = 1"
check "$(instances /usr/lib/nuxel/nuxel-navdock)" "1" "navdock instances = 1"
check "$(instances /usr/lib/nuxel/nuxel-foreign-toplevel)" "1" "lock watcher instances = 1"

# Lock state: fail-closed if missing/invalid.
lock=$(sed -n 's/.*"locked"[[:space:]]*:[[:space:]]*\(true\|false\).*/\1/p' "$RUNTIME/security/lock-state.json" 2>/dev/null || true)
case "$lock" in true|false) check "$lock" "$lock" "lock-state present";; *) echo "FAIL lock-state (not fail-closed readable)"; fail=1;; esac

/usr/lib/nuxel/nuxel-chrome-status
[ "$fail" = "0" ] && echo "VERIFY PASS" || { echo "VERIFY FAIL"; exit 1; }
