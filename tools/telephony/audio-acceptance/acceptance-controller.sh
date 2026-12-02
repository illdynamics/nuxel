#!/usr/bin/env bash
# Nuxel interactive audio acceptance controller (development-only).
#
# Drives the owner * / # acceptance loop against the production Phone/radiod
# path over SSH. Never performs unattended calls; requires an explicit
# owner-present round. Each round:
#   AcceptanceBegin -> Dial 1200 -> wait for owner_audio_acceptance -> hangup.
#
# Usage:
#   acceptance-controller.sh ROUND ROUTE CANDIDATE  : ROUND in 1..3, ROUTE earpiece|speaker
#   (owner presses * = PASS or # = FAIL on the in-call keypad)
set -u

ROUND="${1:-}"
ROUTE="${2:-earpiece}"
CANDIDATE="${3:-unknown}"
SSH_KEY="${NUXEL_SSH_KEY:-$HOME/.ssh/nuxel-tri-link_ed25519}"
SSH_USER="${NUXEL_SSH_USER:-root}"
SSH_HOST="${NUXEL_SSH_HOST:-10.11.12.99}"
SSH=(ssh -i "$SSH_KEY" -o ConnectTimeout=8 -o StrictHostKeyChecking=accept-new "$SSH_USER@$SSH_HOST")

usage() { echo "usage: $0 <1|2|3> <earpiece|speaker> [candidate]"; exit 2; }

[[ "$ROUND" =~ ^[123]$ ]] || usage
[[ "$ROUTE" == earpiece || "$ROUTE" == speaker ]] || usage
CALL_NUM="1200"

echo "[acceptance] round=$ROUND route=$ROUTE candidate=$CANDIDATE"

# 1. Verify readiness: IMS registered, no active call.
IMS=$("${SSH[@]}" "busctl --system call nl.nuxel.Radio1Control /nl/nuxel/Radio1Control nl.nuxel.Radio1 GetImsStatus 2>/dev/null")
echo "[acceptance] ims_status=$IMS"
if ! echo "$IMS" | grep -qi "registered"; then
  echo "[acceptance] WARNING: IMS not registered; checking raw output above."
fi

# 2. Begin acceptance scoped to a call id we will obtain after dial.
#    We dial first to learn the call id, then re-arm acceptance with it.
echo "[acceptance] dialing $CALL_NUM on $ROUTE ..."
DIAL_RC=$("${SSH[@]}" "busctl --system call nl.nuxel.Radio1Control /nl/nuxel/Radio1Control nl.nuxel.Radio1 Dial s '$CALL_NUM' 2>&1")
echo "[acceptance] dial_rc=$DIAL_RC"

# Small settle for call establishment.
sleep 3

# 3. Determine the active call id from GetCalls.
CALLS=$("${SSH[@]}" "busctl --system call nl.nuxel.Radio1Control /nl/nuxel/Radio1Control nl.nuxel.Radio1 GetCalls 2>&1")
echo "[acceptance] calls=$CALLS"
CALL_ID=$(echo "$CALLS" | grep -oE '\b[0-9]+' | head -1)
if [[ -z "${CALL_ID:-}" ]]; then
  echo "[acceptance] ERROR: no active call id found; hanging up."
  "${SSH[@]}" "busctl --system call nl.nuxel.Radio1Control /nl/nuxel/Radio1Control nl.nuxel.Radio1 HangupCall 2>/dev/null"
  exit 3
fi
echo "[acceptance] call_id=$CALL_ID"

# 4. Arm acceptance for this exact call.
"${SSH[@]}" "busctl --system call nl.nuxel.Radio1Control /nl/nuxel/Radio1Control nl.nuxel.Radio1 AcceptanceBegin uuss $ROUND $CALL_ID '$ROUTE' '$CANDIDATE' 2>&1"
echo "[acceptance] acceptance armed. Owner: enable speaker if round=2/3, listen, then press * (PASS) or # (FAIL)."

# 5. Tail journal for the acceptance event.
DEADLINE=$(( $(date +%s) + 240 ))   # 4 min bounded window
while [[ $(date +%s) -lt $DEADLINE ]]; do
  EV=$("${SSH[@]}" "journalctl -u nuxel-radiod --no-pager --since='-10s' 2>/dev/null | grep -oE '\"event\":\"owner_audio_acceptance\".*' | tail -1")
  if echo "$EV" | grep -q "owner_audio_acceptance"; then
    echo "[acceptance] EVENT: $EV"
    if echo "$EV" | grep -q '"result":"PASS"'; then
      RESULT=PASS; break
    fi
    if echo "$EV" | grep -q '"result":"FAIL"'; then
      RESULT=FAIL; break
    fi
  fi
  sleep 3
done

RESULT="${RESULT:-TIMEOUT}"

# 6. Hang up cleanly.
"${SSH[@]}" "busctl --system call nl.nuxel.Radio1Control /nl/nuxel/Radio1Control nl.nuxel.Radio1 HangupCall 2>/dev/null" >/dev/null
"${SSH[@]}" "busctl --system call nl.nuxel.Radio1Control /nl/nuxel/Radio1Control nl.nuxel.Radio1 AcceptanceEnd 2>/dev/null" >/dev/null

echo "[acceptance] RESULT=$RESULT (round=$ROUND route=$ROUTE call_id=$CALL_ID candidate=$CANDIDATE)"
if [[ "$RESULT" == PASS ]]; then exit 0; fi
if [[ "$RESULT" == TIMEOUT ]]; then exit 4; fi
exit 5   # FAIL
