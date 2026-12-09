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
