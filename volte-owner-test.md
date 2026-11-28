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

## 7. PHYSICAL STATUS AS OF 2026-11-28 EVENING (read this first)

The stack is now **deployed and reboot-persistent** on your device (see
`volte-physical-endgame.md`). But **the carrier is currently refusing IMS registration**:
the P-CSCF answers the initial REGISTER with `480 Temporarily Unavailable` for this subscription.
Until it accepts again, `GetVoiceStatus` will report `volte=unavailable` and **Dial refuses without
placing anything** (verified).

### How to know it is ready for your first call
Run on the device:
```
busctl --system call nl.nuxel.Radio1Bridge /nl/nuxel/Radio1 nl.nuxel.Radio1 GetVoiceStatus
```
Wait for `"volte"` = `"available"` (registration `registered`, IMS `registered/native-sip-200-ok`).
You can watch it recover:
```
busctl --system call nl.nuxel.Radio1Bridge /nl/nuxel/Radio1 nl.nuxel.Radio1 GetImsStatus
# ready when state = registered ; while blocked it shows
#   state=retry-wait reason=pcscf-temporarily-unavailable
```
The daemon now retries by itself (honouring Retry-After, bounded) and survives reboots, so you do
**not** need to restart anything; just re-check periodically.

### When it shows available
Follow sections 1–3 above exactly (open Phone, pick your contact, press Call). This is the first
real call — **you** must place it. Do not test emergency numbers (they are refused by design).

### If 480 persists for a long time
That is a network/account-side condition for this SIM, not something the Phone can fix. If you can,
confirm on a stock VoLTE handset with the same SIM whether IMS registration works; that tells us
whether the carrier service is down for the account or whether there is a remaining P-CSCF nuance
we can chase with the exact 480 response.
