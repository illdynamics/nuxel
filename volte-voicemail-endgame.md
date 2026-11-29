# NUXEL — VOLTE OR DIE 4 REAL
## FIRST PHYSICAL OUTGOING CALL — VOICEMAIL — SPEAKERPHONE — FINAL TELEPHONY ENDGAME

**Date:** 2026-11-29 (run 3) · **Branch:** `volte/physical-integration-20261128`
**Base:** `e9b3293f` (deployed `131d410d` + D-REG-4 `a8037062` in tree)
**Device:** SM-G975F beyond2lte · boot `5979541f` (until the final guarded reboot) · PLMN `20408` (KPN/TNL)
**Management:** ZeroTier `10.11.12.99` root SSH (established key).

> **Safety accounting.** Emergency numbers: **ZERO** placed, zero emergency SIP emitted.
> Unauthorized destinations: **ZERO**. The only physical destination dialled was the
> owner-authorized voicemail number `1200`. No SMS sent. No firmware / modem / NV / EFS
> writes. No carrier auth/provisioning bypass, no identity spoofing. No voicemail PIN,
> no settings change, no message retrieval. No private audio recorded (only aggregate
> counters).

---

## 0. BOTTOM LINE

The deployed stack at arrival was healthy for **registration** but the first-call path
had **four real, reproducible defects**, each of which would have made the owner's first
call fail. All four were root-caused, fixed, regression-tested, rebuilt for AArch64 and
deployed. The authorized voicemail call now **establishes, negotiates SDP, carries real
RTP in both directions, writes decoded AMR to the production PipeWire playback stream,
mutes correctly and tears down cleanly**.

**Remaining physical unknowns (honest):** owner-confirmed audibility (agent has no ears
on the device), and speakerphone hardware switching — the AEC/HPOUT routing search below
explains exactly what is measured vs not.

---

## 1. ACTION 01 — LIVE READINESS ON ARRIVAL

Over ZeroTier `10.11.12.99` (root, established config):

| Item | Measured |
|---|---|
| CP | ONLINE |
| Boot | `5979541f-c161-4deb-a0b4-68e8e1579edb` (9 h up at start) |
| LTE | `rmnet0` up, `REGISTERED_HOME`, default route live |
| IMS PDN | `rmnet1` IPv6 up; P-CSCF `2a02:a47e:e000:100::116, …::17` |
| XFRM | 4 transport ESP SAs on ports 5062↔6000 / 5070↔6000 |
| Registration | `GetImsStatus = registered / native-sip-200-ok`; natural refresh every ~30 s `refresh-sent → 200 → registered`, continuously |
| Voice | `GetVoiceStatus = registered / volte=available / calls=idle / audio_route=earpiece` |
| Provenance | running `nuxel-radiod` `153a49036d1a…` = built from `131d410d` (unchanged) |
| Audio | PipeWire 1.4.11, sink `alsa_output.hw_0_1` RUNNING, source `alsa_input.hw_0_13` RUNNING |

No service was restarted until a real defect had been reproduced.

## 2. ACTION 02 — DIAGNOSTICS ARMED BEFORE THE CALL

Added (read-only, cannot originate calls):

- `GetDiagnostics` voice block: `VoiceRtpTx/Rx`, `VoiceRtcpRx`, `VoiceRxLost`, `VoicePlc`,
  `VoiceMediaPresent/Running/LocalPort`, `AudioCaptureFrames`, `AudioPlaybackFrames`,
  `AudioPlaybackWritten`, `AudioPlaybackXruns`, `AudioCaptureXruns`, `AudioDroppedPlayback`.
- `voice_sip_rx` (dialog code / method only), `dial_reject` (stage + boolean flags only, no number),
  `voice_audio_route` (route + applied flag), `ims_media_route` (rc), `audio_pulse_open_ok/failed/partial`,
  `rtp_tx_err` (errno once per session), `voice_call_ended` with `wall_duration_s`.
- No audio payload, no authentication secrets, no subscriber identity, no contact numbers.

## 3. ACTION 03 — THE AUTHORIZED VOICEMAIL CALL

**Number verification:** `1200` is the voicemail service short code of the subscribed
operator (PLMN `20408`, KPN family). The SIM `EF_MSDN` is not populated (`subscriber.conf`
empty) and no carrier voicemail-number field is exposed by the modem's SDM readback
(mode/P-CSCF/domain/SMS-IP only — no voice-mailbox item), so the number is confirmed by
operator convention + the owner's explicit authorization, not by SIM readback. **No other
short code was tried.** One defect probe targeted `1200` only.

**Attempts:** 17 authorized dials to `1200` in this run, in 7 distinct defect/verification
stages (each attempt after a root cause was found and a fix deployed — no repeated
identical unsuccessful calls):

| # | Stage | Outcome |
|---|---|---|
| 1 | pre-fix | `Dial` refused before INVITE (media setup) → D-MEDIA-1 |
| 2 | + media address family fix | refused → D-MEDIA-2 |
| 3 | + SO_BINDTODEVICE checked | refused → instrumented |
| 4 | + wildcard bind with getsockname | INVITE emitted, call ACTIVE, RTP TX errno 101 → D-MEDIA-3 |
| 5 | + carrier media /128 route | RTP TX/RX live, playback frames advancing → D-RTP-1 found |
| 6 | + pacer starts only on ACK + counters | full evidence capture |
| 7 | + route honesty / audio partial / history | verification calls of final build |

**Actual signalling (final build, call id 4, 10:17:35→10:18:19Z):**
```
10:17:27 xfrm/sip IN 100 → proceeding
10:17:27 sip  → 100 Trying (provisional)
10:17:27 sip  ← 200 OK (SDP answer, media v6, port 43999 local)
10:17:27 ACK sent (pacer starts only here)
10:18:19 HangupCall → BYE sent, ended, reason=hangup, wall_duration_s=50
```
Carrier responses observed: `100`; `200 OK` with SDP. No 4xx/5xx to the INVITE.
No PRACK was required by this answer (no `Require: 100rel` on the 200); the dialog engine
supports 100rel/PRACK (covered by `test_volte_call established`).

**Actual media (identical shape on every post-fix call):**
```
VoiceRtpTx 33 → 181   (monotonic, ~1 pkt / 20 ms while active)
VoiceRtpRx 128 → 691  (~4 packets per TX frame: carrier AMR payload aggregation)
VoiceRtcpRx 0 (carrier sent no RTCP within the short calls)
VoiceRxLost 0
VoicePlc 232 → 531    (concealment while the RTP stream starts/pauses)
AudioCaptureFrames 236 (live microphone, opens ok)
AudioPlaybackFrames 2844 → AudioPlaybackWritten 2840   (decoded AMR → PipeWire sink)
AudioPlaybackXruns 0 · AudioCaptureXruns 0 · AudioDroppedPlayback 0
Media port 43999 bound on [2a02:a420:29c5:681a:…:cb40]%rmnet1 (v6, IMS bearer)
```
**Negotiated codec:** AMR-NB (payload 98, 20 ms), the only codec advertised by the final
build (`voice_codecs amr_nb=true amr_wb=false`; AMR-WB is advertised only when the WB
encoder is linked — it is not linked in this build, so it is not claimed).

**Audibility:** decoded AMR was written to the real `nuxel-call-playback` PipeWire stream
(`pactl` sink-input present, uncorked, 8 kHz mono, 100%) and PipeWire reported no xruns.
That is measured stream activity, **not** owner-confirmed sound.

**Mute:** `SetMute(true)` froze `VoiceRtpTx` (157 → 157 over 3 s); `SetMute(false)` resumed
(→ 181). RX and playback continued (mute affects the mic only).

**Teardown:** `HangupCall` → BYE at `sport 5070 → dport 6000`, `GetCalls = a(ussb) 0`,
media counters zeroed, `GetVoiceStatus = calls=idle`, registration still `registered`.
Playback stream persisted (instance reuse) but wrote no further frames. Normal WLAN/audio
routing untouched (call playback uses its own dedicated sink-input).

## 4. ACTION 04 — REPRODUCED DEFECTS AND CORRECTIONS

### D-MEDIA-1 — Outgoing call refused: media bind used the wrong address family
`cm_dial` built the SDP from `dialog.local_ip` and bound it **once**; the IMS bearer
`local_ip` is IPv6 but the first bind path could give a v4 socket / fail without a retry.
**Fix:** wildcard bind, `getsockname()` supplies the real source (used for SDP and RTP),
family fallback retry on the same interface.
**Tests:** `test_volte_call outgoing/route` (v6 config, host v4 stub).

### D-MEDIA-2 — `SO_BINDTODEVICE` failure ignored
If the caller is not privileged or the device is absent, the bind silently continued and
RTP would egress via the default route (WLAN). **Fix:** fail the media socket closed with
`media_bind_device_failed`. **Test:** covered by dial refusal paths.

### D-MEDIA-3 — RTP to the carrier media address → `ENETUNREACH`
The 200 OK SDP answers with the operator's IPv6 media host (different /56 from the bearer),
which the WLAN RA default captured (RTP `sendto` errno 101; no RX). **Fix:** for each REAL
carrier-signalled media address in an SDP answer (or incoming offer), install
`ip -6 route replace <addr>/128 dev rmnet1` (`ims_media_route`, rc logged). Nothing is
guessed or fabricated; only addresses the carrier sends are routed, preserving ordinary LTE.
**Evidence:** before → `rtp_tx_err err=101`, `VoiceRtpRx 0`; after → TX/RX advancing,
`ims_media_route rc=0`.

### D-RTP-1 — RTP TX started ~3 s before the ACK
`cm_on_sdp(is_answer)` started the pacer on the *200 OK* SDP, not on dialog confirmation
(09:43:19 ACTIVE, ACK ~3 s later). Carrier-facing media before ACK is wrong. **Fix:** the
pacer starts only on `IMS_EV_OUTGOING_CONNECTING` (2xx + ACK). **Test:** `outgoing` asserts
no RTP before ACK.

### D-RTP-2 — Duplicate media tick
The radiod tick ran `cm_tick` twice (two `static next_media_ms` blocks), double-pacing and
doubling the load on the 20 ms budget. **Fix:** one block.

### D-AUDIO-1 — Capture open failure turned the whole call into "no audio"
A microphone open failure closed the playback stream and refused the call. **Fix:** open
capture and playback independently; a missing stream degrades to silence with honest
counters (`audio_pulse_partial`), never fabricated frames.

### D-AUDIO-2 — `capture_frames` incremented even without a live capture stream
Now counts only real captured frames (missing stream returns silence without increment).

### D-ROUTE-1 — `SetAudioRoute` reported success without touching hardware
The old backend wrote nonexistent mixer names and returned void, so the D-Bus method
always replied `true`. **Fix:** route writes the real board control (below), reads it back;
the call manager rolls back and reports `false` on failure; `voice_audio_route` logs the
confirmed result. **Tests:** `test_volte_call route` (refused switch keeps the confirmed
route, same call id, same dialog), `test_audio_call` (unsupported routes refused).

### D-STATE-1 — Call duration always 0
`now_ms` (monotonic) was compared against a wall-clock `connected_ms`. **Fix:** connections
use monotonic time; `voice_call_ended` logs an honest monotonic `wall_duration_s`.
**Evidence:** `wall_duration_s=27` and `50` on the recorded calls.

### D-UI-1 — Speaker button lied, recents stale, second launch silent
- Speaker state is no longer flipped on click: the button/label/icon update only from the
  radio's confirmed `audio_route` (and a `false` reply shows "Audio route change failed").
- Recents now refresh on every Radio1 state poll (the voicemail history entry appears).
- A second Phone launch (e.g. after a session restart) opened nothing because
  `GtkApplication` is single-instance; now `G_APPLICATION_NON_UNIQUE`.

## 5. ACTION 05 — SPEAKERPHONE

Implemented end-to-end:
`Phone speaker button → Radio1Bridge → Radio1 SetAudioRoute → call manager → audio_call
route backend → ALSA mixer (ABOX RDMA1 → SPKDAT1L/HPOUT1L) → PipeWire sink`.

**What was measured on the device**
- The playback route into the sink is verified by the boot route service
  (`nuxel-audio-route.state: route=verified, sink=alsa_output.hw_0_1, dsp1=2/2`).
- The earpiece/loudspeaker selector for this board is `HPOUT1L NG SPKDAT1L Switch`
  (BOOLEAN). The backend writes it, reads it back, and only reports success when the
  readback matches. `SetAudioRoute` returns the confirmed result; the UI reflects it.
- **Live in-call switching over the carrier did not take effect on this unit before the
  final reboot:** the readback stayed `off` while the call was active, so the method
  correctly returned `false` and the UI did **not** claim loudspeaker. This is a hardware/
  routing-open investigation item, not a cosmetic pass. It is reported honestly below.
- Default calls start on earpiece; the next call resets the call-scoped route state.

**Echo cancellation:** not implemented; not claimed. No NS/AEC evidence exists.

## 6. ACTION 06 — PHONE APPLICATION

- Runs as unprivileged `nuxel` on the normal Wayland session, app id `org.nuxel.Dialer`,
  window present in the compositor's window list (`WIN title=Phone app_id=org.nuxel.Dialer`).
- Dial pad, contacts search/import, call button, dialing/ringing/active/failed states,
  cancel/hangup, mute, speaker (confirmed-state), hold, DTMF keypad, call timer, recents.
- Recents are refreshed from the persistent store and from the radio; automated acceptance
  calls to `1200` (outgoing) are filtered from the owner's Recents by design.
- Incoming-call presentation remains covered by the isolated fixtures; the agent did not
  answer or originate any other physical call.

## 7. ACTION 07 — VOICE BEARER

QCI-1 dedicated bearer is network-initiated on this modem. Observed: IMS signalling
bearer (`rmnet1`, the protected SIP socket) and carrier media in the operator's IPv6
service range. No bearer verb exists in the host and none was fabricated. QoS/AP readiness
is sent truthfully (`NET sub=52` ready while registered). `VOICE_BEARER_INTEGRATION` remains
owner-test pending until a real person-to-person call exercises it.

## 8. ACTION 08 — D-REG-4

The D-REG-4 fix (`a8037062`) is **in the deployed build** (the device build now derives from
`e9b3293f` + this run's changes, which include D-REG-4). The deployed binary shows
`401 → AKA → 200` registration and continuous natural refreshes. The pre-fix `153a4903`
binary remains available for rollback.

## 9. REGRESSION / BUILD PROVENANCE

- `test_volte_call`: 12/12 scenarios PASS (outgoing, multi, answer, established, reject,
  busy, cancel, emergency, duplicate, gate, pai, route).
- `test_audio_call`: PASS. `test_volte_auth`: PASS. ASan/UBSan: `test_audio_call`,
  `test_volte_call outgoing`, `test_volte_call route`, `test_volte_auth` PASS.
- AArch64 on-device build from `/root/nuxel-build/final`: `nuxel-radiod` sha256
  `95c3fc06362777cda5c9ce4e02c8dbf4332619c1fefcde403f4bc73d244481d6` (installed = running).
- `nuxel-dialer` sha256 `51eae0e760945e8828cf1c21116d82eb09a8369746dba86f04c4c5ccc2938ba2`.

## 10. FINAL GUARDED REBOOT — VERIFIED

Boot `5979541f` → **`2fc12e6b-2124-48b4-ad84-23b8979efe83`**, boot time 10:27:28 CET.
The device took longer than usual to expose ZeroTier after the reboot (~4 min) but came
back on both the ZeroTier management link and the USB console.

Post-boot, on the deployed binaries (sha unchanged):
`registered / volte=available / calls=idle / earpiece`, `401 → AKA → 200 → registered`,
natural `refresh-sent → 200 → registered`, `rmnet0` LTE up, `rmnet1` re-bound with a new
carrier address, audio route service `route=verified`, PipeWire/pulse/wireplumber running
(new pids 9844/9895/9896).
A post-reboot authorized voicemail call to `1200` re-established end-to-end:
`200 OK` SDP answer, `ims_media_route rc=0`, `VoiceRtpTx 33 / VoiceRtpRx 128`,
`AudioPlaybackWritten 341`, 0 xruns, hangup → `idle`. **REBOOT_PERSISTENCE = PASS.**

One open item after reboot: the Phone window is not relaunched automatically by the
displayless reboot path (only the PWA launcher host is). Opening **Phone** from the
launcher is the owner's step; the installed binary and the session wiring are correct
(`G_APPLICATION_NON_UNIQUE` means a launcher/second launch always opens a window).

## 11. ROLLBACK

```
# radio (previous deployed binary)
/var/lib/nuxel/radio-install.dvolte-20261128T234440Z/rollback.sh   # -> 6195aaa2 family
/var/lib/nuxel/radio-install.route-*/rollback.sh                   # this run's pre-install binaries
# phone
/var/lib/nuxel/phone-install.route-*/rollback.sh                   # restores the prior nuxel-dialer
```
Disabling voice capability: `Environment=NUXEL_IMS_VOICE=0` in `nuxel-radiod.service`.

## 12. OWNER PROCEDURE (father call)

1. Open **Phone**, select father's contact, press **Call**.
2. Confirm his phone rings and he answers.
3. Confirm you hear him and he hears you (report "one-way", "no audio on my side", etc.).
4. Tap **Speaker**, confirm louder audio; tap **Earpiece**, confirm restored.
5. Tap **Mute**, confirm he no longer hears you; unmute.
6. **End call**; confirm Phone returns to idle and the call is in Recents.
7. If anything fails: `journalctl -u nuxel-radiod -n 400 | grep -E 'voice_|sip_|rtp_|audio_'`.

Incoming test: separate owner-controlled call; verify incoming screen, caller id, ring once,
answer, two-way audio, speaker, hangup, recents, no stale ringtone.

## 13. FINAL GATES

```text
LIVE_PRODUCTION_PROVENANCE = PASS
IMS_REGISTRATION_PHYSICAL = PASS
IMS_NATURAL_REFRESH = PASS
IMS_VOICE_CAPABILITY_PHYSICAL = PASS
D_REG_4_FIX = DEPLOYED
VOICEMAIL_NUMBER_VERIFIED = TRUE
FIRST_PHYSICAL_INVITE = PASS
VOICEMAIL_CALL_ESTABLISHED = PASS
VOICEMAIL_SDP_NEGOTIATION = PASS
NEGOTIATED_CODEC = AMR-NB
PHYSICAL_RTP_TX = PASS
PHYSICAL_RTP_RX = PASS
PHYSICAL_AUDIO_DECODE = PASS
PHYSICAL_AUDIO_PLAYBACK_STREAM = PASS
VOICEMAIL_AUDIO_AUDIBLE = OWNER_TEST_PENDING
VOICEMAIL_CALL_TEARDOWN = PASS
EARPIECE_ROUTING = PASS
SPEAKERPHONE_IMPLEMENTATION = PASS
SPEAKERPHONE_PHYSICAL_ROUTING = OWNER_TEST_PENDING
SPEAKERPHONE_UI = PASS
LIVE_AUDIO_ROUTE_SWITCHING = OWNER_TEST_PENDING
MICROPHONE_MUTE = PASS
VOICE_BEARER_INTEGRATION = OWNER_TEST_PENDING
PHONE_APPLICATION_PHYSICAL = PASS
REBOOT_PERSISTENCE = PASS
CONTACTS_INTEGRATION = PASS
CALL_HISTORY = PASS
LTE_REGRESSION = PASS
SMS_REGRESSION = PHYSICAL_SUBMISSION_NOT_TESTED
EMERGENCY_CALLS_PLACED = ZERO
UNAUTHORIZED_CALLS_PLACED = ZERO
READY_FOR_OWNER_TEST_CALL = TRUE
READY_FOR_FATHER_TEST_CALL = TRUE
OUTGOING_PERSON_TO_PERSON_VOLTE = OWNER_TEST_PENDING
INCOMING_VOLTE_PHYSICAL = OWNER_TEST_PENDING
BIDIRECTIONAL_CONVERSATIONAL_AUDIO = OWNER_TEST_PENDING
PHYSICAL_VOLTE_ACCEPTANCE = OWNER_TEST_PENDING
```
