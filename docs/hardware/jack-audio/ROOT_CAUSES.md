# Nuxel 3.5 mm Headphone Jack — Root Causes

## 1. Speaker amplifier leaked over headphones
- Root cause: `nuxel-audio-route.sh` health loop re-applied the speaker route
  (`ABOX UAIF1 SPK=SIFS1`, `ABOX SPKAMP_EN=On`) whenever it observed the
  headphone route as "drift". The health loop had no headphone awareness.
- Affected component: `nuxel-audio-route.sh` (speaker route authority).
- Previous behavior: SPEAKER and RECEIVER DAPM widgets re-enabled while
  HEADPHONE was active; private media would leak onto the loudspeaker.
- Implemented correction: added `headphone_active()` (reads `madera-extcon`
  `HEADPHONE=1`) and deferrals in both the apply path and the health loop,
  mirroring the existing `call_active()` deferral.
- Validation evidence: after correction, DAPM stays `HEADPHONE: On`,
  `SPEAKER: Off`, `RECEIVER: Off` with `SPKAMP_EN=Off` and `UAIF1 SPK=RESERVED`.

## 2. Stale USB-C microphone remained the default source
- Root cause: `nuxel-usb-audio` resolved the module numeric index from
  `pactl -f json list modules`, but this PipeWire build drops `index` from the
  JSON, so the stale `module-alsa-source alsa_input.usb-Earphones-0` was never
  unloaded after the USB-C earphones were physically removed.
- Affected component: `services/nuxel-sound/nuxel-usb-audio`.
- Previous behavior: default source stayed `alsa_input.usb-Earphones-0` (a
  nonexistent endpoint) instead of the internal `alsa_input.hw_0_13`.
- Implemented correction: added `module_index_by_arg()` using
  `pactl list modules short` (tab-delimited, carries the real numeric index),
  gated on the exact owned `source_name=`/`sink_name=` fragment.
- Validation evidence: after correction, default source is `alsa_input.hw_0_13`.

## 3. Analogue jack not integrated into the canonical policy
- Root cause: the previous session (Astra) created `nuxel_analogue_audio.py`
  but hit a usage limit before wiring jack detection/routing into
  `nuxel_audio_outputs.py` / `nuxel-soundd.py`.
- Affected component: `nuxel_audio_outputs.py`, `nuxel-soundd.py`.
- Previous behavior: jack insertion was reported by the kernel but the audio
  server never re-classified the endpoint or applied the codec route.
- Implemented correction: added `parse_jack_state()`, `KIND_ANALOGUE`,
  `classify_sink(headphones_plugged)`, `choose_output` analogue priority,
  `jack_reader`/`on_jack` on `AudioOutputManager`, and a `_jack_changed`
  handler in `nuxel-soundd` that invokes `CodecRoute.apply()`.
- Validation evidence: `/run/nuxel/audio-outputs.json` reports
  `accessory_type=headphones_without_microphone`, `current_id`
  `alsa:beyond-madera:headphone`, `kind=analogue`.

## 4. (Not a defect, a known limitation) Physical Notes feedback not received
- Root cause: three 30-second Notes feedback windows timed out with no owner
  `yes`/`no` typed. The audio path is verified correct at every software
  observable (jack state, codec route, DAPM, PCM RUNNING, default sink/source);
  the physical "yes" remains pending owner interaction and is NOT recorded as
  PASS.
- Status: BLOCKED on owner response, not on engineering.
