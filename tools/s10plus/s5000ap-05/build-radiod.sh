#!/usr/bin/env bash
# Canonical Nuxel S10+ telephony radio daemon (nuxel-radiod) build.
# Builds the production daemon from ./src into ./nuxel-radiod.
#
# Mirrors the on-device build script (/root/nx-radio-build/build_tel05.sh),
# which is the authoritative cross-compile command for the S10+ (aarch64).
# Build on the device (native aarch64) or a matching sysroot.
set -euo pipefail
H="$(cd "$(dirname "$0")" && pwd)"
cd "$H" || exit 1
OUT="${1:-$H/nuxel-radiod}"
mkdir -p "$(dirname "$OUT")"
TMP="$(mktemp "${OUT}.XXXXXX")"
trap 'rm -f "$TMP"' EXIT
pkg-config --exists alsa libpulse-simple libsystemd sqlite3

CFLAGS=(-O2 -Wall -Wextra -Werror -std=gnu11 -DNUXEL_HAVE_ALSA -DNUXEL_HAVE_PULSE)
ALSA_CFLAGS=($(pkg-config --cflags alsa 2>/dev/null))
ALSA_LIBS=($(pkg-config --libs alsa 2>/dev/null))
PULSE_CFLAGS=($(pkg-config --cflags libpulse-simple 2>/dev/null))
PULSE_LIBS=($(pkg-config --libs libpulse-simple 2>/dev/null))
AMR_LIBS=(-lopencore-amrnb -lopencore-amrwb)
if echo '#include <vo-amrwbenc/enc_if.h>' | gcc -E -x c - >/dev/null 2>&1; then
  CFLAGS+=(-DNUXEL_HAVE_AMRWBENC); AMR_LIBS+=(-lvo-amrwbenc)
fi

gcc "${CFLAGS[@]}" "${ALSA_CFLAGS[@]}" "${PULSE_CFLAGS[@]}" -I"$H/src" -o "$TMP" \
 "$H/src/radiod.c" "$H/src/oes_cert.c" "$H/src/transport.c" "$H/src/sipc5_fmt.c" \
 "$H/src/rfs_proto.c" "$H/src/rfs_respond.c" "$H/src/fmt_tx.c" \
 "$H/src/fmt_rx.c" "$H/src/data_session.c" "$H/src/mbim_tx.c" "$H/src/rfs_nv.c" "$H/src/efs_nv.c" "$H/src/nv_items.c" \
 "$H/src/fmt_sms.c" "$H/src/sms_pdu.c" "$H/src/sms_store.c" "$H/src/sms_service.c" \
 "$H/src/fmt_call.c" "$H/src/call_service.c" "$H/src/call_manager.c" "$H/src/ims_dialog.c" "$H/src/sdp.c" "$H/src/amr_codec.c" "$H/src/pcm_codec.c" "$H/src/rtp_media.c" "$H/src/audio_call.c" "$H/src/cellular_link.c" "$H/src/mobile_data.c" \
 "$H/src/ims_pdn.c" "$H/src/ims_service.c" "$H/src/ims_init.c" \
 "$H/src/ims_iil.c" "$H/src/ims_iil_rx.c" "$H/src/iil_pdn.c" "$H/src/iil_auth.c" \
 "$H/src/ims_sdm.c" "$H/src/ims_msisdn.c" \
 "$H/src/ims_sip.c" "$H/src/ims_sip_tr.c" "$H/src/ims_security.c" "$H/src/ims_sms.c" \
 -lsystemd -lsqlite3 -lm "${ALSA_LIBS[@]}" "${PULSE_LIBS[@]}" "${AMR_LIBS[@]}"
chmod 755 "$TMP"
mv "$TMP" "$OUT"
file "$OUT"
