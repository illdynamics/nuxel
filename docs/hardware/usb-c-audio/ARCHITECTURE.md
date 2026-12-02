# Observed architecture

Samsung DWC3 dual-role controller -> xhci-hcd.10.auto -> USB Audio Class
04e8:a05e -> built-in snd-usb-audio -> ALSA Earphones PCM 0 -> existing
USB helper -> PipeWire sink/source -> soundd output policy -> GStreamer Amp.

Playback supports stereo S16_LE/S24_3LE/S32_LE at 48/96 kHz. Capture supports
stereo S16_LE at 48 kHz; ALSA plug converts the existing mono server source.
Stable PCM name: plughw:Earphones,0 (current card 3, not a production constant).

The full Radio1 API is on the compositor session bus. System-bus Radio1
introspection currently exposes only data methods. Installed incoming watcher
listens on the system bus, hardcodes internal ringtone playback. Telephony
source in owner work/fix-20261201 is newer than tracked audio_call.c and
contains the async Pulse implementation and buffering fixes. Live provenance
must be resolved before changing native call code. Do not replace it with
the older tracked version.
