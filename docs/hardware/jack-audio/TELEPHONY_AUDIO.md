# Nuxel 3.5 mm Headphone Jack — Telephony Audio

## Required paths
- Downlink: modem -> existing call bridge -> internal codec HPOUT2 -> headphones
- Uplink: internal mic -> codec capture -> bridge -> modem

## Status
- Downlink: software-verified (headphone route active); live 1200 call + DTMF
  `*` NOT yet run (gated on media physical pass).
- Uplink: internal mic source verified (`alsa_input.hw_0_13`); remote-party
  intelligibility not verified.

## Preserved existing work
- Jitter buffer, clock-drift correction, DTMF, call termination unchanged.
- `nuxel-audio-route.sh` call-active deferral preserved; headphone deferral
  added adjacent to it.
