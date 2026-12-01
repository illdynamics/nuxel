#!/bin/bash
H=/root/nx-radio-build
cd $H
CFLAGS=(-O2 -Wall -Wextra -Werror -std=gnu11 -DNUXEL_HAVE_ALSA -DNUXEL_HAVE_PULSE)
ALSA_CFLAGS=($(pkg-config --cflags alsa)); ALSA_LIBS=($(pkg-config --libs alsa))
PULSE_CFLAGS=($(pkg-config --cflags libpulse-simple)); PULSE_LIBS=($(pkg-config --libs libpulse-simple))
AMR_LIBS=(-lopencore-amrnb -lopencore-amrwb)
if echo '#include <vo-amrwbenc/enc_if.h>' | gcc -E -x c - >/dev/null 2>&1; then CFLAGS+=(-DNUXEL_HAVE_AMRWBENC); AMR_LIBS+=(-lvo-amrwbenc); fi
gcc "${CFLAGS[@]}" "${ALSA_CFLAGS[@]}" "${PULSE_CFLAGS[@]}" -I"$H/src" -o /tmp/radiod_repro \
 "$H/src/radiod.c" "$H/src/oes_cert.c" "$H/src/transport.c" "$H/src/sipc5_fmt.c" \
 "$H/src/rfs_proto.c" "$H/src/rfs_respond.c" "$H/src/fmt_tx.c" \
 "$H/src/fmt_rx.c" "$H/src/data_session.c" "$H/src/mbim_tx.c" "$H/src/rfs_nv.c" "$H/src/efs_nv.c" "$H/src/nv_items.c" \
 "$H/src/fmt_sms.c" "$H/src/sms_pdu.c" "$H/src/sms_store.c" "$H/src/sms_service.c" \
 "$H/src/fmt_call.c" "$H/src/call_service.c" "$H/src/call_manager.c" "$H/src/ims_dialog.c" "$H/src/sdp.c" "$H/src/amr_codec.c" "$H/src/rtp_media.c" "$H/src/audio_call.c" "$H/src/cellular_link.c" "$H/src/mobile_data.c" \
 "$H/src/ims_pdn.c" "$H/src/ims_service.c" "$H/src/ims_init.c" \
 "$H/src/ims_iil.c" "$H/src/ims_iil_rx.c" "$H/src/iil_pdn.c" "$H/src/iil_auth.c" \
 "$H/src/ims_sdm.c" "$H/src/ims_msisdn.c" \
 "$H/src/ims_sip.c" "$H/src/ims_sip_tr.c" "$H/src/ims_security.c" "$H/src/ims_sms.c" \
 -lsystemd -lsqlite3 -lm "${ALSA_LIBS[@]}" "${PULSE_LIBS[@]}" "${AMR_LIBS[@]}" 2>&1 | tail -20
echo "build rc=${PIPESTATUS[0]}"
ls -la /tmp/radiod_repro 2>&1
md5sum /tmp/radiod_repro /root/nx-radio-build/nuxel-radiod /usr/libexec/nuxel/nuxel-radiod 2>&1
strings /usr/libexec/nuxel/nuxel-radiod | grep -c "audio_pulse_playback_open_failed"
