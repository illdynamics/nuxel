#!/bin/bash
export DBUS_SESSION_BUS_ADDRESS=unix:path=/run/nuxel-wayland/bus
export XDG_RUNTIME_DIR=/run/nuxel-wayland PULSE_SERVER=unix:/run/nuxel-wayland/pulse/native
C() { gdbus call --session --dest nl.nuxel.Radio1 --object-path /nl/nuxel/Radio1 --method "nl.nuxel.Radio1.$1" 2>&1; }
echo "=== before ==="; C GetCalls
echo "=== dial 1200 ==="; C Dial "1200"
sleep 6
echo "=== calls ==="; C GetCalls
echo "=== voice ==="; C GetVoiceStatus
echo "=== pipewire streams ==="; pactl list short source-outputs; pactl list short sink-inputs
echo "=== radiod audio events ==="; journalctl -u nuxel-radiod.service --no-pager -b | grep -Ei "audio_pulse|call_audio|media_pacer|cm_media|voice_audio|audio_route" | tail -12
echo "=== diag (rtp) ==="; C GetDiagnostics
echo "=== hangup ==="; C HangupCall
