#!/usr/bin/env bash
# Canonical Nuxel S10+ telephony radio daemon (nuxel-radiod) build.
# Builds the production daemon from ./src into ./nuxel-radiod.
#
# Native aarch64 on the phone is the default.  For an isolated cross build:
#   CC=aarch64-linux-gnu-gcc SYSROOT=/path/to/sysroot \
#   PKG_CONFIG_SYSROOT_DIR="$SYSROOT" PKG_CONFIG_LIBDIR="$SYSROOT/usr/lib64/pkgconfig" \
#   OUT=/tmp/radiod-arm64/nuxel-radiod bash build-radiod.sh
#
# The compiler, sysroot, pkg-config and linker inputs are deliberately explicit:
# mixing host headers or host libraries into an aarch64 link must fail.
set -euo pipefail
H="$(cd "$(dirname "$0")" && pwd)"
cd "$H"
# Optional first positional still overrides OUT for compatibility with the
# telephony/CI full-source build wrapper. It does not weaken the AArch64 gate.
if [ $# -ge 1 ] && [ -n "${1:-}" ]; then OUT=$1; fi

CC=${CC:-gcc}
if ! command -v "$CC" >/dev/null 2>&1; then
  echo "build-radiod: compiler not found: $CC" >&2
  exit 127
fi

SYSROOT=${SYSROOT:-}
PKG_CONFIG=${PKG_CONFIG:-pkg-config}
PKG_CONFIG_SYSROOT_DIR=${PKG_CONFIG_SYSROOT_DIR:-$SYSROOT}
PKG_CONFIG_LIBDIR=${PKG_CONFIG_LIBDIR:-}
export PKG_CONFIG_SYSROOT_DIR PKG_CONFIG_LIBDIR
export PKG_CONFIG_PATH=${PKG_CONFIG_PATH:-}

SYSROOT_FLAGS=()
if [ -n "$SYSROOT" ]; then
  [ -d "$SYSROOT" ] || { echo "build-radiod: SYSROOT is not a directory: $SYSROOT" >&2; exit 1; }
  SYSROOT_FLAGS=(--sysroot="$SYSROOT")
fi

OUT=${OUT:-$H/nuxel-radiod}
mkdir -p "$(dirname "$OUT")"
OUT_DIR="$(cd "$(dirname "$OUT")" && pwd)"
OUT_FILE="$OUT_DIR/$(basename "$OUT")"
WORK="$(mktemp -d "${TMPDIR:-/tmp}/nuxel-radiod-build.XXXXXX")"
cleanup() { rm -rf "$WORK"; }
trap cleanup EXIT
TMP_OUT="$WORK/nuxel-radiod"

CFLAGS_BASE=(-O2 -Wall -Wextra -Werror -std=gnu11 -DNUXEL_HAVE_ALSA -DNUXEL_HAVE_PULSE)
read_pkg_flags() {
  local mode=$1
  shift
  "$PKG_CONFIG" --exists "$@" || {
    echo "build-radiod: missing pkg-config package: $*" >&2
    exit 1
  }
  "$PKG_CONFIG" "$mode" "$@"
}
ALSA_CFLAGS=(); ALSA_LIBS=()
flags_into() {
  local array_name=$1 mode=$2
  shift 2
  local out
  out=$(read_pkg_flags "$mode" "$@") || exit 1
  for word in $out; do eval "${array_name}+=(\"\$word\")"; done
}
ALSA_CFLAGS=(); ALSA_LIBS=()
flags_into ALSA_CFLAGS --cflags alsa
flags_into ALSA_LIBS --libs alsa
PULSE_CFLAGS=(); PULSE_LIBS=()
flags_into PULSE_CFLAGS --cflags libpulse-simple libpulse
flags_into PULSE_LIBS --libs libpulse-simple libpulse
SYSTEMD_CFLAGS=(); SYSTEMD_LIBS=()
flags_into SYSTEMD_CFLAGS --cflags libsystemd
flags_into SYSTEMD_LIBS --libs libsystemd
SQLITE_CFLAGS=(); SQLITE_LIBS=()
flags_into SQLITE_CFLAGS --cflags sqlite3
flags_into SQLITE_LIBS --libs sqlite3

AMR_LIBS=(-lopencore-amrnb -lopencore-amrwb)
if printf '#include <vo-amrwbenc/enc_if.h>\n' | \
   "$CC" "${SYSROOT_FLAGS[@]}" -E -x c - >/dev/null 2>&1; then
  CFLAGS_BASE+=(-DNUXEL_HAVE_AMRWBENC)
  AMR_LIBS+=(-lvo-amrwbenc)
fi

# Compile and link into the private staging directory.  Never leave a prior
# OUT in place when this invocation fails; it would be too easy to deploy a
# stale binary after a broken compiler or missing library.
if ! "$CC" "${SYSROOT_FLAGS[@]}" "${CFLAGS_BASE[@]}" \
    "${ALSA_CFLAGS[@]}" "${ALSA_LIBS[@]}" "${PULSE_CFLAGS[@]}" "${PULSE_LIBS[@]}" \
    "${SYSTEMD_CFLAGS[@]}" "${SYSTEMD_LIBS[@]}" "${SQLITE_CFLAGS[@]}" "${SQLITE_LIBS[@]}" "${AMR_LIBS[@]}" -lm \
    -I"$H/src" -o "$TMP_OUT" \
 "$H/src/radiod.c" "$H/src/oes_cert.c" "$H/src/transport.c" "$H/src/sipc5_fmt.c" \
 "$H/src/rfs_proto.c" "$H/src/rfs_respond.c" "$H/src/fmt_tx.c" \
 "$H/src/fmt_rx.c" "$H/src/data_session.c" "$H/src/mbim_tx.c" "$H/src/rfs_nv.c" "$H/src/efs_nv.c" "$H/src/nv_items.c" \
 "$H/src/fmt_sms.c" "$H/src/sms_pdu.c" "$H/src/sms_store.c" "$H/src/sms_service.c" \
 "$H/src/fmt_call.c" "$H/src/call_service.c" "$H/src/call_manager.c" "$H/src/ims_dialog.c" "$H/src/sdp.c" "$H/src/amr_codec.c" "$H/src/pcm_codec.c" "$H/src/rtp_media.c" "$H/src/audio_call.c" "$H/src/cellular_link.c" "$H/src/mobile_data.c" \
 "$H/src/ims_pdn.c" "$H/src/ims_service.c" "$H/src/ims_init.c" \
 "$H/src/ims_iil.c" "$H/src/ims_iil_rx.c" "$H/src/iil_pdn.c" "$H/src/iil_auth.c" \
 "$H/src/ims_sdm.c" "$H/src/ims_msisdn.c" \
 "$H/src/ims_sip.c" "$H/src/ims_sip_tr.c" "$H/src/ims_security.c" "$H/src/ims_sms.c"; then
  echo "build-radiod: compiler or linker failed for $CC" >&2
  exit 1
fi

# Verify the produced ELF class/endianness/machine here.  The target ABI is
# Linux aarch64; a native x86_64 build is diagnostics only and cannot be
# deployed to the SM-G975F.
# Drain the entire macro dump. grep -q can SIGPIPE GCC under pipefail.
if ! "$CC" "${SYSROOT_FLAGS[@]}" -dM -E -x c /dev/null 2>/dev/null | \
     grep '^#define __aarch64__ 1$' >/dev/null; then
  echo "build-radiod: selected compiler is not an aarch64 target: $CC" >&2
  rm -f "$OUT_FILE" 2>/dev/null || true
  exit 1
fi
if [ -r /usr/bin/file ]; then
  file "$TMP_OUT"
fi
if command -v readelf >/dev/null 2>&1 && ! readelf -h "$TMP_OUT" | grep -q 'Machine:.*AArch64'; then
  echo "build-radiod: produced artifact is not AArch64 ELF: $TMP_OUT" >&2
  rm -f "$OUT_FILE" 2>/dev/null || true
  exit 1
fi

cp -- "$TMP_OUT" "$OUT_FILE.tmp.$$"
mv -f -- "$OUT_FILE.tmp.$$" "$OUT_FILE"
chmod 0755 "$OUT_FILE"
ls -la "$OUT_FILE"
