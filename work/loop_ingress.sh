#!/bin/bash
# Push synthetic inbound RTP to radiod's active-call media port and watch counters.
export DBUS_SESSION_BUS_ADDRESS=unix:path=/run/nuxel-wayland/bus
C() { gdbus call --session --dest nl.nuxel.Radio1 --object-path /nl/nuxel/Radio1 --method "nl.nuxel.Radio1.$1" $2 2>&1; }
C Dial "'1200'" >/dev/null
sleep 3
PORT=$(C GetDiagnostics | python3 -c 'import sys,re; s=sys.stdin.read(); m=re.search(r"VoiceMediaLocalPort.:\s*(\d+)", s); print(m.group(1) if m else "")')
echo "media port=$PORT"
python3 - "$PORT" <<'PY'
import socket,sys,time,struct
port=int(sys.argv[1])
s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
# Minimal RFC4861 AMR-NB payload: CMR(0xF0) + ToC then one 20ms frame of 31 bytes.
# ToC for AMR-NB 4.75k? Use FT=7 (12.2k) mode index bits. Simpler: send zero-ish valid header.
cmr=0xF0
toc=0x3C  # F=0, FT=7 (12.2), Q=1  -> 12.2 kbps 31 bytes
payload=bytes([cmr,toc])+bytes(31)
for i in range(80):
    hdr=struct.pack("!BBHII",0x80,96,i & 0xffff,(i*160)&0xffffffff,0x12345678)
    s.sendto(hdr+payload,("127.0.0.1",port))
    time.sleep(0.02)
PY
sleep 1
echo "=== diag after synthetic ingress ==="; C GetDiagnostics | tr ',' '\n' | grep -E "VoiceRtp|Rtcp|AudioPlayback|VoicePlc|RxLost"
C HangupCall >/dev/null
