# Mission 24 — Front Auxiliary & Intermediate Modes

## S5K3J1 front-main intermediates (new, batch 1)

`3J1-A09`, `3J1-A10`, `3J1-A11` — §39-backed intermediate modes implemented as
MODE_ENUM entries in s5k-cis.c (exact pllinfo/setfile), ENUM_ARMED(maximum_modes).
They join the existing 22-slot front-main container. Default gates hide them;
M24B arms `maximum_modes` after kernel redeploy and physically qualifies.

## S5K4HA Nuxel Bonus Cam (front_aux, fifth eye)

- **4HA-A00** — historical full-resolution ≈24 fps configuration: preserved,
  production-exposed, PHYSICALLY_VERIFIED_HISTORICAL.
- **4HA-A01…A05** — ENUM_ARMED(maximum_modes): intermediate/4:3/16:9/full-field
  binned/high-speed dispositions per §39; hidden from production until armed.
- **4HA-A06** — STREAM_GATED(maximum_modes).
- No invented 1080p60 or 720p60 exists in the model. setB60 is NOT promoted:
  no exact module-compatibility evidence or authorization exists offline.
- Optical FOV measurements are not claimed offline; M23 owns physical optical
  qualification and can populate per-mode readout/evidence fields without any
  capability-model redesign (interface already present).

## Front mounting/mirroring defaults

front_main and front_aux: preview mirror ON / photo OFF / video OFF (shared
model `mirroring.defaults`); canonical mounting correction is separate and
applied at the provider boundary. Rear roles: OFF/OFF/OFF.
