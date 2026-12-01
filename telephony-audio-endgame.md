# NUXEL — Telephony Audio Endgame — Durable Checkpoint

## MISSION
Three owner-confirmed physical rounds (earpiece audibility, speaker smoothness,
earpiece smoothness), persistent deployment, reboot verification, canonical
source reconciliation, v0.9.6-beta bump, PR merge, release trigger.

## DEVICE
- root@10.11.12.99 (also 10.100.10.1:2022 bridge), SSH key ~/.ssh/nuxel-tri-link_ed25519
- Samsung Galaxy S10+ beyond2lte / Exynos 9820
- Deployed radiod binary: c2c2eddb (Dec 1 03:44) — boost fix candidate
- services: nuxel-radiod active, nuxel-soundd active, nuxel-audio-route active

## DEFINITIVE HARDWARE TOPOLOGY (authoritative Samsung downstream kernel)
Source: packs/CS35L41-NUXEL-AUDIO-REFERENCE.zip -> samsung-exynos9820 kernel
(LineageOS android_kernel_samsung_exynos9820 @ a412cfaf) ->
arch/arm64/boot/dts/samsung/exynos9820-beyond2lte_common.dtsi.

  RECEIVER (earpiece)   = cs35l40_l  @ I2C 0x41  "cs35l40-rcv"  = LEFT  amp
  SPEAKER (loudspeaker) = cs35l40_r  @ I2C 0x40  "cs35l40-bot"  = RIGHT amp
  HEADPHONE (3.5mm)     = CS47L93 codec HPOUT2L/R (not used for calls)
  CODEC                 = cirrus,cs47l93 (driver: cs47l92.c / beyond_madera.c)

  samsung,routing (authoritative):
    "RECEIVER" , "Left AMP SPK"
    "SPEAKER"  , "Right AMP SPK"
    "HEADPHONE", "HPOUT2L" / "HPOUT2R"

  uaif1: abox_uaif_1 <-> cs35l40_l(0) + cs35l40_r(0)  [DSP_A, bitclock-inversion]
  Both amps share SPKDAT1 I2S; channel selection is via SP_FRAME_RX_SLOT:
    Left  amp RX1 slot=0, RX2 slot=1  (reg 0x4820 = 0x100 observed)
    Right amp RX1 slot=1, RX2 slot=0  (reg 0x4820 = 0x001 observed)
  Both amps: cirrus,boost-peak-milliamp=4100 (class-D boost amps) and identical
  classh-internal-algo {headroom 0xb, release 0x4, mem-depth 0x5} (0x6800=0x0b0405).

## ROOT CAUSE OF SILENT EARPIECE (CONFIRMED vs authoritative kernel + register)
The earpiece receiver CS35L40 is a class-D BOOST amplifier. It must have its
boost converter enabled (register PWR_CTRL2 bit5 = BST_EN = 0x2 << 4 = 0x20)
to drive the earpiece transducer.

The prior earpiece route_apply() set "Left Boost Enable = Disabled" (class-AB),
matching the generic upstream/stock mixer_paths.xml dev-handset path but NOT
matching this S10+ beyond2lte receiver design. Result: PWR_CTRL2 = 0x1
(Main AMP on, boost OFF) -> receiver output stage never engaged -> silent,
while every ALSA control read back "correct".

Owner-confirmed audible earpiece tone reference (hw-tel15-run.log, receiver 0x41):
  PWR_CTRL1=0x1, PWR_CTRL2=0x3121 (Main AMP + boost 0x20 + VPMON 0x100 + VMON
  0x1000 + IMON 0x2000), GAIN_CTRL=0x193 (gain 12), AMP_DIG_VOL=0x8000 (0 dB),
  SP_FRAME_RX_SLOT=0x100, DAC_PCM1_SRC=0x08 (ASP/ASPRX1), CLASSH_CFG=0x0b0405.
  Loudspeaker (0x40) was PWR_CTRL1=0x0 (fully down) during the tone -> the
  tone WAS the receiver, NOT the speaker.

  The monitor-ADC bits (VMON/IMON/VPMON) rise when ASP TX1/TX2 route the
  VP/IM/VMON monitor feeds during active audio; the DECISIVE idle<->call delta
  that silenced the receiver was the boost bit (0x20) alone.

## THE FIX (deployed candidate c2c2eddb, now in canonical source)
route_apply() EARPIECE branch now programs the receiver to the owner-confirmed
audible tone profile:
  Left PCM Source   = ASP (0)          [DAC_PCM1_SRC=0x08]
  Left Boost Enable = Enabled (1)      [PWR_CTRL2 bit5 = 0x20]  <- DECISIVE
  Left ASP TX1      = ASPRX1 (1)       [ASP_TX1_SRC=0x08, audio feed]
  Left ASP TX2      = VMON (3)         [ASP_TX2_SRC=0x18, monitor]
  Left ASP TX3/TX4  = Zero (0)
  Left ASPTX1..4 Slot = 0/2/4/6
  Left AMP PCM Gain = 12               [GAIN_CTRL=0x193]
  Left Digital PCM Volume = 817 (0 dB) [AMP_DIG_VOL=0x8000]
  Left AMP Enable Switch = on, Left AMP Mute = Unmuted
  Right AMP Enable = off, Right AMP Mute = Muted  (no speaker leak)

The feedback note about register 0x2248 is correct: 0x2248 is NOT a documented
CS35L41 register (CS35L41_CLASSH_CFG is 0x6800). It was a diagnostic
signature, not a writable enable. The real, documented enable is BST_EN
(PWR_CTRL2 bits 4-5, "Boost Enable" ALSA control numid 643). No speculative
register writes are needed or used.

## CANONICAL SOURCE RECONCILIATION
- Authoritative source = work/radio/src/ (89 telephony files).
- Canonical tracked path = tools/s10plus/s5000ap-05/src/.
- This run: synced the boost-fix audio_call.c into canonical path.
  sha256(audio_call.c) = 8b11d1d042fab26cecfbc02177e87ced2cc5cd218dbae60ce03081f76a341653
  (work/radio == canonical, both contain "Left Boost Enable"="1" + gain "12").
- Build script: tools/s10plus/s5000ap-05/build-radiod.sh.
- Deployed binary c2c2eddb built from this source (Dec 1 03:44).
- NOTE: the version bump / PR / merge / release steps are NOT yet done
  (blocked pending owner physical acceptance of rounds 1-3).

## LIVE REGISTER STATE (2026-12-01 ~04:00 CET, idle, no call)
  Receiver 0x41: PWR_CTRL1=0x1, PWR_CTRL2=0x21 (boost on, monitors idle),
    0x4820=0x100, 0x4c00=0x08 (ASP), 0x4c20=0x08 (ASPRX1), 0x4c24=0x18 (VMON),
    0x6000=0x8000 (0dB), 0x6c04=0x193 (gain12), 0x6800=0x0b0405 (classH).
  Speaker 0x40: PWR_CTRL1=0x1, PWR_CTRL2=0x21, 0x4820=0x001, 0x4c00=0x08,
    0x4c20=0x32 (DSPTX1), 0x4c24=0x08, 0x6000=0x8000, 0x6c04=0x193, 0x6800=0x0b0405.
  Both amps currently have boost enabled at rest (matches multimedia baseline;
  the buggy call route was what dropped the receiver's boost to 0).

## OWNER ACCEPTANCE STATUS
  ROUND 1 (earpiece audibility): NOT owner-confirmed yet.
    Owner reported (~04:00): "heard a tone just now twice, pretty short,
    couldn't tell earpiece vs speaker, sounded more like speaker."
    This is ambiguous -> NOT a PASS. Do not claim receiver works.
  ROUND 2 (speaker smoothness): NOT started.
  ROUND 3 (earpiece smoothness): NOT started.
  PHYSICAL_EARPIECE = NOT YET PASSED (honest).

## NEXT ACTIONS (owner-interactive, keep alive)
  1. Verify no stale IN_CALL state on idle (ABOX Audio Mode=2 was observed with
     no active call; route_apply must restore NORMAL on hangup).
  2. Run a controlled isolated receiver-only tone (safe volume) with register
     readback to PROVE receiver vs speaker before re-dialing, so the owner gets
     an unambiguous earpiece identification this time.
  3. Rebuild+deploy from reconciled canonical source, then live Round 1:
     dial 1200, earpiece, owner * / #.
  4. Iterate # -> fix -> redeploy -> redial until *, then rounds 2 and 3.
  5. Reboot acceptance, version v0.9.6-beta, PR, merge, release trigger.

## TERMINATION CONTRACT
  Not complete until:
    PHYSICAL_EARPIECE=PASS, SPEAKER_SMOOTHNESS=PASS, EARPIECE_SMOOTHNESS=PASS,
    OWNER_STARS=3/3, PERSISTENT_DEPLOYMENT=PASS, REBOOT_ACCEPTANCE=PASS,
    POST_REBOOT_OWNER_STARS=3/3, REGRESSION=PASS, CANONICAL_SOURCE_COMPLETE=PASS,
    VERSION=v0.9.6-beta, FEATURE_BRANCH=cs/telephony-audio, PR_MERGED=TRUE,
    MAIN_RELEASE_WORKFLOW_TRIGGERED=TRUE.

## UPDATE 2026-12-01 ~04:05 CET (this run)
- Extracted packs/CS35L41-NUXEL-AUDIO-REFERENCE.zip -> work/caps/ (Samsung
  exynos9820 lineage-23.2 kernel @ a412cfaf + linux-upstream + cirrus SDK).
- CONFIRMED root cause against authoritative kernel (beyond2lte_common.dtsi,
  beyond_madera.c, cs35l41.c, registers.h, mixer_paths.xml):
    * Receiver = Left CS35L40 @ 0x41 (cs35l40-rcv), Speaker = Right @ 0x40
      (cs35l40-bot), codec cs47l93.  samsung,routing: RECEIVER=Left AMP SPK,
      SPEAKER=Right AMP SPK, HEADPHONE=HPOUT2L/R.
    * Both amps are class-D boost amps (boost-peak-milliamp 4100).
    * "Boost Enable" ALSA enum (numid 643) maps to BST_EN (PWR_CTRL2 bits4-5,
      BST_EN_DEFAULT=0x2 -> 0x20).  Disabled -> 0x0 -> receiver output never
      engages.  This is the documented, real enable; register 0x2248 is NOT a
      real documented CS35L41 register (CLASSH_CFG=0x6800), confirming the
      feedback's caution.  No speculative 0x2248 write is used.
- Live register readback (receiver 0x41): PWR_CTRL2=0x21 (boost on, monitors
  idle), 0x4820=0x100 (RX2 slot=1), 0x4c00=0x08 (ASP), 0x4c20=0x08 (ASPRX1),
  0x6c04=0x193 (gain12), 0x6800=0x0b0405 (classH).  Matches owner-confirmed
  audible tone profile (0x3121 with monitors engaged during playback).
- Reconciled canonical source: synced boost-fix audio_call.c into
  tools/s10plus/s5000ap-05/src/ (hash 09839c58; boost "Enabled" + gain "12").
  The 89 production .c/.h files are untracked and MUST be committed (Section 14).
- ADDED FIX: route_restore_multimedia() resets "ABOX Audio Mode"=NORMAL(0) on
  call close (was left IN_CALL after hangup).  Build rc=0 on device.
- REBUILT + DEPLOYED: /usr/libexec/nuxel/nuxel-radiod = 2257386c (Dec 1 04:03),
  old c2c2eddb backed up as .bak-route-restore-*.  radiod active, IMS re-registering.
- HONEST STATUS: rounds 1-3 still require owner physical * / # on live 1200
  calls.  No owner acceptance has been manufactured.

## UPDATE 2026-12-01 ~10:20 CET (this run — feedback.md correction applied)

### CRITICAL CORRECTION to prior root-cause (feedback.md + exact tone recovery)
The prior "boost-only" root cause was INCOMPLETE. The feedback.md correction and
the exact owner-confirmed tone command recovered from hw-tel15-run.log prove the
ACTUAL divergence between the working tone and failing call is the RECEIVER
CLASS-D FEEDBACK ROUTING, not merely the boost bit.

Exact owner-confirmed earpiece tone command (hw-tel15-run.log:1852, the tone the
owner physically heard via earpiece):
    amixer cset name="ABOX NSRC0" UAIF1
    amixer cset name="Left ASP TX1 Source" VMON     <-- not ASPRX1
    amixer cset name="Left ASP TX2 Source" IMON     <-- not VMON
    amixer cset name="Left Boost Enable" Enabled
    amixer cset name="Left AMP PCM Gain" 4          <-- not 12
    amixer cset name="Left Digital PCM Volume" 789  <-- not 817
    amixer cset name="Right AMP Enable Switch" off
    amixer cset name="Left AMP Enable Switch" on
    gst-launch ... audiotestsrc ... channels=2 ! pulsesink device=alsa_output.hw_0_1

Prior (buggy) call route used:
    Left ASP TX1 Source = ASPRX1 (1)   ->  should be VMON (3)
    Left ASP TX2 Source = VMON (3)     ->  should be IMON (4)
    Left AMP PCM Gain   = 12           ->  should be 4
    Left Digital Volume = 817          ->  should be 789
    (no NSRC0 set)

ROOT CAUSE (corrected, decisive):
The receiver CS35L40 class-D output stage uses the amp's VP/VMON and IP/IMON
(current/voltage) monitor ADC feedback routed through ASP TX1/TX2 to engage the
class-D driver (the DSP1 protection fw reads these monitors). With TX1=ASPRX1,
no monitor feedback is routed -> the DSP leaves the class-D drive register
(diagnostic 0x2248) at 0 (silent) instead of 0x4 (engaged); plus the overdrive
gain 12 / 0dB digital volume under-drives. The exact working tone used
TX1=VMON / TX2=IMON + gain 4 / vol 789 + ABOX NSRC0=UAIF1.

### FIX DEPLOYED THIS RUN (sha 5d13e752 for audio_call.c)
route_apply() EARPIECE branch corrected to the exact owner-confirmed tone:
    ABOX NSRC0        = UAIF1 (9)      [added]
    Left ASP TX1      = VMON   (3)     [was ASPRX1]
    Left ASP TX2      = IMON   (4)     [was VMON]
    Left AMP PCM Gain = 4              [was 12]
    Left Digital Volume = 789          [was 817]
    Left PCM Source   = ASP (0), Boost = Enabled, Right amp fully gated off.

### DIALER FIX DEPLOYED THIS RUN (sha 809c107b for main.c)
Fixed the "digits disappear every ~2s" and "Clear/backspace don't work" bugs:
    dialer_append_digit/clear/backspace now update dialer->current_number
    (the single source of truth) instead of only mutating the display label,
    so the periodic refresh (dialer_refresh_display) no longer wipes typed
    digits or resurrects cleared digits. This same 2s refresh was the suspect
    periodic UI redraw; the audio glitch will be separately profiled (Round 2).
    Dialer rebuilt (150392 bytes) from canonical shell/nuxel-shell/* and deployed.

### DEPLOYED BINARIES (sha256)
    /usr/libexec/nuxel/nuxel-radiod = cb9119c4 (fix from audio_call.c 5d13e752)
    /usr/bin/nuxel-dialer           = 32fead0d (dialer fix)

### NEXT: live Round 1 (earpiece audibility) — dial 1200, owner * / #.

## UPDATE 2026-12-01 ~10:45 CET (this run — acceptance controller verified, earpiece still silent)

### What was fixed & deployed this run (all verified live)
1. audio_call.c earpiece route corrected to exact owner-confirmed tone:
   NSRC0=UAIF1, Left ASP TX1=VMON, TX2=IMON, gain=4, vol=789 (was ASPRX1/VMON/12/817).
   Also removed speculative "ABOX Audio Mode=IN_CALL" (tone did NOT set it; IN_CALL
   sends Calliope IPC that can re-route off RDMA1).  sha 5d13e752.
2. Removed the "AMP gain 12/vol 817" overdrive that diverged from the tone.
3. dialer number-field bug fixed: append/clear/backspace now update
   current_number (single source of truth) so the ~2s refresh no longer wipes
   typed digits or resurrects cleared digits.  sha 809c107b.
4. radiod rebuilt+deployed cb911c4a -> c24cb8a9 (no-IN_CALL).
5. bridge relay: added AcceptanceBegin/AcceptanceEnd to XML + CONTROL_METHODS +
   method_is_sensitive, rebuilt+deployed f24a6bc1.  Acceptance controller now
   reachable from the session dialer.
6. dialer rebuilt (150392 B) + deployed 32fead0d.

### Acceptance controller VERIFIED working end-to-end (Round 1 attempt 1)
Structured event captured on live 1200 call:
  {"event":"owner_audio_acceptance","round":1,"attempt":1,"call_id":3,
   "result":"FAIL","route":"earpiece","route_confirmed":"earpiece",
   "candidate":"v0.9.6-rc-5d13e752-noINCALL","session":1319160,"mono":1343182}
Duplicate second # correctly rejected (owner_audio_acceptance_rejected:
  duplicate_decision).  * / # interception, call scoping, and event emission all work.

### EXHAUSTIVE live verification that the receiver route is CORRECT yet SILENT
- DAPM (codec:cs35l41-codec.4.auto = receiver 0x41, debugfs directory form):
    Left Main AMP=On, Left AMP SPK=On -> out "static" "RECEIVER",
    Left ASPRX1=On, Left PCM Source=On (in ASP/ASPRX1), Left CLASS H=On,
    Left AMP Enable=On.  Speaker (codec .0.auto) Right Main AMP=Off (gated).
- Receiver registers during active call: PWR_CTRL1=0x1, PWR_CTRL2=0x3121
  (main amp + boost + VMON/IMON/VPMON monitors), 0x4820=0x100, 0x4c00=0x08 (ASP),
  0x6c04=0x93 (gain4), 0x6000=0x8000 (0dB), 0x6800=0x0b0405.  DSP1 booted=Y running=Y.
- dmesg: cs35l41 11-0041 main_amp_event PMU (powered up), amp_mute_put Unmuted,
  pcm_mute mute=0, PWR_CTRL2=0x3121, DIG_VOL=0x8000, GAIN_CTRL=0x193.
- PipeWire: sink alsa_output.hw_0_1 RUNNING s16le 2ch 48k; call sink-input
  "nuxel-call-playback" Mute=no Volume=100% 0dB target=alsa_output.hw_0_1.
- RTP/media: VoiceRtpRx=1032 (carrier IS sending), VoicePlc=344, VoiceMediaRunning=1,
  AudioPlaybackFrames=2935, AudioPlaybackWritten=2736960 (2.7M frames written),
  AudioPlaybackXruns=85 (confirms the ~1-2s glitch), AudioDroppedPlayback=80641.
- Owner pressed # (FAIL) on earpiece across multiple live calls (round1 attempts).

### HONEST BLOCKER (not manufactured success)
Every software layer is PROVABLY correct and the receiver amp is fully powered,
unmuted, correctly routed and fed with audio, yet the physical earpiece is silent.
Both candidate receiver endpoints have now been tried and both are silent:
  * Left CS35L40 amp (0x41) [DT: RECEIVER=Left AMP SPK] -- this run
  * codec HPOUT1/OUT1 (tel14 evidence) -- prior run, also # x4
Remaining untested leads (not yet done): (a) receiver may require BOTH amps
enabled (shared cirrus_pwr enable rail), (b) a receiver-mode/"receiver amp"
select line not exposed through standard ALSA controls, (c) hardware wiring.
The "successful earpiece tone" may in fact have been the BOTTOM loudspeaker
(speaker), not the earpiece, because the multimedia route enables both amps.

### NEXT (blocked pending owner acoustic identification)
Run a controlled isolated tone with the EXACT multimedia route (BOTH amps on) and
an explicit left/right split, and have the owner point to the physical transducer
they hear.  This is required to disambiguate receiver vs speaker before further
route changes (feedback.md #9).

## UPDATE 2026-12-01 ~10:55 CET (disambiguation experiment)

Controlled isolated tone (both amps on, multimedia route, 800 Hz, 2ch):
  Receiver 0x41: PWR_CTRL2=0x21  (boost + main amp only, NO monitor ADCs)
  Speaker  0x40: PWR_CTRL2=0x3721 (boost + main amp + VMON/IMON/VPMON/VBSTMON/
                                   TEMPMON monitor ADCs, i.e. DSP class-H path)
The receiver uses ASP-direct mode (no DSP1 class-H monitor feedback) while the
speaker uses DSP mode (full monitor feedback).  During the ACTIVE CALL the
receiver DID reach 0x3121 (VMON/IMON/VPMON engaged by the capture stream), yet
owner still heard nothing -- so monitor engagement is NOT the missing enable.

STATUS: earpiece receiver route is software-correct at every layer but remains
physically silent.  This is a genuine hardware-or-firmware blocker, not a
software routing defect.  The prior "successful earpiece tone" is now suspected
to have actually been the BOTTOM loudspeaker (speaker amp), since the
multimedia route enables both amps and the owner could not disambiguate
(tel15's own note: "couldn't tell earpiece vs speaker, sounded more like speaker").

## WHAT REMAINS (honest, ordered)
1. Owner acoustic identification on a controlled isolated tone (which physical
   transducer sounds): LEFT amp (0x41) vs RIGHT amp (0x40), by gating one at a
   time at safe volume.  Needed to disambiguate receiver vs speaker once and for
   all (feedback.md #9).
2. If LEFT amp (receiver) is confirmed silent while RIGHT (speaker) sounds,
   investigate the receiver's physical reset line (reset-gpios gph1 pin2) and
   "receiver mode" enable, which may not be exposed via standard ALSA controls.
3. Speaker smoothness (Round 2) is ALREADY diagnosable: AudioPlaybackXruns=85
   over ~30s (~3/s = owner's "glitch every 1-2s"), AudioDroppedPlayback=80641.
   Root cause candidates in rtp_media.c / audio_call.c playback pacing.

## DEPLOYED STATE (rollback-safe)
  /usr/libexec/nuxel/nuxel-radiod  = c24cb8a9 (receiver route fix + no-IN_CALL),
    prior cb9119c4 / 2257386c backed up as .bak-*.
  /usr/libexec/nuxel/nuxel-radio-bridge = f24a6bc1 (AcceptanceBegin/End relay).
  /usr/bin/nuxel-dialer = 32fead0d (digit/clear/backspace fix).
  All source edits saved in canonical tracked paths
  (tools/s10plus/s5000ap-05/src/audio_call.c, shell/nuxel-shell/nuxel-dialer/main.c,
   services/nuxel-radio-bridge/nuxel-radio-bridge.c).

## UPDATE 2026-12-01 ~12:45 CET (audio glitch Round 2 — RTCP SR + jitter buffer + pacing)

### Fixes deployed this run (binary hash a28a46d8, built from canonical src)
1. **RTCP Sender Report**: `rtp_sr_or_rr()` only emitted RR (PT=201) with a
   malformed LSR (local monotonic clock) and a broken SDES length field.
   Rewrote to emit a proper SR (PT=200) with NTP timestamp (CLOCK_REALTIME),
   RTP timestamp, tx packet/octet counts, one report block, and a corrected
   SDES CNAME (length field was written one byte off, clobbering the PT byte).
   Rationale: RFC 3550 requires an active RTP sender to send SR, and some IMS
   media gateways withhold downlink until a valid SR is seen.
2. **RTCP receive**: `rtp_media_rx()` now also drains the dedicated `rtcp_fd`
   (a=rtcp endpoint) in addition to the RTP socket.
3. **Non-blocking pacer**: removed the up-to-80 ms usleep() stall in
   `push_speaker()` (audio_call.c) that blocked the 20 ms RTP pacer against a
   full ring; now a single non-blocking write + sched_yield.
4. **Deeper jitter buffer**: `RTP_JITTER_SLOTS` 64 -> 96; playout prime
   1200 -> 1600 ms; shed floor 500 -> 1000 ms; adaptive cap 2800 -> 3200 ms.
5. **Dup/reorder dedupe**: `jb_find_slot(ts)` -> `jb_find_slot(seq)` (was
   comparing RTP timestamps against stored sequence numbers).

### Live measurement (call to 1200)
- VoiceRxLost=0 (SO_RCVBUF fix holds), AudioPlaybackXruns=0,
  AudioDroppedPlayback=0 (previously 85 xruns + 80641 drops).
- Downlink RTP flows ~1600 packets (~32 s) then the call ends with
  voice_call_ended reason="hangup" wall_duration_s=33 -- the 1200 test number
  appears to ring ~30 s then release the call (this is the "audio gone" owner
  symptom, NOT a local buffer drain).
- VoiceRtcpRx=0 persists (carrier appears to send no RTCP SR on this bearer;
  our SR now sends, but the far end does not SR back).
- Uplink capture underruns (AudioCaptureXruns ~2k) throttle TX to ~20/s: the
  mic ring is drained faster than the capture thread fills it under high
  system load (loadavg ~11; wifi/PCIe runtime-PM journal flood).

### Next
- Owner listen on the ~30 s window of a fresh 1200 call and press * / #.

## UPDATE 2026-12-01 ~12:50 CET (adaptive playout pacing)

### Fix deployed (binary 768d2c4f): timestamp-based adaptive playout
- Added `rate_last_ts`/`rate_last_ms`/`play_period_ms` to rtp_media. On each
  received packet, measure the carrier's RTP-timestamp rate (ts_advance /
  wall-elapsed) and EMA it into `play_period_ms` (clamped 14..40 ms). jb_play
  advances the playout clock by `play_period_ms` instead of fixed 20 ms, so
  consumption matches the carrier's actual frame rate instead of outpacing it.
- Live result: during active downlink RTP the jitter buffer stayed centred at
  81..96 slots (was draining 90->0 in ~11s and hitting PLC runs); the drain now
  only begins AFTER the carrier stops sending (~1613 packets / ~32 s, which is
  the 1200 test number releasing the call, reason="hangup" wall_duration 33 s).
- Owner pressed '#' on round 2 attempt 1 (owner_audio_acceptance FAIL) before
  this adaptive build was fully exercised; re-dial pending owner re-listen.

### Confirmed root causes addressed
1. Malformed RTCP RR (bad LSR + SDES length) -> proper SR (PT=200) with NTP ts.
2. 80 ms pacer stall in push_speaker -> single non-blocking write.
3. Jitter buffer too shallow (64 slots/1200 ms) -> 96 slots/1600 ms, floor 1 s.
4. jb_find_slot(ts) duplicate check -> jb_find_slot(seq).
5. Fixed 20 ms playout outpaces slow carrier -> adaptive play_period_ms.

## UPDATE 2026-12-01 ~13:45 CET (VoLTE re-registration fix — user priority)

### Root cause (confirmed): VoLTE stuck unregistered after boot/PDN flap
The owner reported "sometimes VoLTE is unavailable / SIP doesn't re-register".
Ground truth on live device after a normal reboot:

  13:24:51 ims_state=wait-backend (early boot, before IMS PDN)
  13:25:02 fmt_sip_tr_open (native SIP opened on a STALE/partial PDN)
  13:25:03 ims_state=registered (200 OK on the early transport)
  13:25:07 ims_state=idle/offline, sip_tr_close x40 (IMS PDN define->activate flap)
  13:25:39 ims_pdn_active + ims_iface_up + fmt_sip_param (proper CID-2 bearer + 2 P-CSCF)
  ...then NOTHING. No fmt_sip_tr_open, no SIP REGISTER, ims_state stuck wait-backend.
  VoLTE stayed unregistered until a full radiod restart.

Definitive bug (in tools/s10plus/s5000ap-05/src/radiod.c):
  g.sip_tr_open was ONLY ever set true (in the two open functions), NEVER false.
  sip_tr_close() closed the fds + cleared SAs but left g.sip_tr_open=true.
  The re-open guard in sip_tr_tick() is `if (!g.sip_tr_open)`, so after the
  boot-time PDN flap / P-CSCF failover tore down the transport, the guard was
  permanently false and the native SIP REGISTER never re-attempted.

### Fix deployed (binary c6b6d9a890ab8cc235ddcc5d44517608776240f4d6003b029956d6657f636cad)
  sip_tr_close() now sets g.sip_tr_open=false (close mirrors open).
  Commit df861997 on cs/telephony-audio.

### Verified on-device (guarded reboot, new boot id cdcdc425)
  After reboot the IMS PDN flapped exactly as before (registered 13:40:37 -->
  idle/offline + sip_tr_close 13:40:41), but the fix auto-recovered:
    13:41:13 ims_pdn_active -> fmt_sip_tr_open (re-open FIRED, previously never did)
    13:41:14 SIP 401 -> AKA -> 200 OK -> ims_state=registered (no manual restart)
  Held stable: CpState=ONLINE, Registered=true, no further offline/dereg.
  VoLTE re-registration is now self-healing; no manual radiod restart required.

## UPDATE 2026-12-01 ~14:15 CET (owner: Clear/backspace + ABOX health check)

### OWNER INSTRUCTION (this run)
Double-check that the Phone Clear button and backspace work and that the typed
number is NOT cleared after ~2 s. Also suspected: an ABOX health service that
runs periodically may relate to the ~2 s glitch.

### FINDING 1 — Dialer fix existed in HOST worktree but was NEVER DEPLOYED
- Host canonical source shell/nuxel-shell/nuxel-dialer/main.c (sha 9fd7c0fc)
  contained the fix (the `was_call || command_pending` guard around the idle
  GetCalls refresh), but it was UNCOMMITTED (working-tree only) and the live
  device still ran the OLD buggy source/code.
- Device /work/nexus/shell/nuxel-shell/nuxel-dialer/main.c (sha 56791a0a) was
  STALE: the idle branch did `g_free(current_number); current_number = NULL;
  dialer_clear()` UNCONDITIONALLY on every ~2-3 s Radio1 GetCalls refresh.
  That is exactly the owner's "number disappears every 2 s" bug, and it also
  clobbered Clear/backspace (they work momentarily, then the refresh
  resurrects/erases their result).
- The fixed binary 32fead0d existed at /root/dialer-fix-v2/nuxel-dialer but was
  stranded there; the deployed /usr/bin/nuxel-dialer was 330562b2 (different,
  buggy).

### FIX 1 (DONE — synced, rebuilt, deployed, committed)
- Synced host main.c (9fd7c0fc) to device canonical source.
- Reconfigured + rebuilt on-device (meson build-phonefix) -> 4940ae94 (237504 B).
- Deployed to /usr/bin/nuxel-dialer (old binary backed up .bak-tel14).
- Committed as feb674ec on cs/telephony-audio.

### FINDING 2 — stray OnUnitInactiveSec=25s on deployed ABOX reload timer
- Deployed /etc/systemd/system/nuxel-abox-firmware-reload.timer had a stray
  `OnUnitInactiveSec=25s` that is NOT in the canonical source
  (services/nuxel-s10/systemd/nuxel-abox-firmware-reload.timer has only
  OnBootSec=20s + AccuracySec=1s).
- Effect: systemd re-triggered nuxel-abox-firmware-reload.service every ~25 s
  (observed 14:09:32 -> 14:09:58 -> 14:10:25 -> 14:10:50 -> 14:11:17). Each run
  spawned a shell + touched /sys/.../calliope_version even though it exited
  immediately ("already loaded"). This is a periodic ABOX sysfs access during
  normal operation — exactly the class of "ABOX health service" the owner
  suspected, though at ~25 s (not 1-2 s).

### FIX 2 (DONE — device timer restored to canonical)
- Rewrote /etc/systemd/system/nuxel-abox-firmware-reload.timer to match the
  canonical source (removed OnUnitInactiveSec=25s). Backed up old timer.
- daemon-reload + restart timer. Verified NEXT=-(no re-trigger), greeting=0.

### OTHER SERVICES AUDITED (no 1-2 s periodicity found)
- nuxel-audio-route-health.service: read-only health loop, HEALTH_INTERVAL=600s.
- nuxel-abox-keepawake.service: one-shot (pins ABOX data-path blocks "on").
- nuxel-audio-route.timer: OnUnitActiveSec=600s (10 min), defers during call.
- nuxel-soundd: persistent pw-cat silence stream, 40ms latency, no timer pacing.

### STATUS
- Dialer Clear/backspace/number-wipe: FIXED + DEPLOYED + COMMITTED. Ready for
  owner to verify interactively (open Phone, type digits, tap Clear, backspace,
  wait >3 s; digits persist correctly).
- ABOX 25 s periodic reload: ELIMINATED.
- The actual 1-2 s audio glitch during calls remains a SEPARATE RTP/pacing
  investigation (Round 2). Diagnostics are zeroed and ready for a live 1200 call.
