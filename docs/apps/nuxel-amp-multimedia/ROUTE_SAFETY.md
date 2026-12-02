# Route-aware volume safety

- Headphone / USB-C / Bluetooth / speaker / earpiece remain separate routes in
  `nuxel_audio_outputs.py::AudioOutputManager`.
- The 0..200% logical volume is media-only and route-scoped in practice because
  the boost (100..200%) is applied ONLY by the media player's per-stream DSP.
- Call uplink/downlink, ringtones, alarms, EMERGENCY audio are not routed through
  the boost limiter and are therefore never amplified by default.
- Headphone unplug: existing safe media-pause policy is preserved; the boosted
  gain is not transferred to the loudspeaker.  Reconnect applies gain smoothly
  (volume starts from the stored normal range).
- Internal microphone remains selected (mic-free headset never touches capture).
