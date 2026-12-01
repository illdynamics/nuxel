#!/bin/bash
export DBUS_SESSION_BUS_ADDRESS=unix:path=/run/nuxel-wayland/bus
C() { gdbus call --session --dest nl.nuxel.Radio1 --object-path /nl/nuxel/Radio1 --method "nl.nuxel.Radio1.$1" $2 2>&1; }
echo "=== dial ==="; C Dial "'1200'"
for i in 1 2 3 4 5 6 7 8; do
  sleep 1
  calls=$(C GetCalls)
  echo "t${i} calls=$calls"
done
echo "=== diag ==="; C GetDiagnostics
echo "=== calls now ==="; C GetCalls
echo "=== hangup ==="; C HangupCall
echo "=== diag after hangup ==="; C GetDiagnostics
