# Audio tooling

Recovered audio diagnostics and source for USB-C, Bluetooth, 3.5 mm, earpiece,
speaker, microphones, ALSA, PipeWire, WirePlumber, and call routing.

## Tools

- `nuxel-audio-diag.sh` — read-oriented audio diagnostics; live commands require explicit device/context review.
- `nuxel-cs35.py` — CS35L40/41 I2C codec register helper; `/dev/i2c-11`, root, and explicit target required. Writes are contained to explicit arguments but are hardware mutations; do not run during rescue.
- Existing audio routing/session source is preserved from R1 and architecture modules.

## Verification

Syntax and static review only. No ALSA/PipeWire/WirePlumber configuration change, service restart, or hardware audio transaction was executed.
