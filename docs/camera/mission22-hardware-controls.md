# Mission 22A — Native hardware controls (rev26, SM-G975F beyond2lte)

Basis: camageddon-modes.md §52–§54 (PRE24C controlling matrix), the pinned
Linux4 source tree (`kernel/s10plus/.build/src`, commit f7194c1d15ed) and the
native driver stack in `drivers/s10-camera-v4l2/`. Every control below exists
in tracked production source; nothing is a stub that reports success without
hardware effect.

Classification legend (Mission 22 §17): SOURCE_SUPPORTED, IMPLEMENTED_OFFLINE,
PHYSICALLY_VERIFIED_HISTORICAL, PENDING_PHYSICAL_QUALIFICATION, BLOCKED,
PROVEN_UNSUPPORTED. MFC/hardware-codec capability is DEFERRED_OUTSIDE_CAMAGEDDON
and appears nowhere in this document.

## 1. Board control routes (rev26 DTS lines 2483–2687)

| Sensor | AF actuator | Flash | OIS | PD declaration |
|---|---|---|---|---|
| S5K2L4 rear main | AK737X I²C ch1 (product 0x12) | rear flash 0x0b / S2MPB02 | MCU product 0x01 @0x51 ch1 + reset | PD_MOD3 ordinary rows; PD_NONE high-speed/SSM |
| S5K3P9 ultrawide | NOTHING (0x64) — fixed focus | flash 0x0b | NOTHING, no MCU | PD_NONE; VC0 RAW10 only |
| S5K3M3 rear tele | AK737X ch3 | flash 0x0b | MCU 0x01 @0x51 ch3 + shared reset; shared MCLK0 | PD_NONE on every board row; VC1 tail is receiver layout |
| S5K3J1 front main | AK737X ch5 | none | NOTHING | PD_MOD3 on PD rows (A00/A08…), PD_NONE on nonPD rows (A12/A14) |
| S5K4HA front aux | NOTHING | NOTHING | NOTHING, no MCU | PD_NONE; two-lane VC0 RAW10 |

Route facts are declarations, not measured actuator behavior.

## 2. Sensor subdev controls — `s5k-cis.c` (lines ~763–851, ~1040–1100)

| Control | ID | Range / step | Default | Units / effect | State |
|---|---|---|---|---|---|
| V4L2_CID_LINK_FREQ | 1 (menu) | index into per-model source-backed menu | active mode's link | DDR lane Hz; RO after probe | IMPLEMENTED_OFFLINE, PHYSICALLY_VERIFIED_HISTORICAL on preserved modes |
| V4L2_CID_PIXEL_RATE | — | fixed per mode | mode pclk | Hz | RO export |
| V4L2_CID_HBLANK | — | fixed per mode | source-derived | lines | RO export |
| V4L2_CID_VBLANK | — | 0 .. 0xffff − height | mode default | blanking lines; writes frame length reg 0x0340 = height + vblank; re-derives exposure max | IMPLEMENTED_OFFLINE |
| V4L2_CID_EXPOSURE | — | model `exposure_min` .. frame_length − `exposure_margin` | s5k_exposure_default() | coarse integration lines, reg 0x0202 | IMPLEMENTED_OFFLINE; historically used on preserved modes |
| V4L2_CID_ANALOGUE_GAIN | — | 0x20 (32) .. 0x200 (512), step 1 | 0x80 (128) | raw vendor gain code, reg 0x0204; unit scale uncalibrated offline | IMPLEMENTED_OFFLINE |
| PD_TAIL_W / PD_TAIL_H | USER_BASE+16/+17 | 0..0xffff | active mode's stock module-cfg tail (0 = identity) | sensor pixels on VC_IN(1); CSIS receiver reads via s10_remote_user_ctrl and programs ISP_RESOL_CH1 | IMPLEMENTED_OFFLINE (Mission 22A receiver contract), PENDING_PHYSICAL_QUALIFICATION for every new row |
| MODE_SELECT | USER_BASE+18 | 0..num_modes, step 1 | 0 | 0 = historical nearest-match first-wins; ≥1 pins exact array slot (geometry must match exactly, else -EINVAL) | IMPLEMENTED_OFFLINE |

Per-model exposure bounds (`exposure_min` / `exposure_margin`, lines):
3P9 7/8, 3M3 7/28, 3J1 2/4, 4HA 4/6, 2L4 16/48.

`s5k_set_ctrl` writes only 0x0202 (exposure), 0x0204 (gain) and 0x0340
(frame length via VBLANK). There is no OIS, EIS, flip, temperature, flash,
test-pattern or PDAF-output application control in that handler — those
controls are absent from the subdev, not faked.

## 3. Autofocus actuator — `ak7374.c` (AK737X)

- Only control: V4L2_CID_FOCUS_ABSOLUTE, range 0..511 (`AK7374_POS_MAX`),
  step 1, default 120 (`AK7374_FIRST_POS`). Manual high/low position writes.
- Routes: 2L4 → I²C ch1, 3M3 → ch3, 3J1 → ch5 (board declaration + native
  probe). 3P9/4HA declare NOTHING (0x64): fixed-focus product, no actuator —
  correctly absent from those subdevs.
- No single-shot AF search, no continuous AF loop, no lens calibration or
  readiness state in the inspected native code.
- Classification: **IMPLEMENTED_MANUAL_ONLY / PHYSICALLY_UNQUALIFIED** (§53).
  Manual positioning is source-backed and wired; optical range, infinity
  focus and per-lens calibration require M22B read-only calibration plus
  supervised physical qualification.

## 4. PDAF

- PD_MOD3/PD_NONE is a mode/VC declaration, not a completed PDAF pipeline (§53).
- 2L4: native `sensor_2l4_cis_set_paf_stat_enable` marks the PD mode set in
  `cis_shared_data.paf_stat_enable` (stock driver lines 878–901); high-speed/
  SSM rows are PD_NONE. Mission 22A exports each row's stock module-cfg tail
  geometry through PD_TAIL_W/H and the CSIS receiver programs CH1 accordingly
  (QUAD for every streaming 2L4 row).
- 3J1: same mode-dependent split with a 12-case `paf_stat_enable` switch
  (stock lines 470–495). A12/A14 are the exact native nonPD tables; A00/A08
  remain distinct PD variants (PRE24B correction). The 3648×684 tail serves
  both A12 and A00 per the forensic face-recognition cfg row.
- 3M3: every board row is PD_NONE; the VC1 128×736 (and per-mode varying)
  tails are a receiver/VC layout, not proof PDAF statistics are decoded. The
  DUAL tail path programs CH1 and identity-maps CH2/CH3.
- 3P9/4HA: PD_NONE, no board PD pipeline; identity VC1.
- Classification: **IMPLEMENTED_MANUAL_ONLY (tail geometry + receiver contract) /
  PHYSICALLY_UNQUALIFIED**. No PDAF-to-actuator feedback loop exists in the
  inspected source; none is claimed.

## 5. OIS

- rev26 declares `ois product_name=0x64` (NOTHING) for all five sensors, plus
  an MCU (`product_name=0x01`, addr 0x51) on 2L4 ch1 and 3M3 ch3 with
  `gpio_ois_reset = <&gpg0 0x06 0x01>`.
- Native presence: the 3M3 OIS reset node (`/fimc-is_sensor_3m3@5A`) and
  sequence at `s5k-cis.c` lines 650–725 — 8 ms after sensor reset, deassert
  OIS reset, 20 ms wait. The 3M3 supply list carries the OIS rails
  (VDDAF_2.8V_SUB, VDD_VM_2.8V_OIS, VDDD_1.8V_OIS). This is **release-only**:
  no OIS firmware, gyro calibration, closed-loop actuator or V4L2 control was
  found in the inspected native files.
- Classification: route/reset IMPLEMENTED_OFFLINE; OIS function
  PENDING_PHYSICAL_QUALIFICATION (unproven). No OIS control is exposed.

## 6. EIS

No sensor register table or CIS callback implements electronic stabilization
in the inspected source (§54). EIS would require motion samples, synchronized
timestamps, crop/overscan and an ISP/GPU consumer; the native s5k handler has
none. Classification: **PROVEN_UNSUPPORTED as a sensor hardware control** —
absent from the subdev, no fake stabilisation toggle. Any computational
stabilisation belongs to the M24/M21 GPU pipeline domain, not to this driver.

## 7. HDR

- No inspected native CIS callback uses `hdr_ctrl_by_again` as an active path;
  all five sensor drivers set it false. No sensor HDR/staggered-exposure
  selector was found (§54).
- The only HDR-adjacent board declarations are the 2L4 A18/A19 EX_DRAMTEST
  factory sections (not ordinary HDR — FACTORY_SECTION_FILE_ONLY in the
  register audit) and the SSM/mode2 high-speed rows (SPECIAL_PURPOSE, gated
  outside ordinary containers).
- Stock `libMultiFrameProcessing20*`/`libLocalTM*` identify candidate
  proprietary processing, not a per-camera HDR mode map.
- Classification: **BLOCKED** for an exact per-camera enable path; no automatic
  enable is safe. Native/staggered/multiframe-AEB HDR remain distinct,
  source-unimplemented or proprietary-unproved mechanisms.

## 8. Flash / torch

Rear flash route (product 0x0b, S2MPB02) is declared on 2L4/3P9/3M3; 3J1 and
4HA have no flash. The native s5k handler exposes no flash/torch control and
the inspected source carries no torch register path for these sensors.
Classification: route SOURCE_SUPPORTED (board declaration only); sensor-side
torch **PROVEN_UNSUPPORTED in the inspected native path** — no fake torch
control is exposed. Flash synchronization for stills therefore cannot be
hardware-qualified offline; M22B may qualify it only against a source-backed
register path if one is recovered from retained vendor artifacts.

## 9. Zoom, calibration, auxiliary

- Optical zoom: the AK737X absolute-position actuator (ch1/ch3/ch5) is the only
  optical element; no native zoom-range control exists. Digital zoom is a
  computational feature owned by M24/ISP — not a sensor control here.
- Factory calibration: Mission 12 calibration infrastructure is preserved and
  consumed read-only; nothing overwrites EEPROM, factory calibration or secure
  storage (no write path to those regions exists in the driver).
- Burst capture: the .s5k containers carry burst blobs referenced from the
  global table only (2L4: 2 bursts, 3P9/3M3/3J1: 1 each, 4HA: 0); continuous
  vs limited-duration burst distinction is recorded in the capability matrix.

## 10. M22B physical control qualification harness

Prepared procedures (no handset action in M22A):

1. AF: write FOCUS_ABSOLUTE sweep 120→511→120 on each AK737X route; verify
   I²C traffic and readback; capture frames at min/mid/max to measure focus
   travel; record infinity-focus position per lens.
2. Exposure/gain: step EXPOSURE from `exposure_min` to frame_length−margin and
   GAIN 0x20→0x200 on each preserved mode plus one new row per sensor; verify
   luminance response monotonicity and no underflow at VBLANK extremes.
3. PDAF tails: for every PD row, read PD_TAIL_W/H, confirm CSIS CH1 resolution
   write matches, capture a PD frame and verify tail pixels are non-garbage
   (per-sensor QUAD/DUAL/identity paths).
4. MODE_SELECT: pin each same-geometry twin (2L4 4032×3024 A00/A08, 4032×2268
   A01@60/A02/A09, 3024×3024 A04/A11, 4032×1908 A03/A10; 3P9 4608×3456
   A00/A05; 3J1 3648×2736 A12/A00, 3968×2232 A02/A13/A20@60, 1824×1368
   A14/A08) and verify the negotiated slot matches the pin.
5. OIS: 3M3 reset-sequence timing on the scope (8 ms deassert after sensor
   reset, 20 ms wait); MCU @0x51 ch3 presence probe; function qualification
   only if a source-backed actuator path is recovered.
6. Readback audit: every RO control (LINK_FREQ, PIXEL_RATE, HBLANK, PD_TAIL_*)
   must equal the model/source value after probe and after each mode switch.

## R5 physical delta

The corrected still helper read `V4L2_CID_EXPOSURE` and
`V4L2_CID_ANALOGUE_GAIN` on the sensor subdevice after device captures:
3J1-A12 reported exposure 1377/gain 128; 2L4-A08 reported exposure
6069/gain 128. Those initial captures established readback; the physical
response tests are below. Focus, PDAF effects, OIS, EIS, AE/AWB response,
HDR, calibration consumption, zoom and lens correction remain unqualified.
Flash/torch still require
specific owner consent. See physical acceptance §11 and the R5 delta ledger.

Subsequent R5 physical RAW comparisons changed the controls on each live
sensor subdevice after S_FMT, captured one full-resolution frame after four
ramp frames, and restored the original values. The same spatial stride-101
RAW16 sample gives the 95th-percentile 10-bit code below. Exposure low is
200 lines; default exposure varies by mode. Gain low/default is 128 and high
is 512. The tested room scene was dim, so these show a measurable response,
not an optical calibration or full dynamic-range characterization.

| Sensor / native mode | Exposure 200 → default, gain 128 | Gain 128 → 512, default exposure |
| --- | ---: | ---: |
| 2L4-A08 | p95 68 → 77 at 200 → 4000 lines (targeted comparison) | p95 77 → 116 at 4000 lines |
| 3P9-A00 | p95 66 → 73 at 200 → 1759 lines | p95 73 → 94 |
| 3M3-A00 | p95 67 → 73 at 200 → 1633 lines | p95 73 → 94 |
| 3J1-A12 | p95 67 → 72 at 200 → 1377 lines | p95 72 → 99 |
| 4HA-A00 | p95 67 → 71 at 200 → 912 lines | p95 71 → 88 |

All set/readback ioctls succeeded and the original gain/exposure readbacks
were restored. The 11 control-comparison RAW16 files and sidecars were copied
to `/Users/wicked/x/m22b-r5-private-evidence/` outside Git, SHA-256 verified
against the handset, and then removed from the handset to recover space. The
five native still pairs and JPEGs remain on both hosts. Only exposure and gain have this R5 physical effect
evidence; other hardware controls retain their open dispositions.
