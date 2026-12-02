# Nuxel 3.5 mm Headphone Jack — Routing Policy

## Output priority (automatic)
1. USB-C headset (USB)
2. Analogue headphones/headset (3.5 mm)
3. HDMI / USB-C display
4. Bluetooth
5. Internal speaker (fallback)

Manual mode always respects the explicit stable-id override while available.

## Input selection (independent of output)
- Headphones without mic: internal microphone (`alsa_input.hw_0_13`).
- Headset with verified mic: headset microphone (only when hardware confirms).
- Unknown mic capability: keep the working internal microphone.

## Transitions
- Insert: debounce via reconcile; classify; apply HPOUT codec route; migrate
  active streams to the analogue endpoint; keep internal mic.
- Remove: invalidate analogue endpoint; restore speaker; keep internal mic;
  pause media by default.
- Mid-call: switch downlink to headphones (insert) or restore earpiece (remove);
  never expose private call audio to the loudspeaker.
