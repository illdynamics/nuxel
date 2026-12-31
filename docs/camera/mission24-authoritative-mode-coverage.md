# Mission 24 — Authoritative Mode Coverage (disposition matrix)

Source of truth: `camageddon-modes.md` §39 PRE24C matrix (123 rows, SHA-256
`a32f8575…018087c`). Runtime model: `configs/nuxel/camera/capability-model.json`
(schema v2, 71 slots = 61 M22A + 10 M24A special-purpose).

## Per-sensor disposition

| Sensor | Role | Slots | Existing qualified | Existing pending requalification | Implemented pending physical qualification | Exposed (production) | Gated / non-streaming |
|--------|------|-------|--------------------|----------------------------------|--------------------------------------------|----------------------|-----------------------|
| S5K2L4 | rear_main | 18 | 1 (2L4-A05) | 9 | 8 (new: A00 ENUM_ONLY, A12–A17; pre-existing gated A01@60) | 10 | 7 gated + 1 ENUM_ONLY (A00) |
| S5K3P9 | rear_wide | 14 | 1 (3P9-A10 owner-pinned 2304×1728, native 60.04 fps) | 12 | 1 (3P9-A00 gated full-field binned) | 13 | 1 gated |
| S5K3M3 | rear_tele | 10 | 1 (3M3-A05) | 7 | 2 (3M3-A00 gated; A08 armed) | 8 | 2 gated |
| S5K3J1 | front_main | 22 | 1 (3J1-A14 balanced preview default) | 17 | 4 (new intermediates A09/A10/A11; pre-existing gated A12) | 18 | 4 gated |
| S5K4HA | front_aux (Nuxel Bonus Cam) | 7 | 1 (4HA-A00 ~full-res ≈24 fps historical) | 0 | 6 (A01–A05 armed, A06 stream-gated) | 1 | 6 gated |

Totals: 71 modes; dispositions EXISTING_QUALIFIED=5,
EXISTING_PENDING_REQUALIFICATION=45, IMPLEMENTED_PENDING_PHYSICAL_QUALIFICATION=21.
Production-exposed=50; gated (hidden until arming + M24B qualification)=20;
ENUM_ONLY non-streaming special row 2L4-A00.

## Newly implemented modes (batch 1, `c2db1f14`)

Ten §39 special-purpose MODE_ENUM entries in `kernel/s10plus/.../s5k-cis.c`
with exact pllinfo/setfile and PD tails: **2L4-A00** (ENUM_ONLY),
**2L4-A12…A17** (ENUM_ARMED maximum_modes), **3J1-A09, A10, A11** (front-main
auxiliary intermediates, ENUM_ARMED maximum_modes). Containers updated:
S5K2L4→18 modes, S5K3M3→10, S5K3J1→22. Compile evidence: all four camera
driver objects built cleanly with aarch64-linux-gnu-gcc 15.2.0 against Linux
4.14.253 tree @ `f7194c1d15ed`; .ko modpost packaging blocked by macOS host
toolchain (environmental; M24B Linux CI completes it).

## Gate arming

- `rear_main_60` arms 2L4-A01@60 (STREAM_GATED).
- `maximum_modes` arms the remaining gated rows incl. all ten new specials and
  4HA A01–A06. Production surfaces default to both OFF; M24B arms after kernel
  redeploy + physical qualification.

## Known reconciliation items for M24B

- 3M3-A06 PDAF tail mismatch (open M22B item).
- MemFd guard caps 60 fps → 30 fps on affected paths (open M22B item).
- M23 not started: owns S5K4HA optical/FOV qualification; capability model
  exposes an interface (`readout`, `capabilities`, per-mode evidence fields)
  for M23 to populate without redesign.
