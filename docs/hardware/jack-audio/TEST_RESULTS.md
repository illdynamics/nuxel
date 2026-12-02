# Nuxel 3.5 mm Headphone Jack — Test Results

## Automated (offline; pass)
- `tests/hardware/jack-audio/` — 12 passed
  - jack detection classification (5), routing priority (3), codec route (3), ... 
- `tests/hardware/usb-c-audio/` — 21 passed (no regression)

## Physical (owner feedback)
- MP3: 3 attempts, all TIMEOUT (no owner `yes`/`no`).
- WAV / telephony / hotplug / stereo / reboot: NOT RUN.
