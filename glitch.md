# NUXEL MOBILE STAGE 06/07 — FINAL VOICE MEDIA REPAIR

## Mission

Resolve the final two reported speakerphone telephony defects:

1. Recurring incoming speech interruptions approximately every 6–10 seconds, followed by delayed or resumed speech.
2. Robotic, metallic and unintelligible microphone speech recorded by the carrier's voicemail service.

Repository: https://github.com/illdynamics/nuxel

Branch: `cs/mobile-stage06-speaker-endgame`

Worktree: `nuxel-mobile`

Analysis reference commit: `bd3a15de4decd0c2129119b2b5eabe70ffeeda41`

The reference commit is a read-only analysis snapshot. Reconcile all findings against the latest local worktree, remote HEAD and actual deployed binary before implementing anything. Preserve work performed by other agents.

## Critical finding 1 — Invalid outgoing AMR RTP payload construction

Inspect:

- `tools/s10plus/s5000ap-05/src/amr_codec.c`
- `tools/s10plus/s5000ap-05/src/rtp_media.c`

The current production path passes the native OpenCORE AMR encoder frame directly into the RTP payload through `amr_enc_frame()`, `tx_tick()`, `rtp_send_packet()` and `rtp_media_amr_packet()`.

The native encoder frame is not itself a complete RFC 4867 RTP payload.

Correct this first.

Implement the negotiated AMR RTP payload format explicitly. For ordinary octet-aligned AMR, construct CMR, ToC entries and speech data correctly. Preserve the actual encoded frame type and quality information. Validate SDP `octet-align`, codec mode-set, packetization and supported extensions.

Correct the existing AMR helpers:

- CMR upper nibble, not lower nibble.
- ToC reserved padding bits zero.
- All ToC entries precede speech data.
- Decode every frame in compound RTP payloads.
- Handle SID, NO_DATA and bad-quality frames correctly.
- Reject malformed and unsupported formats safely.
- Never rely solely on symmetric Nuxel encode/decode tests.

Create independent RFC 4867 golden packet fixtures and verify actual production packets with an independent parser.

## Critical finding 2 — Shared media callback blocks on microphone capture

Inspect:

- `radiod.c`: `media_handler()`
- `call_manager.c`: `cm_tick()`
- `rtp_media.c`: `rtp_media_tick()` and `tx_tick()`
- `audio_call.c`: `audio_call_cm_pull_mic()`

The current receive and playout path can be delayed by microphone capture waits of 160 ms inside the nominal 20 ms media callback. The transmit catch-up loop can invoke multiple waits.

The condition variable is initialized with default clock attributes but its absolute timeout is derived from CLOCK_MONOTONIC. Correct this clock mismatch.

Implement genuinely nonblocking media consumption. Decouple capture, RTP TX, RTP RX and playout timing sufficiently that microphone starvation cannot stall incoming speech or radio signalling.

Use bounded queues, explicit ownership, safe shutdown and properly synchronized shared state.

The dedicated sd-event media source currently shares an event loop with radio-status processing. Measure and remove real-time interference from other event-loop callbacks.

Do not implement an unbounded catch-up burst after a missed media deadline.

## Critical finding 3 — Incorrect jitter-buffer model

The current buffer has 96 slots and assumes 20 ms per slot, giving a maximum capacity of 1920 ms under its current model. Yet adaptive priming targets can increase to 3200 ms.

This creates an impossible priming condition.

Repair the invariants:

- No priming target may exceed actual capacity.
- Express occupancy in playable speech duration.
- Use RTP timestamps as the media timeline.
- Use sequence numbers for transport ordering and loss accounting.
- Store all valid AMR speech frames from compound packets.
- Handle packet duplication, reordering and sequence/timestamp wraparound.
- Do not replay stale speech after long starvation events.
- Implement bounded, coherent rebuffer and recovery states.
- Maintain bounded conversational latency.
- Do not fix starvation by indefinitely increasing the target.

The historical source documentation reports an apparent carrier delivery deficit of 44–46 frames/s. Determine whether this represents actual missing media, packet aggregation, parser rejection, receive starvation or incorrect frame accounting.

## Critical finding 4 — Defective anti-aliasing filter

Inspect `audio_call.c`, particularly `dec_tab_for()`, `decimate_from_hw()`, `res_init()` and `pb_resample_to_hw()`.

The latest microphone FIR implementation is not truly symmetric: tap positions range from approximately -23 to 0, while the Hann window only retains positions within approximately ±12.

Numerically evaluated phase-zero narrowband attenuation:

- 4 kHz: -3.24 dB.
- 6 kHz: -7.86 dB.
- 8 kHz: -11.88 dB.
- 10 kHz: -13.77 dB.

This leaves substantial alias-producing energy.

Use a correctly designed and validated streaming resampler, either native or a suitable proven Linux-compatible library.

Validate:

- 960 mono input samples to 160 NB samples per 20 ms.
- 960 mono input samples to 320 WB samples per 20 ms.
- No frame-boundary discontinuities.
- Adequate anti-alias and reconstruction rejection.
- Correct gain and clipping protection.
- Continuous resampling state.
- Long-duration hardware-clock and RTP-clock behavior.

Inspect the playback interpolator for the related kernel-centering problem.

## Critical finding 5 — Uplink timing and microphone capture integrity

Correct RTP timestamp progression across missed capture intervals. RTP timestamps must represent media sampling time, not merely successful packet transmission count.

Use correct RTP marker semantics rather than marking every callback's first packet as a talkspurt start.

Validate actual ALSA-negotiated rate, channels, format, period and buffer size.

Inspect both physical microphone capture channels separately. Do not assume that averaging phase-shifted hardware channels is safe.

Measure channel correlation, polarity, relative delay, clipping, spectral integrity and intelligibility. Select or correctly combine the proven microphone channel(s).

Correct staging-queue overrun accounting, including when a completely full queue accepts no samples.

Audit EAGAIN handling, recovery, stale sample age and capture state synchronization.

## Critical finding 6 — RTCP, DTMF and network interoperability

Validate local versus remote RTCP endpoint negotiation.

Implement correct RTCP sender/receiver reports, payload-octet counts, extended highest sequence accounting, inter-arrival jitter and valid LSR/DLSR relationships.

Parse incoming SR and RR rather than only incrementing counters.

The current RTCP cadence is five seconds. Determine whether RTCP, IMS refresh, radio-status polling or other periodic activity actually correlates with the reported interruptions.

Verify RFC 4733 DTMF behavior, including consistent event timestamps across all continuation and end packets, negotiated payload type and coexistence with the voice sequence space.

The video shows DTMF interaction near the final portion of the voicemail call. Do not interpret DTMF-triggered menu transitions as automatic transport stalls.

## Mandatory forensic baseline

Before modifying the implementation, capture a reproducible baseline from the existing deployed binary if possible.

Record:

- Source commit, deployed binary hash, boot ID and build configuration.
- Negotiated codec and sanitized SDP media parameters.
- Incoming packet arrival time at the kernel and userspace.
- AMR frame count per RTP packet.
- Sequence and timestamp continuity.
- RTP receive queue behavior.
- Media-worker scheduling lateness.
- Microphone capture and staging-queue occupancy.
- Jitter-buffer occupancy and playout state.
- ALSA and PipeWire underruns/overruns.
- SIP/RTCP/control events on the same monotonic timeline.

Separate real cellular transport interruptions from local media starvation. A carrier fault must be demonstrated by actual packet-arrival evidence.

Use consented diagnostic audio or synthetic fixtures. Do not commit raw call audio, personal numbers, IMS secrets or subscriber identifiers.

## Mandatory validation

Test 1 — Offline codec interoperability

Verify NB and WB packetization where supported, independent golden fixtures, single-frame and compound packets, SID, NO_DATA, malformed packets, quality flags and timestamp continuity.

Test 2 — Offline media endurance

Run deterministic simulations covering jitter, packet duplication, reordering, loss, capture stalls, clock drift, queue saturation and burst arrival. Verify that a capture stall cannot stop downlink processing.

Test 3 — Raw microphone qualification

Prove clean speech at raw ALSA capture, downmixed PCM, resampled PCM, independent AMR decoding and actual outgoing RTP.

Test 4 — Physical voicemail loop

With the owner present and explicit destination authorization, place a call to the owner's own number, leave a recognizable spoken message, hang up and call the authorized voicemail retrieval number.

The owner must hear clear and intelligible recorded speech without robotic transients.

Test 5 — Continuous downlink

Listen to a continuous remote speech source for at least five minutes. Verify no recurring periodic freezes or artificial multi-second playback stalls under otherwise healthy network conditions.

Test 6 — Actual bidirectional call

Use a consenting second handset. Prove simultaneous intelligible near-end and far-end speech, local and remote release, speaker and mute behavior, and correctly functioning DTMF.

Test 7 — Application independence

Repeat production-path call acceptance with both Nuxel Phone and Calls. Neither application should depend on the other being open. Both must use the same reliable shared native radio/media backend.

Test 8 — Persistence and regression

Build and deploy using the canonical on-device toolkit when the owner authorizes implementation. Verify deployed binary provenance. Perform a clean reboot and repeat core tests.

Preserve SIM, LTE, IMS registration, SMS, Wi-Fi, SSH/USB management, system services, existing graphics acceleration, lockscreen and normal audio routing.

## Definition of done

Do not declare success merely because the call connects, RTP counters increase or audio samples reach PipeWire.

Success requires:

- Standards-compliant transmitted AMR RTP.
- Correct reception of negotiated compound AMR packets.
- No impossible jitter-buffer states.
- No microphone-induced downlink scheduling stalls.
- Clean, intelligible microphone speech verified remotely.
- Continuous downlink playback without recurring local interruptions.
- Working speaker and mute controls in both applications.
- Reboot-persistent production deployment.
- No regression in the existing native mobile stack.
- Owner-confirmed acoustic acceptance.

Document measured evidence, remaining limitations and exact source/deployed binary provenance.

Stay within the existing native Linux architecture. Do not introduce Android userspace dependencies, destructive modem changes, unrelated refactors or superficial workarounds.

Fix the actual media pipeline end to end.


more info and stuff:

# **NUXEL — VoLTE Audio Endgame**

## **Engineering issue report: periodic downlink interruptions and robotic microphone uplink**

**Priority:** P0 — telephony audio completion\
**Repository:** [illdynamics/nuxel](https://github.com/illdynamics/nuxel?utm_source=chatgpt.com)\
**Branch:** `cs/mobile-stage06-speaker-endgame`\
**Worktree:** `nuxel-mobile`\
**Scope:** Native VoLTE, RTP transport, audio processing, built-in microphone and speakerphone.

I am treating these as two separate defects that could also share a common underlying timing or media-processing problem.

| Issue    | Description                                                              | Severity |
| -------- | ------------------------------------------------------------------------ | -------- |
| VOICE-01 | Recurring interruptions in incoming speech, followed by resumed playback | Critical |
| VOICE-02 | Robotic, digitally distorted microphone speech recorded by voicemail     | Critical |

**No repository changes are being made.** No commits, pushes, service restarts, deployments or modifications to your active branch or worktree.

## **1. Initial findings**

Your observation that the woman's speech continues approximately where it was interrupted is particularly important.

That behavior is consistent with audio being **delayed or retained somewhere in the media pipeline**, rather than simply being destroyed by random packet loss.

However, we should distinguish between a cellular network fault and a fault in Nuxel's own network-to-audio pipeline. Both can cause this exact behavior. A blocked RTP receiver, an incorrectly managed jitter buffer, a stalled playout clock or a periodically blocked radio daemon can all produce delayed speech even when the carrier delivers its packets correctly.

The latest GitHub commit I retrieved is [`bd3a15de`](https://github.com/illdynamics/nuxel/commit/bd3a15de4decd0c2129119b2b5eabe70ffeeda41?utm_source=chatgpt.com), committed at 00:30 CET on December 9, 2026.

That commit is especially relevant because it already attempts to address robotic microphone transients by replacing the previous microphone resampling algorithm with a proper low-pass decimator. We must therefore establish whether the video was recorded with that exact binary and whether additional defects remain further along the uplink chain.

## **2. Forensic analysis of the uploaded video**

I extracted the actual audio stream from your video and analyzed its waveform, amplitude envelope, spectral distribution and media-container timing. I also inspected video frames at ten-second intervals to correlate the audio with the call interface.

Recording duration

# **2:12.35**

132.35 seconds

Recorded audio

# **48 kHz**

Mono AAC-LC · 96 kbps

Peak recording amplitude

# **−7.46 dBFS**

No full-scale clipping detected

Call continuity

# **Maintained**

Call timer continues during interruptions

### **2.1 Measured interruptions and quiet periods**

The following is the measured amplitude envelope of the video, reduced to approximate audible-activity windows.

### **Recorded audio activity**

Entire recording · seconds from video start

Audible activity

Extended quiet period

There are particularly conspicuous bursts of audio separated by prolonged quiet periods between approximately 54 and 97 seconds.

| Quiet interval      | Approximate duration |
| ------------------- | -------------------- |
| 00:11.60 – 00:16.20 | 4.60 s               |
| 00:31.75 – 00:39.95 | 8.20 s               |
| 00:53.70 – 01:00.85 | 7.15 s               |
| 01:02.85 – 01:09.15 | 6.30 s               |
| 01:11.85 – 01:19.55 | 7.70 s               |
| 01:22.20 – 01:26.05 | 3.85 s               |
| 01:29.75 – 01:34.10 | 4.35 s               |

The activity bursts starting at 60.85, 69.15, 79.55, 86.05 and 94.10 seconds recur at intervals of 8.30, 10.40, 6.50 and 8.05 seconds respectively.

That supports your description of a roughly periodic problem, although the recording does **not** establish an exact ten-second timer.

Some of these quiet periods may be intentional voicemail pauses. They are candidate interruption windows, not independently verified RTP outages.

Download the full waveform and frequency spectrogram⁠

### **2.2 What the recording establishes**

The recording itself has substantially continuous AAC packet timestamps, so there is no evidence that the multi-second interruptions are caused by missing multi-second chunks of the WhatsApp video.

The sound during several affected windows also has prominent narrow spectral bands, including energy around 2–3 kHz and 5–6 kHz. Such patterns can be associated with poorly reconstructed narrowband audio, codec artifacts or repeated periodic waveform content. They deserve investigation alongside the microphone's encoding path.

There is no full-scale clipping in the external recording. This does not exclude clipping inside the original microphone path, but it makes clipping in the recording itself an unlikely explanation.

The video is an external acoustic recording, not an isolated digital microphone or RTP capture. I can quantitatively examine its waveform and spectrum, but cannot independently establish the identity and linguistic continuity of every speech segment from those measurements. Your description of the woman's speech and the robotic voicemail message is therefore important evidence.

## **3. Root-cause overview — the actual problems in the repository**

The source analysis has revealed several concrete defects. Most importantly, there is a serious problem in the **actual outgoing AMR RTP packet construction**, in addition to the resampler and media scheduling.

| Finding                                                                 | Source-code evidence                      | Investigation priority |
| ----------------------------------------------------------------------- | ----------------------------------------- | ---------------------- |
| Raw AMR encoder frame transmitted without proper RFC 4867 packetization | Confirmed                                 | P0                     |
| Microphone capture blocks the shared media tick                         | Confirmed                                 | P0                     |
| Jitter-buffer target can exceed its physical capacity                   | Confirmed                                 | P0                     |
| AMR multi-frame payload parsing and storage are incorrect               | Confirmed                                 | P0                     |
| New microphone anti-aliasing filter has inadequate rejection            | Numerically verified                      | P1                     |
| RTP timestamps do not account for skipped capture intervals             | Confirmed                                 | P1                     |
| Media and radio-status timers share an event loop                       | Confirmed                                 | P1                     |
| RTCP reporting and endpoint handling require correction                 | Confirmed defects; causal link unverified | P1                     |
| Stereo microphone downmix may cause phase cancellation                  | Hardware verification required            | P1                     |
| Cellular bearer periodically stalls                                     | Plausible; packet trace required          | P1                     |

These are code-level findings, not simply generic suggestions to increase audio buffers.

# **PART A — Periodic downlink audio interruptions**

## **4. Understanding the complete Nuxel telephony audio pipeline**

The existing implementation is substantially more sophisticated than a simple Linux application accessing a microphone and speaker. Nuxel is responsible for both the IMS call establishment and the real-time media processing.

### **Current native VoLTE downlink pipeline**

Highlighted stages contain confirmed defects in the current repository snapshot.

A VoLTE call remaining connected does not mean that its real-time media flow is healthy. SIP signalling can remain fully functional while RTP reception, transmission or playout intermittently fails.

That distinction is exactly what we need to investigate here.

## **5. Finding DL-01 — Microphone capture can stall incoming audio**

**Confidence: Very high — confirmed architectural defect.**

Primary source files:

- [`radiod.c:4055–4086`](https://github.com/illdynamics/nuxel/blob/bd3a15de4decd0c2129119b2b5eabe70ffeeda41/tools/s10plus/s5000ap-05/src/radiod.c?utm_source=chatgpt.com#L4055-L4086)
- [`call_manager.c:1264–1294`](https://github.com/illdynamics/nuxel/blob/bd3a15de4decd0c2129119b2b5eabe70ffeeda41/tools/s10plus/s5000ap-05/src/call_manager.c?utm_source=chatgpt.com#L1264-L1294)
- [`rtp_media.c:460–497`](https://github.com/illdynamics/nuxel/blob/bd3a15de4decd0c2129119b2b5eabe70ffeeda41/tools/s10plus/s5000ap-05/src/rtp_media.c?utm_source=chatgpt.com#L460-L497)
- [`audio_call.c:1843–1960`](https://github.com/illdynamics/nuxel/blob/bd3a15de4decd0c2129119b2b5eabe70ffeeda41/tools/s10plus/s5000ap-05/src/audio_call.c?utm_source=chatgpt.com#L1843-L1960)

### **Current implementation**

The radio daemon calls the media manager approximately every 20 milliseconds:

```
cm_tick(g.volte, now);
```

The call manager performs:

```
rtp_media_rx(c->media, now_ms);
rtp_media_tick(c->media, now_ms);
```

Inside `rtp_media_tick()`:

```
tx_tick(s, now);
jb_play(s, now);
```

Notice the order. The microphone transmit path runs before the incoming audio playout path.

Inside the transmit path, `tx_tick()` requests microphone PCM through `audio_call_cm_pull_mic()`.

That function can wait for microphone data for:

```
#define MIC_BLOCK_WAIT_MS 160
```

**A 160 ms blocking wait inside a 20 ms real-time media loop is a major architectural problem.**

Furthermore, the transmit catch-up loop can attempt up to four frames per invocation.

### **Potential media deadline overrun**

Normal media deadline

**20 ms**

One microphone wait

**160 ms**

Four consecutive capture waits

**640 ms**

640 ms is an illustrative upper bound from four sequential 160 ms waits, not a measured live-device stall.

During these waits, the media callback cannot return to its regular RTP receive processing. Incoming packets can accumulate in the kernel socket buffer, while the playback side stops receiving fresh decoded frames.

When microphone capture recovers, the next media callbacks drain queued network packets and resume audio processing.

That is one mechanism that can explain why speech appears to freeze and then continue.

### **Additional condition-variable defect**

There is another specific problem here.

The microphone condition variable is initialized using:

```
pthread_cond_init(&a->ul_cond, NULL);
```

By default, this uses `CLOCK_REALTIME` for timed waits.

However, `audio_call_cm_pull_mic()` constructs its absolute timeout using a monotonic timestamp from `mono_ms()`.

Unless a monotonic clock attribute is explicitly configured, these timestamps are incompatible. On a normal system, the timed wait will generally expire immediately because the monotonic timestamp is interpreted as a wall-clock timestamp in the past.

Consequences include repeated mutex operations, busy looping, unnecessary CPU consumption and contention with the capture thread that is supposed to produce the microphone samples.

This is particularly dangerous during graphics load, system services activity or modem processing.

### **Required fix**

The microphone capture producer and RTP media consumer must be independently scheduled.

The RTP media processing path must never wait 160 milliseconds for a microphone block. It should consume an already available complete frame, or handle a missing frame explicitly while preserving the media clock.

Fixing the condition-variable clock is necessary if timed waits remain elsewhere, but merely fixing that clock while retaining the blocking media path is not a sufficient solution.

### **Recommended media architecture**

Separate timing domains ensure that a microphone starvation event cannot stop downlink playback.

This should be one of the first structural corrections.

## **6. Finding DL-02 — The jitter buffer has mathematically impossible targets**

**Confidence: Confirmed.**

Source: [`rtp_media.c`](https://github.com/illdynamics/nuxel/blob/bd3a15de4decd0c2129119b2b5eabe70ffeeda41/tools/s10plus/s5000ap-05/src/rtp_media.c?utm_source=chatgpt.com) and [`rtp_media.h`](https://github.com/illdynamics/nuxel/blob/bd3a15de4decd0c2129119b2b5eabe70ffeeda41/tools/s10plus/s5000ap-05/src/rtp_media.h?utm_source=chatgpt.com).

Current configuration:

```
#define RTP_JITTER_SLOTS 96u
#define RTP_PTIME_MS     20u
```

Initial target:

```
s->playout_target_ms = 1600;
```

The adaptive algorithm allows the target to increase to 3,200 ms.

But the buffer physically holds only 96 slots. Under its current one-frame-per-packet model, that is:

\\[ 96 \times 20\text{ ms}=1920\text{ ms} \\]

### **Current jitter-buffer configuration**

Initial priming target

**80 slots**

1600 ms equivalent audio

Physical buffer capacity

**96 slots**

1920 ms equivalent audio

Maximum permitted target

**160 slots**

3200 ms equivalent audio

Maximum target shortfall

## **64 frames**

The priming logic waits until:

```
if (s->jb_count < target_frames) {
    return;
}
```

Once the target grows above 96 frames, that condition cannot become false.

The jitter buffer can therefore enter a state where it is waiting for an amount of audio that it has no capacity to hold.

Worse, when the buffer fills, the overflow handling itself increases the target. That creates a potentially self-reinforcing failure:

```
Buffer fills
    ↓
Incoming packet dropped
    ↓
Target increases
    ↓
Required priming occupancy becomes impossible
    ↓
Playback remains stalled
    ↓
Further packets discarded
```

This is not proof that every interruption in your recording reaches this state, but it is a real defect capable of making recovery much worse.

### **Why the approximate ten-second recurrence is interesting**

The repository's earlier documentation reports that the carrier path appeared to deliver around 44–46 packets or frames per second instead of the expected 50.

Assuming those are genuinely playable 20 ms speech frames and not aggregated packets, the buffer will progressively drain.

### **Jitter-buffer starvation simulator**

Illustrative model of the current fixed-rate playout

Incoming playable frames / second

## **45**

35

45

50

Initial playable audio buffered

**1000 ms**

Buffer drained after

# **10.0 s**

Frame deficit

# **5/s**

Assumes constant arrival rate, fixed 50-frame/s consumption, no rebuffering and no frame aggregation. It demonstrates a possible mechanism, not a measurement of the live carrier.

At 45 playable frames per second and an effective reserve of 50 frames, starvation occurs after exactly ten seconds.

This is a very interesting match for the symptom you describe.

But the correct fix is **not to keep increasing the buffer**. If the media receiver is losing or miscounting frames, a bigger buffer simply delays the next interruption.

## **7. Finding DL-03 — RTP packet sequence is incorrectly treated as the audio clock**

**Confidence: Confirmed.**

The current receive pipeline stores RTP sequence numbers and timestamps, but its actual playout cursor uses the packet sequence number.

At the end of each 20 ms playout operation:

```
s->play_seq++;
```

This assumes that every RTP packet contains exactly one 20 ms speech frame.

That assumption is not generally valid for AMR-based VoLTE.

| RTP property        | Actual meaning                             |
| ------------------- | ------------------------------------------ |
| Sequence number     | Datagram ordering                          |
| RTP timestamp       | Position on the media sampling timeline    |
| AMR frame count     | Amount of coded speech carried in a packet |
| Packet arrival time | When the receiver obtains the datagram     |

These are four different quantities.

For example, the carrier could send two AMR frames in a single RTP packet every 40 ms. That is only 25 packets per second, but it still contains the full 50 speech frames per second needed for continuous audio.

The current implementation would incorrectly interpret such a stream as missing audio.

### **Explicit frame-discarding implementation**

At [`rtp_media.c:730–749`](https://github.com/illdynamics/nuxel/blob/bd3a15de4decd0c2129119b2b5eabe70ffeeda41/tools/s10plus/s5000ap-05/src/rtp_media.c?utm_source=chatgpt.com#L730-L749), the receiver contains:

```
/* Keep only the first frame (Nuxel peers send one per packet). */
j->mode = pp.frame_mode[0];
j->len = pp.frame_len[0];
```

This is a major interoperability issue.

The carrier's voicemail server is not another Nuxel peer. It is an IMS media endpoint whose packetization behavior must be handled according to the negotiated RTP format.

### **Potential loss of speech inside valid network packets**

Illustrative multi-frame packet. The live negotiated packetization still requires measurement.

This is how a network connection can successfully deliver packets while Nuxel still experiences an audio-frame deficit.

### **Required correction**

The receiver must unpack every valid speech frame and assign each frame its proper RTP media timestamp.

For AMR-NB, each 20 ms frame advances by 160 timestamp units. For AMR-WB, the corresponding increment is 320.

Sequence numbers should detect transport loss, duplicates and reordering. They should not serve as the sole playout timeline.

The agent must capture the actual distribution of AMR frames per packet before declaring that the network is delivering insufficient voice data.

## **8. Finding DL-04 — Incorrect receive-draining and catch-up strategy**

Source: [`rtp_media.c:772–986`](https://github.com/illdynamics/nuxel/blob/bd3a15de4decd0c2129119b2b5eabe70ffeeda41/tools/s10plus/s5000ap-05/src/rtp_media.c?utm_source=chatgpt.com#L772-L986).

The receiver processes at most eight datagrams per socket per invocation.

Under normal conditions, that should be adequate. But consider a two-second scheduling stall.

At 50 packets per second, approximately 100 datagrams could accumulate.

The receiver then needs multiple callbacks to drain the backlog, while `jb_play()` may immediately attempt to process all the missed 20 ms playout slots in one catch-up loop.

The media pipeline effectively tries to play historical audio faster than real time while the speaker hardware still consumes samples at real time.

That can cause additional ring-buffer overflows, late-packet discards, PLC runs and discontinuities.

There is also no guaranteed hard upper bound on the number of playout iterations after a long scheduling delay.

**The media worker must distinguish between network packet arrival, decoding available media and the physical speaker's consumption clock.**

Increasing the socket receive limit is potentially useful, but it will not repair an incorrect media timeline.

## **9. Finding DL-05 — The dedicated media timer is not truly independent**

The repository introduced an independent 20 ms media timer to correct previous radio status polling interference.

That was a sensible improvement, but it is incomplete.

Both timers are registered on:

```
g.loop
```

The media timer and the radio-status timer remain callbacks on the same `sd-event` event loop.

Consequently, a long-running operation in another callback can still delay media processing.

The current media timer also rearms itself from the time processing finishes:

```
sd_event_source_set_time(
    g.media_src,
    now_ms() * 1000ull + 20000ull
);
```

If a callback takes 3 ms, the next callback is nominally 23 ms after the previous one started.

The RTP deadline logic attempts to compensate through catch-up operations, which means that traffic can become bursty even if the average throughput appears acceptable.

Specific periodic activity to correlate with the audible interruption includes the following.

| Periodic operation               | Source evidence                                                    |
| -------------------------------- | ------------------------------------------------------------------ |
| Media callback                   | Nominally 20 ms                                                    |
| RTP microphone diagnostics       | 1 second                                                           |
| RTCP transmission                | 5 seconds                                                          |
| Radio status queries             | 1-second steps within a query sweep                                |
| Serving-cell information request | 20 seconds                                                         |
| IMS registration refresh         | Carrier-dependent; historical logs report approximately 30 seconds |

The agent should measure callback duration and scheduling lateness for every relevant operation.

The fact that an operation occurs at five, ten or twenty seconds is not sufficient evidence that it is the cause. The trace must show that it actually blocks or disrupts media when the symptom occurs.

## **10. Finding DL-06 — RTCP interoperability problems**

**Confidence: Protocol defects confirmed; connection to the recorded glitches not yet established.**

Source: [`rtp_media.c:499–606`](https://github.com/illdynamics/nuxel/blob/bd3a15de4decd0c2129119b2b5eabe70ffeeda41/tools/s10plus/s5000ap-05/src/rtp_media.c?utm_source=chatgpt.com#L499-L606).

The code sends RTCP every five seconds.

The earlier fix changed a receiver report into a sender report, but several important issues remain.

The implementation does not parse incoming sender reports to retain their actual NTP timestamps. It therefore emits an LSR value of zero while calculating DLSR from the last received RTCP packet of any type.

The transmitted byte count is derived from complete RTP packet lengths instead of payload octets alone. The receive sequence accounting is not a correct extended highest-sequence implementation across reordering and wraparound.

The RTCP receiver mostly counts incoming packets instead of interpreting them.

There is also a questionable RTCP port-selection implementation in [`call_manager.c:512–524`](https://github.com/illdynamics/nuxel/blob/bd3a15de4decd0c2129119b2b5eabe70ffeeda41/tools/s10plus/s5000ap-05/src/call_manager.c?utm_source=chatgpt.com#L512-L524). It appears to use the remote SDP's advertised RTCP port when opening a local RTCP socket.

The local and remote RTCP endpoints need to remain distinct and consistent with both sides of the negotiated SDP.

A standards-compliant implementation should follow [RFC 3550](https://www.rfc-editor.org/rfc/rfc3550?utm_source=chatgpt.com).

Given the five-second RTCP cadence, a relationship to approximately ten-second interruptions is worth testing. However, the recording alone does not demonstrate that KPN is withholding speech because of RTCP.

# **PART B — Robotic microphone speech recorded by voicemail**

## **11. Finding UL-01 — Critical outgoing AMR RTP packetization defect**

**This is the most important microphone-related finding in the entire source review.**

The microphone can produce perfectly valid PCM, the AMR encoder can successfully encode it, and Nuxel can still transmit an invalid RTP speech payload.

That is what the current source appears to do.

Primary files:

- [`amr_codec.c:277–316`](https://github.com/illdynamics/nuxel/blob/bd3a15de4decd0c2129119b2b5eabe70ffeeda41/tools/s10plus/s5000ap-05/src/amr_codec.c?utm_source=chatgpt.com#L277-L316)
- [`rtp_media.c:438–497`](https://github.com/illdynamics/nuxel/blob/bd3a15de4decd0c2129119b2b5eabe70ffeeda41/tools/s10plus/s5000ap-05/src/rtp_media.c?utm_source=chatgpt.com#L438-L497)
- [`rtp_media.c:169–193`](https://github.com/illdynamics/nuxel/blob/bd3a15de4decd0c2129119b2b5eabe70ffeeda41/tools/s10plus/s5000ap-05/src/rtp_media.c?utm_source=chatgpt.com#L169-L193)

### **Current transmit path**

First, the microphone samples are encoded:

```
amr_enc_frame(s->enc, pcm, frame, sizeof frame, &flen);
```

The AMR encoder wrapper invokes OpenCORE AMR:

```
int n = Encoder_Interface_Encode(
    e->state,
    (enum Mode)e->mode,
    pcm,
    out,
    0
);
```

It returns the encoder's native frame directly.

Next:

```
rtp_send_packet(s, frame, flen, frames == 0);
```

The RTP packet constructor then performs:

```
memcpy(out + RTP_HEADER_LEN, amr, amr_len);
```

There is no conversion of the encoder's storage-format frame into the negotiated AMR RTP payload format in this transmit path.

### **Why this is so important**

The native encoder frame contains a frame-type header followed by coded speech data.

An octet-aligned RFC 4867 RTP payload requires a separate Codec Mode Request header, a table of contents and the speech data.

They are not interchangeable formats.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://www.rfc-editor.org\&sz=32)

rfc-editor.org+1



### **AMR-NB 12.2 kbps example**

Native encoder output versus required octet-aligned RTP payload

Current outgoing packet layout

RTP

12 bytes

FT

1 byte

Speech data

31 bytes

Correct RTP packet layout

RTP

12 bytes

CMR

1 byte

ToC

1 byte

Speech data

31 bytes

Example for AMR-NB mode 7. The actual live codec and payload format must be confirmed from SDP.

For this example, a valid single-frame RTP payload is 33 bytes, excluding the RTP header.

The native AMR encoder instead returns 32 bytes.

As a result, a remote decoder expecting standard octet-aligned AMR may interpret the encoder's frame-type byte as the CMR, the first speech-data byte as the ToC, and the remaining speech bytes with the wrong offset or frame type.

The remote endpoint could reject these packets, conceal them, or decode malformed data, depending on its implementation.

This provides a credible explanation for:

- Robotic voicemail audio.
- Speech that is only partially recognizable.
- Digital noises when speaking.
- Unintelligible transients.
- Silence between corrupted audio frames.
- A successful call with advancing RTP counters but unusable recorded speech.

**This issue must be corrected before spending more time tuning microphone gain or replacing audio mixer settings.**

### **Required correction**

The agent must explicitly convert the OpenCORE AMR encoder output into the negotiated RFC 4867 RTP format.

The repository already has helper functions intended for this purpose:

```
amr_frame_to_payload()
amr_rtp_payload_build()
```

However, those helpers also contain protocol defects, so simply invoking them without correcting them first would not be sufficient.

## **12. Finding UL-02 — Additional bugs in the AMR payload builder and parser**

Source: [`amr_codec.c:94–210`](https://github.com/illdynamics/nuxel/blob/bd3a15de4decd0c2129119b2b5eabe70ffeeda41/tools/s10plus/s5000ap-05/src/amr_codec.c?utm_source=chatgpt.com#L94-L210).

### **Incorrect CMR nibble**

The payload builder writes:

```
out[n++] = (uint8_t)(cmr & 0x0f);
```

For octet-aligned AMR, the CMR belongs in the upper four bits of the header byte, not the lower four bits.

For a CMR of 15, meaning no specific codec-mode request, the correct header is `0xF0`, not `0x0F`.

The receiver makes the corresponding error:

```
p->cmr = (uint8_t)(payload[i++] & 0x0f);
```

Two implementations making the same mistake can pass local round-trip tests while remaining incompatible with real carrier equipment.

### **Incorrect ToC padding bits**

`amr_rfc4867_toc()` sets the bottom two padding bits to different nonzero values based on the AMR mode.

These bits must be zero when constructing octet-aligned RTP ToC entries.

The padding bits in the encoded speech data are a separate issue.

### **Incorrect multi-frame packet layout**

The builder currently constructs:

```
CMR → ToC1 → Speech1 → ToC2 → Speech2
```

The normal octet-aligned representation is:

```
CMR → ToC1 → ToC2 → Speech1 → Speech2
```

The parser has the same interleaving assumption. It reads a ToC, immediately consumes speech bytes, and then attempts to read another ToC.

This is incorrect for standard compound AMR payloads.

### **Invalid handling of silence and damaged frames**

The parser rejects NO_DATA frame types instead of handling them according to their defined semantics.

It also extracts the quality flag but does not preserve that flag through the decoding pipeline. The decoder reconstruction forces the frame quality to good.

The receiver therefore cannot reliably distinguish good speech, degraded speech, silence descriptors and missing media.

These findings are independently supported by the octet-aligned AMR payload specification.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://www.rfc-editor.org\&sz=32)

rfc-editor.org+1



### **Required protocol regression tests**

Use independent golden packet fixtures, not exclusively Nuxel encoder-to-Nuxel decoder round trips.

For example, a mode-7 AMR-NB single-frame packet with no mode request and good frame quality should begin its RTP payload with:

```
F0 3C ...
```

For a two-frame payload of the same mode:

```
F0 BC 3C [31 speech bytes] [31 speech bytes]
```

These examples assume ordinary octet-aligned payloads without optional CRC, interleaving or other negotiated extensions.

If the live SDP negotiates bandwidth-efficient AMR instead, the corresponding bit-packed format must be used. Do not silently assume octet alignment.

## **13. Finding UL-03 — The latest microphone resampler fix is insufficient**

The latest commit, [`bd3a15de`](https://github.com/illdynamics/nuxel/commit/bd3a15de4decd0c2129119b2b5eabe70ffeeda41?utm_source=chatgpt.com), replaces an earlier two-tap averaging and interpolation algorithm with a Hann-windowed sinc filter.

That is a move in the right direction. Unfortunately, the mathematical implementation still has a fundamental flaw.

Source: [`audio_call.c:1618–1728`](https://github.com/illdynamics/nuxel/blob/bd3a15de4decd0c2129119b2b5eabe70ffeeda41/tools/s10plus/s5000ap-05/src/audio_call.c?utm_source=chatgpt.com#L1618-L1728).

### **What the microphone pipeline needs to do**

The built-in microphone produces:

| Parameter                        | Value             |
| -------------------------------- | ----------------- |
| Hardware sampling rate           | 48,000 Hz         |
| Hardware channels                | 2                 |
| Sample format                    | Signed 16-bit PCM |
| Hardware frames per 20 ms        | 960               |
| Hardware bytes per 20 ms         | 3,840             |
| AMR-NB encoder samples per 20 ms | 160               |
| AMR-WB encoder samples per 20 ms | 320               |

The microphone must be downmixed correctly and then resampled from 48 kHz to either 8 or 16 kHz.

For AMR-NB, the downsampling ratio is six to one. Before this reduction, frequency components above the new Nyquist frequency of 4 kHz must be sufficiently suppressed.

Otherwise, they fold into the telephone speech band.

### **Aliasing during microphone downsampling**

For 8 kHz output, input components at 6, 10 and 14 kHz can alias into 2 kHz if not adequately filtered.

This is particularly damaging to consonants and sibilants such as S, T, F and SH.

These sounds contain substantial high-frequency energy. When improperly downsampled, they can be transformed into unpleasant digital or metallic components inside the voice band.

### **The specific mathematical mistake**

The new filter claims to have 24 taps:

```
enum {
    DEC_TAPS = 24,
    DEC_OVERSAMPLE = 8
};
```

But the tap position is calculated as:

```
double d =
    (double)(t - (DEC_TAPS - 1))
    + (double)ph / DEC_OVERSAMPLE;
```

The Hann window is then:

```
double win =
    (fabs(d) >= (double)half)
    ? 0.0
    : 0.5 + 0.5 * cos(M_PI * d / half);
```

With 24 taps and phase zero, the tap positions range from −23 to 0.

The window rejects positions whose magnitude is at least 12.

As a result, roughly half the supposed 24-tap filter is zeroed, and the remaining coefficients represent one side of the intended windowed-sinc function.

It is not the symmetric 24-tap filter described in the comments.

### **I calculated the actual frequency response**

I reproduced the coefficient calculation from the exact GitHub source, including its Q15 quantization, and evaluated the resulting digital filter.

### **Actual microphone decimator frequency response**

Calculated from bd3a15de · phase zero · 48 kHz input

AMR-NB decimatorAMR-WB decimator

-21 dB-14 dB-7 dB0 dB7 dB1000600011,0001600020000

| Input frequency | NB attenuation | Consequence                    |
| --------------- | -------------- | ------------------------------ |
| 1 kHz           | −0.17 dB       | Good passband retention        |
| 3 kHz           | −1.70 dB       | Some speech attenuation        |
| 4 kHz           | −3.24 dB       | Very weak rejection at Nyquist |
| 5 kHz           | −5.35 dB       | Aliases into 3 kHz             |
| 6 kHz           | −7.86 dB       | Aliases into 2 kHz             |
| 7 kHz           | −10.24 dB      | Aliases into 1 kHz             |
| 10 kHz          | −13.77 dB      | Aliases into 2 kHz             |

For example, a 6 kHz input component retains approximately 40% of its original amplitude after the current narrowband filter.

That is far too much out-of-band energy for a robust telephony decimator.

The code's nominal cutoff is also different from the one stated in its comments: `0.40 / 6` at 48 kHz corresponds to 3.2 kHz, not 3.6 kHz.

**The latest commit reduces the original resampling problem, but it does not resolve it properly.**

### **Required fix**

Either use a proven streaming resampling library, such as a suitable SpeexDSP or libsamplerate implementation, or design a correctly centered, sufficiently long polyphase FIR decimator with persistent state.

The number of taps should be chosen using measured passband and stopband requirements, rather than an arbitrary fixed value.

A reasonable engineering target would be approximately 50–60 dB or better rejection in the relevant alias-producing stopband, while preserving the negotiated speech passband.

The agent must verify the filter with sinusoidal sweeps, impulses, multi-tone signals and actual recorded speech. It must also verify phase continuity across 20 ms frame boundaries.

This is a computationally modest task for the Exynos 9820. There is no reason to accept a poor-quality microphone filter merely to save CPU cycles.

## **14. Finding UL-04 — Incorrect RTP timing during microphone starvation**

Source: [`rtp_media.c:438–497`](https://github.com/illdynamics/nuxel/blob/bd3a15de4decd0c2129119b2b5eabe70ffeeda41/tools/s10plus/s5000ap-05/src/rtp_media.c?utm_source=chatgpt.com#L438-L497).

When microphone capture fails, the current transmit path advances its scheduling deadline:

```
s->tx_deadline_ms += RTP_PTIME_MS;
```

However, the RTP media timestamp is advanced only inside `rtp_send_packet()`.

This means that missed capture intervals do not advance the RTP sampling timeline.

Consider a temporary 100 ms microphone capture starvation event.

### **Example of incorrect uplink RTP timing**

| Real elapsed time | Current RTP timestamp | Expected timeline |
| ----------------- | --------------------- | ----------------- |
| 0 ms              | 0                     | 0                 |
| 20 ms             | 160                   | 160               |
| 40 ms             | Missing               | 320               |
| 60 ms             | Missing               | 480               |
| 80 ms             | Missing               | 640               |
| 100 ms            | Missing               | 800               |
| 120 ms            | Missing               | 960               |
| 140 ms            | 320                   | 1120              |

Relative AMR-NB timestamp example. RTP timestamps use an 8 kHz sampling clock.

The carrier receives a packet substantially later than expected, but its timestamp suggests that only 20 ms of speech time has elapsed since the previous transmitted frame.

Repeated occurrences can confuse the remote jitter buffer and create apparent clock drift, timing discontinuities and distorted speech.

There is also a marker-bit problem:

```
rtp_send_packet(s, frame, flen, frames == 0);
```

The first frame of almost every transmit callback is marked. For continuous speech, the RTP marker should follow the relevant talkspurt semantics, rather than being asserted merely because the frame is first in a callback.

The agent must correct both behaviors.

Audio samples must retain their relationship to the capture timeline even when some intervals are not transmitted.

## **15. Finding UL-05 — Stereo microphone downmix may cancel wanted speech**

Source: [`audio_call.c:510–593`](https://github.com/illdynamics/nuxel/blob/bd3a15de4decd0c2129119b2b5eabe70ffeeda41/tools/s10plus/s5000ap-05/src/audio_call.c?utm_source=chatgpt.com#L510-L593).

The current hardware capture route opens `hw:0,13` in stereo at 48 kHz.

The code states that both channels contain the same physical microphone, but phase shifted.

It then simply averages the channels:

```
mono[i] = (int16_t)((l + r) / 2);
```

If the channels are phase shifted, this is not necessarily a safe downmix.

### **How microphone phase cancellation can affect speech**

Illustrative phase difference

**120°**

0°

90°

180°

Remaining amplitude after averaging

## **50%**

Idealized identical sinusoids. Real microphone channels require frequency-dependent correlation and delay measurements.

Depending on phase difference, averaging can remove significant parts of speech and introduce a hollow, metallic or comb-filtered sound.

The agent should capture the two raw channels separately and calculate their RMS, peak levels, correlation, polarity, relative sample delay, frequency-dependent phase relationship and clipping rates.

Then compare left-only, right-only and corrected downmix variants.

Do not assume the hardware channels are interchangeable merely because their aggregate RMS values look similar.

## **16. Finding UL-06 — Capture overruns, clock differences and stale samples**

The current microphone staging queue holds eight 20 ms hardware blocks.

That is 160 ms of capture history.

If the RTP consumer is periodically delayed, this queue can fill. The capture producer then copies only whatever fits.

There is a diagnostics bug in the handling of this condition: `capture_overruns` is incremented when a partial block fits, but not when the queue is completely full and zero samples fit.

Therefore, the counters can underreport actual capture loss.

Additionally:

- The hardware's negotiated sample rate is logged but later the internal rate is unconditionally set to 48 kHz.
- `snd_pcm_prepare()` success is not checked in the inspected open path.
- `snd_pcm_recover()` is called even for normal nonblocking `EAGAIN` results.
- Some reads of microphone staging state occur outside its protecting mutex.
- Several shared capture and playback flags require proper synchronization.
- The decimator's phase carry is not a real solution for drift between independent hardware and RTP clocks.

An independently running microphone clock and RTP transmit clock will not necessarily be identical, even if both nominally operate at the correct rates.

Over a long call, queue occupancy must be monitored and controlled without periodically discarding large amounts of speech or encoding stale samples.

## **17. Finding UL-07 — Acoustic echo cancellation is not demonstrated**

The project documentation explicitly states that echo cancellation has not been implemented or verified in the historical speakerphone path.

That is relevant because the built-in microphone is active while the loudspeaker is reproducing the voicemail voice.

Potential effects include acoustic feedback, echo of incoming speech, saturation near the microphone, and degradation by any remote echo suppressor.

Nevertheless, **AEC is not the primary explanation I would pursue for this particular robotic-voice issue**.

The confirmed malformed AMR transmit path and defective resampler are substantially more direct explanations.

Correct those first. Once clean uplink speech is proven, implement or qualify echo cancellation if required for acceptable full-duplex speakerphone conversations.

## **18. Additional playback distortion — the resampler shares a related flaw**

Source: [`audio_call.c:1464–1495`](https://github.com/illdynamics/nuxel/blob/bd3a15de4decd0c2129119b2b5eabe70ffeeda41/tools/s10plus/s5000ap-05/src/audio_call.c?utm_source=chatgpt.com#L1464-L1495).

The playback-side resampler also calculates its sinc and window positions relative to the final tap instead of centering the filter kernel.

This deserves investigation because the recording contains spectral components around 5–6 kHz even during some apparently narrowband audio sections.

A properly reconstructed AMR-NB signal should not contain strong direct speech components above 4 kHz. Higher-frequency components could instead originate from reconstruction images, speaker nonlinearities, environmental sounds or the external recording chain.

The agent should test the digital playback resampler using pure 8 kHz PCM tones, then measure its 48 kHz output for unwanted spectral images.

This is important for overall speaker clarity, although it is not the strongest explanation for multi-second pauses.

# **PART C — Establishing the actual root cause on the live device**

## **19. How to prove whether the ten-second interruptions are network-related**

Your hypothesis is reasonable. Speech resuming where it left off suggests that audio may be buffered rather than lost.

But there are several places where buffering can occur.

### **Where the speech could be getting stuck**

1

**Carrier / IMS media gateway**

Packets cease arriving at the phone and later arrive in a burst.

Possible network fault

2

**Modem / rmnet1**

The cellular bearer or modem delivers packets intermittently.

Possible transport fault

3

**Kernel UDP socket**

Packets arrive normally, but radiod is too busy to read them.

Local receive scheduling

4

**Nuxel RTP jitter buffer**

Packets are available, but priming, ordering or clock logic prevents playout.

Confirmed implementation defects

5

**PipeWire playback ring**

Decoded speech is available but waits in a stalled playback queue.

Possible local audio fault

The following decision matrix should be used by the agent.

| Measurement during audible pause                     | Conclusion                                         |
| ---------------------------------------------------- | -------------------------------------------------- |
| RTP stops arriving at `rmnet1`                       | Investigate carrier or modem bearer                |
| RTP arrives at interface but not at userspace        | Investigate socket queue and event-loop starvation |
| RTP arrives and is parsed but AMR frames are missing | Investigate payload parser and frame extraction    |
| Jitter occupancy rises but no playout occurs         | Investigate priming state and playout cursor       |
| Jitter occupancy falls to zero                       | Investigate frame deficit and timing               |
| Decoded PCM continues but speaker writes stop        | Investigate playback thread / PipeWire             |
| Speaker writes continue but acoustic output stops    | Investigate ABOX, mixer or hardware route          |

The agent must not conclude that the cellular network is at fault solely because the symptom resembles network buffering.

## **20. Live-device instrumentation requirements**

All measurements should use a common monotonic clock, allowing a single audible interruption to be correlated across every subsystem.

### **20.1 RTP and RTCP diagnostics**

For each direction, capture metadata including:

| Metric                          | Purpose                                    |
| ------------------------------- | ------------------------------------------ |
| Kernel packet-arrival timestamp | Establish when the packet actually arrived |
| Userspace receive timestamp     | Measure receive scheduling delay           |
| RTP sequence number             | Detect actual network loss and duplicates  |
| RTP media timestamp             | Reconstruct the sampling timeline          |
| Payload type and length         | Verify negotiated media format             |
| AMR frame count                 | Detect compound packets                    |
| AMR frame type and quality      | Detect speech, SID and damaged frames      |
| RTP inter-arrival gap           | Identify recurring transport interruptions |
| Socket receive-queue occupancy  | Detect application receive backlog         |
| UDP receive-buffer errors       | Identify kernel packet drops               |
| RTCP SR/RR timing               | Correlate transport-control behavior       |
| Transmit spacing                | Detect bursty or starved uplink            |

Use kernel receive timestamps where supported, rather than assigning one `now` timestamp to an entire batch of packets.

A batch of eight queued packets received at the same userspace timestamp does not prove that the carrier delivered them simultaneously.

### **20.2 Audio and media-worker diagnostics**

Instrument the capture, encoding, decoding and playback paths separately.

Required measurements include:

- Media callback scheduled time, actual start, completion and lateness.
- Duration of `tx_tick()`, `jb_play()`, SIP handling and radio-status callbacks.
- Raw ALSA capture rate, available frames, overruns and recovery events.
- Microphone staging-queue occupancy and age of its oldest sample.
- Maximum and percentile microphone-pull duration.
- AMR encoder input RMS, peak, clipped samples and sample count.
- Jitter-buffer occupancy expressed in milliseconds of playable audio.
- Late-frame, duplicate, malformed-packet and concealment counters.
- PipeWire writable size, playback-ring occupancy, underruns and playback latency.
- Time between incoming RTP delivery and physical playback.

Diagnostics should be aggregated efficiently, with bounded in-memory event buffers. Synchronous logging on every 20 ms frame could itself create new timing problems.

### **20.3 Existing counters to inspect**

Nuxel already exposes several useful diagnostics. The agent should use them before adding unnecessary infrastructure.

| Existing diagnostic           | Interpretation                 |
| ----------------------------- | ------------------------------ |
| `VoiceRtpTx`                  | Outgoing RTP activity          |
| `VoiceRtpRx`                  | Incoming RTP activity          |
| `VoiceRtcpRx`                 | RTCP activity                  |
| `VoiceRxLost`                 | Current estimated receive loss |
| `VoicePlc`                    | Packet-loss concealment        |
| `AudioCaptureFrames`          | Captured microphone blocks     |
| `AudioCaptureXruns`           | Capture timing failures        |
| `AudioPlaybackXruns`          | Playback timing failures       |
| `AudioDroppedPlayback`        | Discarded playback audio       |
| `AudioJbOccupancyMin` / `Max` | Jitter-buffer occupancy        |
| `AudioJbRebases`              | Playout-clock rebasing         |
| `AudioJbLatePackets`          | Late media packets             |
| `AudioPcmDiscontinuities`     | PCM continuity problems        |

Existing counters also require validation. An incrementing RTP counter proves activity, not valid encoding. A zero loss count does not prove that all AMR frames were parsed or played.

## **21. Isolating the robotic microphone problem stage by stage**

The voicemail loop is a useful end-to-end test, but alone it cannot tell you at which stage the microphone audio becomes corrupted.

### **Microphone forensic isolation points**

Find the first isolation point where otherwise clean speech becomes distorted.

| Result                                | Root cause localized to                           |
| ------------------------------------- | ------------------------------------------------- |
| A already distorted                   | Hardware capture, ABOX, microphone routing        |
| A clean, B distorted                  | Stereo channel handling                           |
| B clean, C distorted                  | Resampling                                        |
| C clean, D distorted                  | Encoder configuration or codec handling           |
| D clean, E invalid                    | RTP packetization                                 |
| E valid, F distorted                  | Transport timing, loss or remote interoperability |
| F clean, voicemail playback distorted | Voicemail playback or Nuxel downlink              |

Use owner-consented test audio, synthetic speech fixtures or a consenting second handset. Do not upload private audio, subscriber identifiers or carrier authentication material to GitHub.

### **Important: the existing call recorder is not a reliable synchronized reference**

The current recording implementation in [`audio_call.c:824–837`](https://github.com/illdynamics/nuxel/blob/bd3a15de4decd0c2129119b2b5eabe70ffeeda41/tools/s10plus/s5000ap-05/src/audio_call.c?utm_source=chatgpt.com#L824-L837) writes near-end and far-end blocks into a stereo file by appending one side with zeros in the other channel.

It does not inherently synchronize both channels against a shared timeline.

This can produce misleading durations, channel alignment and intermittent silence. Its synchronous `fwrite()` is also undesirable inside a timing-sensitive media path.

For the forensic investigation, use independent timestamped PCM taps and assemble a synchronized recording offline if necessary.

The recorder itself should not be allowed to introduce audio glitches.

# **PART D — Recommended implementation order**

## **22. Prioritized repair plan**

I would approach this as a surgical repair of the existing native media subsystem, not another rewrite of the mobile stack.

**01**

**Correct AMR interoperability**

P0

Fix native-frame to RTP conversion, CMR, ToC, multi-frame parsing, quality bits and negotiated payload formats.

**02**

**Remove microphone blocking from media processing**

P0

Separate capture, TX pacing, RTP reception and downlink playout. Correct condition-variable timing and shared-state synchronization.

**03**

**Repair the RTP media timeline**

P0

Timestamp-based playout, frame-aware jitter storage, sane capacity bounds, late-packet handling and correct TX timestamps.

**04**

**Fix microphone and playback resampling**

P1

Verified anti-aliasing, reconstruction filters, channel selection and persistent streaming state.

**05**

**Correct RTCP and transport observability**

P1

Proper endpoint negotiation, sender/receiver reports, loss accounting, kernel arrival timestamps and periodic task correlation.

**06**

**Qualify continuous real-world calls**

P0

Voicemail and two-way conversations, both applications, mute, speaker, DTMF, reboot persistence.

## **23. Things the agent should explicitly not do**

Do not keep increasing the jitter-buffer target to hide missing media. The initial 1.6-second reserve is already substantial for conversational telephony.

Do not reduce or vary the nominal AMR sample rate to compensate for an incorrect packet count. The codec's sampling clock must remain correct.

Do not send raw microphone PCM directly over an AMR-negotiated RTP stream. Do not introduce artificial recordings or synthetic speech as evidence that the production microphone works.

Do not repeatedly restart `nuxel-radiod` during the investigation. The latest commit already documents a condition where the communication processor can remain ONLINE while the FMT control channel becomes unresponsive after a radio-daemon restart.

Do not rebuild the entire modem integration, change IMS credentials, alter protected EFS/NV data, replace the existing Linux-native architecture or introduce Android userspace dependencies.

Do not modify the working modem registration and LTE connectivity paths unless measured evidence specifically identifies a defect there.

# **PART E — Final agent-ready issue report**

The following is a standalone implementation handoff you can give directly to your agent after its current work finishes.

# NUXEL MOBILE STAGE 06/07 — FINAL VOICE MEDIA REPAIR

## Mission

Resolve the final two reported speakerphone telephony defects:

1. Recurring incoming speech interruptions approximately every 6–10 seconds, followed by delayed or resumed speech.
2. Robotic, metallic and unintelligible microphone speech recorded by the carrier's voicemail service.

Repository: [https://github.com/illdynamics/nuxel](https://github.com/illdynamics/nuxel)

Branch: `cs/mobile-stage06-speaker-endgame`

Worktree: `nuxel-mobile`

Analysis reference commit: `bd3a15de4decd0c2129119b2b5eabe70ffeeda41`

The reference commit is a read-only analysis snapshot. Reconcile all findings against the latest local worktree, remote HEAD and actual deployed binary before implementing anything. Preserve work performed by other agents.

## Critical finding 1 — Invalid outgoing AMR RTP payload construction

Inspect:

- `tools/s10plus/s5000ap-05/src/amr_codec.c`
- `tools/s10plus/s5000ap-05/src/rtp_media.c`

The current production path passes the native OpenCORE AMR encoder frame directly into the RTP payload through `amr_enc_frame()`, `tx_tick()`, `rtp_send_packet()` and `rtp_media_amr_packet()`.

The native encoder frame is not itself a complete RFC 4867 RTP payload.

Correct this first.

Implement the negotiated AMR RTP payload format explicitly. For ordinary octet-aligned AMR, construct CMR, ToC entries and speech data correctly. Preserve the actual encoded frame type and quality information. Validate SDP `octet-align`, codec mode-set, packetization and supported extensions.

Correct the existing AMR helpers:

- CMR upper nibble, not lower nibble.
- ToC reserved padding bits zero.
- All ToC entries precede speech data.
- Decode every frame in compound RTP payloads.
- Handle SID, NO_DATA and bad-quality frames correctly.
- Reject malformed and unsupported formats safely.
- Never rely solely on symmetric Nuxel encode/decode tests.

Create independent RFC 4867 golden packet fixtures and verify actual production packets with an independent parser.

## Critical finding 2 — Shared media callback blocks on microphone capture

Inspect:

- `radiod.c`: `media_handler()`
- `call_manager.c`: `cm_tick()`
- `rtp_media.c`: `rtp_media_tick()` and `tx_tick()`
- `audio_call.c`: `audio_call_cm_pull_mic()`

The current receive and playout path can be delayed by microphone capture waits of 160 ms inside the nominal 20 ms media callback. The transmit catch-up loop can invoke multiple waits.

The condition variable is initialized with default clock attributes but its absolute timeout is derived from CLOCK_MONOTONIC. Correct this clock mismatch.

Implement genuinely nonblocking media consumption. Decouple capture, RTP TX, RTP RX and playout timing sufficiently that microphone starvation cannot stall incoming speech or radio signalling.

Use bounded queues, explicit ownership, safe shutdown and properly synchronized shared state.

The dedicated sd-event media source currently shares an event loop with radio-status processing. Measure and remove real-time interference from other event-loop callbacks.

Do not implement an unbounded catch-up burst after a missed media deadline.

## Critical finding 3 — Incorrect jitter-buffer model

The current buffer has 96 slots and assumes 20 ms per slot, giving a maximum capacity of 1920 ms under its current model. Yet adaptive priming targets can increase to 3200 ms.

This creates an impossible priming condition.

Repair the invariants:

- No priming target may exceed actual capacity.
- Express occupancy in playable speech duration.
- Use RTP timestamps as the media timeline.
- Use sequence numbers for transport ordering and loss accounting.
- Store all valid AMR speech frames from compound packets.
- Handle packet duplication, reordering and sequence/timestamp wraparound.
- Do not replay stale speech after long starvation events.
- Implement bounded, coherent rebuffer and recovery states.
- Maintain bounded conversational latency.
- Do not fix starvation by indefinitely increasing the target.

The historical source documentation reports an apparent carrier delivery deficit of 44–46 frames/s. Determine whether this represents actual missing media, packet aggregation, parser rejection, receive starvation or incorrect frame accounting.

## Critical finding 4 — Defective anti-aliasing filter

Inspect `audio_call.c`, particularly `dec_tab_for()`, `decimate_from_hw()`, `res_init()` and `pb_resample_to_hw()`.

The latest microphone FIR implementation is not truly symmetric: tap positions range from approximately -23 to 0, while the Hann window only retains positions within approximately ±12.

Numerically evaluated phase-zero narrowband attenuation:

- 4 kHz: -3.24 dB.
- 6 kHz: -7.86 dB.
- 8 kHz: -11.88 dB.
- 10 kHz: -13.77 dB.

This leaves substantial alias-producing energy.

Use a correctly designed and validated streaming resampler, either native or a suitable proven Linux-compatible library.

Validate:

- 960 mono input samples to 160 NB samples per 20 ms.
- 960 mono input samples to 320 WB samples per 20 ms.
- No frame-boundary discontinuities.
- Adequate anti-alias and reconstruction rejection.
- Correct gain and clipping protection.
- Continuous resampling state.
- Long-duration hardware-clock and RTP-clock behavior.

Inspect the playback interpolator for the related kernel-centering problem.

## Critical finding 5 — Uplink timing and microphone capture integrity

Correct RTP timestamp progression across missed capture intervals. RTP timestamps must represent media sampling time, not merely successful packet transmission count.

Use correct RTP marker semantics rather than marking every callback's first packet as a talkspurt start.

Validate actual ALSA-negotiated rate, channels, format, period and buffer size.

Inspect both physical microphone capture channels separately. Do not assume that averaging phase-shifted hardware channels is safe.

Measure channel correlation, polarity, relative delay, clipping, spectral integrity and intelligibility. Select or correctly combine the proven microphone channel(s).

Correct staging-queue overrun accounting, including when a completely full queue accepts no samples.

Audit EAGAIN handling, recovery, stale sample age and capture state synchronization.

## Critical finding 6 — RTCP, DTMF and network interoperability

Validate local versus remote RTCP endpoint negotiation.

Implement correct RTCP sender/receiver reports, payload-octet counts, extended highest sequence accounting, inter-arrival jitter and valid LSR/DLSR relationships.

Parse incoming SR and RR rather than only incrementing counters.

The current RTCP cadence is five seconds. Determine whether RTCP, IMS refresh, radio-status polling or other periodic activity actually correlates with the reported interruptions.

Verify RFC 4733 DTMF behavior, including consistent event timestamps across all continuation and end packets, negotiated payload type and coexistence with the voice sequence space.

The video shows DTMF interaction near the final portion of the voicemail call. Do not interpret DTMF-triggered menu transitions as automatic transport stalls.

## Mandatory forensic baseline

Before modifying the implementation, capture a reproducible baseline from the existing deployed binary if possible.

Record:

- Source commit, deployed binary hash, boot ID and build configuration.
- Negotiated codec and sanitized SDP media parameters.
- Incoming packet arrival time at the kernel and userspace.
- AMR frame count per RTP packet.
- Sequence and timestamp continuity.
- RTP receive queue behavior.
- Media-worker scheduling lateness.
- Microphone capture and staging-queue occupancy.
- Jitter-buffer occupancy and playout state.
- ALSA and PipeWire underruns/overruns.
- SIP/RTCP/control events on the same monotonic timeline.

Separate real cellular transport interruptions from local media starvation. A carrier fault must be demonstrated by actual packet-arrival evidence.

Use consented diagnostic audio or synthetic fixtures. Do not commit raw call audio, personal numbers, IMS secrets or subscriber identifiers.

## Mandatory validation

Test 1 — Offline codec interoperability

Verify NB and WB packetization where supported, independent golden fixtures, single-frame and compound packets, SID, NO_DATA, malformed packets, quality flags and timestamp continuity.

Test 2 — Offline media endurance

Run deterministic simulations covering jitter, packet duplication, reordering, loss, capture stalls, clock drift, queue saturation and burst arrival. Verify that a capture stall cannot stop downlink processing.

Test 3 — Raw microphone qualification

Prove clean speech at raw ALSA capture, downmixed PCM, resampled PCM, independent AMR decoding and actual outgoing RTP.

Test 4 — Physical voicemail loop

With the owner present and explicit destination authorization, place a call to the owner's own number, leave a recognizable spoken message, hang up and call the authorized voicemail retrieval number.

The owner must hear clear and intelligible recorded speech without robotic transients.

Test 5 — Continuous downlink

Listen to a continuous remote speech source for at least five minutes. Verify no recurring periodic freezes or artificial multi-second playback stalls under otherwise healthy network conditions.

Test 6 — Actual bidirectional call

Use a consenting second handset. Prove simultaneous intelligible near-end and far-end speech, local and remote release, speaker and mute behavior, and correctly functioning DTMF.

Test 7 — Application independence

Repeat production-path call acceptance with both Nuxel Phone and Calls. Neither application should depend on the other being open. Both must use the same reliable shared native radio/media backend.

Test 8 — Persistence and regression

Build and deploy using the canonical on-device toolkit when the owner authorizes implementation. Verify deployed binary provenance. Perform a clean reboot and repeat core tests.

Preserve SIM, LTE, IMS registration, SMS, Wi-Fi, SSH/USB management, system services, existing graphics acceleration, lockscreen and normal audio routing.

## Definition of done

Do not declare success merely because the call connects, RTP counters increase or audio samples reach PipeWire.

Success requires:

- Standards-compliant transmitted AMR RTP.
- Correct reception of negotiated compound AMR packets.
- No impossible jitter-buffer states.
- No microphone-induced downlink scheduling stalls.
- Clean, intelligible microphone speech verified remotely.
- Continuous downlink playback without recurring local interruptions.
- Working speaker and mute controls in both applications.
- Reboot-persistent production deployment.
- No regression in the existing native mobile stack.
- Owner-confirmed acoustic acceptance.

Document measured evidence, remaining limitations and exact source/deployed binary provenance.

Stay within the existing native Linux architecture. Do not introduce Android userspace dependencies, destructive modem changes, unrelated refactors or superficial workarounds.

Fix the actual media pipeline end to end.

## **24. Proposed final acceptance scorecard**

The following thresholds are proposed engineering targets, not results from your current phone. They should be adjusted only for demonstrated hardware or carrier constraints.

Final qualification checklist

# **0 / 12**

# **0%**

AMR packetization

Independent RFC 4867 validation

Microphone capture

Clean speech in raw PCM

Resampling

Verified anti-aliasing and continuity

Uplink timing

Correct RTP timeline without artificial bursts

Downlink stability

Five minutes without recurring local freezes

Voicemail

Clearly intelligible owner-recorded message

Full duplex

Both parties hear each other clearly

Nuxel Phone

Independent production call acceptance

Calls

Independent production call acceptance

Speaker and mute

Physical behavior matches UI

DTMF

Reliable carrier menu navigation

Reboot persistence

Repeat core tests after reboot

&#x20;Copy acceptance status

## **25. My overall assessment of the Nuxel mobile stack**

Based on the source review and the video, I do not think you need another fundamental modem bring-up mission.

Your existing native IMS and SIP stack, cellular bearer, call establishment, speaker output and voicemail connectivity provide a substantial working foundation. Considering where Nuxel started with the Shannon S5000AP modem, this represents considerable progress.

The remaining problems appear concentrated in the **real-time voice media plane**.

| Subsystem                           | Current assessment                        |
| ----------------------------------- | ----------------------------------------- |
| Modem communication                 | Operational foundation                    |
| SIM and LTE                         | Previously demonstrated                   |
| Native IMS registration             | Operational foundation                    |
| SIP call establishment              | Demonstrated                              |
| Speaker output                      | Demonstrated, continuity defective        |
| Microphone capture                  | Implemented, end-to-end quality defective |
| AMR interoperability                | Critical source defects identified        |
| RTP receive and transmit scheduling | Requires correction                       |
| Jitter-buffer implementation        | Requires correction                       |
| Complete speakerphone telephony     | Not yet qualified                         |

### **What I believe is happening**

For the **robotic microphone**, the strongest concrete finding is the incorrect AMR RTP payload construction, compounded by inadequate anti-aliasing, microphone capture timing and potentially incorrect stereo downmixing.

For the **recurring speaker glitches**, the strongest concrete findings are the shared blocking media callback, discarded or incorrectly parsed AMR frames, and the defective jitter-buffer timing and capacity management.

A genuine cellular transport interruption remains possible, but the current implementation contains enough demonstrated defects to produce very similar symptoms even on a healthy network.

The especially encouraging part is that these are largely software problems in identifiable native C files. They do not appear to require another round of reverse-engineering the entire Samsung modem.

**The next mission should focus on making Nuxel a standards-compliant, continuously paced, full-duplex VoLTE media endpoint.**

Once that is corrected and physically validated, you should be substantially closer to the complete speaker-first mobile stack you've been working toward.

**Analysis limitations:** I inspected the remote branch at the specified commit and quantitatively analyzed the uploaded recording. I did not have access to uncommitted changes in `nuxel-mobile`, the live device, its actual deployed executable, raw microphone PCM or a synchronized RTP packet capture. Consequently, the source defects are concrete findings, while their exact contribution to each recorded interruption still requires live verification.

**Repository modification status: zero changes.**
