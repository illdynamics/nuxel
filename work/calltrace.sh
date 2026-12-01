#!/bin/bash
export DBUS_SESSION_BUS_ADDRESS=unix:path=/run/nuxel-wayland/bus
C() { gdbus call --session --dest nl.nuxel.Radio1 --object-path /nl/nuxel/Radio1 --method "nl.nuxel.Radio1.$1" $2 2>&1; }
echo "counts-before: $(journalctl -u nuxel-radiod.service --no-pager -b | grep -c audio_pulse_open_ok)"
C Dial "'1200'" >/dev/null
sleep 5
C GetCalls
echo "--- pipewire source-outputs (call capture?) ---"; XDG_RUNTIME_DIR=/run/nuxel-wayland pactl list short source-outputs
echo "--- radiod recent events ---"; journalctl -u nuxel-radiod.service --no-pager -b --since "12 seconds ago" | grep -Ei "audio|media|rtp|amr|pacer|pull_mic|route|error" | tail -25
echo "--- diag ---"; C GetDiagnostics | tr ',' '\n' | grep -E "Voice|Audio|Call|Sms" 
C HangupCall >/dev/null
