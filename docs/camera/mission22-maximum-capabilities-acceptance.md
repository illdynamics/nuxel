# Mission 22 maximum capabilities — offline candidate

Status: **MISSION_22A offline stack complete; physical qualification pending (M22B)**.
This branch contains a source-backed, fully enumerated 61-mode native S5K camera
stack across all five physical sensors. Nothing here is installed or physically
qualified except the five preserved historical baselines. No mode may be
advertised as production-qualified before M22B evidence exists.

## Implementation stack (M22A)

- **Sixty-one modes** from exact stock-derived setA register tables: S5K2L4 rear
  main ×12, S5K3P9 rear ultrawide ×14, S5K3M3 rear telephoto ×9, S5K3J1 front
  main ×19, S5K4HA front auxiliary ×7. Five are PHYSICALLY_VERIFIED_HISTORICAL
  operating baselines (preserved additively); 56 are IMPLEMENTED_OFFLINE with
  PENDING_PHYSICAL_QUALIFICATION status. Full timing: `mission22-sensor-mode-timing.md`.
- **Firmware containers** rebuilt from the pinned LineageOS setfile source and
  manifest-hash verified live (`4293e0b9…` 2L4, `496c10f6…` 3P9, `a8185019…` 3M3,
  `882507b7…` 3J1, `07cb8b88…` 4HA). The preserved stock 2L4-A00 table stays
  byte-exact (ADDITIVE conflict flagged, enumeration-only); existing qualified
  payloads remain byte identical.
- **CSIS receiver contracts**: QUAD PD tails for 2L4/3J1 (`0x20ad` CH1 + ISP_DUAL_PIXEL
  CH2/3), DUAL tails for 3M3 (CH1 tail + identity CH2/3), identity for 3P9/4HA.
  `csis_contract_ok()` accepts only source-backed (sensor, lanes, geometry, link)
  tuples; 4HA is 2-lane @ 488.5 MHz.
- **MODE_SELECT** disambiguates same-geometry groups (e.g. 2L4 4032×2268: A01@60
  gated default, A02@30 select=4, A09@24 select=10; 3J1 3968×2232: A02 PD default,
  A13 nonPD select=12, A20@60@936 select=18). Defaults preserve every historical mode.
- **Gating**: `rear_main_60=1` arms the genuine 4032×2268@60.06 rear-main stream;
  `maximum_modes=1` arms maximum-resolution still modes (3P9-A00 4608×3456@30,
  3J1-A12/A00 3648×2736@30, 2L4-A00 enum) and the ENUM_ARMED 4HA A01..A05 rows.
  Default-off keeps production selection on the qualified baselines.
- **Kernel ABI resolved offline**: forced-vermagic build produces exact handset
  release `4.14.253-g73727632c863-dirty SMP preempt mod_unload modversions aarch64`
  for all four modules (root cause and fix in `mission22-kernel-candidate-manifest.md`).
  Symbol CRC harness passes (2 tests). The live running-kernel commit is still
  absent from retained stores; M22B read-only retrieval + CRC comparison is the
  documented recovery path. Module-vs-boot classification: all camera changes are
  loadable-module + firmware-table deliverables; TWRP is not required unless live
  CRCs diverge.
- **Stills**: `camera-rawcap` writes native full-resolution PGM, DNG (byte-for-byte
  canonical TIFF/DNG encoding validated against exiftool) and RAW16+JSON sidecar
  from device capture (MIPI-packed RAW10 unpacked SGRBG10 family), with exposure/
  gain readback via G_CTRL; synthetic mode is explicitly labeled and never passed
  off as physical evidence. Preview→maximum-resolution still transitions are the
  driver's transactional MODE_SELECT path.
- **Hardware controls**: ak7374 FOCUS_ABSOLUTE (0..511, default 120) manual focus on
  2L4/3M3/3J1; V4L2_CID_EXPOSURE / V4L2_CID_ANALOGUE_GAIN manual exposure/gain on all
  five sensors (regs 0x0202/0x0204); PD_TAIL readback controls. AE/AWB, flash/torch,
  HDR, EIS-as-sensor-control, optical/digital zoom are classified BLOCKED or
  PROVEN_UNSUPPORTED with measured reasons in `mission22-hardware-controls.md` and
  the capability matrix — no fake controls.
- **Recording**: Mission 15 qualified software recording baseline preserved
  (pipewiresrc→VP8/Opus webm ≤32 MB, staged MP4 + atomic publish). MFC hardware
  codec is DEFERRED_OUTSIDE_CAMAGEDDON. Codec-limited profiles (e.g. 4K60) stay
  hidden with measured reasons; sensor FPS ≠ processed FPS ≠ encoded FPS, no frame
  duplication.
- **M21 GPU path preserved**: native V4L2 capture, DMA-BUF export where supported,
  EGL import, Panfrost shader ISP, NV12 output, PipeWire DMA-BUF negotiation,
  MemFd fallback, CPU fallback, GPU fence sync, consumer-aware scheduling. No FIMG2D.

## Offline gates (current)

- `tools/s10plus/tests/test-mission22-mode.py`: 9 PASS (container validator ×5,
  audit regression, MODE_SELECT/PD-tail contracts).
- Full offline suite tally: see `mission22a-offline-acceptance.md` (final sweep).
- Kernel build: PASS with exact handset vermagic; config parity PASS; zero
  undefined-symbol/modpost warnings. CRC harness: 2 passed.
- Ordered register equivalence audit: all five globals byte-exact; one preserved
  stock conflict (2L4-A00, ADDITIVE); two documented §55 discrepancies where the
  pinned source governs (3J1-A20 op count, 3J1-A21 NO_ARRAY claim).

## Required physical gate after explicit handover (M22B)

Confirm ownership release, boot ID, known-good module hashes and rollback. Use the
native `camera-subdev-fmt`, `camera-vnode-fmt` and `camera-rawcap` tools plus the
per-mode qualification harness in `mission22b-physical-handover.md`. Qualify
1/8/30/120/300 frames, 60 seconds, 20 start/stop, 10 immediate restarts, 10 app
reopen, recording cycles where supported, lens and 30↔60 transitions, then a
10-minute high-load run. Record DQBUF sequence, timestamps, unique content,
receiver/DMA errors, ownership, PM and idle state. No physical result is claimed here.

## Remaining blockers (honest)

1. **Live kernel ABI**: running-kernel commit `73727632c863` unrecoverable offline;
   M22B read-only retrieval + CRC comparison required before module load. If CRCs
   diverge, one consolidated camera-only boot image is the fallback (owner flash action).
2. **Physical qualification** of all 56 new modes: sustained cadence, allocation,
   Bayer-phase alignment on 3J1 halved crops (flagged for M22B), PDAF tail behavior,
   rear-ultrawide post-boot clock/mux starvation and front-aux post-boot failure
   regressions under live reproduction.
3. **Hardware controls** beyond manual focus/exposure/gain: AE/AWB closed loop,
   flash/torch (S2MPB02 route declared 0x0b rear, no native torch), OIS on 3M3
   (route-only unproven), HDR multi-frame — all gated with measured reasons.
4. **Recording profiles**: software-pipeline qualification of 1080p60/4K30 at the
   new sensor geometries is pending M22B measurement; codec-limited profiles remain
   hidden. Hardware MFC deferred outside CAMAGEDDON by owner ruling (R4).
5. **Application parity**: capability enumeration reaches V4L2/PipeWire/portal/GTK/
   web-PWA/libcamera surfaces via the M22 interface contract; end-to-end app-level
   qualification is an M23/M24 coordination item, not claimed here.

The guarded device-side first-pass harness `tools/s10plus/mission22-qualify-rear-main-60.sh`
requires an explicit handover flag and an armed candidate module; it does not
substitute for the full lifecycle, optical, application or 10-minute gates.

## R5 physical delta (2026-12-28)

The offline handover wording above is historical. The exact R4 candidate
modules were runtime deployed on the live `#18` kernel in R5 after a fresh
rollback snapshot and matching provenance checks. All five preserved RAW
baselines passed 30-frame zero-gap regressions. R5 closed the previously
gapped 60 s RAW runs for 3P9-A13, 4HA-A06 and 3J1-A20 using eight queued
buffers; full cross-layer acceptance remains open. The rear-main A01 600 s
eight-buffer RAW rerun completed with 36,000 frames, 60.04 fps and zero gaps,
drops or receiver/DMA errors. Native RAW16/DNG/JPEG file subgates now exist
for all five sensors; a corrected DNG CFA tag writer passed 50/50 new capture
and baseline return cycles. R5 isolated GPU/DMA-BUF transport passed 60 s runs
on 3P9-A13 and 2L4-A08, with 32/32 unique sample frames for each. Full
optical, displayed preview, controls, recording and application acceptance
remain open.
`mission22b-physical-acceptance.md` §10–11 and
`mission22b-r5-delta-ledger.md` govern current per-mode status. M22 functional
application integration is a current gate; later M23/M24 UX work is separate.

## M22B R6 checkpoint — 2026-12-28

See [R6 delta ledger](mission22b-r6-delta-ledger.md). The MemFd 30 FPS guard is in the production ISP capture loop and remains active. R6 added CPU demosaic timing, compiled the ISP natively, and installed binary SHA-256 `216c862dcedbfb86b9642f051d86099e5b67da03bbc801206ae222c2bca52e75` with the prior binary backed up on the handset. The first two probe setups were rejected by the normal provider lease and the read-only `rear_main_60=N` gate. A guarded CIS-before-CSIS reload then ran a video-only 65-second probe: 3,900 source frames (~60.11 FPS), 1,948 processed (30.0 FPS), 1,947 PipeWire queued and 1,923 encoded (~29.66 FPS). CPU demosaic averaged 21.253 ms/frame before RAW and publication copies; three source gaps were counted. The provider was restored, both high-load gates remain `N`, and idle STREAMOFF was logged. Five post-reload 30-frame baseline regressions passed with zero steady gaps or DMA/receiver errors. No R6 high-FPS, application, or A/V recording qualification is claimed.
