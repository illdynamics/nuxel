# HW-USBC-AUDIO-01 architecture (verified)

## Hardware path

```
Samsung USB C Earphones (UAC, 04e8:a05e)
  -> USB-C receptacle (CCIC/role switch -> host)
  -> xhci-hcd.10.auto (DWC3 DUAL_ROLE)
  -> snd-usb-audio (card 3, id Earphones)
  -> ALSA pcm 3-00 (pcmC3D0p capture+playback, duplex)
```

## Audio server

PipeWire 1.4.11 session at `/run/nuxel-wayland` (runtime dir). WirePlumber owns
device enumeration and profiles. Nodes:
- `alsa_output.hw_0_1` (S10+ speaker RDMA1)
- `alsa_input.hw_0_13` (S10+ microphone WDMA1)
- `alsa_output.usb-Earphones-0` (USB-C earphones)
- `alsa_input.usb-Earphones-0`  (USB-C headset microphone)

Configured default sink `alsa_output.hw_0_1`, default source
`alsa_input.usb-Earphones-0`.

## Routing policy

`services/nuxel-sound/nuxel_audio_outputs.py` + `nuxel-soundd` own output
authority. `services/nuxel-sound/nuxel-usb-audio` (event helper) discovers USB
ALSA endpoints via uevents + Pulse subscriptions. Preference: USB-C headset >
other external > internal speaker (media) / earpiece (call). Manual override
persists.

## Telephony

Native IMS/VoLTE (`nuxel-radiod` + Radio1 D-Bus signals), not circuit-switched.
Downlink/uplink traverse PipeWire pulse. `nuxel-incoming-call-watch` (native C)
pauses Amp via MPRIS and plays ringtone on the selected sink.

## Nuxel Amp

Python GTK4 + GStreamer `playbin3`, no fixed sink; MPRIS exposed on per-user
session bus; lockscreen controls (play/pause/answer/end) via
`services/nuxel-bridge/src/lock_controls.py` + `pwa/nuxel-home` JS.

## Boot/deploy

Kernel+initramfs in v1 `ANDROID!` boot.img on UFS `boot` (`/dev/sda14`), flashed
by TWRP `dd`/heimdall. Kernel is raw arm64 `Image` (S-Boot does not decompress).
Corrected kernel repacks the proven ramdisk with a swapped `Image`.
