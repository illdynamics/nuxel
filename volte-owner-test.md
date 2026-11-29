# NUXEL — OWNER TEST: FIRST REAL VoLTE CALL

This is the final acceptance step for native VoLTE. The stack is implemented,
built and host-tested. The last part — a real call with two-way audio — must be
done by you, the owner, on the physical device.

> **NEVER TEST EMERGENCY CALLS.** Do not dial 112, 911, 999, 110, 118, 000 or any
> emergency service from Nuxel. Emergency calling is deliberately not
> implemented; the Phone app and the radio service refuse those numbers locally.
> Test only with a consenting person on an ordinary number.

---

## 1. Before you start

1. Make sure the device is on LTE with the SIM inserted and IMS registered.
2. On the device, open a terminal as the normal user and run:

   ```
   busctl --system call nl.nuxel.Radio1Bridge /nl/nuxel/Radio1 \
     nl.nuxel.Radio1 GetVoiceStatus
   ```

   You should see `registration` = `registered` and `volte` = `available`.
   If `volte` is `unavailable`, wait 30–60 s for IMS registration to finish and
   run it again. If it stays unavailable, collect diagnostics (§5) and do not
   dial.

## 2. Place an outgoing call

1. Open **Phone** from the launcher.
2. Either tap the number on the keypad, or type a few digits and pick the
   contact from the search list.
3. Tap the green **Call** button.
4. Watch the status: *Dialing… → Calling… → Connecting… → Ringing… → In call*.
   The timer starts only when the call is truly active.
5. Ask the person to say something, and say something to them.
   **Confirm you can hear them and they can hear you.**
6. Try the in-call controls:
   - **Mute** / **Unmute** (the other side stops/starts hearing you),
   - **Speaker** / **Earpiece**,
   - **Hold** / **Resume**,
   - the DTMF keypad (e.g. dial 1 on an automated menu).
7. Tap **End call**. The call screen closes and the call appears in **Recents**.

## 3. Receive an incoming call

1. Ask the consenting person to call you back on your number.
2. The Phone app should show an **Incoming call** screen with the caller name
   (if in Contacts) or number, and it should ring once per call — not
   repeatedly.
3. Tap **Answer** and repeat the audio check in step 2.5.
4. End the call, then repeat once with **Reject** to confirm the other side
   hears it ring out / be declined.

## 4. What “pass” looks like

- The other person hears your voice clearly and you hear theirs.
- No one-way audio, no long delay, no echo storm.
- Mute, speaker, hold and DTMF behave as described.
- Hangup ends the call for both sides.
- Incoming calls ring once and can be answered or rejected.
- Recents shows each call once, with the correct direction.

## 5. If something fails — collect diagnostics

Run these on the device (normal user where possible) and keep the output:

```
# Voice/registration state
busctl --system call nl.nuxel.Radio1Bridge /nl/nuxel/Radio1 \
  nl.nuxel.Radio1 GetVoiceStatus

# Recent radio/voice events (codes and states only, no audio or identities)
journalctl -u nuxel-radiod -n 400 --no-pager | grep -E 'voice_|sip_tr|ims_grant|audio_'
journalctl -u nuxel-radio-bridge -n 100 --no-pager
journalctl -u nuxel-bridge -n 200 --no-pager | grep -i call

# Which binary is running (provenance)
sha256sum /usr/libexec/nuxel/nuxel-radiod
systemctl show nuxel-radiod -p ExecStart -p ActiveState
```

Do not paste SIM authentication data (AUTN/RES/CK/IK) anywhere. None of the
commands above print it.

Send the output together with a one-line description of what happened (e.g.
“other side heard me, I heard nothing”, “call failed at Connecting”, “incoming
call never rang”).

## 6. If you need to roll back

On the device as root:

```
# Restore the previous radio binary kept by the installer
ls -d /var/lib/nuxel/radio-install.*   # pick the most recent timestamp
cp <that-dir>/nuxel-radiod /usr/libexec/nuxel/nuxel-radiod
# Disable voice capability advertisement (SMS/data unaffected)
sed -i 's/^Environment=NUXEL_IMS_VOICE=.*/Environment=NUXEL_IMS_VOICE=0/' \
    /etc/systemd/system/nuxel-radiod.service
systemctl daemon-reload
systemctl restart nuxel-radiod nuxel-radio-bridge nuxel-bridge
```

With `NUXEL_IMS_VOICE=0`, REGISTER advertises only SMS, `GetVoiceStatus`
reports `volte=unavailable`, and `Dial` refuses without placing anything.

---

## 7. PHYSICAL STATUS AS OF 2026-11-28 21:23 CET (read this first)

**The device is ready for your first call.** Registration is restored and genuine (the earlier
`480 Temporarily Unavailable` was a local regression in the voice REGISTER, now fixed — see
`volte-final-endgame.md`).

Current live state on the device (verified):
```
GetImsStatus   -> state=registered, reason=native-sip-200-ok, registered=true, sms_transport=available
GetVoiceStatus -> registration=registered, volte=available, calls=idle
radiod        -> sha256 3def9c5067b629f0 (first 16 hex digits) (running; matches the built binary)
```
Genuine lifecycle observed repeatedly, including after a normal reboot:
`secure-first REGISTER (Require/Proxy-Require: sec-agree) → 401 → native USIM AKA →
protected REGISTER (200 OK) → grant 3600 s → MMTel refresh (200 OK)`.

### Quick readiness check (optional)
```
busctl --system call nl.nuxel.Radio1Bridge /nl/nuxel/Radio1 nl.nuxel.Radio1 GetVoiceStatus
```
You want `"volte"` = `"available"` and `"registration"` = `"registered"`. If it briefly shows
anything else right after boot, wait 30–60 s — the daemon recovers by itself (honours Retry-After,
bounded, reboot-safe) and needs no manual restart.

### Do the first real call (sections 1–3 above)
Open **Phone**, choose a consenting contact, press **Call**, confirm the recipient's phone rings,
confirm two-way audio, hang up, then do one incoming-call test (Answer and Reject). **You** place
the call — do not test emergency numbers.

### What is still unproven (only a real call can show it)
Carrier voice entitlement for this subscription, a dedicated QCI-1 voice bearer, and true
bidirectional audio through the carrier. If a call fails, use §5 to collect the redacted
diagnostics; the journal shows SIP dialog state, provisional responses, codec selection,
RTP/RTCP counters, audio capture/playback and call teardown, but never authentication secrets or
private audio.

### Rollback (now also one-shot)
```
sudo /var/lib/nuxel/rollback-endgame-20261128T202313Z/rollback.sh
sudo systemctl daemon-reload && sudo systemctl restart nuxel-radiod nuxel-radio-bridge
```
or, to keep the binary and only stop advertising voice:
set `Environment=NUXEL_IMS_VOICE=0` in a radiod drop-in and restart `nuxel-radiod`.

---

## Update (2026-11-29) — ready for your first call

The device is live now with genuine native IMS registration (`registered`,
`volte=available`) and 4 IPsec SAs installed. Two last integration defects were fixed this
run (the voice REGISTER now keeps the SMS feature tag, and the Phone→radio bridge no longer
reports a false "not available" during a restart). Run before calling:

```
busctl --system call nl.nuxel.Radio1Bridge /nl/nuxel/Radio1 nl.nuxel.Radio1 GetVoiceStatus
```
Expect `"registration"="registered"`, `"volte"="available"`.

Then open **Phone**, pick a consenting contact, press **Call**. You place the call — never
emergency numbers. Voice entitlement / dedicated bearer / remote audio can only be confirmed
by that real call. Rollback if needed:
`sudo /var/lib/nuxel/rollback-radio-bridge-20261128T215248Z/rollback.sh` and
`sudo /var/lib/nuxel/radio-install.5qyKbC/rollback.sh`.

## Status after the final endgame run (2026-11-29, head `131d410d`)

Deployed radiod `153a49036d1a`. Post-reboot (boot id `5979541f`, normal boot):
- IMS: **registered** (`401 → AKA → 200 OK`, 4 ESP SAs, 3600 s grant) and
  `GetVoiceStatus = registered / volte=available` from the unprivileged `nuxel` uid.
- AP VoLTE readiness bit now sent **truthfully** to the modem (was always `not_ready`).
- LTE, SMS (17 messages, integrity ok), Contacts (5), audio backend all restored.
- `READY_FOR_OWNER_TEST_CALL = TRUE`.

**Still owner-only** (nothing claimed): open Phone → call a consenting contact →
recipient rings → bidirectional audio → hang up → incoming call. The agent placed no
calls, emitted no INVITE, sent no SMS. Emergency numbers remain refused locally.
If anything fails, capture `journalctl -u nuxel-radiod` around the call (redacted diagnostics
already emit `voice_call_state`, `sip_tr_rx`, bearer events) and report it.

## Update — endgame run 2 (2026-11-29 ~00:55–01:45 CET, uncommitted D-REG-4 on `ba6edb4f`)

**Live device unchanged in behavior, still ready.** The running radiod is the deployed
`131d410d` binary (sha `153a49036d1a`); `GetImsStatus = registered /
native-sip-200-ok`, `GetVoiceStatus = registered / volte=available`, 4 IPsec SAs.
Since boot: **0** SIP 480s, 1×`401`→AKA, 3×`200`, two full `refresh-sent → registered`
cycles (00:48 initial, 00:48 MMTel refresh, 01:48 natural refresh).

**What changed this run:** a registration-lifecycle defect (**D-REG-4**) was finally
reproduced and fixed — see `volte-final-endgame.md` §D-REG-4. It only bites when the
P-CSCF retransmits its old 401 just before a refresh; the fix keeps the renewal
cadence intact and ignores the stale challenge. It is built, host-tested on Darwin
and natively on AArch64, and its regression test passes on both. It has **not** been
installed on the device yet (deployment is deliberately left to a focused
install-and-reboot step so an in-flight owner registration is never disturbed).

**Before calling:** as above — `GetVoiceStatus` must show
`"registration"="registered"`, `"volte"="available"`, then open **Phone**, pick a
consenting contact, press **Call**. You place the call; never emergency numbers.
No INVITE was emitted by the agent; emergency numbers remain refused locally.

---

## 8. UPDATE — 2026-11-29 ~10:35 CET (FIRST PHYSICAL CALL COMPLETED)

The first physical outgoing VoLTE call to **1200** (voicemail, owner-authorized) was placed
through the production stack and succeeded end-to-end:

- INVITE on the protected IMS port, `100 Trying`, **`200 OK` with SDP**.
- **AMR-NB** negotiated; **RTP TX and RX both advancing**, `VoiceRxLost 0`.
- Decoded AMR written to the real `nuxel-call-playback` PipeWire stream, **0 xruns**.
- **Mute** froze TX and resumed it; **hangup** ended the call (BYE), state back to `idle`.
- Re-verified **after a normal reboot** (boot `2fc12e6b`).

So the stack now *places a real carrier call with two-way RTP and decoded playback*.
What still needs you (the agent cannot hear the phone):

1. **Audibility** — call 1200 again (or your father). Do you hear the greeting/voice?
2. **Speakerphone** — tap **Speaker**; do you hear it from the loudspeaker? Tap **Earpiece**.
   If the audio stays quiet or in the wrong place, note it — the route button will only
   light up when the mixer readback confirms it, and it will show a failure message if not.
3. **Two-way** — with your father: does he hear you, do you hear him?
4. **Incoming** — ask someone to call you; check the incoming screen, caller id, ring.

The in-app **Speaker** button is icon + label, turns green only when the confirmed route is
loudspeaker, and reports "Audio route change failed" when it is not.

Diagnostics (no secrets):
```
busctl --system call nl.nuxel.Radio1Bridge /nl/nuxel/Radio1 nl.nuxel.Radio1 GetDiagnostics
journalctl -u nuxel-radiod -n 400 | grep -E 'voice_|sip_|rtp_|audio_'
```

---

## 2026-11-29 — FINAL POLISH OWNER TEST (visible voicemail)

Prepared state (boot `ef09bc2e…`, after two guarded reboots): IMS `registered /
native-sip-200-ok`, VoLTE `available`, SMS transport `available`, SIM `ready`, call
manager `idle`, sink at 50 %, microphone preference enabled and enforced.

**Steps (you must stay at the phone):**
1. Open Phone (already running; launcher → Phone).
2. Keypad tab → type **1200** visibly.
3. Tap the green **Call** button yourself.
4. Observe: Dialing… → Calling/Connecting… → In call + live duration.
5. Listen on the earpiece; tap **Speaker** (louder) and back (earpiece). The label shows
   the *confirmed* route.
6. Optional: **Mute** → greeting stops hearing you → Unmute.
7. **End call**; Phone returns to the previous tab; Recents shows it once.
8. Confirm system sound (volume key preview) and Recorder playback still work.

Report which steps differed from the above; the logs
(`journalctl -u nuxel-radiod -n 400 | grep -E 'voice_|sip_|rtp_|audio_'` and
`busctl --system call nl.nuxel.Radio1Bridge /nl/nuxel/Radio1 nl.nuxel.Radio1 GetDiagnostics`)
contain counters only (no audio/identity).

For a real person-to-person call use a contact you are authorized to call; emergency
numbers remain unsupported.

---

## Run 4 owner test addendum (2026-11-29)

Before the visible 1200 test, these were fixed live and verified by API:
session bus no longer drops uid-1000 clients; radio bridge reconnects after a
radiod restart; Home top bar is the single bar over native apps.

Still open: an active call can vanish from the call manager a few seconds after
connect (no BYE logged). Until that is fixed, the on-screen End call control
cannot be accepted. The owner-visible 1200 call and the authorised girlfriend
test (+31 6 49353067) have **not** been placed yet. Emergency calling remains
unsupported.
