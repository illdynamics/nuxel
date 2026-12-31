#!/usr/bin/env bash
# Headless Wayland smoke for the real aarch64 nuxel-statusbar binary.
# Runs inside the Fedora 43 aarch64 target-compatible container (or on aarch64
# Linux with sway + wayland tools).  No GPU/kbase behavior is claimed: sway is
# forced to its headless + pixman software renderer.
set -Eeuo pipefail

BIN="${1:-/usr/lib/nuxel/nuxel-statusbar}"
[ -x "$BIN" ] || { echo "FAIL statusbar binary missing: $BIN" >&2; exit 1; }
[ "$(uname -m)" = "aarch64" ] || { echo "FAIL smoke requires aarch64 execution" >&2; exit 1; }
command -v sway >/dev/null || { echo "FAIL sway is required for headless Wayland" >&2; exit 1; }
command -v swaymsg >/dev/null || { echo "FAIL swaymsg is required" >&2; exit 1; }

RUNTIME="$(mktemp -d /tmp/nuxel-statusbar-smoke.XXXXXX)"
chmod 0700 "$RUNTIME"
SWAY_CONF="$RUNTIME/sway.conf"
SWAY_OUT="$RUNTIME/sway.out"
SWAY_ERR="$RUNTIME/sway.err"
SB_OUT="$RUNTIME/statusbar.out"
SB_ERR="$RUNTIME/statusbar.err"

FG=/run/nuxel/foreground.state
LOCK=/run/nuxel/security/lock-state.json
MODEL=/run/nuxel/statusbar-model.json
STATE=/run/nuxel-statusbar.state
CMD=/run/nuxel-statusbar.cmd
LOG=/run/nuxel-statusbar.log
OWNER_LOCK=/run/nuxel-statusbar.lock

mkdir -p /run/nuxel/security
printf '{"locked":false}\n' > "$LOCK"
printf 'locked=0 native=1 app_id=org.example.SmoothSmoke\n' > "$FG"
cat > "$MODEL" <<'JSON'
{"time":"12:34","battery":50,"charging":false,"wifi_on":true,"location":true,"wifi":"connected","wifi_quality":80,"mobile":"home","signal":70,"bluetooth":true,"bluetooth_state":"on","sound":"normal","usb":"none","theme":"dark"}
JSON
printf 'output HEADLESS-1 resolution 720x1520 scale 2\n' > "$SWAY_CONF"
rm -f "$STATE" "$CMD" "$LOG" "$OWNER_LOCK"

export XDG_RUNTIME_DIR="$RUNTIME"
export WLR_BACKENDS=headless
export WLR_RENDERER=pixman
export WLR_LIBINPUT_NO_DEVICES=1
export WLR_HEADLESS_OUTPUTS=1

sway -c "$SWAY_CONF" >"$SWAY_OUT" 2>"$SWAY_ERR" &
SWAY_PID=$!
SB_PID=""
cleanup() {
  if [ -n "$SB_PID" ]; then kill "$SB_PID" 2>/dev/null || true; fi
  kill "$SWAY_PID" 2>/dev/null || true
  if [ -n "$SB_PID" ]; then wait "$SB_PID" 2>/dev/null || true; fi
  wait "$SWAY_PID" 2>/dev/null || true
}
trap cleanup EXIT

for _ in $(seq 1 100); do
  SOCK="$(find "$RUNTIME" -maxdepth 1 -type s -name 'wayland-*' | head -1 || true)"
  [ -n "$SOCK" ] && break
  sleep 0.1
done
[ -n "${SOCK:-}" ] || { cat "$SWAY_ERR" >&2; exit 1; }
export WAYLAND_DISPLAY="$(basename "$SOCK")"
export SWAYSOCK="$(find "$RUNTIME" -maxdepth 1 -type s -name 'sway-ipc.*.sock' | head -1)"

WAYLAND_DEBUG=1 "$BIN" >"$SB_OUT" 2>"$SB_ERR" &
SB_PID=$!

commit_count() { grep -a -cE 'wl_surface#[0-9]+\.commit\(\)' "$SB_ERR" || true; }
pool_count() { grep -a -cE 'wl_shm#[0-9]+\.create_pool' "$SB_ERR" || true; }
wait_for() {
  local needle="$1" file="$2" tries="${3:-80}"
  for _ in $(seq 1 "$tries"); do
    touch "$FG"   # foreground watcher requires mtime <= 3 s old
    if [ -f "$file" ] && grep -aqE -- "$needle" "$file"; then return 0; fi
    sleep 0.1
  done
  return 1
}
fail() {
  echo "FAIL $*" >&2
  echo "--- statusbar log ---" >&2
  cat "$LOG" 2>/dev/null >&2 || true
  echo "--- wayland tail ---" >&2
  tail -50 "$SB_ERR" >&2 || true
  exit 1
}

wait_for 'STATUSBAR_READY width=360 height=40 scale=2' "$LOG" || fail 'initial strip configure/render missing'
kill -0 "$SB_PID" || fail 'statusbar exited before first render'
wait_for 'create_pool.*, fd [0-9]+, 230400)' "$SB_ERR" || fail 'strip shm pool is not 360x40@2x ARGB'
wait_for 'create_buffer.*, 720, 80, 2880, 0' "$SB_ERR" || fail 'strip buffer is not 360x40@2x'
echo 'PASS aarch64 statusbar created strip surface on headless Wayland (pixman)'

printf 'level 1\n' > "$CMD"
wait_for '"level":1' "$STATE" || fail 'level-1 state not published'
wait_for 'create_buffer.*, 720, 72, 2880, 0' "$SB_ERR" || fail 'level-1 buffer is not 360x36@2x'
sleep 0.5
C0="$(commit_count)"; P0="$(pool_count)"
[ "$C0" -gt 0 ] && [ "$P0" -gt 0 ] || fail 'level-1 did not commit/render'

# Same command + unchanged model: bar_set_level() calls render(), which must
# skip the shm allocation, cairo repaint and wl_surface commit.
printf 'level 1\n' > "$CMD"
sleep 1
C1="$(commit_count)"; P1="$(pool_count)"
[ "$C1" -eq "$C0" ] || fail "static level-1 repeated command committed again ($C0 -> $C1)"
[ "$P1" -eq "$P0" ] || fail "static level-1 repeated command allocated another shm pool ($P0 -> $P1)"
echo 'PASS unchanged bar skips shm allocation and wl_surface commit'

# A model state change must invalidate the skip and repaint.
sed -i 's/"battery":50/"battery":51/; s/"charging":false/"charging":true/' "$MODEL"
printf 'level 1\n' > "$CMD"
C2="$C1"; P2="$P1"
for _ in $(seq 1 50); do
  C2="$(commit_count)"; P2="$(pool_count)"
  [ "$C2" -gt "$C1" ] && [ "$P2" -gt "$P1" ] && break
  sleep 0.1
done
[ "$C2" -gt "$C1" ] || fail 'model state change did not repaint'
[ "$P2" -gt "$P1" ] || fail 'model state change did not allocate a new buffer'
echo 'PASS model state change repaints'

# Resize (portrait -> landscape) must repaint through the real output event /
# layer configure path; scale change must repaint too.
C3="$(commit_count)"
swaymsg output HEADLESS-1 resolution 800x600 >/dev/null
wait_for 'create_buffer.*, 800, 72, 3200, 0' "$SB_ERR" || fail 'resize to 800x600 did not repaint at 2x'
C4="$(commit_count)"; [ "$C4" -gt "$C3" ] || fail 'resize did not commit'
echo 'PASS output resize repaints with new geometry'

swaymsg output HEADLESS-1 scale 1 >/dev/null
wait_for 'create_buffer.*, 800, 36, 3200, 0' "$SB_ERR" || fail 'scale change did not repaint at 1x'
C5="$(commit_count)"
[ "$C5" -gt "$C4" ] || fail 'scale change did not commit'
echo 'PASS output scale change repaints at new buffer scale'

# Level 1 intentionally auto-hides after 4.5 s.  Move to level 2 (expanded)
# first so the idle timer can be observed without a gesture-autohide.
printf 'level 2\n' > "$CMD"
wait_for '"level":2' "$STATE" || fail 'level-2 state not published'
wait_for 'create_buffer.*, 800, 216, 3200, 0' "$SB_ERR" || fail 'level-2 buffer did not render'
sleep 0.5
C5b="$(commit_count)"; P5="$(pool_count)"

# Cover the 10 s static-refresh timer: with a fresh foreground file and no
# model change, it must not allocate or commit.  Keep the foreground watcher
# fresh (mtime <=3 s) while crossing the refresh boundary.
for _ in $(seq 1 23); do
  touch "$FG"
  sleep 0.5
done
C6="$(commit_count)"; P6="$(pool_count)"
[ "$C6" -eq "$C5b" ] || fail "10 s static timer committed again ($C5b -> $C6)"
[ "$P6" -eq "$P5" ] || fail "10 s static timer changed shm pool count ($P5 -> $P6)"
kill -0 "$SB_PID" || fail 'statusbar exited during idle interval'
grep -aq 'STATUSBAR_READY' "$LOG" || fail 'statusbar log lost ready receipt'
echo 'PASS 10 s static refresh timer skipped (0 new commits/pools)'

echo 'STATUSBAR_ARM64_HEADLESS_SMOKE: PASS'
