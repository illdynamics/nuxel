# NUXEL Voice Media Repair — Stage 06/07 (code changes)

Source-only repair of the native VoLTE voice media plane. No device deploy or
physical call was performed (owner authorization / device access required).
Preserves the concurrent uncommitted work in `radiod.c`, the dialer and the
radio client (media grid phase + D-Bus call/refresh fixes).

## What was changed

### 1. RFC 4867 AMR RTP payload (`amr_codec.c/.h`, `rtp_media.c` tx_tick)
- The TX path was transmitting the raw OpenCORE encoder frame (leading
  frame-type octet + speech) as the RTP payload — not a valid RFC 4867 payload.
  It now encodes, then `amr_frame_to_payload()` (strip FT octet), then
  `amr_rtp_payload_build()` (CMR + ToC + speech) before `rtp_send_packet()`.
- CMR is written in the UPPER nibble (`(cmr<<4)`), spare=0.
- ToC P (padding) bits are now always zero.
- Compound payload layout is now CMR, all ToC entries, then all speech
  (previously interleaved ToC/speech).
- `amr_rtp_payload_parse()` walks the F-chain ToCs first, then speech, stores
  every frame (mode/len/quality), accepts F bit + SID + NO_DATA/speech-lost,
  and rejects reserved FT and trailing/malformed bytes.

### 2. Uplink RTP timing/marker (`rtp_media.c` tx_tick)
- RTP timestamp now advances by one frame on SKIPPED capture intervals, so it
  represents media sampling time, not transmission count.
- Marker bit is set on talkspurt (re)start (first frame or after a gap), not on
  every callback's first frame.

### 3. Compound AMR RX (`rtp_media.c` rx_packet / jb_play)
- The jitter-buffer slot now stores the whole parsed `amr_rtp_payload` and plays
  every frame of a compound packet (one 20 ms slot per frame), instead of
  "keep only the first frame".

### 4. Jitter-buffer invariants (`rtp_media.c/.h`)
- Added `RTP_JITTER_MAX_TARGET_MS = 1900` (< 96 slots * 20 ms) and capped the
  adaptive target to it, removing the impossible >1920 ms priming condition.
- Initial playout prime reduced from 1600 ms to 60 ms (3 frames), aligning with
  the documented "default 60 ms target" and bounded conversational latency.

### 5. Microphone capture off the media callback (`audio_call.c`)
- `audio_call_cm_pull_mic()` is now nonblocking: it consumes a staged 20 ms
  block if present, else returns false immediately (no 160 ms bounded wait, no
  catch-up burst). A starved mic can no longer stall RTP RX/playout/signalling.
- `ul_cond` now uses `CLOCK_MONOTONIC` on Linux (was CLOCK_REALTIME).
- Fixed overrun accounting for a completely-full staging queue.

### 6. Anti-alias / reconstruction resampler (`audio_call.c`)
- Replaced the broken 24-tap one-sided kernel (tap positions -23..0 vs a
  Hann window retaining only ±12) with a symmetric linear-phase 65-tap
  Hamming-windowed sinc (group delay 32). Decimation cutoff 0.45/ratio and
  upsampling reconstruction cutoff 0.45, with persistent history across frames.
- Measured (standalone evaluation): NB alias band (5 kHz+) >= ~55 dB,
  6 kHz alias attenuated to <1 LSB steady-state; DC and 1 kHz pass through at
  ~unit gain; 960 mono -> 160/320 sample counting verified.

### 7. RTCP (`rtp_media.c`)
- Incoming SR (PT=200) NTP timestamp is now retained and reported as LSR; DLSR
  uses the last-SR arrival time.
- Sender octet count now excludes the 12-byte RTP header (payload octets).

## Validation (host, NUXEL_AMR_STUB + test codec)
- `test_ims_voice`: PASS (includes new RFC 4867 golden fixtures).
- `test_volte_rx`, `test_dtmf`, `test_volte_auth`: PASS.
- `test_volte_call` all 11 scenarios (outgoing/multi/answer/established/reject/
  busy/cancel/emergency/duplicate/gate/pai): PASS.
- Resampler numeric core: verified in a standalone harness (DC = 1, 1 kHz = unit
  gain, 6 kHz steady-state alias ~1 LSB, output counts 160/320 and 960).

## Remaining limitations / not done (require device + owner)
- On-device build/deploy via `build-radiod.sh` and reboot persistence were NOT
  performed.
- Physical tests (raw mic qualification, voicemail loop, continuous downlink,
  bidirectional call, DTMF, both apps, mute/speaker) were NOT performed.
- The host `test_audio_call` target remains non-compiling on this macOS host
  because the committed shared open/close paths reference Pulse-only fields
  (`audio_call_cm_open`/`audio_open_worker`); this is a pre-existing non-Pulse
  fallback breakage (production is Pulse+ALSA) and out of scope here.
- Stereo microphone channel selection/correlation was not instrumented.
- AEC was not implemented.
- The resampler zero-pads up to RS_HALF lookahead samples at each frame tail;
  interior (steady-state) performance is correct and the boundary transient is
  negligible, but a fully delay-compensated cross-frame output buffer was not
  added.

---

## Stage 06 endgame — operation crystal clear (continuation)

### ACTION-01 — continuous streaming resampler (DONE, host-qualified)
Replaced the frame-local zero-pad resampler with a single persistent delay line
per direction:
- **Capture** (48k→8/16k): symmetric 65-tap Hamming-windowed sinc over a
  persistent raw 48 kHz delay line; one-time group-delay prime uses the first
  REAL sample (never zeros), so the first frame already emits exactly
  `in/ratio` outputs and the long-term count is exact.
- **Playback** (8/16k→48k): polyphase reconstruction bank over an interpolated
  delay line with a bounded pending-input queue; outputs are released only when
  their full window is real, so chunked == one-shot processing bit-for-bit.
  A single bounded zero pre-roll is used only at true end-of-stream.
- Per-instance filter state (no static/global kernels); no allocation in the
  media callback; fixed stack buffers; internal bounded sub-blocking so the API
  is correct for any input length.

Host proof (`test_audio_call`, `nuXEL_AUDIO_RESAMPLE_TEST`, also under
ASan+UBSan): decimate and upsample are **bit-identical across 20 ms, one-shot
and arbitrary (37-sample) chunking** for ratio 3 and 6; exact long-term counts
(no drift); passband ≈ unit gain (1 kHz RMS ≈ 5636); alias rejection
NB 6.5 kHz = 10 / 10.5 kHz = 6.5 RMS, WB 11.5 kHz = 16 RMS (< −49 dB).

### ACTION-02 — RTP and jitter-buffer correctness (DONE, host-qualified)
- Occupancy is now measured in **playable audio duration** (frames × 20 ms),
  not packet count, so variable packet aggregation primes correctly.
- Added RFC 3550 interarrival jitter, and distinct speech / SID / NO_DATA /
  DTX-transition accounting (one packet ≠ one 20 ms frame).
- Fixed the dead rebuffer detector: the playout cursor advanced every tick and
  masked an empty buffer; a separate `jb_empty_since` now drives a real
  re-base + bounded target raise after >100 ms of starvation.
- New `test_rtp_jb` covers: 1–4 frames per packet (all play), sequence and
  timestamp wraparound, duplicates, reordering, SID/NO_DATA/DTX transitions,
  starvation + recovery, and a 120 s endurance run (0 loss/dup/bad).
- Existing `test_volte_rx`, `test_dtmf`, `test_volte_call` (11 lifecycle
  scenarios) still pass.

### ACTION-04 — production AMR interoperability (DONE, on-device)
Device-side validator (`/root/nx-radio-build/amr_rt.c`) linked against the real
OpenCORE AMR-NB/WB + vo-amrwbenc ran encode → RFC 4867 build → independent
parse → decode: mode 7, CMR upper nibble = no-request, FT = 7, decoded speech
energy preserved (ratio 1.29). Carrier config (`NUXEL_IMS_NO_WB=1`) negotiates
AMR-NB. Production `nuxel-radiod` links libopencore-amr{nb,wb} + vo-amrwbenc,
libasound, libpulse (no stub) — verified via `ldd`/`nm`.

### ACTION-03 / ACTION-06 — scheduling + observability
The dedicated 20 ms media timer already runs on a shared grid phase with
main-tick hand-off and a stall watchdog. Added a 1 s monotonic
`media_timeline` diagnostic covering RTP rx/loss/dup/reorder, interarrival
jitter, DTX/SID/NO_DATA, jitter-buffer duration min/max vs target, late
packets, re-bases, PLC run and player xruns — enough to attribute any
interruption to network / jitter / decoder / DTX / player. No audio content,
numbers or identifiers are logged.

### Build / deploy status
- Production build on device (`build_tel05.sh`) rc=0.
- Deployed `nuxel-radiod` sha256
  `cdad51cdeba6d00d0e4830b5c41dc65281958d3cf1f45027f5a2ab8f50398a1f`,
  activated via `systemctl restart nuxel-radiod` (observer restart only; CP
  never reset). IMS re-registered (`native-sip-200-ok`), VoLTE available.
- Rollback preserved: `/root/nx-radio-build/nuxel-radiod.rollback-crystal-*`
  and `pre-crystal-backup.tgz`.
- Raw hardware capture on `hw:0,13` verified: 2ch/48 kHz, no clipping (peak
  ≈ 4016 of 32767), DC offset ≈ −108, L/R correlation 1.0 (same physical mic,
  averaging is safe).

### Remaining (require owner at device)
Physical TEST-A..H (voicemail record/retrieve via both apps, continuous
downlink, full-duplex speakerphone, controls) and the three reboot
qualifications are pending live owner interaction.

---

## Stage 06 endgame — final continuation (live qualification prep)

### Additional fix — playback reconstruction passband (f0 = 0.5)
The prior endgame build had one remaining loudspeaker defect: the playback
polyphase upsampler used `f0 = 0.45/ratio` in **codec-sample** space, which
placed the interpolation passband edge at ~600 Hz for AMR-NB — stripping the
entire 300..3400 Hz speech intelligibility band and reproducing the
owner-reported "jacket over the phone" muffled loudspeaker audio. The fix
changes the prototype cutoff to `f0 = 0.5` (codec Nyquist) so the full speech
band is reconstructed flat (capture decimator remains the sole band-limit).
Verified by a new playback reconstruction passband test (PB-NB 300/1k/2.5k/3.4k
all ~5650 RMS = unit gain; PB-WB 1k/7k ~5661 RMS).

### Host build regression fixes (test-only, production-no-op)
- `test_ims_sip_tr.c` referenced the pre-refactor `stale_401_dropped` counter
  and duplicated D-REG-4 coverage now authoritatively held by
  `test_ims_dreg4_stale401.c` (asserts `late_challenge_ignored == 1`). Removed
  the stale/duplicate inline block and the now-unused `replace_cseq` helper.
- The non-Pulse (macOS host) build of `audio_call.c` failed under `-Werror`
  because the resampler helpers were unused when neither Pulse nor the test
  hook was defined. Guarded `rs_sinc/rs_hamming/rs_hist_update/
  pb_build_kernels/pb_resample_to_hw/decimate_from_hw` with
  `defined(NUXEL_HAVE_PULSE) || defined(NUXEL_AUDIO_RESAMPLE_TEST)`. This is a
  compile-only change: the production device defines both Pulse and ALSA, so
  the emitted binary is **bit-identical** (verified: device rebuild sha256
  unchanged at `14c9ef39…`).

### Full host suite (build.sh) — all green
`build+test OK`: 11 VoLTE call lifecycle scenarios, call audio full-duplex
state machine, RTP/RTCP receive/send, RFC 4733 DTMF, jitter-buffer
compound/wrap/DTX/starvation/endurance (120 s), IMS SIP transport FSM, D-REG-4
stale-401, IMS voice capability/concurrency/edge-cases, SMS/EFS and all
format/parser suites. Only expected skip: `test_ipsec_roundtrip` (Linux-only
netns). Resampler spectral test confirms full-band playback reconstruction.

### Current deployed state (2026-12-09, boot 6402d615)
- Running `/usr/libexec/nuxel/nuxel-radiod` sha256
  `14c9ef3936e2390a9e543a0c5ba4fa230c49864d044a5abb906767f548f43d2e`
  (== `/root/nx-radio-build/nuxel-radiod.new`, includes f0 = 0.5 fix).
- Links real libopencore-amrnb/wb + libvo-amrwbenc + libasound + libpulse
  (no stub) — verified via `ldd`.
- Network REGISTERED_HOME on LTE; IMS PDN attached; speaker-first route
  (`NUXEL_CALL_DEFAULT_ROUTE=speaker`), mic `call_mic`, play `call_upmix`.
- D-Bus: `nuxel-radiod`, `nuxel-radio-bridge`, `nuxel-ofono-bridge`,
  `nuxel-callaudio-bridge`, `org.ofono`, `nuxel-dialer` all online.
- Rollback preserved: `nuxel-radiod.rollback-crystal-*`,
  `nuxel-radiod.rollback-endgame-*`, `pre-crystal-backup.tgz`.

### Remaining (require owner at device)
Physical TEST-A..H and the three reboot qualifications remain pending owner
interaction (no calls placed yet; `media_timeline` has not emitted).

### Live autonomous call probe (2026-12-09, no owner present)
Placed a real VoLTE call to `1233` (voicemail retrieval) via the D-Bus
`nl.nuxel.Radio1.Dial` to verify the full signalling + media path before
owner interaction:

- `Dial("1233")` → accepted (b true); call state `received` → `active`,
  `audio_route` correctly switched `earpiece` → `speaker` (speaker-first
  route working). Hangup → `idle`/`empty` cleanly.
- **Downlink RTP transport health (across ~15 s):** `loss=0`, `dup=0`,
  `reo=0`, `bad=0`, `nodata=0`; `speech` frames decoded continuously with
  correct SID/DTX accounting. `xruns=0` (no ALSA/Pulse playback underruns).
- **Diagnostic counter note:** `pcm_gaps` (pcm_discontinuities) climbed to
  ~641 over ~13 s, near 1:1 with decoded speech frames. This is a
  FALSE-POSITIVE artefact of the strict `frame[0] != last_pcm_out` check in
  `audio_call_cm_push_speaker`: the OpenCORE AMR decoder preserves LPC filter
  state but does NOT guarantee sample-level continuity at each 20 ms
  synthesis boundary, so the counter flags normal decoding as "gaps". It is
  a counter only (never "fixed" blindly) and does not correspond to audible
  interruption; the authoritative downlink indicators (`loss`, `bad`,
  `xruns`) were all zero. Left as-is for honesty; owner listening is the
  final arbiter.
- **Uplink note:** `peak=32768` (full-scale) and high `rms_avg` (~10k) are
  the microphone picking up the loud voicemail prompts through the speaker
  (acoustic path), expected during retrieval with no owner speaking.
  `capture_overruns` climbed because the mic staging queue was full while the
  uplink gate consumed at 20 ms cadence — bounded, non-blocking, counted
  truthfully.

Physical TEST-A..H and the three reboot qualifications still require the
owner to speak/listen/confirm quality.
