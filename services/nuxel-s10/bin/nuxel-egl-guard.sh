#!/usr/bin/env bash
# nuxel-egl-guard — fail-closed runtime guardian for the pinned kbase EGL set.
#
# PERF18.  PWNAGE-53000/60000 pin the Mali-G76 kbase Mesa build at
# /usr/lib64/libEGL_mesa.so.0.0.0 and require the glvnd vendor link
# /usr/lib64/libEGL_mesa.so.0 -> libEGL_mesa.so.0.0.0.  A later `dnf` reinstall
# of mesa-libEGL runs glvnd's %post, which silently re-points that link at the
# stock llvmpipe-capable library (recorded live, target libEGL_mesa.so.0.0.0
# .nuxel-bak).  Phoc/WebKit are unaffected because they are vested through
# __EGL_VENDOR_LIBRARY_FILENAMES=/etc/nuxel/egl-kbase.json, but ANY unvested EGL
# consumer then silently falls back to software rendering.
#
# This guard runs before the Wayland session (and can be invoked on demand) to
# detect and repair that drift in a fail-closed way:
#
#   * It NEVER invents a GPU path.  It only re-points the link back to the kbase
#     build when that build's sha256 matches the pinned release manifest, so a
#     corrupt or replaced kbase library fails closed instead of being linked.
#   * It NEVER deletes the stock backup.  The .nuxel-bak stays for rollback.
#   * It records the decision to /run/nuxel-egl-guard.state (per-boot tmpfs) and
#     appends one line to /var/lib/nuxel/egl-guard.log for a durable audit trail.
#   * It is idempotent and takes no GPU/panel/driver locks.
#
# Paths are overridable via NUXEL_EGL_GUARD_* env vars purely so the off-device
# regression test can exercise the logic against an isolated stage; the systemd
# unit calls this with no overrides and the real /usr/lib64 paths are used.
set -u

LINK="${NUXEL_EGL_GUARD_LINK:-/usr/lib64/libEGL_mesa.so.0}"
KBASE="${NUXEL_EGL_GUARD_KBASE:-/usr/lib64/libEGL_mesa.so.0.0.0}"
MANIFEST="${NUXEL_EGL_GUARD_MANIFEST:-/usr/share/nuxel/gpu-manifest.json}"
STATE="${NUXEL_EGL_GUARD_STATE:-/run/nuxel-egl-guard.state}"
LOG="${NUXEL_EGL_GUARD_LOG:-/var/lib/nuxel/egl-guard.log}"

ts() { date -u +%FT%TZ; }
sha() { sha256sum "$1" 2>/dev/null | awk '{print $1}'; }

wanted=""
if [ -f "$MANIFEST" ] && command -v python3 >/dev/null 2>&1; then
  wanted=$(python3 - "$MANIFEST" <<'PY'
import json, sys
try:
    m = json.load(open(sys.argv[1]))
    for f in m.get("files", []):
        if f.get("install") == "/usr/lib64/libEGL_mesa.so.0.0.0":
            print(f.get("sha256", ""))
            break
except Exception:
    pass
PY
)
fi

kbase_sha=$(sha "$KBASE")
action="ok"
detail=""

if [ ! -e "$KBASE" ]; then
  action="fail"
  detail="kbase library missing"
elif ! [[ "$wanted" =~ ^[0-9a-f]{64}$ ]]; then
  action="fail"
  detail="missing or invalid pinned EGL hash in runtime manifest"
elif [ "$kbase_sha" != "$wanted" ]; then
  action="fail"
  detail="kbase sha mismatch (${kbase_sha:-none} != ${wanted:0:16}...)"
elif [ -L "$LINK" ]; then
  cur=$(readlink "$LINK")
  if [ "$cur" != "libEGL_mesa.so.0.0.0" ]; then
    if ln -sfn libEGL_mesa.so.0.0.0 "$LINK" 2>/dev/null; then
      action="repaired"
      detail="was -> $cur"
    else
      action="fail"
      detail="could not re-point link (was -> $cur)"
    fi
  fi
elif [ -e "$LINK" ] && [ ! -L "$LINK" ]; then
  action="fail"
  detail="link is a regular file, not a symlink"
else
  if ln -sfn libEGL_mesa.so.0.0.0 "$LINK" 2>/dev/null; then
    action="repaired"
    detail="link was absent"
  else
    action="fail"
    detail="could not create link"
  fi
fi

# Report-only target_fps drift check (informational; the authoritative runtime
# value is NUXEL_TARGET_FPS in the wl-fb drop-in, which is not modified here).
fps_note=""
prof="${NUXEL_EGL_GUARD_PROFILE:-/etc/nuxel/graphics/graphics-profile.json}"
if [ -f "$prof" ] && command -v python3 >/dev/null 2>&1; then
  fps_doc=$(python3 - "$prof" <<'PY'
import json, sys
try:
    print(json.load(open(sys.argv[1])).get("presentation", {}).get("target_fps", ""))
except Exception:
    pass
PY
)
  [ "$fps_doc" != "20" ] && fps_note=" target_fps_prof=$fps_doc"
fi

printf '%s action=%s kbase_sha=%s%s%s\n' \
  "$(ts)" "$action" "${kbase_sha:-none}" \
  "${detail:+ detail=\"$detail\"}" "$fps_note" > "$STATE" 2>/dev/null || true
printf '%s boot=%s action=%s kbase_sha=%s%s%s\n' \
  "$(ts)" "$(cat /proc/sys/kernel/random/boot_id 2>/dev/null)" \
  "$action" "${kbase_sha:-none}" "${detail:+ detail=\"$detail\"}" "$fps_note" \
  >> "$LOG" 2>/dev/null || true

if [ "$action" = "fail" ]; then
  echo "nuxel-egl-guard: $detail" >&2
  exit 1
fi
echo "nuxel-egl-guard: $action${detail:+ ($detail)}${fps_note}"
exit 0
