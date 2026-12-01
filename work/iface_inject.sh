#!/bin/bash
export DBUS_SESSION_BUS_ADDRESS=unix:path=/run/nuxel-wayland/bus
C() { gdbus call --session --dest nl.nuxel.Radio1 --object-path /nl/nuxel/Radio1 --method "nl.nuxel.Radio1.$1" $2 2>&1; }
C Dial "'1200'" >/dev/null
sleep 3
PORT=$(C GetDiagnostics | python3 -c 'import sys,re; s=sys.stdin.read(); m=re.search(r"VoiceMediaLocalPort.:\s*(\d+)", s); print(m.group(1) if m else "")')
RADDR=$(C GetDiagnostics >/dev/null; ip -6 -o addr show rmnet1 | awk '{print $4}' | cut -d/ -f1 | head -1)
echo "media port=$PORT rmnet1=$RADDR"
python3 - "$PORT" "$RADDR" <<'PY'
import socket,sys,time,struct
port=int(sys.argv[1]); addr=sys.argv[2]
s=socket.socket(socket.AF_INET6,socket.SOCK_DGRAM)
s.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_UNICAST_HOPS, 64)
s.bind((addr,0))
cmr=0xF0; toc=0x3C; payload=bytes([cmr,toc])+bytes(31)
for i in range(150):
    hdr=struct.pack("!BBHII",0x80,98,(i)&0xffff,(i*160)&0xffffffff,0x12345678)
    try: s.sendto(hdr+payload,(addr,port))
    except Exception as e: print("send err",e); break
    time.sleep(0.02)
print("sent 150 pkts ->",addr,port)
PY
sleep 1
echo "=== diag after rmnet1 ingress ==="; C GetDiagnostics | tr ',' '\n' | grep -E "VoiceRtp|Rtcp|AudioPlayback|VoicePlc|RxLost|AudioCapture"
C HangupCall >/dev/null
