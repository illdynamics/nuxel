# Nuxel 3.5 mm Headphone Jack — Implementation

## Repository changes

### `services/nuxel-sound/nuxel_audio_outputs.py`
- `KIND_ANALOGUE`, `ANALOGUE_ID`, `ANALOGUE_EXTCON_NAME` constants.
- `parse_jack_state(raw)` + `_read_extcon_jack()` to decode `madera-extcon`.
- `classify_sink(sink, headphones_plugged)` and `stable_id_for(...)` reclassify
  the internal sink `speaker` <-> `analogue` on jack state.
- `endpoint_from_sink(...)` accepts jack state; description `3.5 mm headphones`
  (or `3.5 mm headset` for a TRRS accessory).
- `choose_output()` analogue priority between USB and HDMI.
- `AudioOutputManager` gains `jack_reader` and `on_jack`; reads jack state in
  `_reconcile_locked`; fires `on_jack` on accessory transition; publishes
  `jack`, `analogue_jack_connected`, `accessory_type`, etc. in `status()`.
- uevent listener now also wakes on `madera`/`jack`/`headphone`/`headset`.

### `services/nuxel-sound/nuxel-soundd.py`
- Imports `CodecRoute` from `nuxel_analogue_audio`.
- Instantiates `AudioOutputManager(on_route=..., on_jack=self._jack_changed)`.
- `_jack_changed(jack)` applies `CodecRoute.apply(bool(jack["available"]))`,
  guarded so a codec failure never kills the daemon.

### `services/nuxel-sound/nuxel-usb-audio` (USB-C helper, minimal fix)
- `module_index_by_arg()` resolves the numeric module index via
  `pactl list modules short`, allowing stale USB modules to be unloaded.

### `services/nuxel-s10/bin/nuxel-audio-route.sh` (live patch)
- `headphone_active()` predicate + apply-path and health-loop deferrals,
  mirroring the existing `call_active()` pattern.

### Deployment mapping
- `scripts/nuxel-deploy-live.py`: maps `nuxel_analogue_audio.py` to
  `/usr/lib/nuxel/nuxel_analogue_audio.py` (module, not an executable).

## New/updated artifacts
- `services/nuxel-sound/nuxel_analogue_audio.py` (module; from Astra's candidate)
- `tools/hardware/jack-audio/{deploy,rollback}.py`
- `tools/hardware/jack-audio/{verify.sh,collect-diagnostics.sh,notes-feedback.py}`
- `tests/hardware/jack-audio/{test_jack_detection,test_routing,test_codec_route}.py`

## Scripts
- `services/nuxel-sound/nuxel_audio_outputs.py` — policy module
- `services/nuxel-sound/nuxel-soundd.py` — sound daemon
- `services/nuxel-sound/nuxel-usb-audio` — USB helper
- `services/nuxel-s10/bin/nuxel-audio-route.sh` — speaker route authority
