# NUXEL — S5000AP Stage 07: Native Telephony / VoLTE / Speakerphone

Date: 2026-12-07/08
Branch: cs/mobile-stage06-speaker-endgame (PR #109)

## Root cause identified: inbound "could not answer" (definitive)
The production VoLTE control plane was already correct. The reproducible
"incoming call could not be answered" failure in the regression suite traced to
the **test harness**, not the production state machine:

- `test_incoming_answer_and_bye` waited for the peer ACK with only
  `for (i < 5) h_step()`, where `h_step()` drains the SIP socket with
  `recvfrom(MSG_DONTWAIT)` and does not yield to the kernel. Under `-O2` the
  loop runs in microseconds and deterministically missed the single loopback
  ACK datagram, so the call never observed `IMS_EV_ANSWERED` -> `CM_ACTIVE`.

  Demonstrated: 5/5 FAIL at -O2 (feature-branch code), 5/5 PASS once a bounded
  wait + `usleep(1000)` yield replaced the 5-iteration drain. Re-verified 5/5.

- The production `cm_answer` ACK-gated audio change (start RTP only on
  `IMS_EV_ANSWERED`, stop ring at answer) is correct and unchanged. RTP pacer is
  gated by `cm_tick -> rtp_media_tick` returning early while `!running`, so no
  RTP transmits during the 200-in-flight window.

## Added regression scenarios (production FSM, no mocks)
- `cancel-in`   : remote CANCEL before answer -> release offered call, stop ring.
- `hangup-conn` : local hangup after answer but before ACK -> BYE, release.

## Truthful state of the two-way-speech gate
- TWO_WAY_VOICE = PENDING. No autonomous outbound destination other than 1200
  was dialed; no inbound call was placed autonomously; the owner was not present,
  so no physical acoustic acceptance was performed.
- The interactive controller `tools/telephony/audio-acceptance/acceptance-controller.sh`
  is unchanged and correctly: requires `NUXEL_OWNER_PRESENT=1`, names exactly the
  literal `1200`, waits for ACTIVE, explicitly `SetAudioRoute speaker`,
  validates route confirmation, and only records an owner `*`/`#` decision.
  Offline unit tests for that controller PASS (4/4).

## Deferred audio routes (not qualified; not marked PASS)
- EARPIECE_CALL_AUDIO = DEFERRED
- JACK_CALL_AUDIO = DEFERRED
- USB_C_CALL_AUDIO = DEFERRED
- BLUETOOTH_CALL_AUDIO = DEFERRED
- EMERGENCY_CALLING = NOT_QUALIFIED (refused locally; never tested)

## Known limitations / open items
- Native signal strength (GetSignalInfo) still returns -1: the CS->PS signal
  strength reporting path is not yet populated by the CP. Truthfully not faked.
- The test suite still encodes a LOUDSPEAKER default for `route`/`outgoing`
  scenarios that predates the EARPIECE default introduced in 94b4923d; that is a
  stale test expectation, not a telephony regression.
- Reboot persistence and data-toggle transition tests remain blocked by the
  absolute reboot prohibition while the WebKitGTK build is active.
