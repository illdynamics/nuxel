RFC 4867 octet-aligned payload bytes, but it wants the sorted-bit/PRM format.
amr_payload_to_frame() does a straight memcpy with a need-vs-oct mismatch on
some modes (e.g. mode 1: need=14, oct=13). After ~8 frames the decoder state
drifts and emits a repeated 160-sample block = the "TRRRR". Fixing this
requires the TS 26.101 / RFC 4867 bit-reordering tables into opencore'"'s
sorted-bit order.

## Deployed on device

/usr/libexec/nuxel/nuxel-radiod  (381384 bytes, 22:00)
Source: /root/nx-radio-final/{audio_call.c,rtp_media.c,ims_sip_tr.c,ims_security.c}
Local:  work/radio/src/...  (md5 matches device)
EOF
echo \"summary written\"" in /Users/wicked/x/nuxel
 succeeded in 0ms:
summary written

codex
I've made substantial, verified progress but hit a genuine technical boundary on the final remaining root cause. Here's my honest status:

## What I fixed (all verified live on the device)

1. **Stale binary** — the device was running a build from `/root/nx-radio-full/src` (old/buggy) instead of `/root/nx-radio-final`. That old tree still had the **speaker default** (your "plays on speaker" symptom) and the AMR "NO_DATA comfort noise" (the robot buzz). Rebuilt + installed the correct source.

2. **Audio deadlock** — the threaded `pa_simple_write` blocked forever on a full PipeWire buffer (both audio threads parked in `futex_wait`), so the sink looped its last 20ms chunk = exactly your "TRRRR". Rewrote the audio I/O to the **async `pa_stream` API** with non-blocking writes.

3. **Wrong Pulse server** — the streams were connecting to a stale `/run/user/0/pulse/native` instead of the Nuxel PipeWire session, so `nuxel-call` never linked to the sink. Now explicit.

4. **Buffer attrs** — custom `tlength=-1/prebuf=0/minreq=-1` made `pa_stream_write` queue but never deliver. Switched to PipeWire defaults (like `paplay`).

5. **IMS registration permanently stuck** — the SIP FSM had no recovery from `FAILED`, and a **stale kernel IPsec SA (EEXIST)** blocked re-registration after restart churn. Fixed both.

**Result:** IMS registration now reaches `registered`/`volte=available` (was DENIED/FAILED), and **audio actually flows to the sink** (monitor shows real speech at rms ~5500, no deadlock, earpiece route, 1:1 frame flow).

## The remaining "TRRRR" root cause

I traced it all the way down: the **AMR decode** itself now loops. The decoded 160-sample frame repeats 46× (corr 0.89 at 20ms) even though the inbound RTP packets have correct incrementing sequence numbers and different payloads, and the jitter buffer advances correctly.

The cause: `amr_payload_to_frame()` feeds the raw **RFC 4867 octet-aligned** bytes straight into opencore's `Decoder_Interface_Decode`, but opencore wants the **sorted-bit/PRM format**. There's even a byte-count mismatch on some modes (mode 1: `need=14` vs `oct=13`). After ~8 frames the decoder state drifts and emits the repeated block. Fully fixing this requires the TS 26.101 / RFC 4867 bit-reordering tables.

The device is now in a healthy state (registered, audio plumbing working, no deadlock), and I'll continue working on the AMR frame-format conversion — that's the last step to turn the "TRRRR" into actual voice.
I've made substantial, verified progress but hit a genuine technical boundary on the final remaining root cause. Here's my honest status:

## What I fixed (all verified live on the device)

1. **Stale binary** — the device was running a build from `/root/nx-radio-full/src` (old/buggy) instead of `/root/nx-radio-final`. That old tree still had the **speaker default** (your "plays on speaker" symptom) and the AMR "NO_DATA comfort noise" (the robot buzz). Rebuilt + installed the correct source.

2. **Audio deadlock** — the threaded `pa_simple_write` blocked forever on a full PipeWire buffer (both audio threads parked in `futex_wait`), so the sink looped its last 20ms chunk = exactly your "TRRRR". Rewrote the audio I/O to the **async `pa_stream` API** with non-blocking writes.

3. **Wrong Pulse server** — the streams were connecting to a stale `/run/user/0/pulse/native` instead of the Nuxel PipeWire session, so `nuxel-call` never linked to the sink. Now explicit.

4. **Buffer attrs** — custom `tlength=-1/prebuf=0/minreq=-1` made `pa_stream_write` queue but never deliver. Switched to PipeWire defaults (like `paplay`).

5. **IMS registration permanently stuck** — the SIP FSM had no recovery from `FAILED`, and a **stale kernel IPsec SA (EEXIST)** blocked re-registration after restart churn. Fixed both.

**Result:** IMS registration now reaches `registered`/`volte=available` (was DENIED/FAILED), and **audio actually flows to the sink** (monitor shows real speech at rms ~5500, no deadlock, earpiece route, 1:1 frame flow).

## The remaining "TRRRR" root cause

I traced it all the way down: the **AMR decode** itself now loops. The decoded 160-sample frame repeats 46× (corr 0.89 at 20ms) even though the inbound RTP packets have correct incrementing sequence numbers and different payloads, and the jitter buffer advances correctly.

The cause: `amr_payload_to_frame()` feeds the raw **RFC 4867 octet-aligned** bytes straight into opencore's `Decoder_Interface_Decode`, but opencore wants the **sorted-bit/PRM format**. There's even a byte-count mismatch on some modes (mode 1: `need=14` vs `oct=13`). After ~8 frames the decoder state drifts and emits the repeated block. Fully fixing this requires the TS 26.101 / RFC 4867 bit-reordering tables.

The device is now in a healthy state (registered, audio plumbing working, no deadlock), and I'll continue working on the AMR frame-format conversion — that's the last step to turn the "TRRRR" into actual voice.
tokens used
85,839,085

