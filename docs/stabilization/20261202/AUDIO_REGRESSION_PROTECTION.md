# Protected audio baseline

No audio code, gain, codec, mixer, detection, route, server or microphone configuration was changed. Private on-device checkpoint contains amixer -c 0 contents and production configuration. Host baseline records PipeWire/WirePlumber topology, ALSA playback/capture inventory and Pulse defaults.

Measured defaults: playback alsa_output.hw_0_1, capture alsa_input.hw_0_13. A speaker-named PipeWire node alone does not establish physical speaker versus jack routing; codec routing and listening must be verified together.

Existing headphone regression suite passed as part of 54 host unit tests. This is not listening evidence. Requested track/headphone quality, internal-speaker exclusion, volume, jack detection, microphone, locked/background/screen-off and post-reboot listening: NOT_RUN. No fresh owner confirmation; no historical yes reused.

## Continuation evidence, 2026-12-02 evening

No audio code/configuration, gain, routing, codec or detection changed. Twelve jack unit tests and ten lock-control unit tests pass on host. Live audio provider reports no analogue headphones connected, manual speaker route; owner was asked to connect headphones. Physical listening, microphone-free headset behavior, locked and screen-off playback remain BLOCKED. Unit tests are not physical evidence.
