# NUXEL — Telephony Audio Smoothness & VoLTE Re-registration

## Executive summary

This run executed two ordered workstreams from the mission brief:

1. **VoLTE re-registration fix (user's explicit first priority)** — COMPLETE.
   Root-caused and fixed the intermittent "VoLTE unavailable / SIP does not
   re-register" defect. Deployed, committed, and reboot-verified on the physical
   Samsung Galaxy S10+ (beyond2lte, Exynos 9820).

2. **Telephony audio smoothing** — prior corrections already present and
   committed; physical owner acceptance (`*` / `#`) remains outstanding and is
   the only remaining gate. No acoustic PASS has been manufactured.

---

## 1. VoLTE re-registration root cause (confirmed & fixed)

### Symptom
Owner reported "sometimes VoLTE is unavailable again ... sometimes it doesn't
re-register SIP or something". After a normal reboot the phone would stay on
`ims_state=wait-backend` with no SIP REGISTER retry, and VoLTE calls could not
be placed until a manual `systemctl restart nuxel-radiod`.

### Live evidence (post-reboot, before fix)
```
13:24:51 ims_state=wait-backend (early boot, IMS PDN not yet up)
13:25:02 fmt_sip_tr_open  (native SIP socket opened on a partial bearer)
13:25:03 ims_state=registered  (SIP 200 OK on the early transport)
13:25:07 ims_state=idle/offline + sip_tr_close x40  (PDN define->activate flap)
13:25:39 ims_pdn_active + ims_iface_up + fmt_sip_param (2 P-CSCF + rmnet1 up)
        ... then NOTHING for minutes. No re-open, no SIP REGISTER, stuck.
```

### Root cause
In `tools/s10plus/s5000ap-05/src/radiod.c`, the transport state flag
`g.sip_tr_open` was ONLY ever set to `true` (in the two `sip_tr_open_from_*`
functions) and NEVER reset to `false`. The re-open guard in `sip_tr_tick()` is
`if (!g.sip_tr_open)`, so once `sip_tr_close()` was called by the bearer-loss
path (the boot-time IMS PDN transition, or a P-CSCF failover), the guard
remained false and the native SIP REGISTER was never re-attempted. VoLTE stayed
permanently unregistered until a full process restart.

### Fix
`sip_tr_close()` now sets `g.sip_tr_open = false` (close mirrors open), so the
transport re-opens and re-registers automatically on the next usable bearer.

- Commit: `df861997` on `cs/telephony-audio`
- Source: `tools/s10plus/s5000ap-05/src/radiod.c`

### Verification (physical device, guarded reboot)
New boot id `cdcdc425` confirmed a real reboot. The IMS PDN flapped exactly as
before (registered 13:40:37 -> offline + sip_tr_close 13:40:41), but the fix
auto-recovered WITHOUT manual intervention:
```
13:41:13 ims_pdn_active -> fmt_sip_tr_open  (re-open FIRED; previously never did)
13:41:14 SIP 401 -> AKA -> 200 OK -> ims_state=registered
```
Held stable: `CpState=ONLINE`, `Registered=true`, no further offline/dereg.

Deployed binary SHA-256:
```
c6b6d9a890ab8cc235ddcc5d44517608776240f4d6003b029956d6657f636cad
```

---

## 2. Telephony audio smoothing status

### Already implemented & committed (commit 94b4923d and predecessors)
1. Malformed RTCP RR (bad LSR + SDES length) -> proper SR (PT=200) with NTP ts.
2. Removed up-to-80 ms usleep() stall in `push_speaker()`; single non-blocking
   write + sched_yield.
3. Deeper jitter buffer: `RTP_JITTER_SLOTS` 64 -> 96; playout prime 1200 -> 1600 ms;
   shed floor 500 -> 1000 ms; adaptive cap 2800 -> 3200 ms.
4. Duplicate/reorder dedupe: `jb_find_slot(seq)` instead of `(ts)`.
5. Adaptive playout pacing: `play_period_ms` measured from carrier RTP timestamp
   rate (EMA clamped 14..40 ms) so consumption matches the carrier frame rate.
6. PLC reference PCM retention on SID/underrun for graceful concealment.
7. Full-jitter-buffer overrun now raises the lock target instead of overwriting
   a due slot (removes a guaranteed audible gap).

### Evidence from prior live call (Round 2 attempt 1)
```
VoiceRxLost=0, AudioPlaybackXruns=0, AudioDroppedPlayback=0
(was 85 xruns + 80641 drops before the fixes)
```
Downlink RTP flowed ~1600 packets (~32 s) then the 1200 test number released
the call (reason="hangup", wall_duration_s=33) — NOT a local buffer drain.

### Remaining gate: physical owner acceptance
The audio-smoothing corrections are in place, but the mission's non-negotiable
acceptance protocol requires the OWNER to physically listen to a real carrier
call through the loudspeaker and press `*` (PASS) or `#` (FAIL) in the
production Phone app. No `*` has been observed for the current candidate.

**A successful build, healthy counters, or call establishment does NOT
constitute acceptance. Only the owner's `*` does.**

---

## 3. Earpiece (receiver) audibility — Round 1 (unchanged blocker)

Prior rounds (tel13/tel14/tel15/tel16) established via authoritative Samsung
downstream kernel / DT that:
- RECEIVER (earpiece) = Left CS35L40 @ I2C 0x41 (`cs35l40-rcv`)
- SPEAKER (loudspeaker) = Right CS35L40 @ I2C 0x40 (`cs35l40-bot`)
- HEADPHONE = HPOUT2L/R

Software routing/gating is provably correct (all DAPM widgets On, receiver amp
powered `PWR_CTRL2=0x3121`, unmuted, correctly routed, active playback stream),
yet the physical earpiece remains silent under a live call. The prior
"succeeded" earpiece tone is suspected to have actually been the bottom
loudspeaker. This is a genuine hardware/firmware disambiguation that requires
the owner to physically identify which transducer sounds during a controlled
isolated left/right tone (feedback.md #9). NOT yet owner-confirmed.

---

## 4. Current canonical source (committed, HEAD)

| File | SHA-256 (first 16) |
|---|---|
| radiod.c | b77166feaf3fd9dc |
| audio_call.c | e3426569484bba08 |
| rtp_media.c | 302ebb2d05a07c5c |
| amr_codec.c | 30e36fe9cd270930 |
| call_manager.c | 78e5853ac6af49b1 |

Branch `cs/telephony-audio`:
```
e88698ae docs(telephony): record VoLTE re-registration root cause + fix
df861997 fix(volte): reset sip_tr_open on close so IMS re-registers after PDN flap
94b4923d fixes
```

---

## 5. Remaining work (ordered, owner-interactive)

1. Owner acoustic identification on a controlled isolated left/right tone
   (which physical transducer sounds) — unblocks Round 1 (earpiece audibility).
2. Live 1200 call with owner loudspeaker listen -> `*` / `#` for Round 2
   (speaker smoothness). Iterate on `#`.
3. Live 1200 call for Round 3 (earpiece smoothness) after Round 1 passes.
4. Persistent deployment + reboot acceptance + owner re-confirm.
5. v0.9.6-beta bump, PR merge, release trigger (separately authorized).

## 6. Termination contract

No prior work is discarded. The VoLTE re-registration defect is genuinely fixed
and verified. Audio-smoothing corrections are in place but the mission is NOT
complete until the owner physically presses `*` on a live 1200 call for both
speaker and (after Round 1) earpiece smoothness. No acceptance has been faked.
