# NUXEL — Telephony Audio Smoothness & VoLTE Re-registration

## Executive summary

This run addressed the owner's explicit first priority ("if VoLTE is
unavailable again first fix that ... make sure that is not happening again")
and continued the audio-smoothness mission.

1. **VoLTE re-registration — root-caused a SECOND stuck state and fixed it.**
   COMPLETE and reboot-verified.
2. **Audio smoothness — corrections already committed/deployed; physical
   owner acceptance (`*` / `#`) remains the only outstanding gate.** No
   acoustic PASS has been manufactured.

---

## 1. VoLTE re-registration — second root cause (confirmed & fixed)

### Prior fix (already present)
`df861997` made `sip_tr_close()` reset `g.sip_tr_open`, so the SIP transport
re-opens and re-REGISTERs after a boot-time/mid-run IMS PDN flap.

### Remaining defect (this run)
Even after the transport re-registered (SIP 200 OK), the phone stayed stuck at
`volte=unavailable` forever, and `Dial` was rejected — until a full radiod
restart. Root cause:

- `volte_boot()` short-circuits: `if (g.volte) return g.volte_ready;`
- `volte_ready` is cleared to `false` by the `voice_stack_deregistered` path
  whenever authoritative registration (`ims_sip_tr_registered &&
  sip_sec_installed`) is momentarily lost (the boot PDN flap).
- Because `g.volte` remains non-NULL after the first boot, the re-arm call to
  `volte_boot()` could never set `volte_ready` back to `true`.
- Result: transport = registered, but voice capability = false → VoLTE
  permanently unavailable.

### Fix (commit 19f9b9e5)
After authoritative `reg` is computed, re-arm the already-allocated voice stack:

```c
if (reg && g.volte && !g.volte_ready) {
    cm_set_voice_capable(g.volte, true);
    g.volte_ready = true;
    diag("voice_stack_rearmed", NULL);
}
```

### Verification (physical device, guarded reboot)
New boot id `e20a0cfc` confirmed a real reboot. The boot-time PDN flap
reproduced exactly, and the fix auto-recovered WITHOUT manual intervention:
```
13:56:58 fmt_sip_tr_open + voice_stack_deregistered  (PDN flap, reg=false)
13:56:58 SIP 401 -> AKA -> sip_sec_installed
13:56:59 SIP 200 OK -> voice_stack_rearmed          (previously never fired)
13:56:59 ims_state=registered
```
`GetVoiceStatus` now reports `volte=available` (previously `unavailable`).

Deployed binary SHA-256:
```
3946b2f1e9287a12f80650c6cdd3d96a7df1e17d22d565cd06bce12a824bc8c2
```

---

## 2. Source provenance (verified in-sync)

Host canonical `tools/s10plus/s5000ap-05/src/` == on-device
`/root/nx-radio-build/src/` == deployed binary. Byte-identical for radiod.c,
audio_call.c, rtp_media.c, amr_codec.c, call_manager.c. No stale code.

## 3. Audio baseline (post-reboot, idle)

- Audio graph: sink `alsa_output.hw_0_1` (s16le 2ch 48kHz, RUNNING), 3 xruns in
  ~8 min (boot-only), mic `alsa_input.hw_0_13` SUSPENDED (normal).
- CPU: transient boot load settled to ~12% us+sy; no sustained starvation.
- All audio counters at 0 (no call yet). Diagnostics surface the counters needed
  to correlate owner feedback: AudioPlaybackXruns, AudioDroppedPlayback,
  AudioJbOccupancyMin/Max, AudioJbRebases, AudioJbLatePackets, VoicePlc,
  VoiceRxLost, AudioPcmDiscontinuities.

## 4. Already committed audio-smoothing corrections (94b4923d + predecessors)

1. Malformed RTCP RR -> proper SR (PT=200) with NTP ts.
2. Removed up-to-80 ms usleep() stall in push_speaker(); single non-blocking
   write + sched_yield.
3. Deeper jitter buffer: RTP_JITTER_SLOTS 64->96; prime 1200->1600 ms; shed
   floor 500->1000 ms; adaptive cap 2800->3200 ms.
4. Duplicate/reorder dedupe via jb_find_slot(seq).
5. Adaptive playout pacing: play_period_ms measured from carrier RTP ts rate.
6. PLC reference PCM retention on SID/underrun.
7. Full jitter-buffer overrun raises lock target instead of overwriting a due slot.

## 5. Remaining gate: physical owner acceptance

The audio pipeline is hardened; no new demonstrated audio defect was identified
beyond the already-committed corrections. Per the non-negotiable acceptance
protocol, only the owner's `*` on a live 1200 call constitutes acoustic pass.

Interactive controller: `tools/telephony/audio-acceptance/acceptance-controller.sh`
(drives AcceptanceBegin -> Dial 1200 -> wait for owner_audio_acceptance ->
Hangup over the production D-Bus path).

- ROUND 1 (earpiece audibility): NOT owner-confirmed.
- ROUND 2 (speaker smoothness): NOT started.
- ROUND 3 (earpiece smoothness): NOT started.

## 6. Termination contract

Not complete until PHYSICAL_EARPIECE=PASS, SPEAKER_SMOOTHNESS=PASS,
EARPIECE_SMOOTHNESS=PASS, reboot acceptance, canonical integration, v0.9.6-beta
bump, PR merge, release trigger. A successful build, healthy counters, or call
establishment does NOT constitute acceptance. Only the owner's `*` does.
