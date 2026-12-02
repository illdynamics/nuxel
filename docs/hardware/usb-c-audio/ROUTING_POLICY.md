# Routing policy

Automatic output: USB first, then existing HDMI/external fallback and internal
speaker. Explicit existing manual output selection wins while available. Multiple
USB devices are chosen deterministically, retaining the current USB output when
possible. Stable ALSA card identity is used, not card index. Initial USB volume is
capped at 20%; normal volume adjustment remains available.

Input: valid explicitly selected source, otherwise USB microphone, existing valid
source, then internal source. Playback-only devices never invent a capture PCM.
On removal the helper pauses Amp, removes stale modules and reconciles defaults.
Kernel uevents and Pulse subscriptions trigger reconciliation; no audio service
restart is needed for routine events. A 30-second fallback catches lost events.

Unplug privacy timing is not physically verified: the audio server may migrate a
stream before the helper receives removal. Do not mark safe fallback PASS yet.
Explicit Bluetooth output handling remains in the existing soundd policy. Capture
migration and simultaneous external-device overrides require regression testing.
Call earpiece/internal-mic restoration is not implemented by changing defaults alone.
