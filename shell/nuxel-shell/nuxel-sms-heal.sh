#!/bin/sh
# nuxel-sms-heal — keep the native IMS/SMS transport alive without a reboot.
#
# nuxel-radiod registers the native SIP/IMS transport (200 OK -> SMS over IMS /
# VoLTE) a few seconds after it starts.  The transport can be closed (CP reset,
# PDP change, carrier refresh) leaving the service running but with
# `sms_transport=unavailable` and `volte=unavailable`; SMS then queues and calls
# report no voice network until something restarts radiod.  This service
# watches the authoritative state document and restarts radiod ONLY when the
# transport has been unavailable while the radio is registered, with a bounded
# backoff so it can never spin.  It never boots/resets the CP.
set -u
BUS=unix:path=/run/nuxel-wayland/bus
IFACE=nl.nuxel.Radio1
PATHOBJ=/nl/nuxel/Radio1
LOG=/run/nuxel-sms-heal.log
STATE=/run/nuxel-sms-heal.state
say() { echo "$(date -u +%FT%TZ) $*" >>"$LOG"; }

last_restart=0
fails=0
while :; do
  st=$(busctl --address="$BUS" call "$IFACE" "$PATHOBJ" "$IFACE" GetImsStatus 2>/dev/null)
  if [ -z "$st" ]; then
    fails=$((fails + 1))
    say "no IMS status (fails=$fails)"
    [ "$fails" -ge 20 ] && { systemctl restart nuxel-radiod; fails=0; last_restart=$(date +%s); }
    sleep 10; continue
  fi
  fails=0
  transport=$(printf '%s' "$st" | python3 -c 'import re,sys; d=dict(re.findall(r"\"([^\"]+)\" \"([^\"]*)\"", sys.stdin.read())); print(d.get("sms_transport","?"))' 2>/dev/null)
  registered=$(printf '%s' "$st" | python3 -c 'import re,sys; d=dict(re.findall(r"\"([^\"]+)\" \"([^\"]*)\"", sys.stdin.read())); print(d.get("registered","?"))' 2>/dev/null)
  now=$(date +%s)
  printf '{"schema_version":1,"transport":"%s","registered":"%s","updated_at":%s}\n' \
    "${transport:-?}" "${registered:-?}" "$now" > "$STATE"
  # Restart radiod when the native SIP/IMS transport is not REGISTERED while
  # the modem is online.  Measured on this device: after a cold boot the IMS
  # bearer is re-created but radiod's SIP FSM does not re-open (PUBLIC-ID /
  # P-CSCF race with the USIM identity); a radiod restart re-registers within
  # ~15 s and restores SMS over IMS and VoLTE.  "registered" must be read from
  # the GetImsStatus dict's registered key (the string value, not the reason).
  online=$(busctl --address="$BUS" call nl.nuxel.Radio1 "$PATHOBJ" "$IFACE" GetSignalInfo 2>/dev/null)
  if [ "$registered" != "true" ] && [ -n "$online" ] && [ -n "$transport" ]; then
    if [ $((now - last_restart)) -ge 120 ]; then
      say "IMS not registered (transport=$transport registered=$registered) -> restarting radiod"
      systemctl restart nuxel-radiod
      last_restart=$now
      sleep 25
    fi
  fi
  sleep 15
done
