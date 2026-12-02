# Observed hardware

Samsung USB C Earphones, USB VID:PID 04e8:a05e, digital USB Audio Class.
The real device enumerated at full speed on xhci-hcd.10.auto and bound to
snd-usb-audio (built in). ALSA card ID Earphones, currently card 3; policy
uses the card ID, never the number. Playback/capture PCM: plughw:Earphones,0.
Pulse endpoints: alsa_output.usb-Earphones-0 and alsa_input.usb-Earphones-0.

Playback supports stereo S16_LE/S24_3LE/S32_LE at 48/96 kHz. Capture supports
stereo S16_LE at 48 kHz. These are enumerated capabilities, not proof of
functional DMA or microphone capture. Analogue accessory mode is not used.

The running kernel enables CONFIG_SND_EXYNOS_USB_AUDIO. Samsung sound/usb/pcm.c
conditionally replaces native endpoint setup/start with ABOX offload IPC.
During MP3 preflight, PCM was RUNNING but hw_ptr remained zero and USB stream
momentary frequency/packet size remained zero. No audible playback is verified.
A kernel candidate disables only this configuration option; deployment is gated
on source provenance, build validation and separate owner authorization.
