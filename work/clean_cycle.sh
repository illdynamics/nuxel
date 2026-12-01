#!/bin/bash
export DBUS_SESSION_BUS_ADDRESS=unix:path=/run/nuxel-wayland/bus
C() { gdbus call --session --dest nl.nuxel.Radio1 --object-path /nl/nuxel/Radio1 --method "nl.nuxel.Radio1.$1" $2 2>&1; }
echo "pre: $(C GetVoiceStatus | grep -o "'calls': '[a-z]*'")"
echo "dial: $(C Dial "'1200'")"
for i in 1 2 3 4 5; do sleep 1; echo "  t$i $(C GetVoiceStatus | grep -o "'calls': '[a-z]*'") $(C GetCalls | grep -o "active" | head -1)"; done
echo "hangup: $(C HangupCall)"
sleep 2
echo "post: $(C GetVoiceStatus | grep -o "'calls': '[a-z]*'") calls=$(C GetCalls)"
sleep 3
echo "post+3s: $(C GetVoiceStatus | grep -o "'calls': '[a-z]*'")"
echo "sip chatter last 6s: $(journalctl -u nuxel-radiod.service --no-pager --since "6 seconds ago" | grep -cE 'voice_sip|sip_tr_tx')"
