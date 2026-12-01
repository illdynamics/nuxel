#!/bin/bash
export DBUS_SESSION_BUS_ADDRESS=unix:path=/run/nuxel-wayland/bus
C() { gdbus call --session --dest nl.nuxel.Radio1 --object-path /nl/nuxel/Radio1 --method "nl.nuxel.Radio1.$1" $2 2>&1; }
C Dial "'1200'" >/dev/null
PORT=0
for i in $(seq 1 20); do
  sleep 1
  PORT=$(C GetDiagnostics | python3 -c 'import sys,re; s=sys.stdin.read(); m=re.search(r"VoiceMediaLocalPort.:\s*(\d+)", s); print(m.group(1) if m else "0")')
  echo "t$i port=$PORT calls=$(C GetCalls | grep -o "active" | head -1)"
  [ "$PORT" != "0" ] && break
done
echo "peer flow (rmnet1 udp to :$PORT):"; ss -unp 2>/dev/null | grep ":$PORT "
