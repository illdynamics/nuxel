#!/bin/bash
export DBUS_SESSION_BUS_ADDRESS=unix:path=/run/nuxel-wayland/bus
C() { gdbus call --session --dest nl.nuxel.Radio1 --object-path /nl/nuxel/Radio1 --method "nl.nuxel.Radio1.$1" $2 2>&1; }
D() { C GetDiagnostics | tr ',' '\n' | grep -E "VoiceRtp|VoiceRtcp|AudioCapture|AudioPlayback|VoicePlc|VoiceRxLost"; }
echo "IMS: $(C GetImsStatus | grep -o 'registered[^,]*' | head -1)"
C Dial "'1200'" >/dev/null
for t in 2 4 6 8 10; do sleep 2; echo "== t${t}s =="; D; done
echo "calls: $(C GetCalls)"
C HangupCall >/dev/null
