# Nuxel 3.5 mm Headphone Jack — Baseline

Mission: HW-JACK-AUDIO-02 (continuing from Astra's partial work).
Target: Samsung Galaxy S10+ / beyond2lte / SM-G975F.

## Repository
- Branch: `feature/usb-c-audio`
- Revision: `ccccd2a3cab1c7270c3040efbf99fe398a55200c`
- Nuxel version: `0.9.7-beta` (VERSION file)
- Kernel: Linux 4.14.253 `aarch64` (WIN-CLIENT hostname is misleading; target is S10+)

## Actual audio hardware (measured, not assumed)
- ALSA sound card 0 id: `beyondmadera` / `beyond-madera`
- Codec: Cirrus Logic CS47L93 (Madera family)
- Platform: Samsung ABOX (Calliope core) + two CS35L41 speaker amplifiers
- Machine driver: `beyond-madera`
- Sound cards: `beyondmadera`, `aboxvdma`, `aboxdump`

## Jack detection mechanism (measured)
- `madera-extcon` extcon node (`/sys/class/extcon/extcon1`)
- State lines: `MECHANICAL=1`, `MICROPHONE=0`, `HEADPHONE=1`
- Input device: `Name="Headset" Phys=madera/extcon` (event8)
- Accessory classification is capability-aware: `HEADPHONE=1 MICROPHONE=0` =>
  `headphones_without_microphone` (no external mic, internal mic retained).

## Audio server
- PipeWire + WirePlumber (PulseAudio-compatible API)
- Persistent `pw-cat` silence cue stream owned by `nuxel-soundd`
- Internal codec sink: `alsa_output.hw_0_1` (RDMA1, 48 kHz)
- Internal microphone source: `alsa_input.hw_0_13` (WDMA1, 48 kHz)

## Analogue headphone routing (measured, verified)
- `RDMA1/SIFS1 -> UAIF0/AIF1 -> HPOUT2L/R` (headphone)
- `RDMA1/SIFS1 -> UAIF1 -> CS35L41` (internal speaker)
- Headphone route (media):
  - `HPOUT2 Digital Switch` on
  - `HPOUT2L Input 1 = AIF1RX1`, `HPOUT2R Input 1 = AIF1RX2`
  - `ABOX UAIF0 SPK = SIFS1`
  - `ABOX UAIF1 SPK = RESERVED` (speaker UAIF1 disabled)
  - `ABOX SPKAMP_EN = Off`
- Verified DAPM after headphone route: `HEADPHONE: On`, `SPEAKER: Off`, `RECEIVER: Off`

## Existing route authority
- `nuxel-audio-route.sh` (`/usr/lib/nuxel/`) owns the speaker route
  (RDMA1 -> SPUS -> SIFS1 -> UAIF1 -> CS35L41) and has a long-lived health loop
  that re-applies the speaker route on "drift".
- This mission EXTENDS that authority with a `headphone_active()` deferral, so
  the health loop does not re-enable the loudspeaker over headphones.
