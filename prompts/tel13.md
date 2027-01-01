# 2026-11-30 tel13 — audio works (woman heard at 1200), stutter + earpiece routing + call recording

Handset: root@10.100.10.1:2022 (key ~/.ssh/nuxel-tri-link_ed25519)

## Confirmed state
- Audio flows: owner heard the 1200 voicemail woman speaking properly.
- Still "a bit stuttery" -> wants more buffer.
- "earpiece or speaker makes no difference, all speaker" -> route_apply is wrong.
- Request: Record/Stop buttons -> WAV, both call sides.

## Stutter root cause candidates
- rtp_media.c playout_target_ms=160 (8 pkts).  Raise toward 240.
- audio_call.c spk_ring/mic_ring = 120 ms.  Raise toward 240/320.
- playback_thread drops a 20 ms chunk whenever pa_stream_writable_size < want
  (silent drop = audible stutter).  Should block/keep data instead of drop.

## Earpiece/speaker routing root cause (FOUND)
- There is exactly ONE PipeWire sink: alsa_output.hw_0_1 (RDMA1), s16le 2ch 48k.
- The real speaker is the CS35L41 external amp fed by:
    RDMA1 -> SPUS -> SIFS1 -> UAIF1 -> CS35L41   (nuxel-audio-route.sh boot route)
  gated by ABOX SPKAMP_EN (=1), SPKAMP_A/B=2 (RDMA1).
- audio_call.c route_apply() toggled ONLY "HPOUT1L NG SPKDAT1L/R Switch"(451/452)
  and "SPKDAT1 Digital"(386) — DAPM NG cross-links that do NOT gate the CS35L41
  speaker amp.  SPKAMP_EN stayed 1, so call audio always reached the speaker.
- nuxel-audio-route.service/timer and --health re-assert SPKAMP_EN=1 every 600s.

## Fixes to make (this pass)
1. route_apply: speaker = SPKAMP_EN on; earpiece = SPKAMP_EN off + wire the
   codec receiver (HPOUT2L Input 1 = AIF1RX1=20 ... verify) so the handset
   earpiece actually sounds.
2. Buffer: playout_target_ms 160->240; spk/mic rings 120->240 ms; playback
   thread must not drop a chunk when the sink is briefly not writable.
3. Recording: tap both TX (mic) and RX (speaker) PCM, interleave to stereo s16
   48k WAV via radiod; add StartRecording/StopRecording (+GetRecordingState)
   DBus methods on Radio1, allow-list them in nuxel-radio-bridge, and add
   Record/Stop buttons to nuxel-dialer in-call row.
4. Final 1200 loop: owner presses # = still stuttery (reinvestigate/tweak),
   * = smooth (stop).  Do not stop before *.

## VERIFIED this pass (on-device, live 1200 call)
- radiod rebuilt (447448 bytes) via build_final.sh; bridge (73824) via gcc gio;
  dialer via ninja (build-phonefix). All installed + services active.
- Dial via busctl Radio1Control -> active call id (1 then 2). RTP both ways:
  VoiceRtpTx=219..604, VoiceRtpRx=448..1232, VoicePlc present (carrier jitter).
- Earpiece routing NOW REAL: ABOX SPKAMP_EN=0 (speaker amp off),
  HPOUT2 Digital Switch=on,on, HPOUT2L Input 1=20 (AIF1RX1). audio_route_applied
  earpiece events confirm read-back verified.  (Old code only toggled
  HPOUT1L NG SPKDAT1L DAPM cross-links and never gated SPKAMP_EN -> always speaker.)
- Stutter: playout_target_ms 160->240; spk/mic rings 120->320 ms; playback thread
  no longer drops a 20ms chunk when PipeWire briefly not writable
  (AudioPlaybackXruns=0, AudioDroppedPlayback=0 measured).
- Recording: StartCallRecording/StopCallRecording/GetCallRecording DBus methods on
  Radio1 + bridge allowlist; Record/Stop toggle button in dialer in-call row.
  Verified: stopped->"/run/nuxel/call-20261130-223817.wav" (752684 bytes, valid
  RIFF/WAVE PCM stereo 48k 16-bit, both near-end L / far-end R non-zero).
- NOTE: dialer auto-dial (NUXEL_PHONE_DIAL=1200) does NOT fire the ticker (native
  _poll 3s fires, autodial 2s does not) — pre-existing, worked around by dialling
  via busctl. In-call DTMF # / * still reachable on the dialer keypad.

## Final loop protocol
- Place 1200 call (busctl Dial -> active). Owner presses '#' = still stuttery
  (re-investigate/tweak config), '*' = smooth (stop). Watch radiod journal
  event dialer_dtmf_pressed digits for '#' or '*'.
