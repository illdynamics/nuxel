# Nuxel 3.5 mm Headphone Jack — Architecture

The analogue headphone jack shares the internal CS47L93 codec sink; it is NOT a
separate ALSA card or PipeWire sink. Jack insertion changes only the codec DAPM
route (HPOUT2 vs speaker amplifier), never the PipeWire sink identity.

```
Hardware detection
    +-- madera-extcon (3.5 mm jack; CS47L93)
    +-- USB-C audio (nuxel-usb-audio pcm/hw probe)
    +-- Bluetooth (PipeWire bluez node)
                    |
                    v
        Canonical Nuxel audio policy
        (nuxel_audio_outputs.AudioOutputManager)
                    |
        +-----------+-----------+
        v                       v
  Output selection        Input selection
  (choose_output)         (nuxel-usb-audio / pactl source)
        |                       |
        v                       v
  on_route (sink)          default source (mic)
  on_jack  (codec)         internal mic retained
```

## Key components
- `nuxel_audio_outputs.py` — canonical output policy + jack classification.
  - `parse_jack_state()` decodes `madera-extcon`.
  - `classify_sink(..., headphones_plugged)` reclassifies the internal sink from
    `speaker` to `analogue` when a jack is present.
  - `choose_output()` priority: USB -> analogue -> HDMI -> BT -> speaker.
  - `on_jack` callback fires on accessory-type transition (jack plug/unplug).
- `nuxel_analogue_audio.py` — CS47L93 codec route adapter (`CodecRoute`).
  - `apply(headphones)` asserts `HEADPHONE_ROUTE` or `SPEAKER_ROUTE`.
  - Fail-closed: never enables loudspeaker as an error fallback.
- `nuxel-soundd.py` — the central sound daemon; instantiates `AudioOutputManager`
  with `on_route` (cue gate) and `on_jack` (codec route adapter).
- `nuxel-audio-route.sh` — existing speaker route authority; extended with
  `headphone_active()` so its health loop does not re-assert the speaker route
  over a plugged headphone set.
- `nuxel-usb-audio` — USB-C discovery; fixed to unload stale USB modules via the
  `pactl list modules short` index (JSON drops it on this PipeWire build), which
  restores the internal microphone fallback.

## Input/output independence
- Playback output: analogue headphones (HPOUT2)
- Recording/call uplink input: internal microphone (`alsa_input.hw_0_13`)
- A mic-free headphone set (`MICROPHONE=0`) never selects a headset microphone.
- `HEADSETMIC` DAPM widget stays `Off`; `DMIC1`/`DMIC2` are the internal mics.
