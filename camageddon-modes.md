# CAMAGEDDON — Unified Nuxel Camera Engineering Master

**Consolidated:** 2026-12-26 | **Target:** Samsung Galaxy S10+ SM-G975F / beyond2lte / Exynos 9820 / rev26 | **Kernel lineage:** Linux 4.14.253, `f7194c1d15eded1c2a1a4dc63825b26103435cc0`  
**Scope:** all five camera sensors, native Linux implementation, stock-source forensics, modes, controls, optical calibration, stabilization, HDR/WDR, capture and downstream video architecture. No Android userspace dependency.

## 0. Read this first — controlling implementation decisions

This is the single consolidated research reference assembled from all supplied documents. It is an editorial integration, not a fresh source audit or a handset test. The complete historical master, latest R3 closure and both additional R2 summaries are retained in this file. Older statements are evidence/history, not independent authorization to enable a mode. Session-specific citation markers and historical attachment links were preserved in the source material; they may not resolve in a standalone checkout. All supplied technical report text is embedded here, so no additional input attachment is required to read it.



### Latest update — final external source investigation (17)

**2026-12-26 update:** [Final OSRC TRIDENT investigation](#osrc-final-investigation) added in full; the prior consolidated master remains intact. This is corroborating external research, not a new local code audit or live test. R3 remains the controlling detailed autofocus/PDAF reference; report (17) addresses OSRC, OIS/EIS and HDR/WDR rather than providing a new autofocus protocol or algorithm. No mode or hardware qualification gate has been promoted.

| Feature | What is now established | Remaining dependency / decision |
|---|---|---|
| AF mechanics | Existing AK737X routes for 2L4, 3M3 and 3J1; manual VCM position is the known native primitive. 3P9 and 4HA are board-declared fixed focus. | Implement/calibrate contrast-based single/continuous AF over the safe actuator path; demonstrate convergence/tracking. Report (17) adds no AF-specific closure. |
| PDAF | R3's mode-specific 2L4/3J1 PD_MOD3 plumbing and PAF-stat gates; 3M3 board PD_NONE remains controlling. | Decode statistics/phase geometry/defocus/confidence, calibrate and prove a usable feedback loop. Not solved; contrast AF need not wait for PDAF. |
| OIS | Rev26 MCU route at 0x51 (main ch1, tele ch3), product enum 0x01; generic enum 0x64 denotes OIS_NAME_NOTHING. Tele reset relationship approximately 8 ms before OIS reset release and 20 ms after. Related SM-G973F manual identifies STM32G071E8Y6, and S10/S10e teardown identifies STM32G071EBY6; both are related-device leads only. | Exact target part, physical topology, commands, firmware/loader and gyro/calibration protocol are unresolved. Keep OIS inactive; trace exact target stock behavior and statically analyze blobs. No generic STM32 registers/commands may be treated as target OIS protocol. |
| Software EIS | Native IIO/V4L2 timestamp-domain mapping, per-mode rolling-shutter compensation and negotiated DMA-BUF GPU warp architecture established. | Implement and measure gyro-camera calibration, timing, fences/copies, crop, latency and thermal stability. EIS-only first; OIS telemetry not required. |
| Software HDR | Sequential controlled RAW bracket/alignment/radiance fusion is independently implementable on all five eyes once exposure/capture primitives are qualified. | Implement and measure actual dynamic-range gain, motion rejection, per-sensor black/saturation levels, noise, timing and thermals. No HDR certification from tone mapping alone. |
| Sensor-native WDR | 3J1 active mode-gated 0x021E enable, 0x0202 short, 0x0226 long writes corroborated. 2L4 WDR predicate/register reads, 3M3 long/short computations, 3P9 commented candidate long write, 4HA active ordinary exposure only. | 3J1 second-exposure CSI/CSIS/ISP/DMA transport and physical HDR output not proved; 2L4/3M3 write tails and transport incomplete. 3P9/4HA unsupported by inspected active code. Keep unqualified WDR disabled. |
| OSRC | Pinned public object and SHA-512 corroborated; additional exact immutable source URLs and PHN package metadata recorded. | Neither exact DTK9 nor FUL1 OSRC archive/hash/delta recovered. Firmware package hashes are not OSRC source hashes; regional publication dates may differ. |

**Decision for preferred ordinary camera modes:** these unresolved advanced-feature gaps do not, by themselves, prevent implementation and qualification of ordinary source-authorized still/preview/video capture. They do prevent claiming full feature parity for native OIS, PDAF-assisted AF or hardware WDR/HDR. Contrast AF, EIS and sequential HDR are separate implementation workstreams; prioritize AF and stable capture before HDR research. For any requested profile depending on stabilization or true simultaneous dual-exposure HDR, retain explicit feature gates until the necessary path passes validation. Section 39 mode authority, §55 equivalence and §§56–57 deployment and certification remain controlling; R3's MFC workstream remains separate from the camera-only scope of report (17).

### Navigation / recommended reading order

| What you need | Where to read |
|---|---|
| Current engineering decisions and priority order | This opening section |
| All five sensors, per-mode geometry, PLL timing, CSI lanes, crop and setfile source references | [Local master, Parts I–V](#local-master); §§1–7 |
| Native controls, calibration, software profiles and hardware constraints | §§8–15, 19–29, 37–38, 44–54 |
| Complete 123-ID mode authorization | §39 (controlling); §30 is historical timing/source detail |
| Ordered register equivalence, exact hashes and deployment ABI | §§55–56 |
| Qualification, recovery, certification and implementation gates | §§42, 56–57 |
| R2 reconciliation | §§58–60 |
| Latest targeted research: AF/PDAF, OIS, HDR/WDR, EIS, MFC, fifth eye, all remaining gaps and agent tasks | [R3 closure](#r3-closure) |
| Final OSRC source investigation (report 17): stronger OIS leads and HDR/WDR corroboration | [Final OSRC TRIDENT](#osrc-final-investigation) |
| Full historical external research, competing hypotheses and source citations | [R2 evidence archive](#r2-archive) |
| Two additional R2 summaries, including device firmware dates and related-device MCU lead | [Supplementary reports](#supplementary-reports) |
| Input-by-input coverage and SHA-256 manifest | [Consolidation audit](#consolidation-audit) |

### Evidence precedence

1. **Mode authorization:** §39 overrides §30; §55 refines the exact ordered-register result; §56 defines the build/ABI and packaging contract. Nothing here changes these gates.
2. **Latest research:** R3 and §59 refine earlier OIS/HDR/provenance findings. A newer corroborating report does not override exact board-specific evidence without an equivalent source basis.
3. **Hardware truth:** source authorization, table equivalence and successful offline builds are distinct from deployed functionality, measured sensor capture, processed video and sustained recording. Every new path needs its own physical acceptance evidence.
4. **Scope:** §§56–57 defer hardware MFC from camera-only certification. R3 covers MFC as a separate video-pipeline workstream; it does not silently redefine the earlier camera-only gate or require codec work to pass it.
5. The research reflects its documented snapshots, not the current state of any running CLI agent, feature branch or handset. Re-check the actual running kernel/commit and artifacts before deployment.

### Five-eye operating boundary (source evidence, not physical certification)

| Sensor / role | Board set | Focus | Phase detection | OIS | Sensor-native WDR/HDR |
|---|---|---|---|---|---|
| S5K2L4 rear main | A | AK737X manual position; closed loop pending | PD_MOD3 on eligible ordinary modes; special modes differ | MCU route 0x51 ch1 | WDR-aware; active programming tail/transport incomplete |
| S5K3P9 rear ultrawide | A | Fixed | PD_NONE | None declared | No active long-exposure write in inspected path |
| S5K3M3 rear tele | A | AK737X manual position; closed loop pending | PD_NONE; tail layout is not decoded PDAF proof | MCU route 0x51 ch3 | Long/short calculations known; complete write tail unresolved |
| S5K3J1 front main | A | AK737X manual position; closed loop pending | Mode-specific PD/non-PD variants | None declared | Active 0x021E WDR, 0x0202 short, 0x0226 long; output transport unproved |
| S5K4HA front auxiliary | A | Fixed | PD_NONE; two-lane VC0 RAW10 | None declared | Active fine/short path only; sequential bracket candidate |

### Reconciled decisions and remaining blockers

| Domain | Controlling disposition |
|---|---|
| Complete inventory | 73 setA entries + 50 setB variants = 123 IDs; 71 operational setA configurations after excluding two 2L4 DRAM sections, 70 with board matches. Do not equate any inventory count with tested modes. |
| Register audit | Four exact effective globals and eight exact ordered mode tables. Of 70 board-matched rows, 55 lack exact loaded-container matches, seven 4HA rows lack a container; see §55 for excluded/uncomparable IDs and arithmetic. These gaps are not a geometry-only count. |
| Focus priorities | Establish safe repeatable AK737X manual movement on main/tele/front main, then native contrast AF; decode per-mode PDAF and add calibrated assistance. Do not claim autofocus from a position slider or PD_MOD3 alone. |
| Fifth eye | A00 nominal 30 conflicts with ≈24 FPS PLL arithmetic; measure cadence. Keep setB B05 1632×1224@60 hidden pending validated read-only module identity and compatibility. A06 is special purpose. |
| Provenance | Exact official DTK9/FUL1 OSRC archive IDs, hashes and source delta remain unavailable. R3 adds independent postmarketOS packaging and SHA-512 for the pinned Linux4 object, not proof of exact Samsung release equivalence. |
| OIS | Main/tele routes and reset resources established; product enum 0x01 is not MCU silicon ID. Related S10 STM32G071E8Y6 is a lead only. MCU protocol, firmware and physical topology remain unresolved; hold inactive and never guess commands. |
| HDR | Highest-value native follow-up is 3J1 second-exposure VC/ISP/DMA transport. 2L4/3M3 programming gaps remain. Sequential RAW bracket/fusion is independently implementable; do not label SDR tone mapping captured HDR. |
| EIS | Native IIO + V4L2 timing + per-camera calibration + GPU warp over negotiated DMA-BUF. Inspect actual timestamp clock and SOE/EOF flags; do not assume CLOCK_BOOTTIME or zero-copy compatibility. Qualify EIS-only before hybrid OIS. |
| Recording | MFC V4L2 mem2mem architecture, distinct stock firmware images and 2160p30 stock profile evidence are documented. 4K60 sensor acquisition is not sustained encoding proof. Verify firmware/kernel binding, formats, bandwidth, CMA, QoS and thermal limits in a separate video workstream. |
| Deployment | Historical M22 artifact vermagic differs from recorded handset vermagic. Use actual live ABI and source/artifact hashes; no forced module loading. Exact flash count remains unknown. Preserve baseline paths and rollback. |
| Certification | Q++ and physical camera certification remain NOT_CERTIFIED. Research completion with limitations is not functional acceptance. |

### Implementation sequence

- **Offline first:** preserve §39 mode IDs, source-pinned tables and §55 ordered equivalence; close missing native table/container paths; reconcile WDR write tails, PDAF decoding and bounded OIS/HAL analysis without hardware mutation.
- **Capture foundation:** match actual ABI, CSIS/VC, power/reset, DMA/CMA and module/firmware assets. Promote ordinary board-authorized modes individually against cadence, image integrity and regression gates.
- **Autofocus and calibration:** read-only EEPROM checks, safe actuator sweep, contrast AF first, then decoded PDAF with convergence and tracking qualification.
- **Pipeline features:** independently qualify gyro timestamp mapping, GPU EIS and sequential HDR. Keep native WDR disabled until transport is proved.
- **Recording:** separate profile from sensor acquisition; validate 1080p30, then higher rates and 4K30 before experimental 4K60. MFC is a separate workstream.
- **Fifth eye and OIS:** no setB exposure or undocumented MCU commands. Close identity/protocol/calibration gates before isolated experiments.
- **Application exposure:** advertise only qualified combinations; verify stream cycling, suspend/resume, thermal stability, memory pressure, format/color/orientation and rollback. See §§56–57 and R3 task register for detailed acceptance.

---

<a id="local-master"></a>

# Local mode reference and PRE24 investigation (complete historical master)

The original source text follows. Existing numbering is intentionally retained for agent prompts and cross-references; latest decisions above and R3 apply wherever the old narrative disagrees.

# NUXEL CAMAGEDDON — DEFINITIVE CAMERA MODE REFERENCE

Prepared by CSI WoNQ Division. Operation SHERLONQ WOLMES PRE-24. Lead investigator: Solarflare.

Offline source investigation, 2026-12-26. No physical qualification is inferred from this report.

## Executive Summary

Five physical sensors investigated. The compiled setA pointer inventories contain **73 mode entries** (2L4 20, 3P9 14, 3M3 10, 3J1 22, 4HA 7); **70** have matching board module width, height and nominal FPS. The setB inventories add **50 variant entries**, which are separately counted and are not confirmed for this rev26 board. The five established Nuxel baseline resolutions are historical implementation references. The 2L4 final two slots are DRAM test sections rather than independent continuous modes; the count of operational setA configurations is 71, of which 70 have matching module declarations and undisputed mode identity. Most consequential discovery: setB S5K4HA includes 1632×1224 at 60 FPS, while this board selects setA, whose seven slots contain no intermediate 60 FPS mode. SetA instead includes 2744×2056 at 30 FPS and 3104×1746 at 30 FPS. Do not deploy setB on this module without identifying its exact revision and compatibility.

Counts are table entries, including distinct special-purpose timings. They are not a count of physically qualified modes. The M22 native arrays list 16 of the 71 operational setA configurations by exact resolution/FPS, leaving 55 source-listed configurations absent from those arrays. Ten of the 16 M22 entries are marked stream-enabled; the 2L4 full-resolution entry is enumeration-only and five 4HA intermediate entries have streaming disabled. Eight board setA entries at intermediate resolutions specify nominal 60 FPS (four 2L4 special SSM paths, three 3P9 binned/cropped paths, one 3M3 1920×1080); 4HA setB contributes one variant-only intermediate 60 FPS lead. The Samsung app exposure and exact MFC encoding ceiling remain unestablished.

## 1. Device and Source Provenance

Target: SM-G975F beyond2lte Exynos 9820, rev26 merged DTS `kernel/s10plus/dts/merged/beyond2lte_eur_open_26-camera-merged.dts`. Kernel reference is downstream Linux 4.14.253, upstream commit `f7194c1d15eded1c2a1a4dc63825b26103435cc0` per `kernel/s10plus/README-toolchain.md:24-31`. The `.build/src` working tree may contain Nuxel patches; citations identify files in this pinned checkout, not an untouched Samsung archive. Four copied setA headers in `pwn/camera-tables-src` provide an independent local copy for comparison.

`packs` holds stock SM-G975F firmware G975FXXS9DTK9 (Android 10, 2020) and G975FXXSEFUL1 (Android 11, 2021), including AP tar.md5 and compressed vendor images. These are binary corroboration/provenance, not the source of the mode tables. The `packs` tree did not expose a Samsung OSRC kernel archive. Its unrelated fingerprint and audio material is excluded. No large archive was extracted (13 GiB free before investigation). The matching board DTS references five module nodes at lines 2483-2651 and setfile selections at 3364-3576; 4HA explicitly selects setA. The two AP tar.md5 member indexes were streamed and contain boot.img.lz4, dtbo.img.lz4 and vendor.img.lz4; no camera source member was visible. Stock binary setfile names in `firmware/s10plus/blobs/device-vendor-firmware` do not independently prove their internal mode content.

## 2. Five-Eye Master Capability Matrix

| Role | Sensor | Board setA entries | Variant setB entries | Highest setA resolution | Highest setA nominal FPS | Highest setA 60 FPS | Baseline Nuxel mode |
|---|---|---:|---:|---|---:|---|---|
| rear_main | S5K2L4 | 20 | 20 | 4032×3024 | 240 | 4032×2268 | 2016×1512 @30 |
| rear_wide | S5K3P9 | 14 | 9 | 4608×3456 | 112 | 2304×1728 | 2304×1728 @60 |
| rear_tele | S5K3M3 | 10 | 9 | 4032×3024 | 120 | 1920×1080 | 2016×1512 @30 |
| front_main | S5K3J1 | 22 | 5 | 3648×2736 | 240 | 3648×2736 | 1824×1368 @30 |
| front_aux | S5K4HA | 7 | 7 | 3104×2326 | 120 | none | 3104×2326 @24 |

The table reports sensor setA nominal values, not end-to-end video rates. See detailed tables for setB.

## 3. Rear Main — S5K2L4

Mode IDs use sensor, setfile variant, and pointer-array index. A board confirmation requires matching `config_module_2l4` geometry and nominal FPS. SetB is sensor-source evidence only. RAW10 for A is the module VC0 declaration; B requires variant confirmation. Binning column shows the raw 0x0900 register only when found, without claiming an unsupported interpretation.

| Mode ID | Native Resolution | MP | Nominal FPS | Calculated FPS | Aspect Ratio | Binning/Crop | Continuous/Burst | RAW Format | MIPI Configuration | Nuxel Status | Evidence Classification | Source Reference |
|---|---:|---:|---:|---:|---:|---|---|---|---|---|---|---|
| 2L4-A00 | 4032×3024 | 12.19 | 30 | 30.01 | 4:3 | 0x0900=0x111 | continuous candidate | RAW10 (module for A); B UNKNOWN | 4 lanes × 2054 Mb/s; CSI_MODE_VC_ONLY; PD_MOD3 | M22 format-enumerated only | BOARD_CONFIRMED | `fimc-is-cis-2l4-setA.h:2509` `sensor_2l4_pllinfo_A_4032x3024_30fps:11754` |
| 2L4-A18 | 4032×3024 | 12.19 | 30 | 30.55 | 4:3 | 0x0900=0x111 | special/qualification needed | RAW10 (module for A); B UNKNOWN | 4 lanes × 2054 Mb/s; CSI_MODE_VC_ONLY; PD_NONE | Source candidate | CANDIDATE_REQUIRES_INVESTIGATION; DRAM test section/PLL name mismatch | `fimc-is-cis-2l4-setA.h:9197` `sensor_2l4_pllinfo_A_4032x3024_30fps_mode2_aeb_factory:11899` |
| 2L4-A19 | 4032×3024 | 12.19 | 30 | 30.55 | 4:3 | UNKNOWN | special/qualification needed | RAW10 (module for A); B UNKNOWN | UNKNOWN for this board | Source candidate | CANDIDATE_REQUIRES_INVESTIGATION; DRAM test section/PLL name mismatch | `fimc-is-cis-2l4-setA.h:9352` `sensor_2l4_pllinfo_A_4032x3024_30fps_mode2_aeb_factory_stage2:11907` |
| 2L4-A08 | 4032×3024 | 12.19 | 24 | 24.01 | 4:3 | 0x0900=0x111 | continuous candidate | RAW10 (module for A); B UNKNOWN | 4 lanes × 2054 Mb/s; CSI_MODE_VC_ONLY; PD_MOD3 | Source candidate | BOARD_CONFIRMED | `fimc-is-cis-2l4-setA.h:4577` `sensor_2l4_pllinfo_A_4032x3024_24fps:11818` |
| 2L4-A01 | 4032×2268 | 9.14 | 60 | 60.06 | 16:9 | 0x0900=0x111 | continuous candidate | RAW10 (module for A); B UNKNOWN | 4 lanes × 2177 Mb/s; CSI_MODE_VC_ONLY; PD_MOD3 | M22 stream-defined; physical qualification not established here | BOARD_CONFIRMED | `fimc-is-cis-2l4-setA.h:2806` `sensor_2l4_pllinfo_A_4032x2268_60fps:11762` |
| 2L4-A02 | 4032×2268 | 9.14 | 30 | 30.05 | 16:9 | 0x0900=0x111 | continuous candidate | RAW10 (module for A); B UNKNOWN | 4 lanes × 2054 Mb/s; CSI_MODE_VC_ONLY; PD_MOD3 | Source candidate | BOARD_CONFIRMED | `fimc-is-cis-2l4-setA.h:3035` `sensor_2l4_pllinfo_A_4032x2268_30fps:11770` |
| 2L4-A04 | 3024×3024 | 9.14 | 30 | 30.01 | 1:1 | 0x0900=0x111 | continuous candidate | RAW10 (module for A); B UNKNOWN | 4 lanes × 2054 Mb/s; CSI_MODE_VC_ONLY; PD_MOD3 | Source candidate | BOARD_CONFIRMED | `fimc-is-cis-2l4-setA.h:3629` `sensor_2l4_pllinfo_A_3024x3024_30fps:11786` |
| 2L4-A09 | 4032×2268 | 9.14 | 24 | 24.01 | 16:9 | 0x0900=0x111 | continuous candidate | RAW10 (module for A); B UNKNOWN | 4 lanes × 2054 Mb/s; CSI_MODE_VC_ONLY; PD_MOD3 | Source candidate | BOARD_CONFIRMED | `fimc-is-cis-2l4-setA.h:4874` `sensor_2l4_pllinfo_A_4032x2268_24fps:11826` |
| 2L4-A11 | 3024×3024 | 9.14 | 24 | 24.01 | 1:1 | 0x0900=0x111 | continuous candidate | RAW10 (module for A); B UNKNOWN | 4 lanes × 2054 Mb/s; CSI_MODE_VC_ONLY; PD_MOD3 | Source candidate | BOARD_CONFIRMED | `fimc-is-cis-2l4-setA.h:5468` `sensor_2l4_pllinfo_A_3024x3024_24fps:11842` |
| 2L4-A03 | 4032×1908 | 7.69 | 30 | 30.05 | 112:53 | 0x0900=0x111 | continuous candidate | RAW10 (module for A); B UNKNOWN | 4 lanes × 2054 Mb/s; CSI_MODE_VC_ONLY; PD_MOD3 | Source candidate | BOARD_CONFIRMED | `fimc-is-cis-2l4-setA.h:3332` `sensor_2l4_pllinfo_A_4032x1908_30fps:11778` |
| 2L4-A10 | 4032×1908 | 7.69 | 24 | 24.01 | 112:53 | 0x0900=0x111 | continuous candidate | RAW10 (module for A); B UNKNOWN | 4 lanes × 2054 Mb/s; CSI_MODE_VC_ONLY; PD_MOD3 | Source candidate | BOARD_CONFIRMED | `fimc-is-cis-2l4-setA.h:5171` `sensor_2l4_pllinfo_A_4032x1908_24fps:11834` |
| 2L4-A05 | 2016×1512 | 3.05 | 30 | 30.01 | 4:3 | 0x0900=0x122 | continuous candidate | RAW10 (module for A); B UNKNOWN | 4 lanes × 1352 Mb/s; CSI_MODE_VC_ONLY; PD_MOD3 | M22 stream-defined; physical qualification not established here | BOARD_CONFIRMED | `fimc-is-cis-2l4-setA.h:3926` `sensor_2l4_pllinfo_A_2016x1512_30fps:11794` |
| 2L4-A12 | 2016×1134 | 2.29 | 240 | 240.18 | 16:9 | 0x0900=0x242 | special/qualification needed | RAW10 (module for A); B UNKNOWN | 4 lanes × 2054 Mb/s; CSI_MODE_VC_ONLY; PD_NONE | Source candidate | BOARD_CONFIRMED | `fimc-is-cis-2l4-setA.h:5765` `sensor_2l4_pllinfo_A_2016x1134_240fps_mode2:11850` |
| 2L4-A14 | 2016×1134 | 2.29 | 60 | 60.14 | 16:9 | 0x0900=0x242 | special/qualification needed | RAW10 (module for A); B UNKNOWN | 4 lanes × 2054 Mb/s; CSI_MODE_VC_DT; PD_NONE | Source candidate | BOARD_CONFIRMED | `fimc-is-cis-2l4-setA.h:6200` `sensor_2l4_pllinfo_A_2016x1134_60fps_mode2_ssm_960:11867` |
| 2L4-A15 | 2016×1134 | 2.29 | 60 | 60.14 | 16:9 | 0x0900=0x242 | special/qualification needed | RAW10 (module for A); B UNKNOWN | 4 lanes × 2054 Mb/s; CSI_MODE_VC_DT; PD_NONE | Source candidate | BOARD_CONFIRMED | `fimc-is-cis-2l4-setA.h:6522` `sensor_2l4_pllinfo_A_2016x1134_60fps_mode2_ssm_480:11875` |
| 2L4-A06 | 2016×1134 | 2.29 | 30 | 30.01 | 16:9 | 0x0900=0x122 | continuous candidate | RAW10 (module for A); B UNKNOWN | 4 lanes × 1352 Mb/s; CSI_MODE_VC_ONLY; PD_MOD3 | Source candidate | BOARD_CONFIRMED | `fimc-is-cis-2l4-setA.h:4143` `sensor_2l4_pllinfo_A_2016x1134_30fps:11802` |
| 2L4-A07 | 1504×1504 | 2.26 | 30 | 30.01 | 1:1 | 0x0900=0x122 | continuous candidate | RAW10 (module for A); B UNKNOWN | 4 lanes × 1352 Mb/s; CSI_MODE_VC_ONLY; PD_MOD3 | Source candidate | BOARD_CONFIRMED | `fimc-is-cis-2l4-setA.h:4360` `sensor_2l4_pllinfo_A_1504x1504_30fps:11810` |
| 2L4-A16 | 1280×720 | 0.92 | 60 | 60.10 | 16:9 | 0x0900=0x242 | special/qualification needed | RAW10 (module for A); B UNKNOWN | 4 lanes × 2054 Mb/s; CSI_MODE_VC_DT; PD_NONE | Source candidate | BOARD_CONFIRMED | `fimc-is-cis-2l4-setA.h:6844` `sensor_2l4_pllinfo_A_1280x720_60fps_mode2_ssm_960:11883` |
| 2L4-A17 | 1280×720 | 0.92 | 60 | 60.10 | 16:9 | 0x0900=0x242 | special/qualification needed | RAW10 (module for A); B UNKNOWN | 4 lanes × 2054 Mb/s; CSI_MODE_VC_DT; PD_NONE | Source candidate | BOARD_CONFIRMED | `fimc-is-cis-2l4-setA.h:7166` `sensor_2l4_pllinfo_A_1280x720_60fps_mode2_ssm_480:11891` |
| 2L4-A13 | 1008×756 | 0.76 | 120 | 120.20 | 4:3 | 0x0900=0x242 | special/qualification needed | RAW10 (module for A); B UNKNOWN | 4 lanes × 2054 Mb/s; CSI_MODE_VC_ONLY; PD_NONE | Source candidate | BOARD_CONFIRMED | `fimc-is-cis-2l4-setA.h:5982` `sensor_2l4_pllinfo_A_1008x756_120fps_mode2:11858` |
| 2L4-B00 | 4032×3024 | 12.19 | 30 | 30.01 | 4:3 | 0x0900=0x111 | continuous candidate | RAW10 (module for A); B UNKNOWN | UNKNOWN for this board | Source candidate | SENSOR_SOURCE_CONFIRMED; board variant NOT ESTABLISHED | `fimc-is-cis-2l4-setB.h:2512` `sensor_2l4_pllinfo_B_4032x3024_30fps:11631` |
| 2L4-B18 | 4032×3024 | 12.19 | 30 | 30.01 | 4:3 | 0x0900=0x111 | special/qualification needed | RAW10 (module for A); B UNKNOWN | UNKNOWN for this board | Source candidate | CANDIDATE_REQUIRES_INVESTIGATION; DRAM test section/PLL name mismatch | `fimc-is-cis-2l4-setB.h:9074` `sensor_2l4_pllinfo_B_4032x3024_30fps_mode2_aeb_factory:11776` |
| 2L4-B19 | 4032×3024 | 12.19 | 30 | 30.01 | 4:3 | UNKNOWN | special/qualification needed | RAW10 (module for A); B UNKNOWN | UNKNOWN for this board | Source candidate | CANDIDATE_REQUIRES_INVESTIGATION; DRAM test section/PLL name mismatch | `fimc-is-cis-2l4-setB.h:9229` `sensor_2l4_pllinfo_B_4032x3024_30fps_mode2_aeb_factory_stage2:11784` |
| 2L4-B08 | 4032×3024 | 12.19 | 24 | 24.01 | 4:3 | 0x0900=0x111 | continuous candidate | RAW10 (module for A); B UNKNOWN | UNKNOWN for this board | Source candidate | SENSOR_SOURCE_CONFIRMED; board variant NOT ESTABLISHED | `fimc-is-cis-2l4-setB.h:4524` `sensor_2l4_pllinfo_B_4032x3024_24fps:11695` |
| 2L4-B01 | 4032×2268 | 9.14 | 60 | 60.06 | 16:9 | 0x0900=0x111 | continuous candidate | RAW10 (module for A); B UNKNOWN | UNKNOWN for this board | Source candidate | SENSOR_SOURCE_CONFIRMED; board variant NOT ESTABLISHED | `fimc-is-cis-2l4-setB.h:2802` `sensor_2l4_pllinfo_B_4032x2268_60fps:11639` |
| 2L4-B02 | 4032×2268 | 9.14 | 30 | 30.05 | 16:9 | 0x0900=0x111 | continuous candidate | RAW10 (module for A); B UNKNOWN | UNKNOWN for this board | Source candidate | SENSOR_SOURCE_CONFIRMED; board variant NOT ESTABLISHED | `fimc-is-cis-2l4-setB.h:3024` `sensor_2l4_pllinfo_B_4032x2268_30fps:11647` |
| 2L4-B04 | 3024×3024 | 9.14 | 30 | 30.01 | 1:1 | 0x0900=0x111 | continuous candidate | RAW10 (module for A); B UNKNOWN | UNKNOWN for this board | Source candidate | SENSOR_SOURCE_CONFIRMED; board variant NOT ESTABLISHED | `fimc-is-cis-2l4-setB.h:3604` `sensor_2l4_pllinfo_B_3024x3024_30fps:11663` |
| 2L4-B09 | 4032×2268 | 9.14 | 24 | 24.01 | 16:9 | 0x0900=0x111 | continuous candidate | RAW10 (module for A); B UNKNOWN | UNKNOWN for this board | Source candidate | SENSOR_SOURCE_CONFIRMED; board variant NOT ESTABLISHED | `fimc-is-cis-2l4-setB.h:4814` `sensor_2l4_pllinfo_B_4032x2268_24fps:11703` |
| 2L4-B11 | 3024×3024 | 9.14 | 24 | 24.01 | 1:1 | 0x0900=0x111 | continuous candidate | RAW10 (module for A); B UNKNOWN | UNKNOWN for this board | Source candidate | SENSOR_SOURCE_CONFIRMED; board variant NOT ESTABLISHED | `fimc-is-cis-2l4-setB.h:5394` `sensor_2l4_pllinfo_B_3024x3024_24fps:11719` |
| 2L4-B03 | 4032×1908 | 7.69 | 30 | 30.05 | 112:53 | 0x0900=0x111 | continuous candidate | RAW10 (module for A); B UNKNOWN | UNKNOWN for this board | Source candidate | SENSOR_SOURCE_CONFIRMED; board variant NOT ESTABLISHED | `fimc-is-cis-2l4-setB.h:3314` `sensor_2l4_pllinfo_B_4032x1908_30fps:11655` |
| 2L4-B10 | 4032×1908 | 7.69 | 24 | 24.01 | 112:53 | 0x0900=0x111 | continuous candidate | RAW10 (module for A); B UNKNOWN | UNKNOWN for this board | Source candidate | SENSOR_SOURCE_CONFIRMED; board variant NOT ESTABLISHED | `fimc-is-cis-2l4-setB.h:5104` `sensor_2l4_pllinfo_B_4032x1908_24fps:11711` |
| 2L4-B05 | 2016×1512 | 3.05 | 30 | 30.01 | 4:3 | 0x0900=0x122 | continuous candidate | RAW10 (module for A); B UNKNOWN | UNKNOWN for this board | Source candidate | SENSOR_SOURCE_CONFIRMED; board variant NOT ESTABLISHED | `fimc-is-cis-2l4-setB.h:3894` `sensor_2l4_pllinfo_B_2016x1512_30fps:11671` |
| 2L4-B12 | 2016×1134 | 2.29 | 240 | 240.18 | 16:9 | 0x0900=0x242 | special/qualification needed | RAW10 (module for A); B UNKNOWN | UNKNOWN for this board | Source candidate | SENSOR_SOURCE_CONFIRMED; board variant NOT ESTABLISHED | `fimc-is-cis-2l4-setB.h:5684` `sensor_2l4_pllinfo_B_2016x1134_240fps_mode2:11727` |
| 2L4-B14 | 2016×1134 | 2.29 | 60 | 60.14 | 16:9 | 0x0900=0x242 | special/qualification needed | RAW10 (module for A); B UNKNOWN | UNKNOWN for this board | Source candidate | SENSOR_SOURCE_CONFIRMED; board variant NOT ESTABLISHED | `fimc-is-cis-2l4-setB.h:6105` `sensor_2l4_pllinfo_B_2016x1134_60fps_mode2_ssm_960:11744` |
| 2L4-B15 | 2016×1134 | 2.29 | 60 | 60.14 | 16:9 | 0x0900=0x242 | special/qualification needed | RAW10 (module for A); B UNKNOWN | UNKNOWN for this board | Source candidate | SENSOR_SOURCE_CONFIRMED; board variant NOT ESTABLISHED | `fimc-is-cis-2l4-setB.h:6420` `sensor_2l4_pllinfo_B_2016x1134_60fps_mode2_ssm_480:11752` |
| 2L4-B06 | 2016×1134 | 2.29 | 30 | 30.01 | 16:9 | 0x0900=0x122 | continuous candidate | RAW10 (module for A); B UNKNOWN | UNKNOWN for this board | Source candidate | SENSOR_SOURCE_CONFIRMED; board variant NOT ESTABLISHED | `fimc-is-cis-2l4-setB.h:4104` `sensor_2l4_pllinfo_B_2016x1134_30fps:11679` |
| 2L4-B07 | 1504×1504 | 2.26 | 30 | 30.01 | 1:1 | 0x0900=0x122 | continuous candidate | RAW10 (module for A); B UNKNOWN | UNKNOWN for this board | Source candidate | SENSOR_SOURCE_CONFIRMED; board variant NOT ESTABLISHED | `fimc-is-cis-2l4-setB.h:4314` `sensor_2l4_pllinfo_B_1504x1504_30fps:11687` |
| 2L4-B16 | 1280×720 | 0.92 | 60 | 60.10 | 16:9 | 0x0900=0x242 | special/qualification needed | RAW10 (module for A); B UNKNOWN | UNKNOWN for this board | Source candidate | SENSOR_SOURCE_CONFIRMED; board variant NOT ESTABLISHED | `fimc-is-cis-2l4-setB.h:6735` `sensor_2l4_pllinfo_B_1280x720_60fps_mode2_ssm_960:11760` |
| 2L4-B17 | 1280×720 | 0.92 | 60 | 60.10 | 16:9 | 0x0900=0x242 | special/qualification needed | RAW10 (module for A); B UNKNOWN | UNKNOWN for this board | Source candidate | SENSOR_SOURCE_CONFIRMED; board variant NOT ESTABLISHED | `fimc-is-cis-2l4-setB.h:7050` `sensor_2l4_pllinfo_B_1280x720_60fps_mode2_ssm_480:11768` |
| 2L4-B13 | 1008×756 | 0.76 | 120 | 120.20 | 4:3 | 0x0900=0x242 | special/qualification needed | RAW10 (module for A); B UNKNOWN | UNKNOWN for this board | Source candidate | SENSOR_SOURCE_CONFIRMED; board variant NOT ESTABLISHED | `fimc-is-cis-2l4-setB.h:5894` `sensor_2l4_pllinfo_B_1008x756_120fps_mode2:11735` |

### Timing and bandwidth

| Mode ID | PCLK used (Hz) | Frame lines | Line clocks | MP/s nominal | RAW10 payload MB/s | Packed/frame MiB | RAW16/frame MiB |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2L4-A00 | 1080444000 | 12640 | 2848 | 365.8 | 457.2 | 14.53 | 23.26 |
| 2L4-A01 | 1080444000 | 4836 | 3720 | 548.7 | 685.8 | 10.90 | 17.44 |
| 2L4-A02 | 1080444000 | 9664 | 3720 | 274.3 | 342.9 | 10.90 | 17.44 |
| 2L4-A03 | 1080444000 | 9664 | 3720 | 230.8 | 288.5 | 9.17 | 14.67 |
| 2L4-A04 | 1080444000 | 12640 | 2848 | 274.3 | 342.9 | 10.90 | 17.44 |
| 2L4-A05 | 1080444000 | 25280 | 1424 | 91.4 | 114.3 | 3.63 | 5.81 |
| 2L4-A06 | 1080444000 | 25280 | 1424 | 68.6 | 85.7 | 2.73 | 4.36 |
| 2L4-A07 | 1080444000 | 25280 | 1424 | 67.9 | 84.8 | 2.70 | 4.31 |
| 2L4-A08 | 1080444000 | 15800 | 2848 | 292.6 | 365.8 | 14.53 | 23.26 |
| 2L4-A09 | 1080444000 | 12096 | 3720 | 219.5 | 274.3 | 10.90 | 17.44 |
| 2L4-A10 | 1080444000 | 12096 | 3720 | 184.6 | 230.8 | 9.17 | 14.67 |
| 2L4-A11 | 1080444000 | 15800 | 2848 | 219.5 | 274.3 | 10.90 | 17.44 |
| 2L4-A12 | 1080444000 | 5112 | 880 | 548.7 | 685.8 | 2.73 | 4.36 |
| 2L4-A13 | 1080444000 | 7296 | 1232 | 91.4 | 114.3 | 0.91 | 1.45 |
| 2L4-A14 | 1080444000 | 20416 | 880 | 137.2 | 171.5 | 2.73 | 4.36 |
| 2L4-A15 | 1080444000 | 20416 | 880 | 137.2 | 171.5 | 2.73 | 4.36 |
| 2L4-A16 | 1080444000 | 14592 | 1232 | 55.3 | 69.1 | 1.10 | 1.76 |
| 2L4-A17 | 1080444000 | 14592 | 1232 | 55.3 | 69.1 | 1.10 | 1.76 |
| 2L4-A18 | 1080444000 | 12416 | 2848 | 365.8 | 457.2 | 14.53 | 23.26 |
| 2L4-A19 | 1080444000 | 12416 | 2848 | 365.8 | 457.2 | 14.53 | 23.26 |
| 2L4-B00 | 1080444000 | 12640 | 2848 | 365.8 | 457.2 | 14.53 | 23.26 |
| 2L4-B01 | 1080444000 | 4836 | 3720 | 548.7 | 685.8 | 10.90 | 17.44 |
| 2L4-B02 | 1080444000 | 9664 | 3720 | 274.3 | 342.9 | 10.90 | 17.44 |
| 2L4-B03 | 1080444000 | 9664 | 3720 | 230.8 | 288.5 | 9.17 | 14.67 |
| 2L4-B04 | 1080444000 | 12640 | 2848 | 274.3 | 342.9 | 10.90 | 17.44 |
| 2L4-B05 | 1080444000 | 25280 | 1424 | 91.4 | 114.3 | 3.63 | 5.81 |
| 2L4-B06 | 1080444000 | 25280 | 1424 | 68.6 | 85.7 | 2.73 | 4.36 |
| 2L4-B07 | 1080444000 | 25280 | 1424 | 67.9 | 84.8 | 2.70 | 4.31 |
| 2L4-B08 | 1080444000 | 15800 | 2848 | 292.6 | 365.8 | 14.53 | 23.26 |
| 2L4-B09 | 1080444000 | 12096 | 3720 | 219.5 | 274.3 | 10.90 | 17.44 |
| 2L4-B10 | 1080444000 | 12096 | 3720 | 184.6 | 230.8 | 9.17 | 14.67 |
| 2L4-B11 | 1080444000 | 15800 | 2848 | 219.5 | 274.3 | 10.90 | 17.44 |
| 2L4-B12 | 1080444000 | 5112 | 880 | 548.7 | 685.8 | 2.73 | 4.36 |
| 2L4-B13 | 1080444000 | 7296 | 1232 | 91.4 | 114.3 | 0.91 | 1.45 |
| 2L4-B14 | 1080444000 | 20416 | 880 | 137.2 | 171.5 | 2.73 | 4.36 |
| 2L4-B15 | 1080444000 | 20416 | 880 | 137.2 | 171.5 | 2.73 | 4.36 |
| 2L4-B16 | 1080444000 | 14592 | 1232 | 55.3 | 69.1 | 1.10 | 1.76 |
| 2L4-B17 | 1080444000 | 14592 | 1232 | 55.3 | 69.1 | 1.10 | 1.76 |
| 2L4-B18 | 1080444000 | 12640 | 2848 | 365.8 | 457.2 | 14.53 | 23.26 |
| 2L4-B19 | 1080444000 | 12640 | 2848 | 365.8 | 457.2 | 14.53 | 23.26 |

## 4. Rear Ultrawide — S5K3P9

Mode IDs use sensor, setfile variant, and pointer-array index. A board confirmation requires matching `config_module_3p9` geometry and nominal FPS. SetB is sensor-source evidence only. RAW10 for A is the module VC0 declaration; B requires variant confirmation. Binning column shows the raw 0x0900 register only when found, without claiming an unsupported interpretation.

| Mode ID | Native Resolution | MP | Nominal FPS | Calculated FPS | Aspect Ratio | Binning/Crop | Continuous/Burst | RAW Format | MIPI Configuration | Nuxel Status | Evidence Classification | Source Reference |
|---|---:|---:|---:|---:|---:|---|---|---|---|---|---|---|
| 3P9-A00 | 4608×3456 | 15.93 | 30 | 30.00 | 4:3 | 0x0900=0x11 | continuous candidate | RAW10 (module for A); B UNKNOWN | 4 lanes × 2054 Mb/s; CSI_MODE_VC_ONLY; PD_NONE | M22 stream-defined; physical qualification not established here | BOARD_CONFIRMED | `fimc-is-cis-3p9-setA.h:357` `sensor_3p9_pllinfo_A_4608x3456_30fps:1171` |
| 3P9-A05 | 4608×3456 | 15.93 | 24 | 24.00 | 4:3 | 0x0900=0x11 | continuous candidate | RAW10 (module for A); B UNKNOWN | 4 lanes × 2054 Mb/s; CSI_MODE_VC_ONLY; PD_NONE | Source candidate | BOARD_CONFIRMED | `fimc-is-cis-3p9-setA.h:637` `sensor_3p9_pllinfo_A_4608x3456_24fps:1246` |
| 3P9-A01 | 4608×2592 | 11.94 | 30 | 30.00 | 16:9 | 0x0900=0x11 | continuous candidate | RAW10 (module for A); B UNKNOWN | 4 lanes × 2054 Mb/s; CSI_MODE_VC_ONLY; PD_NONE | Source candidate | BOARD_CONFIRMED | `fimc-is-cis-3p9-setA.h:413` `sensor_3p9_pllinfo_A_4608x2592_30fps:1186` |
| 3P9-A04 | 3456×3456 | 11.94 | 30 | 30.00 | 1:1 | 0x0900=0x11 | continuous candidate | RAW10 (module for A); B UNKNOWN | 4 lanes × 2054 Mb/s; CSI_MODE_VC_ONLY; PD_NONE | Source candidate | BOARD_CONFIRMED | `fimc-is-cis-3p9-setA.h:581` `sensor_3p9_pllinfo_A_3456x3456_30fps:1231` |
| 3P9-A06 | 4608×2592 | 11.94 | 24 | 24.00 | 16:9 | 0x0900=0x11 | continuous candidate | RAW10 (module for A); B UNKNOWN | 4 lanes × 2054 Mb/s; CSI_MODE_VC_ONLY; PD_NONE | Source candidate | BOARD_CONFIRMED | `fimc-is-cis-3p9-setA.h:693` `sensor_3p9_pllinfo_A_4608x2592_24fps:1261` |
| 3P9-A09 | 3456×3456 | 11.94 | 24 | 24.00 | 1:1 | 0x0900=0x11 | continuous candidate | RAW10 (module for A); B UNKNOWN | 4 lanes × 2054 Mb/s; CSI_MODE_VC_ONLY; PD_NONE | Source candidate | BOARD_CONFIRMED | `fimc-is-cis-3p9-setA.h:861` `sensor_3p9_pllinfo_A_3456x3456_24fps:1306` |
| 3P9-A02 | 4608×2240 | 10.32 | 30 | 30.00 | 72:35 | 0x0900=0x11 | continuous candidate | RAW10 (module for A); B UNKNOWN | 4 lanes × 2054 Mb/s; CSI_MODE_VC_ONLY; PD_NONE | Source candidate | BOARD_CONFIRMED | `fimc-is-cis-3p9-setA.h:469` `sensor_3p9_pllinfo_A_4608x2240_30fps:1201` |
| 3P9-A07 | 4608×2240 | 10.32 | 24 | 24.00 | 72:35 | 0x0900=0x11 | continuous candidate | RAW10 (module for A); B UNKNOWN | 4 lanes × 2054 Mb/s; CSI_MODE_VC_ONLY; PD_NONE | Source candidate | BOARD_CONFIRMED | `fimc-is-cis-3p9-setA.h:749` `sensor_3p9_pllinfo_A_4608x2240_24fps:1276` |
| 3P9-A03 | 4608×2184 | 10.06 | 30 | 30.00 | 192:91 | 0x0900=0x11 | continuous candidate | RAW10 (module for A); B UNKNOWN | 4 lanes × 2054 Mb/s; CSI_MODE_VC_ONLY; PD_NONE | Source candidate | BOARD_CONFIRMED | `fimc-is-cis-3p9-setA.h:525` `sensor_3p9_pllinfo_A_4608x2184_30fps:1216` |
| 3P9-A08 | 4608×2184 | 10.06 | 24 | 24.00 | 192:91 | 0x0900=0x11 | continuous candidate | RAW10 (module for A); B UNKNOWN | 4 lanes × 2054 Mb/s; CSI_MODE_VC_ONLY; PD_NONE | Source candidate | BOARD_CONFIRMED | `fimc-is-cis-3p9-setA.h:805` `sensor_3p9_pllinfo_A_4608x2184_24fps:1291` |
| 3P9-A10 | 2304×1728 | 3.98 | 60 | 60.04 | 4:3 | 0x0900=0x112 | continuous candidate | RAW10 (module for A); B UNKNOWN | 4 lanes × 2054 Mb/s; CSI_MODE_VC_ONLY; PD_NONE | M22 stream-defined; physical qualification not established here | BOARD_CONFIRMED | `fimc-is-cis-3p9-setA.h:917` `sensor_3p9_pllinfo_A_2304x1728_60fps:1321` |
| 3P9-A11 | 2304×1296 | 2.99 | 60 | 60.04 | 16:9 | 0x0900=0x112 | continuous candidate | RAW10 (module for A); B UNKNOWN | 4 lanes × 2054 Mb/s; CSI_MODE_VC_ONLY; PD_NONE | Source candidate | BOARD_CONFIRMED | `fimc-is-cis-3p9-setA.h:973` `sensor_3p9_pllinfo_A_2304x1296_60fps:1336` |
| 3P9-A12 | 1728×1728 | 2.99 | 60 | 60.04 | 1:1 | 0x0900=0x112 | continuous candidate | RAW10 (module for A); B UNKNOWN | 4 lanes × 2054 Mb/s; CSI_MODE_VC_ONLY; PD_NONE | Source candidate | BOARD_CONFIRMED | `fimc-is-cis-3p9-setA.h:1029` `sensor_3p9_pllinfo_A_1728x1728_60fps:1351` |
| 3P9-A13 | 1152×864 | 1.00 | 112 | 112.00 | 4:3 | 0x0900=0x114 | continuous candidate | RAW10 (module for A); B UNKNOWN | 4 lanes × 2054 Mb/s; CSI_MODE_VC_ONLY; PD_NONE | Source candidate | BOARD_CONFIRMED | `fimc-is-cis-3p9-setA.h:1085` `sensor_3p9_pllinfo_A_1152x864_112fps:1366` |
| 3P9-B00 | 4608×3456 | 15.93 | 30 | 30.00 | 4:3 | 0x0900=0x11 | continuous candidate | RAW10 (module for A); B UNKNOWN | UNKNOWN for this board | Source candidate | SENSOR_SOURCE_CONFIRMED; board variant NOT ESTABLISHED | `fimc-is-cis-3p9-setB.h:349` `sensor_3p9_pllinfo_B_4608x3456_30fps:857` |
| 3P9-B01 | 4608×2592 | 11.94 | 30 | 30.00 | 16:9 | 0x0900=0x11 | continuous candidate | RAW10 (module for A); B UNKNOWN | UNKNOWN for this board | Source candidate | SENSOR_SOURCE_CONFIRMED; board variant NOT ESTABLISHED | `fimc-is-cis-3p9-setB.h:405` `sensor_3p9_pllinfo_B_4608x2592_30fps:872` |
| 3P9-B04 | 3456×3456 | 11.94 | 30 | 30.00 | 1:1 | 0x0900=0x11 | continuous candidate | RAW10 (module for A); B UNKNOWN | UNKNOWN for this board | Source candidate | SENSOR_SOURCE_CONFIRMED; board variant NOT ESTABLISHED | `fimc-is-cis-3p9-setB.h:573` `sensor_3p9_pllinfo_B_3456x3456_30fps:917` |
| 3P9-B02 | 4608×2240 | 10.32 | 30 | 30.00 | 72:35 | 0x0900=0x11 | continuous candidate | RAW10 (module for A); B UNKNOWN | UNKNOWN for this board | Source candidate | SENSOR_SOURCE_CONFIRMED; board variant NOT ESTABLISHED | `fimc-is-cis-3p9-setB.h:461` `sensor_3p9_pllinfo_B_4608x2240_30fps:887` |
| 3P9-B03 | 4608×2184 | 10.06 | 30 | 30.00 | 192:91 | 0x0900=0x11 | continuous candidate | RAW10 (module for A); B UNKNOWN | UNKNOWN for this board | Source candidate | SENSOR_SOURCE_CONFIRMED; board variant NOT ESTABLISHED | `fimc-is-cis-3p9-setB.h:517` `sensor_3p9_pllinfo_B_4608x2184_30fps:902` |
| 3P9-B05 | 2304×1728 | 3.98 | 60 | 60.04 | 4:3 | 0x0900=0x112 | continuous candidate | RAW10 (module for A); B UNKNOWN | UNKNOWN for this board | Source candidate | SENSOR_SOURCE_CONFIRMED; board variant NOT ESTABLISHED | `fimc-is-cis-3p9-setB.h:629` `sensor_3p9_pllinfo_B_2304x1728_60fps:932` |
| 3P9-B06 | 2304×1296 | 2.99 | 60 | 60.04 | 16:9 | 0x0900=0x112 | continuous candidate | RAW10 (module for A); B UNKNOWN | UNKNOWN for this board | Source candidate | SENSOR_SOURCE_CONFIRMED; board variant NOT ESTABLISHED | `fimc-is-cis-3p9-setB.h:685` `sensor_3p9_pllinfo_B_2304x1296_60fps:947` |
| 3P9-B07 | 1728×1728 | 2.99 | 60 | 60.04 | 1:1 | 0x0900=0x112 | continuous candidate | RAW10 (module for A); B UNKNOWN | UNKNOWN for this board | Source candidate | SENSOR_SOURCE_CONFIRMED; board variant NOT ESTABLISHED | `fimc-is-cis-3p9-setB.h:741` `sensor_3p9_pllinfo_B_1728x1728_60fps:962` |
| 3P9-B08 | 1152×864 | 1.00 | 112 | 112.00 | 4:3 | 0x0900=0x114 | continuous candidate | RAW10 (module for A); B UNKNOWN | UNKNOWN for this board | Source candidate | SENSOR_SOURCE_CONFIRMED; board variant NOT ESTABLISHED | `fimc-is-cis-3p9-setB.h:797` `sensor_3p9_pllinfo_B_1152x864_112fps:977` |

### Timing and bandwidth

| Mode ID | PCLK used (Hz) | Frame lines | Line clocks | MP/s nominal | RAW10 payload MB/s | Packed/frame MiB | RAW16/frame MiB |
|---|---:|---:|---:|---:|---:|---:|---:|
| 3P9-A00 | 559619048 | 3666 | 5088 | 477.8 | 597.2 | 18.98 | 30.38 |
| 3P9-A01 | 559619048 | 3666 | 5088 | 358.3 | 447.9 | 14.24 | 22.78 |
| 3P9-A02 | 559619048 | 3666 | 5088 | 309.7 | 387.1 | 12.30 | 19.69 |
| 3P9-A03 | 559619048 | 3666 | 5088 | 301.9 | 377.4 | 12.00 | 19.20 |
| 3P9-A04 | 559619048 | 3666 | 5088 | 358.3 | 447.9 | 14.24 | 22.78 |
| 3P9-A05 | 559619048 | 4582 | 5088 | 382.2 | 477.8 | 18.98 | 30.38 |
| 3P9-A06 | 559619048 | 4582 | 5088 | 286.7 | 358.3 | 14.24 | 22.78 |
| 3P9-A07 | 559619048 | 4582 | 5088 | 247.7 | 309.7 | 12.30 | 19.69 |
| 3P9-A08 | 559619048 | 4582 | 5088 | 241.5 | 301.9 | 12.00 | 19.20 |
| 3P9-A09 | 559619048 | 4582 | 5088 | 286.7 | 358.3 | 14.24 | 22.78 |
| 3P9-A10 | 559619048 | 1832 | 5088 | 238.9 | 298.6 | 4.75 | 7.59 |
| 3P9-A11 | 559619048 | 1832 | 5088 | 179.2 | 223.9 | 3.56 | 5.70 |
| 3P9-A12 | 559619048 | 1832 | 5088 | 179.2 | 223.9 | 3.56 | 5.70 |
| 3P9-A13 | 559619048 | 982 | 5088 | 111.5 | 139.3 | 1.19 | 1.90 |
| 3P9-B00 | 559619048 | 3666 | 5088 | 477.8 | 597.2 | 18.98 | 30.38 |
| 3P9-B01 | 559619048 | 3666 | 5088 | 358.3 | 447.9 | 14.24 | 22.78 |
| 3P9-B02 | 559619048 | 3666 | 5088 | 309.7 | 387.1 | 12.30 | 19.69 |
| 3P9-B03 | 559619048 | 3666 | 5088 | 301.9 | 377.4 | 12.00 | 19.20 |
| 3P9-B04 | 559619048 | 3666 | 5088 | 358.3 | 447.9 | 14.24 | 22.78 |
| 3P9-B05 | 559619048 | 1832 | 5088 | 238.9 | 298.6 | 4.75 | 7.59 |
| 3P9-B06 | 559619048 | 1832 | 5088 | 179.2 | 223.9 | 3.56 | 5.70 |
| 3P9-B07 | 559619048 | 1832 | 5088 | 179.2 | 223.9 | 3.56 | 5.70 |
| 3P9-B08 | 559619048 | 982 | 5088 | 111.5 | 139.3 | 1.19 | 1.90 |

## 5. Rear Telephoto — S5K3M3

Mode IDs use sensor, setfile variant, and pointer-array index. A board confirmation requires matching `config_module_3m3` geometry and nominal FPS. SetB is sensor-source evidence only. RAW10 for A is the module VC0 declaration; B requires variant confirmation. Binning column shows the raw 0x0900 register only when found, without claiming an unsupported interpretation.

| Mode ID | Native Resolution | MP | Nominal FPS | Calculated FPS | Aspect Ratio | Binning/Crop | Continuous/Burst | RAW Format | MIPI Configuration | Nuxel Status | Evidence Classification | Source Reference |
|---|---:|---:|---:|---:|---:|---|---|---|---|---|---|---|
| 3M3-A00 | 4032×3024 | 12.19 | 30 | 30.02 | 4:3 | 0x0900=0x11 | continuous candidate | RAW10 (module for A); B UNKNOWN | 4 lanes × 1196 Mb/s; CSI_MODE_VC_ONLY; PD_NONE | M22 stream-defined; physical qualification not established here | BOARD_CONFIRMED | `fimc-is-cis-3m3-setA.h:479` `sensor_3m3_pllinfo_A_4032x3024_30fps:1062` |
| 3M3-A01 | 4032×2268 | 9.14 | 30 | 30.02 | 16:9 | 0x0900=0x11 | continuous candidate | RAW10 (module for A); B UNKNOWN | 4 lanes × 1196 Mb/s; CSI_MODE_VC_ONLY; PD_NONE | Source candidate | BOARD_CONFIRMED | `fimc-is-cis-3m3-setA.h:537` `sensor_3m3_pllinfo_A_4032x2268_30fps:1070` |
| 3M3-A04 | 3024×3024 | 9.14 | 30 | 30.02 | 1:1 | 0x0900=0x11 | continuous candidate | RAW10 (module for A); B UNKNOWN | 4 lanes × 1196 Mb/s; CSI_MODE_VC_ONLY; PD_NONE | Source candidate | BOARD_CONFIRMED | `fimc-is-cis-3m3-setA.h:714` `sensor_3m3_pllinfo_A_3024x3024_30fps:1094` |
| 3M3-A02 | 4032×1960 | 7.90 | 30 | 30.02 | 72:35 | 0x0900=0x11 | continuous candidate | RAW10 (module for A); B UNKNOWN | 4 lanes × 1196 Mb/s; CSI_MODE_VC_ONLY; PD_NONE | Source candidate | BOARD_CONFIRMED | `fimc-is-cis-3m3-setA.h:596` `sensor_3m3_pllinfo_A_4032x1960_30fps:1078` |
| 3M3-A03 | 4032×1908 | 7.69 | 30 | 30.02 | 112:53 | 0x0900=0x11 | continuous candidate | RAW10 (module for A); B UNKNOWN | 4 lanes × 1196 Mb/s; CSI_MODE_VC_ONLY; PD_NONE | Source candidate | BOARD_CONFIRMED | `fimc-is-cis-3m3-setA.h:656` `sensor_3m3_pllinfo_A_4032x1908_30fps:1086` |
| 3M3-A05 | 2016×1512 | 3.05 | 30 | 30.04 | 4:3 | 0x0900=0x112 | continuous candidate | RAW10 (module for A); B UNKNOWN | 4 lanes × 1196 Mb/s; CSI_MODE_VC_ONLY; PD_NONE | M22 stream-defined; physical qualification not established here | BOARD_CONFIRMED | `fimc-is-cis-3m3-setA.h:772` `sensor_3m3_pllinfo_A_2016x1512_30fps:1102` |
| 3M3-A09 | 2016×1134 | 2.29 | 30 | 30.03 | 16:9 | 0x0900=0x112 | continuous candidate | RAW10 (module for A); B UNKNOWN | 4 lanes × 1196 Mb/s; CSI_MODE_VC_ONLY; PD_NONE | Source candidate | BOARD_CONFIRMED | `fimc-is-cis-3m3-setA.h:1004` `sensor_3m3_pllinfo_A_2016x1134_30fps:1134` |
| 3M3-A06 | 1504×1504 | 2.26 | 30 | 30.03 | 1:1 | 0x0900=0x112 | continuous candidate | RAW10 (module for A); B UNKNOWN | 4 lanes × 1196 Mb/s; CSI_MODE_VC_ONLY; PD_NONE | Source candidate | BOARD_CONFIRMED | `fimc-is-cis-3m3-setA.h:830` `sensor_3m3_pllinfo_A_1504x1504_30fps:1110` |
| 3M3-A07 | 1920×1080 | 2.07 | 60 | 60.26 | 16:9 | 0x0900=0x11 | continuous candidate | RAW10 (module for A); B UNKNOWN | 4 lanes × 1196 Mb/s; CSI_MODE_VC_ONLY; PD_NONE | Source candidate | BOARD_CONFIRMED | `fimc-is-cis-3m3-setA.h:888` `sensor_3m3_pllinfo_A_1920x1080_60fps:1118` |
| 3M3-A08 | 1344×756 | 1.02 | 120 | 120.21 | 16:9 | 0x0900=0x113 | special/qualification needed | RAW10 (module for A); B UNKNOWN | 4 lanes × 1196 Mb/s; CSI_MODE_VC_ONLY; PD_NONE | Source candidate | BOARD_CONFIRMED | `fimc-is-cis-3m3-setA.h:946` `sensor_3m3_pllinfo_A_1344x756_120fps:1126` |
| 3M3-B00 | 4032×3024 | 12.19 | 30 | 30.02 | 4:3 | 0x0900=0x11 | continuous candidate | RAW10 (module for A); B UNKNOWN | UNKNOWN for this board | Source candidate | SENSOR_SOURCE_CONFIRMED; board variant NOT ESTABLISHED | `fimc-is-cis-3m3-setB.h:479` `sensor_3m3_pllinfo_B_4032x3024_30fps:1010` |
| 3M3-B01 | 4032×2268 | 9.14 | 30 | 30.02 | 16:9 | 0x0900=0x11 | continuous candidate | RAW10 (module for A); B UNKNOWN | UNKNOWN for this board | Source candidate | SENSOR_SOURCE_CONFIRMED; board variant NOT ESTABLISHED | `fimc-is-cis-3m3-setB.h:538` `sensor_3m3_pllinfo_B_4032x2268_30fps:1018` |
| 3M3-B03 | 3024×3024 | 9.14 | 30 | 30.02 | 1:1 | 0x0900=0x11 | continuous candidate | RAW10 (module for A); B UNKNOWN | UNKNOWN for this board | Source candidate | SENSOR_SOURCE_CONFIRMED; board variant NOT ESTABLISHED | `fimc-is-cis-3m3-setB.h:656` `sensor_3m3_pllinfo_B_3024x3024_30fps:1034` |
| 3M3-B02 | 4032×1960 | 7.90 | 30 | 30.02 | 72:35 | 0x0900=0x11 | continuous candidate | RAW10 (module for A); B UNKNOWN | UNKNOWN for this board | Source candidate | SENSOR_SOURCE_CONFIRMED; board variant NOT ESTABLISHED | `fimc-is-cis-3m3-setB.h:597` `sensor_3m3_pllinfo_B_4032x1960_30fps:1026` |
| 3M3-B04 | 2016×1512 | 3.05 | 30 | 30.04 | 4:3 | 0x0900=0x112 | continuous candidate | RAW10 (module for A); B UNKNOWN | UNKNOWN for this board | Source candidate | SENSOR_SOURCE_CONFIRMED; board variant NOT ESTABLISHED | `fimc-is-cis-3m3-setB.h:715` `sensor_3m3_pllinfo_B_2016x1512_30fps:1042` |
| 3M3-B08 | 2016×1134 | 2.29 | 30 | 30.03 | 16:9 | 0x0900=0x112 | continuous candidate | RAW10 (module for A); B UNKNOWN | UNKNOWN for this board | Source candidate | SENSOR_SOURCE_CONFIRMED; board variant NOT ESTABLISHED | `fimc-is-cis-3m3-setB.h:951` `sensor_3m3_pllinfo_B_2016x1134_30fps:1074` |
| 3M3-B05 | 1504×1504 | 2.26 | 30 | 30.03 | 1:1 | 0x0900=0x112 | continuous candidate | RAW10 (module for A); B UNKNOWN | UNKNOWN for this board | Source candidate | SENSOR_SOURCE_CONFIRMED; board variant NOT ESTABLISHED | `fimc-is-cis-3m3-setB.h:774` `sensor_3m3_pllinfo_B_1504x1504_30fps:1050` |
| 3M3-B06 | 1920×1080 | 2.07 | 60 | 60.26 | 16:9 | 0x0900=0x11 | continuous candidate | RAW10 (module for A); B UNKNOWN | UNKNOWN for this board | Source candidate | SENSOR_SOURCE_CONFIRMED; board variant NOT ESTABLISHED | `fimc-is-cis-3m3-setB.h:833` `sensor_3m3_pllinfo_B_1920x1080_60fps:1058` |
| 3M3-B07 | 1344×756 | 1.02 | 120 | 120.21 | 16:9 | 0x0900=0x113 | special/qualification needed | RAW10 (module for A); B UNKNOWN | UNKNOWN for this board | Source candidate | SENSOR_SOURCE_CONFIRMED; board variant NOT ESTABLISHED | `fimc-is-cis-3m3-setB.h:892` `sensor_3m3_pllinfo_B_1344x756_120fps:1066` |

### Timing and bandwidth

| Mode ID | PCLK used (Hz) | Frame lines | Line clocks | MP/s nominal | RAW10 payload MB/s | Packed/frame MiB | RAW16/frame MiB |
|---|---:|---:|---:|---:|---:|---:|---:|
| 3M3-A00 | 481000000 | 3400 | 4712 | 365.8 | 457.2 | 14.53 | 23.26 |
| 3M3-A01 | 481000000 | 3400 | 4712 | 274.3 | 342.9 | 10.90 | 17.44 |
| 3M3-A02 | 481000000 | 3400 | 4712 | 237.1 | 296.4 | 9.42 | 15.07 |
| 3M3-A03 | 481000000 | 3400 | 4712 | 230.8 | 288.5 | 9.17 | 14.67 |
| 3M3-A04 | 481000000 | 3400 | 4712 | 274.3 | 342.9 | 10.90 | 17.44 |
| 3M3-A05 | 481000000 | 1639 | 9768 | 91.4 | 114.3 | 3.63 | 5.81 |
| 3M3-A06 | 481000000 | 1631 | 9822 | 67.9 | 84.8 | 2.70 | 4.31 |
| 3M3-A07 | 481000000 | 1694 | 4712 | 124.4 | 155.5 | 2.47 | 3.96 |
| 3M3-A08 | 481000000 | 898 | 4456 | 121.9 | 152.4 | 1.21 | 1.94 |
| 3M3-A09 | 481000000 | 1232 | 13002 | 68.6 | 85.7 | 2.73 | 4.36 |
| 3M3-B00 | 481000000 | 3400 | 4712 | 365.8 | 457.2 | 14.53 | 23.26 |
| 3M3-B01 | 481000000 | 3400 | 4712 | 274.3 | 342.9 | 10.90 | 17.44 |
| 3M3-B02 | 481000000 | 3400 | 4712 | 237.1 | 296.4 | 9.42 | 15.07 |
| 3M3-B03 | 481000000 | 3400 | 4712 | 274.3 | 342.9 | 10.90 | 17.44 |
| 3M3-B04 | 481000000 | 1639 | 9768 | 91.4 | 114.3 | 3.63 | 5.81 |
| 3M3-B05 | 481000000 | 1631 | 9822 | 67.9 | 84.8 | 2.70 | 4.31 |
| 3M3-B06 | 481000000 | 1694 | 4712 | 124.4 | 155.5 | 2.47 | 3.96 |
| 3M3-B07 | 481000000 | 898 | 4456 | 121.9 | 152.4 | 1.21 | 1.94 |
| 3M3-B08 | 481000000 | 1232 | 13002 | 68.6 | 85.7 | 2.73 | 4.36 |

## 6. Front Main — S5K3J1

Mode IDs use sensor, setfile variant, and pointer-array index. A board confirmation requires matching `config_module_3j1` geometry and nominal FPS. SetB is sensor-source evidence only. RAW10 for A is the module VC0 declaration; B requires variant confirmation. Binning column shows the raw 0x0900 register only when found, without claiming an unsupported interpretation.

| Mode ID | Native Resolution | MP | Nominal FPS | Calculated FPS | Aspect Ratio | Binning/Crop | Continuous/Burst | RAW Format | MIPI Configuration | Nuxel Status | Evidence Classification | Source Reference |
|---|---:|---:|---:|---:|---:|---|---|---|---|---|---|---|
| 3J1-A19 | 3648×2736 | 9.98 | 60 | 60.03 | 4:3 | 0x0900=0x221 | continuous candidate | RAW10 (module for A); B UNKNOWN | 4 lanes × 1872 Mb/s; CSI_MODE_VC_ONLY; PD_NONE | Source candidate | BOARD_CONFIRMED | `fimc-is-cis-3j1-setA.h:6632` `sensor_3j1_pllinfo_A_3648x2736_60fps:7964` |
| 3J1-A00 | 3648×2736 | 9.98 | 30 | 30.05 | 4:3 | 0x0900=0x11 | continuous candidate | RAW10 (module for A); B UNKNOWN | 4 lanes × 1807 Mb/s; CSI_MODE_VC_ONLY; PD_NONE | M22 stream-defined; physical qualification not established here | BOARD_CONFIRMED | `fimc-is-cis-3j1-setA.h:267` `sensor_3j1_pllinfo_A_3648x2736_30fps:7836` |
| 3J1-A12 | 3648×2736 | 9.98 | 30 | 30.05 | 4:3 | 0x0900=0x221 | continuous candidate | RAW10 (module for A); B UNKNOWN | 4 lanes × 1807 Mb/s; CSI_MODE_VC_ONLY; PD_NONE | M22 stream-defined; physical qualification not established here | BOARD_CONFIRMED | `fimc-is-cis-3j1-setA.h:4223` `sensor_3j1_pllinfo_A_3648x2736_30fps:7836` |
| 3J1-A20 | 3968×2232 | 8.86 | 60 | 60.03 | 16:9 | 0x0900=0x221 | continuous candidate | RAW10 (module for A); B UNKNOWN | 4 lanes × 1872 Mb/s; CSI_MODE_VC_ONLY; PD_NONE | Source candidate | BOARD_CONFIRMED | `fimc-is-cis-3j1-setA.h:7069` `sensor_3j1_pllinfo_A_3968x2232_60fps:7972` |
| 3J1-A02 | 3968×2232 | 8.86 | 30 | 30.06 | 16:9 | 0x0900=0x11 | continuous candidate | RAW10 (module for A); B UNKNOWN | 4 lanes × 1807 Mb/s; CSI_MODE_VC_ONLY; PD_MOD3 | Source candidate | BOARD_CONFIRMED | `fimc-is-cis-3j1-setA.h:927` `sensor_3j1_pllinfo_A_3968x2232_30fps:7852` |
| 3J1-A13 | 3968×2232 | 8.86 | 30 | 30.06 | 16:9 | 0x0900=0x221 | continuous candidate | RAW10 (module for A); B UNKNOWN | 4 lanes × 1807 Mb/s; CSI_MODE_VC_ONLY; PD_NONE | Source candidate | BOARD_CONFIRMED | `fimc-is-cis-3j1-setA.h:4587` `sensor_3j1_pllinfo_A_3968x2232_30fps:7852` |
| 3J1-A01 | 2736×2736 | 7.49 | 30 | 30.05 | 1:1 | 0x0900=0x11 | continuous candidate | RAW10 (module for A); B UNKNOWN | 4 lanes × 1807 Mb/s; CSI_MODE_VC_ONLY; PD_MOD3 | Source candidate | BOARD_CONFIRMED | `fimc-is-cis-3j1-setA.h:597` `sensor_3j1_pllinfo_A_2736x2736_30fps:7844` |
| 3J1-A03 | 3968×1880 | 7.46 | 30 | 30.06 | 496:235 | 0x0900=0x11 | continuous candidate | RAW10 (module for A); B UNKNOWN | 4 lanes × 1807 Mb/s; CSI_MODE_VC_ONLY; PD_MOD3 | Source candidate | BOARD_CONFIRMED | `fimc-is-cis-3j1-setA.h:1257` `sensor_3j1_pllinfo_A_3968x1880_30fps:7860` |
| 3J1-A21 | 3216×2208 | 7.10 | 30 | 30.05 | 67:46 | 0x0900=0x11 | continuous candidate | RAW10 (module for A); B UNKNOWN | 4 lanes × 1807 Mb/s; CSI_MODE_VC_ONLY; PD_MOD3 | Source candidate | BOARD_CONFIRMED | `fimc-is-cis-3j1-setA.h:7506` `sensor_3j1_pllinfo_A_3216x2208_30fps:7980` |
| 3J1-A04 | 2944×2208 | 6.50 | 30 | 30.05 | 4:3 | 0x0900=0x11 | continuous candidate | RAW10 (module for A); B UNKNOWN | 4 lanes × 1807 Mb/s; CSI_MODE_VC_ONLY; PD_MOD3 | Source candidate | BOARD_CONFIRMED | `fimc-is-cis-3j1-setA.h:1587` `sensor_3j1_pllinfo_A_2944x2208_30fps:7868` |
| 3J1-A05 | 3216×1808 | 5.81 | 30 | 30.06 | 201:113 | 0x0900=0x11 | continuous candidate | RAW10 (module for A); B UNKNOWN | 4 lanes × 1807 Mb/s; CSI_MODE_VC_ONLY; PD_MOD3 | Source candidate | BOARD_CONFIRMED | `fimc-is-cis-3j1-setA.h:1916` `sensor_3j1_pllinfo_A_3216x1808_30fps:7876` |
| 3J1-A06 | 3216×1528 | 4.91 | 30 | 30.06 | 402:191 | 0x0900=0x11 | continuous candidate | RAW10 (module for A); B UNKNOWN | 4 lanes × 1807 Mb/s; CSI_MODE_VC_ONLY; PD_MOD3 | Source candidate | BOARD_CONFIRMED | `fimc-is-cis-3j1-setA.h:2245` `sensor_3j1_pllinfo_A_3216x1528_30fps:7884` |
| 3J1-A07 | 2208×2208 | 4.88 | 30 | 30.05 | 1:1 | 0x0900=0x11 | continuous candidate | RAW10 (module for A); B UNKNOWN | 4 lanes × 1807 Mb/s; CSI_MODE_VC_ONLY; PD_MOD3 | Source candidate | BOARD_CONFIRMED | `fimc-is-cis-3j1-setA.h:2574` `sensor_3j1_pllinfo_A_2208x2208_30fps:7892` |
| 3J1-A08 | 1824×1368 | 2.50 | 30 | 30.04 | 4:3 | 0x0900=0x122 | continuous candidate | RAW10 (module for A); B UNKNOWN | 4 lanes × 1807 Mb/s; CSI_MODE_VC_ONLY; PD_MOD3 | M22 stream-defined; physical qualification not established here | BOARD_CONFIRMED | `fimc-is-cis-3j1-setA.h:2903` `sensor_3j1_pllinfo_A_1824x1368_30fps:7900` |
| 3J1-A14 | 1824×1368 | 2.50 | 30 | 30.04 | 4:3 | 0x0900=0x242 | continuous candidate | RAW10 (module for A); B UNKNOWN | 4 lanes × 1807 Mb/s; CSI_MODE_VC_ONLY; PD_NONE | M22 stream-defined; physical qualification not established here | BOARD_CONFIRMED | `fimc-is-cis-3j1-setA.h:4951` `sensor_3j1_pllinfo_A_1824x1368_30fps:7900` |
| 3J1-A10 | 1988×1120 | 2.23 | 240 | 240.10 | 71:40 | 0x0900=0x242 | special/qualification needed | RAW10 (module for A); B UNKNOWN | 4 lanes × 1807 Mb/s; CSI_MODE_VC_ONLY; PD_NONE | Source candidate | BOARD_CONFIRMED | `fimc-is-cis-3j1-setA.h:3563` `sensor_3j1_pllinfo_A_1988x1120_240fps:7916` |
| 3J1-A09 | 1988×1120 | 2.23 | 120 | 120.36 | 71:40 | 0x0900=0x122 | special/qualification needed | RAW10 (module for A); B UNKNOWN | 4 lanes × 1807 Mb/s; CSI_MODE_VC_ONLY; PD_NONE | Source candidate | BOARD_CONFIRMED | `fimc-is-cis-3j1-setA.h:3233` `sensor_3j1_pllinfo_A_1988x1120_120fps:7908` |
| 3J1-A15 | 1472×1104 | 1.63 | 30 | 30.04 | 4:3 | 0x0900=0x122 | continuous candidate | RAW10 (module for A); B UNKNOWN | 4 lanes × 1807 Mb/s; CSI_MODE_VC_ONLY; PD_MOD3 | Source candidate | BOARD_CONFIRMED | `fimc-is-cis-3j1-setA.h:5312` `sensor_3j1_pllinfo_A_1472x1104_30fps:7932` |
| 3J1-A16 | 1616×904 | 1.46 | 30 | 30.04 | 202:113 | 0x0900=0x122 | continuous candidate | RAW10 (module for A); B UNKNOWN | 4 lanes × 1807 Mb/s; CSI_MODE_VC_ONLY; PD_MOD3 | Source candidate | BOARD_CONFIRMED | `fimc-is-cis-3j1-setA.h:5642` `sensor_3j1_pllinfo_A_1616x904_30fps:7940` |
| 3J1-A17 | 1616×768 | 1.24 | 30 | 30.04 | 101:48 | 0x0900=0x122 | continuous candidate | RAW10 (module for A); B UNKNOWN | 4 lanes × 1807 Mb/s; CSI_MODE_VC_ONLY; PD_MOD3 | Source candidate | BOARD_CONFIRMED | `fimc-is-cis-3j1-setA.h:5972` `sensor_3j1_pllinfo_A_1616x768_30fps:7948` |
| 3J1-A18 | 1104×1104 | 1.22 | 30 | 30.04 | 1:1 | 0x0900=0x122 | continuous candidate | RAW10 (module for A); B UNKNOWN | 4 lanes × 1807 Mb/s; CSI_MODE_VC_ONLY; PD_MOD3 | Source candidate | BOARD_CONFIRMED | `fimc-is-cis-3j1-setA.h:6302` `sensor_3j1_pllinfo_A_1104x1104_30fps:7956` |
| 3J1-A11 | 912×684 | 0.62 | 120 | 120.45 | 4:3 | 0x0900=0x244 | special/qualification needed | RAW10 (module for A); B UNKNOWN | 4 lanes × 1807 Mb/s; CSI_MODE_VC_ONLY; PD_NONE | Source candidate | BOARD_CONFIRMED | `fimc-is-cis-3j1-setA.h:3893` `sensor_3j1_pllinfo_A_912x684_120fps:7924` |
| 3J1-B00 | 2608×1960 | 5.11 | 30 | UNKNOWN | 326:245 | UNKNOWN | continuous candidate | RAW10 (module for A); B UNKNOWN | UNKNOWN for this board | Source candidate | SENSOR_SOURCE_CONFIRMED; board variant NOT ESTABLISHED | `fimc-is-cis-3j1-setB.h:19` `sensor_3j1_pllinfo_B_2608x1960_30fps:667` |
| 3J1-B02 | 1304×980 | 1.28 | 30 | UNKNOWN | 326:245 | UNKNOWN | continuous candidate | RAW10 (module for A); B UNKNOWN | UNKNOWN for this board | Source candidate | SENSOR_SOURCE_CONFIRMED; board variant NOT ESTABLISHED | `fimc-is-cis-3j1-setB.h:147` `sensor_3j1_pllinfo_B_1304x980_30fps:682` |
| 3J1-B03 | 1304×980 | 1.28 | 15 | UNKNOWN | 326:245 | UNKNOWN | continuous candidate | RAW10 (module for A); B UNKNOWN | UNKNOWN for this board | Source candidate | SENSOR_SOURCE_CONFIRMED; board variant NOT ESTABLISHED | `fimc-is-cis-3j1-setB.h:278` `sensor_3j1_pllinfo_B_1304x980_15fps:697` |
| 3J1-B04 | 1304×980 | 1.28 | 7 | UNKNOWN | 326:245 | UNKNOWN | continuous candidate | RAW10 (module for A); B UNKNOWN | UNKNOWN for this board | Source candidate | SENSOR_SOURCE_CONFIRMED; board variant NOT ESTABLISHED | `fimc-is-cis-3j1-setB.h:409` `sensor_3j1_pllinfo_B_1304x980_7fps:712` |
| 3J1-B01 | 652×488 | 0.32 | 112 | UNKNOWN | 163:122 | UNKNOWN | continuous candidate | RAW10 (module for A); B UNKNOWN | UNKNOWN for this board | Source candidate | SENSOR_SOURCE_CONFIRMED; board variant NOT ESTABLISHED | `fimc-is-cis-3j1-setB.h:540` `sensor_3j1_pllinfo_B_652x488_112fps:727` |

### Timing and bandwidth

| Mode ID | PCLK used (Hz) | Frame lines | Line clocks | MP/s nominal | RAW10 payload MB/s | Packed/frame MiB | RAW16/frame MiB |
|---|---:|---:|---:|---:|---:|---:|---:|
| 3J1-A00 | 807720000 | 2864 | 9384 | 299.4 | 374.3 | 11.90 | 19.04 |
| 3J1-A01 | 807720000 | 2864 | 9384 | 224.6 | 280.7 | 8.92 | 14.28 |
| 3J1-A02 | 807720000 | 2372 | 11328 | 265.7 | 332.1 | 10.56 | 16.89 |
| 3J1-A03 | 807720000 | 2062 | 13032 | 223.8 | 279.7 | 8.89 | 14.23 |
| 3J1-A04 | 807720000 | 2864 | 9384 | 195.0 | 243.8 | 7.75 | 12.40 |
| 3J1-A05 | 807720000 | 2372 | 11328 | 174.4 | 218.0 | 6.93 | 11.09 |
| 3J1-A06 | 807720000 | 2062 | 13032 | 147.4 | 184.3 | 5.86 | 9.37 |
| 3J1-A07 | 807720000 | 2864 | 9384 | 146.3 | 182.8 | 5.81 | 9.30 |
| 3J1-A08 | 806000000 | 1431 | 18752 | 74.9 | 93.6 | 2.97 | 4.76 |
| 3J1-A09 | 806000000 | 1222 | 5480 | 267.2 | 334.0 | 2.65 | 4.25 |
| 3J1-A10 | 812200000 | 1251 | 2704 | 534.4 | 668.0 | 2.65 | 4.25 |
| 3J1-A11 | 807240000 | 746 | 8984 | 74.9 | 93.6 | 0.74 | 1.19 |
| 3J1-A12 | 807720000 | 2864 | 9384 | 299.4 | 374.3 | 11.90 | 19.04 |
| 3J1-A13 | 807720000 | 2372 | 11328 | 265.7 | 332.1 | 10.56 | 16.89 |
| 3J1-A14 | 806000000 | 1431 | 18752 | 74.9 | 93.6 | 2.97 | 4.76 |
| 3J1-A15 | 806000000 | 1431 | 18752 | 48.8 | 60.9 | 1.94 | 3.10 |
| 3J1-A16 | 806000000 | 1431 | 18752 | 43.8 | 54.8 | 1.74 | 2.79 |
| 3J1-A17 | 806000000 | 1431 | 18752 | 37.2 | 46.5 | 1.48 | 2.37 |
| 3J1-A18 | 806000000 | 1431 | 18752 | 36.6 | 45.7 | 1.45 | 2.32 |
| 3J1-A19 | 812000000 | 2856 | 4736 | 598.9 | 748.6 | 11.90 | 19.04 |
| 3J1-A20 | 812000000 | 2856 | 4736 | 531.4 | 664.2 | 10.56 | 16.89 |
| 3J1-A21 | 807720000 | 2864 | 9384 | 213.0 | 266.3 | 8.46 | 13.54 |
| 3J1-B00 | UNKNOWN | 2040 | 2920 | 153.4 | 191.7 | 6.09 | 9.75 |
| 3J1-B01 | UNKNOWN | 568 | 2820 | 35.6 | 44.5 | 0.38 | 0.61 |
| 3J1-B02 | UNKNOWN | 1060 | 5650 | 38.3 | 47.9 | 1.52 | 2.44 |
| 3J1-B03 | UNKNOWN | 2010 | 2820 | 19.2 | 24.0 | 1.52 | 2.44 |
| 3J1-B04 | UNKNOWN | 4300 | 2820 | 8.9 | 11.2 | 1.52 | 2.44 |

## 7. Front Auxiliary — S5K4HA

Mode IDs use sensor, setfile variant, and pointer-array index. A board confirmation requires matching `config_module_4ha` geometry and nominal FPS. SetB is sensor-source evidence only. RAW10 for A is the module VC0 declaration; B requires variant confirmation. Binning column shows the raw 0x0900 register only when found, without claiming an unsupported interpretation.

| Mode ID | Native Resolution | MP | Nominal FPS | Calculated FPS | Aspect Ratio | Binning/Crop | Continuous/Burst | RAW Format | MIPI Configuration | Nuxel Status | Evidence Classification | Source Reference |
|---|---:|---:|---:|---:|---:|---|---|---|---|---|---|---|
| 4HA-A00 | 3104×2326 | 7.22 | 24 | 24.00 | 1552:1163 | 0x0900=0x0 | continuous candidate | RAW10 (module for A); B UNKNOWN | 2 lanes × 977 Mb/s; CSI_MODE_VC_ONLY; PD_NONE | M22 stream-defined; physical qualification not established here | SENSOR_SOURCE_CONFIRMED; module declaration DISCREPANCY | `fimc-is-cis-4ha-setA.h:82` `sensor_4ha_pllinfo_A_3104x2326_24fps:458` |
| 4HA-A01 | 2744×2056 | 5.64 | 30 | 30.01 | 343:257 | 0x0900=0x0 | continuous candidate | RAW10 (module for A); B UNKNOWN | 2 lanes × 977 Mb/s; CSI_MODE_VC_ONLY; PD_NONE | M22 table entry; stream disabled | BOARD_CONFIRMED | `fimc-is-cis-4ha-setA.h:136` `sensor_4ha_pllinfo_A_2744x2056_30fps:466` |
| 4HA-A03 | 3104×1746 | 5.42 | 30 | 30.04 | 16:9 | 0x0900=0x0 | continuous candidate | RAW10 (module for A); B UNKNOWN | 2 lanes × 977 Mb/s; CSI_MODE_VC_ONLY; PD_NONE | M22 table entry; stream disabled | BOARD_CONFIRMED | `fimc-is-cis-4ha-setA.h:244` `sensor_4ha_pllinfo_A_3104x1746_30fps:482` |
| 4HA-A02 | 3104×1746 | 5.42 | 24 | 24.07 | 16:9 | 0x0900=0x0 | continuous candidate | RAW10 (module for A); B UNKNOWN | 2 lanes × 977 Mb/s; CSI_MODE_VC_ONLY; PD_NONE | M22 table entry; stream disabled | BOARD_CONFIRMED | `fimc-is-cis-4ha-setA.h:190` `sensor_4ha_pllinfo_A_3104x1746_24fps:474` |
| 4HA-A05 | 2328×2328 | 5.42 | 24 | 24.07 | 1:1 | 0x0900=0x0 | continuous candidate | RAW10 (module for A); B UNKNOWN | 2 lanes × 977 Mb/s; CSI_MODE_VC_ONLY; PD_NONE | M22 table entry; stream disabled | BOARD_CONFIRMED | `fimc-is-cis-4ha-setA.h:352` `sensor_4ha_pllinfo_A_2328x2328_24fps:498` |
| 4HA-A04 | 3104×1472 | 4.57 | 24 | 24.07 | 97:46 | 0x0900=0x0 | continuous candidate | RAW10 (module for A); B UNKNOWN | 2 lanes × 977 Mb/s; CSI_MODE_VC_ONLY; PD_NONE | M22 table entry; stream disabled | BOARD_CONFIRMED | `fimc-is-cis-4ha-setA.h:298` `sensor_4ha_pllinfo_A_3104x1472_24fps:490` |
| 4HA-A06 | 768×576 | 0.44 | 120 | 120.12 | 4:3 | 0x0900=0x1 | special/qualification needed | RAW10 (module for A); B UNKNOWN | 2 lanes × 977 Mb/s; CSI_MODE_VC_ONLY; PD_NONE | M22 stream-defined; physical qualification not established here | BOARD_CONFIRMED | `fimc-is-cis-4ha-setA.h:405` `sensor_4ha_pllinfo_A_768x576_120fps:506` |
| 4HA-B00 | 3264×2448 | 7.99 | 30 | 30.09 | 4:3 | 0x0900=0x0 | continuous candidate | RAW10 (module for A); B UNKNOWN | UNKNOWN for this board | Source candidate | SENSOR_SOURCE_CONFIRMED; board variant NOT ESTABLISHED | `fimc-is-cis-4ha-setB.h:62` `sensor_4ha_pllinfo_B_3264x2448_30fps:442` |
| 4HA-B01 | 3264×1836 | 5.99 | 30 | 30.09 | 16:9 | 0x0900=0x0 | continuous candidate | RAW10 (module for A); B UNKNOWN | UNKNOWN for this board | Source candidate | SENSOR_SOURCE_CONFIRMED; board variant NOT ESTABLISHED | `fimc-is-cis-4ha-setB.h:114` `sensor_4ha_pllinfo_B_3264x1836_30fps:450` |
| 4HA-B03 | 2448×2448 | 5.99 | 30 | 30.09 | 1:1 | 0x0900=0x0 | continuous candidate | RAW10 (module for A); B UNKNOWN | UNKNOWN for this board | Source candidate | SENSOR_SOURCE_CONFIRMED; board variant NOT ESTABLISHED | `fimc-is-cis-4ha-setB.h:219` `sensor_4ha_pllinfo_B_2448x2448_30fps:466` |
| 4HA-B02 | 3264×1588 | 5.18 | 30 | 30.09 | 816:397 | 0x0900=0x0 | continuous candidate | RAW10 (module for A); B UNKNOWN | UNKNOWN for this board | Source candidate | SENSOR_SOURCE_CONFIRMED; board variant NOT ESTABLISHED | `fimc-is-cis-4ha-setB.h:167` `sensor_4ha_pllinfo_B_3264x1588_30fps:458` |
| 4HA-B05 | 1632×1224 | 2.00 | 60 | 60.24 | 4:3 | 0x0900=0x1 | continuous candidate | RAW10 (module for A); B UNKNOWN | UNKNOWN for this board | Source candidate | SENSOR_SOURCE_CONFIRMED; board variant NOT ESTABLISHED | `fimc-is-cis-4ha-setB.h:331` `sensor_4ha_pllinfo_B_1632x1224_60fps:482` |
| 4HA-B04 | 1632×1224 | 2.00 | 30 | 30.09 | 4:3 | 0x0900=0x1 | continuous candidate | RAW10 (module for A); B UNKNOWN | UNKNOWN for this board | Source candidate | SENSOR_SOURCE_CONFIRMED; board variant NOT ESTABLISHED | `fimc-is-cis-4ha-setB.h:279` `sensor_4ha_pllinfo_B_1632x1224_30fps:474` |
| 4HA-B06 | 800×600 | 0.48 | 120 | 120.47 | 4:3 | 0x0900=0x1 | special/qualification needed | RAW10 (module for A); B UNKNOWN | UNKNOWN for this board | Source candidate | SENSOR_SOURCE_CONFIRMED; board variant NOT ESTABLISHED | `fimc-is-cis-4ha-setB.h:391` `sensor_4ha_pllinfo_B_800x600_120fps:490` |

### Timing and bandwidth

| Mode ID | PCLK used (Hz) | Frame lines | Line clocks | MP/s nominal | RAW10 payload MB/s | Packed/frame MiB | RAW16/frame MiB |
|---|---:|---:|---:|---:|---:|---:|---:|
| 4HA-A00 | 278200000 | 2375 | 4880 | 173.3 | 216.6 | 8.61 | 13.77 |
| 4HA-A01 | 278200000 | 2138 | 4336 | 169.2 | 211.6 | 6.73 | 10.76 |
| 4HA-A02 | 278200000 | 2368 | 4880 | 130.1 | 162.6 | 6.46 | 10.34 |
| 4HA-A03 | 278200000 | 1898 | 4880 | 162.6 | 203.2 | 6.46 | 10.34 |
| 4HA-A04 | 278200000 | 2368 | 4880 | 109.7 | 137.1 | 5.45 | 8.71 |
| 4HA-A05 | 278200000 | 2368 | 4880 | 130.1 | 162.6 | 6.46 | 10.34 |
| 4HA-A06 | 278200000 | 628 | 3688 | 53.1 | 66.4 | 0.53 | 0.84 |
| 4HA-B00 | 280800000 | 2530 | 3688 | 239.7 | 299.6 | 9.53 | 15.24 |
| 4HA-B01 | 280800000 | 2530 | 3688 | 179.8 | 224.7 | 7.14 | 11.43 |
| 4HA-B02 | 280800000 | 2530 | 3688 | 155.5 | 194.4 | 6.18 | 9.89 |
| 4HA-B03 | 280800000 | 2530 | 3688 | 179.8 | 224.7 | 7.14 | 11.43 |
| 4HA-B04 | 280800000 | 2530 | 3688 | 59.9 | 74.9 | 2.38 | 3.81 |
| 4HA-B05 | 280800000 | 1264 | 3688 | 119.9 | 149.8 | 2.38 | 3.81 |
| 4HA-B06 | 280800000 | 632 | 3688 | 57.6 | 72.0 | 0.57 | 0.92 |

### Intermediate 60 FPS and Ultrawide Field-of-View Investigation

SetA has no 60 FPS pointer slot. SetB has 1632×1224 at nominal 60 FPS with a populated register array and PLL, but the board DTS selects setA. The setB 1640×924 60 FPS declaration is an empty array and is not in the active setB pointer list: it is **not a confirmed mode**. Exact 1920×1080 60 and 1280×720 60 are absent from both active 4HA pointer lists. SetB 1632×1224 is the closest evidenced intermediate 60 FPS geometry, conditional on module compatibility. Its 0x0344-0x034B crop is 8..3271 by 8..2455, the same span as setB full 3264×2448; 0x0900=0x01 and 0x0901=0x22 indicate a 2×2 binning configuration. Thus it appears to preserve the setB full-mode field, but optical FOV on the mounted setA module remains unmeasured and cannot be transferred from setB. SetA 2744×2056 at 30 FPS is a practical intermediate candidate, although it uses a smaller center region than 3104×2326 based on register start/end. The 4HA setA first-mode discrepancy is material: module `config_module_4ha` says 3104×2326 @30, while setA name and PLL calculate about 24 FPS. Treat it as ~24 FPS pending actual cadence measurement.

## 8. Hardware Controls and Special Capabilities

The board module tables declare PD_MOD3 for 2L4 and 3J1, PD_NONE for 3P9 and 4HA, with mode-dependent PD_NONE on high-speed 2L4; inspect individual rows and module VC tables for 3M3. Sensor CIS drivers provide exposure and gain operations; these are sensor controls. Rear main and tele autofocus/OIS require separate actuator/stabilizer driver and module/EEPROM evidence; do not infer them from CIS modes. Flash/torch are separate board nodes (`beyond2lte_eur_open_26-camera-merged.dts`, `fimc-is-flash-gpio` and `s2mpb02`). AWB, EIS, HDR synthesis and lens corrections are ISP/userspace or calibration matters unless a mode explicitly defines sensor HDR. Hardware flip register 0x0101 appears in setfiles; Bayer order must be reconciled with CIS `bayer_order` and native ISP before Mission 24 exposes mirror controls. Physical FOV, OIS performance, focus accuracy, temperature readout, test-pattern support, and complete EEPROM calibration mapping remain unverified here.

Board control cross-check (`beyond2lte_eur_open_26-camera-merged.dts:2483-2687`):

| Camera | Separate AF entry | Separate OIS entry | Flash entry | Interpretation |
|---|---|---|---|---|
| 2L4 rear main | product 0x12 | product 0x64 plus reset/MCU | product 0x0b | Board declares AF, OIS and flash controllers; operation needs driver and calibration checks. |
| 3P9 rear ultrawide | product 0x64 | product 0x64 | product 0x0b | Product code 0x64 appears to be a placeholder/none; do not claim AF/OIS merely because subnodes exist. |
| 3M3 rear tele | product 0x12 | product 0x64 plus reset | product 0x0b | AF and OIS supply/routing evidence; exact enabled driver and physical behavior require confirmation. |
| 3J1 front main | product 0x12 | product 0x64 | product 0x64 | Front AF declared; front OIS/flash not established. |
| 4HA front aux | product 0x64 | product 0x64 | product 0x64 | No source-backed AF/OIS/flash claim. |

The `product_name` values need enumeration definitions before they can prove a controller model. Sensor exposure/gain are distinct from automatic exposure and white-balance algorithms. No sensor-register table alone proves AWB, EIS or HDR image fusion.

## 9. Receiver, Processing and Encoding Constraints

Module configuration provides lane count/rate and RAW10 VC information for setA. Theoretical minimum image payload = width × height × 10 bits × FPS; packed frame = width × height × 1.25 bytes, unpacked RAW16 = width × height × 2 bytes. Actual MIPI wire demand includes packets, blanking and safety margin; the timing table does not prove receiver headroom. The receiver, FIMC-IS processing, GPU DMA-BUF, display preview and MFC encoder are independent ceilings. In particular 2L4 4032×2268 @60 does not prove 3840×2160 encoded @60. `docs/camera/mission22-sensor-mode-timing.md` gives prior 2L4 ×4 timing convention and buffer estimates. MFC firmware filenames/compatibility and H.264/H.265 limits require a separate validated firmware and driver capability trace. The Nuxel firmware manifest (`firmware/s10plus/manifest.yml:244-267`) names `mfc_fw.bin`, size 685832, SHA-256 `f3802d34524f5919c16505c03b4cbfe184963f98787feed6232b643bda68b55f`, from `Linux4/proprietary_vendor_samsung` commit `05c9ef8f16e0ad5ab274e408c120dfd99fd5c628`, expected IP `0x1300`. The driver requests this filename (`drivers/media/platform/exynos/mfc/mfc_common.h:71`, `mfc_buf.c:568-631`). The blob was not present among the five local camera setfile files, and manifest provenance does not prove runtime compatibility. No firmware was loaded. The source checkout commit is `f7194c1d15eded1c2a1a4dc63825b26103435cc0`; the source is a patched working tree, so stock-only claims require checking against that pinned revision and any local patch diffs.

## 10. Samsung Application Modes Versus Native Hardware Modes

The module and setfile pointer lists establish native configurations, including live-focus and special high-speed paths. They do not prove which Android camera characteristics or Samsung application profiles advertise each mode. `EX_LIVEFOCUS`, `EX_DUALFPS_960/480`, and `EX_DRAMTEST` in module arrays identify special routing, not ordinary continuous recording. No Android HAL dependency is recommended for Nuxel.

## 11. Existing Nuxel Implementation Versus Discoverable Hardware

Nuxel base revision `7be9007784ecf895db28a773cb86fc6f9272eb94`; M22 worktree revision `3dce74b14fbb0dd045aeacb4eefd6cd9606a8822`. Other worktrees were read-only and may change independently. `drivers/s10-camera-v4l2/s5k-cis.c` contains native mode definitions, including several 4HA setA modes. Historical acceptance documents in M22 `docs/camera/mission0*-*acceptance.md` and `mission22-maximum-capabilities-acceptance.md` are historical evidence only. The M22 native arrays contain 2L4 three modes, 3P9 two, 3M3 two, 3J1 two and 4HA seven; only the 4HA first and last are marked STREAM, while its five intermediate modes are table entries with streaming disabled. The 2L4 full 4032×3024 mode is ENUM-only. Historical acceptance documents require artifact-level review before any row is promoted to NUXEL_PHYSICALLY_VERIFIED. Other source entries need implementation and physical qualification checks. Current deployed status was not accessed.

## 12. Recommended Mission 24 Camera Profiles

| Sensor | Balanced | Performance | Maximum Quality | High-resolution Video | Slow Motion | Low Power | Pro / Custom |
|---|---|---|---|---|---|---|---|
| S5K2L4 | 2016×1512 @30 | 4032×2268 @60 (pipeline-dependent) | 4032×3024 @30 | 4032×2268 @60 sensor only | 2016×1134 @240 special | 2016×1512 @30 | All board-confirmed modes after qualification |
| S5K3P9 | 2304×1728 @60 | 2304×1728 @60 | 4608×3456 @30 | 4608×2592 @30 pipeline-dependent | 1152×864 @112 | 2304×1296 @60 | All board-confirmed modes after qualification |
| S5K3M3 | 2016×1512 @30 | 1920×1080 @60 | 4032×3024 @30 | 4032×2268 @30 pipeline-dependent | 1344×756 @120 | 2016×1512 @30 | All board-confirmed modes after qualification |
| S5K3J1 | 1824×1368 @30 | 3968×2232 @60 (verify board/pipeline) | 3648×2736 @30 | 3968×2232 @60 sensor only | 1988×1120 @240 | 1472×1104 @30 | All board-confirmed modes after qualification |
| S5K4HA | 2744×2056 @30 | 768×576 @120 high-speed only | 3104×2326 @24 | 3104×1746 @30 pipeline-dependent | 768×576 @120 | 2744×2056 @30 | All board-confirmed modes after qualification |

These are proposed profiles, not production exposure or acceptance. Preserve existing modes; allow independent preview/photo/video selection. A maximum-resolution still may require a temporary setfile switch followed by restoration of preview. Front aux setB 60 FPS must stay hidden until module identity and compatibility are proved.

## 13. Consolidated Kernel and Firmware Implementation Checklist

1. For M22, compare each setA pointer index and module receiver VC/PD configuration against native `s5k-cis.c` and firmware container; add missing full and intermediate modes with exact source timing. Group compatible CIS/module/receiver additions in one kernel candidate.
2. For M23, retain 4HA setA, add missing 2744×2056 @30 and 3104×1746 @30 in userspace where existing native firmware tables already contain exact timing. Investigate setB 1632×1224 @60 only after module revision/EEPROM and board routing prove compatibility; no speculative transplant.
3. For M24, mode/profile selectors, mirror transforms and sensor-mode restore state largely belong in userspace. A new sensor register or module table requires a compatible module or kernel build, but a module update is not automatically a TWRP flash. Determine runtime module replacement compatibility before proposing kernel image flash.
4. M21 GPU/DMA-BUF integration and a validated MFC firmware/encoder path are prerequisites for some high-rate preview and encoded recording goals, independent of setfile support.

## 14. Safety and Physical Qualification Requirements

For each proposed mode, verify exact setfile selection, clocks, lanes, VC, PD routing, buffer allocation, frame cadence, exposure/gain behavior, thermal stability, mode-switch recovery and suspend/resume. High-speed/DRAM special modes require separate burst semantics. Qualify preview, RAW capture and encoder separately. Do not overclock, raise voltage, invent PLL/MIPI settings or bypass thermal protection. No deployment was performed.

## 15. Unresolved Questions and Missing Evidence

- Matching source archive for the pinned Linux4 checkout inside `packs` was not found; source checkout provenance is recorded in README-toolchain.
- Exact stock Samsung Android application and CameraCharacteristics mode advertisement was not decoded from vendor images.
- Board-mounted 4HA module revision compatibility with setB is not established; setB 60 FPS is sensor-source evidence only.
- 4HA setA 3104×2326 module @30 versus setfile/PLL ~24 discrepancy needs measured cadence.
- Exact optical FOV of both front modules and crop-relative calibrated FOV remain unknown.
- Complete per-mode exposure/gain limits, OIS/AF actuator mapping, EEPROM data, HDR behavior, MFC firmware compatibility and end-to-end encode ceilings remain to be established.

## 16. Source Reference Index

All file paths below are relative to `/Users/wicked/x/nuxel`; `K` abbreviates `kernel/s10plus/.build/src/drivers/media/platform/exynos/fimc-is2/sensor/module_framework`. Each table row cites its exact header basename, declaration line and PLL declaration.

| Sensor | SetA SHA-256 | SetB SHA-256 | Board module |
|---|---|---|---|
| 2L4 | `858bcedcff68dcd4671a09234a959a36a82ded6b5903ca6f07fa448c95362c7b` | `8af1ac7c6123ee41147c0c60f0e8bae633e72c444c13a1beaa77473c06d059c6` | `K/modules/fimc-is-device-module-2l4.c` |
| 3P9 | `59e9e8cb37226cf3b25400e3180f6a0ab8d96ceada3164a0b3fa5a89156afac5` | `0b505b238cab7d1adf376673c07fc941a50e23614071770646bc7406c72a8c2f` | `K/modules/fimc-is-device-module-3p9.c` |
| 3M3 | `f1f2c003e0dee60525a6b5bfe35a17a06969d56aa090102f5479fb0ab6130c34` | `748a49828ae74e1dc38ddd656c3d2e28e2c59c7c3b12ac055063fdd5ed22460c` | `K/modules/fimc-is-device-module-3m3.c` |
| 3J1 | `400fb51211eea00dc9d99c93657d750e72d4f9a156ba7f134a9770374badffe2` | `1e66fd5fdcbedf53dc3c75490ad57e1bb16b2172286b45b9ca42d8643d4d359a` | `K/modules/fimc-is-device-module-3j1.c` |
| 4HA | `1251d34578f6bcbc08e79e3eb910b53e5279d9841217eee066235a31531dd797` | `bb2719635c3cc1f097a62ed4aeb4e05bb9f419b7d61d650ab6004e7a7dd2d4ad` | `K/modules/fimc-is-device-module-4ha.c` |

Additional chain: `kernel/s10plus/README-toolchain.md:24-31`; `kernel/s10plus/dts/merged/beyond2lte_eur_open_26-camera-merged.dts:2483-2651,3360-3576`; `K/cis/fimc-is-cis-4ha.c:2035-2105`; stock firmware archives `packs/SAMFW.COM_SM-G975F_TNL_G975FXXS9DTK9_fac/AP_G975FXXS9DTK9_CL20034833_QB35905779_REV01_user_low_ship_meta_OS10.tar.md5` and `packs/G975FXXSEFUL1-analysis/files/AP_G975FXXSEFUL1_CL22340597_QB46766494_REV01_user_low_ship_meta_OS11.tar.md5`. Firmware archives were inventoried, not interpreted as mode tables.

## 17. Forensic Completeness Audit

Second pass: re-enumerated all ten compiled `setfiles_A/B` pointer arrays and paired them by index with PLL pointer arrays. Enumerated all five board `config_module_*` arrays independently; compared width, height and nominal FPS. Omitted empty 4HA B declarations (1640×1228 7/15, 1640×924 60, 816×604 115) because the active pointer list excludes them. Preserved distinct 2L4 SSM 480/960 paths and 3J1 PD/nonPD variants where pointers differ. Identified the 4HA A module first-mode FPS contradiction; it remains a documented discrepancy. The first automated timing draft incorrectly selected the MIPI data-rate field as compact PLL PCLK (and omitted an arithmetic `*4` in 3J1), causing implausible 2L4/3M3 and unknown 3J1 FPS. Manual checks against 2L4 4032×2268, 3P9 4608×3456 and 4HA B 1632×1224 corrected the parser; all tables were regenerated. Two 2L4 DRAM test sections had PLL pointer names suggesting AEB factory paths; they were reclassified as partial, not board-confirmed operating modes. SetB modes were kept separate from board-confirmed counts. Calculated FPS uses compact PLL pclk divided by frame and line counts (2L4 driver scales both pclk and line count by four, cancelling), and the 3P9 PLL divider/multiplier path; calculated figures are arithmetic checks, not measurements.

## 18. Final SHERLONQ WOLMES Verdict

Status: `SHERLONQ_PRE24_COMPLETE_WITH_SOURCE_GAPS`. The source inventory supports 73 setA pointer entries (71 operational configurations after excluding two 2L4 DRAM test sections) and 50 setB variant entries. There are 70 board-confirmed operating configurations and 55 setA operating configurations absent from the inspected M22 native mode arrays. The front auxiliary setB intermediate 60 FPS mode is a useful new lead, but is not certified for this rev26 handset. Kernel changes should be consolidated only after exact native implementation comparison and module compatibility checks. No mode became physically qualified in this offline investigation.

### CSI WoNQ Division — Forensic Hardware Certification

Investigator: Solarflare. Operation: Five Eyes Intelligence. Target: Samsung Galaxy S10+ Exynos 9820. Certification authority: SherloNQ Wolmes. Certification grade: **Q++ CONDITIONAL**. Certification verdict: `SHERLONQ_WOLMES_APPROVED=YES` for offline investigation with documented source limitations; this is an internal fictional self-assessment, not an external audit.

| Gate | Result |
|---|---|
| 01 | PASS_WITH_DOCUMENTED_SOURCE_GAPS |
| 02 | PASS_WITH_DOCUMENTED_SOURCE_GAPS |
| 03 | PASS_WITH_DOCUMENTED_SOURCE_GAPS |
| 04 | PASS_WITH_DOCUMENTED_SOURCE_GAPS |
| 05 | PASS_WITH_DOCUMENTED_SOURCE_GAPS |
| 06 | PASS_WITH_DOCUMENTED_SOURCE_GAPS |
| 07 | PASS_WITH_DOCUMENTED_SOURCE_GAPS |
| 08 | PASS_WITH_DOCUMENTED_SOURCE_GAPS |
| 09 | PASS_WITH_DOCUMENTED_SOURCE_GAPS |
| 10 | PASS_WITH_DOCUMENTED_SOURCE_GAPS |
| 11 | PASS_WITH_DOCUMENTED_SOURCE_GAPS |
| 12 | PASS_WITH_DOCUMENTED_SOURCE_GAPS |

Handset access: ZERO. Reboots: ZERO. TWRP flashes: ZERO. Implementation files modified: ZERO.


# PART II — CSI WoNQ DIVISION ROUND TWO: PRE24B FORENSIC SUPPLEMENT

Append-only boundary: original 69,400 bytes / 442 lines; SHA-256 `c91f3469e73194fe69580345de96fe3661f241e3b222a0205d753345a3707ca7`; final original numbered section 18. Original bytes are retained verbatim. This supplement records offline evidence only. “Source authorized” never means deployed or physically qualified.

## 19. PRE24B — Stock Samsung Vendor Forensics

Both exact-target retained images were opened as ext4 filesystems offline: `packs/SAMFW.COM_SM-G975F_TNL_G975FXXS9DTK9_fac/vendor.img.lz4` (decompressed Android sparse image, then converted to ext4) and `packs/G975FXXSEFUL1-analysis/files/vendor.raw.img` (ext4). DTK9 is Android 10; FUL1 Android 11. The inspected internal files are `etc/media_profiles_V1_0.xml`, `etc/media_codecs.xml`, `firmware/mfc_fw.bin`, five `firmware/setfile_*.bin`, `lib64/libexynoscamera3.so`, and `lib64/hw/camera.exynos9820.so`. Archive listing confirms the HAL files and proprietary processing libraries; their CameraCharacteristics arrays were not decoded. Profiles XML has identical SHA-256 `94e0e442595351f1a35fc828c4c2efdb44a21159024d174c9c20aa268e08cc84` in both releases. This is Android encoder profile evidence, not native readout or Samsung app exposure.

| Android camera ID in both stock XMLs | Advertised standard H.264 recording dimensions/FPS | Physical sensor mapping |
|---|---|---|
| 0 | 3840×2160, 1920×1080, 1280×720, 720×480, 320×240, 176×144, all 30 | Not proven by profiles XML alone |
| 1 | 1920×1080, 1280×720, 720×480, 320×240, 176×144, all 30 | Not proven by profiles XML alone |
| 2 | 3840×2160, 1920×1080, 1280×720, 720×480, 320×240, 176×144, all 30 | Not proven by profiles XML alone |
| 3 | 1920×1080, 1280×720, 720×480, 320×240, 176×144, all 30 | Not proven by profiles XML alone |

The XML does not list still/preview/RAW stream combinations, AE FPS ranges, high-speed camera2 configurations, OIS, EIS, autofocus, flash, burst, or logical-to-physical mapping. Permission XML files (`etc/permissions/android.hardware.camera.{raw,autofocus,flash-autofocus,front}.xml`) assert device-level features only. The proprietary `lib64/libexynoscamera3.so` and `lib64/hw/camera.exynos9820.so` were inventoried, not decoded to per-camera static metadata; this is a material remaining offline task. Output profiles may involve ISP crop or scale; none authorize an identically sized sensor register mode.

## 20. PRE24B — Autofocus, PDAF and Native Hardware Controls

`kernel/s10plus/.build/src/drivers/media/platform/exynos/fimc-is2/include/exynos-fimc-is-sensor.h:163-187,223-227` proves `ACTUATOR_NAME_AK737X=18 (0x12)`, `ACTUATOR_NAME_NOTHING=100 (0x64)`, and `OIS_NAME_NOTHING=100`; Section 8’s tentative placeholder conclusion is now a confirmed enum mapping. Matching rev26 DTS lines 2483-2687 and I²C child nodes 3486-3499,3597-3600 declare AK737X for 2L4, 3M3, 3J1. These declarations do not establish autofocus operation or calibrated range. Flash `0x0b` routes rear 2L4/3M3/3P9 to `fimc-is-flash-gpio` with `s2mpb02`; front `0x64` is no flash product. PDAF module definitions: 2L4 and 3J1 PD_MOD3; 3P9 and 4HA PD_NONE; 3M3 requires VC-specific audit. Manual exposure/gain/frame length are distinct from AF/AE algorithms. Nuxel `drivers/s10-camera-v4l2/s5k-cis.c` exposes exposure/gain controls but an actuator, PDAF processing, and flash application path need separate proof.

| Physical camera | AF board product | PDAF source | Flash routing | Native control disposition |
|---|---|---|---|---|
| 2L4 main | AK737X, I²C ch 1 | PD_MOD3, mode dependent | rear S2MPB02 | Actuator calibration/driver and VC pipeline unqualified |
| 3P9 ultrawide | NOTHING | PD_NONE | rear S2MPB02 | Fixed focus per board enum; no AF authority |
| 3M3 tele | AK737X, I²C ch 3 | VC audit pending | rear S2MPB02 | AF and OIS MCU/calibration unqualified |
| 3J1 front | AK737X, I²C ch 5 | PD_MOD3 | NOTHING | AF calibration and PDAF pipeline unqualified |
| 4HA front aux | NOTHING | PD_NONE | NOTHING | Fixed focus per board enum |

## 21. PRE24B — OIS, EIS and HDR Hardware Intelligence

The DTS OIS child `product_name=0x64` is **none** for all five; Section 8’s implication of a declared OIS controller is superseded. The rear main and tele instead declare an OIS **MCU** `product_name=1`, address `0x51`, on I²C channels 1 and 3 plus shared reset (DTS 2500-2571, 3385-3391). This is separate positive board evidence for an OIS subsystem, with real device identity, firmware, factory calibration and operating modes unresolved. The source also contains RUMBA S4/S6 drivers, but their existence alone does not identify this board MCU. EIS needs motion samples, synchronized timestamps, overscan/crop and processing; no sensor setfile alone implements EIS. Native HDR/AEB must be tied to a specific setfile and VC path; DRAM/AEB factory sections 2L4-A18/A19 remain special, not ordinary HDR. Stock `libMultiFrameProcessing20*` and `libLocalTM*` prove proprietary processing components exist, not exact per-camera HDR behavior. M21/GPU may improve EIS/HDR processing but cannot substitute calibration or timing proof.

## 22. PRE24B — EEPROM, Module Identity and Factory Optical Calibration

Rev26 DTS provides three EEPROM nodes and shared ROM IDs: rear `rear_eeprom@50` (main and tele, ROM 0), `rear2_eeprom@51` (ultrawide, ROM 2), `front_eeprom@51` (front main and aux, ROM 1), at lines 3422-3632. These are unit-specific stores; source offsets are layout declarations, never actual unit values. Main rear header module ID `0xae`, sensor ID `0xb8`, AWB master/module `0x7450/0x7474`, main AF macro/D50/pan `0x7430/0x7428/0x7424`, tele sensor2 ID `0xc8`, tele AWB `0xae60/0xae84`, tele AF `0xae38/0xae34`, OIS calibration address list at 3543. Rear2 header module/sensor IDs `0xae/0xb8`, AWB `0x2200/0x2224`. Front header module/sensor IDs `0xae/0x70`, front aux sensor2 ID `0x80`, AWB `0x1a40/0x1a4c`, AF macro/pan `0x1a20/0x1a14`; front dualcal block `0x3500` and tilt list at 3630-3632. M12 needs validated AWB/shading/geometry; M23 needs front sensor2 identity and tilt/FOV; M22 AF/OIS and M24 optics controls need calibration integration. Later non-destructive retrieval: export raw ROM via a known read-only interface, hash entire dump, validate declared length/checksums and IDs against matching layout, retain private unit-specific data, compare module identity with board revision; never write EEPROM.

## 23. PRE24B — Exynos9820 MFC Hardware Encoder Intelligence

The earlier manifest’s `mfc_fw.bin` 685,832-byte SHA-256 `f3802d34524f5919c16505c03b4cbfe184963f98787feed6232b643bda68b55f` is independently **confirmed in FUL1** `vendor.raw.img:firmware/mfc_fw.bin`. DTK9’s same path instead has 685,784 bytes, SHA-256 `e4314a3000390dd8e70709d896f6c51978335b8f8a5a7b7b1cd0713fe6dd6da4`; M22’s untracked offline extraction metadata independently records this older blob. The manifest’s Linux4 Git origin is not needed to establish FUL1 stock-image provenance, but that origin remains unverified. `mfc_common.h:34,71` expects IP 0x1300 and bare filename; `mfc_buf.c:568-631` loads at first open. Historical `evidence/pwnage-60000/mfc/README.md:20-45` records missing live firmware and a blocking firmware-loader fallback; it is historical read-only evidence, not a new handset probe. Charger `mfc_fw_flash*.ihex` files are unrelated. Neither stock blob has been loaded here.

Both `etc/media_codecs.xml` versions advertise OMX Exynos AVC and HEVC encoders at max 3840×2160, max 120 Mbit/s, 2×2 alignment. AVC has 16×16 blocks and max 3,888,000 blocks/s; HEVC has 32×32 blocks and max 979,200 blocks/s. Each advertises a 3840×2160 performance point of 120, but the generic camcorder profiles advertise 3840×2160 **30** on Android camera IDs 0 and 2. These are vendor codec declarations, not demonstrated Nuxel sustained recording, nor proof that either FUL1/DTK9 firmware runs safely under the target kernel. A 4032×2268@60 sensor stream, processed 3840×2160@60 image, preview, MFC encoded stream, and sustained recording are five distinct qualification stages. M22A: select one stock-release blob with provenance/hash; confirm 0x1300 kernel/firmware and memory/IOMMU/clock/format contracts offline, keep missing-firmware fail-closed. M22B: separately qualify safe open, H.264, HEVC, DMA-BUF, frame rate, thermal stability and rollback under a supervised procedure; no unverified probe is authorized by this report.

## 24. PRE24B — Exact Register Equivalence and Native Implementation Audit

Pinned inspected M22 revision `3dce74b14fbb0dd045aeacb4eefd6cd9606a8822`; native mode source `drivers/s10-camera-v4l2/s5k-cis.c`. Runtime `.s5k` containers use `S10S5K1` (`s5k-fw.h`), with ordered five-byte register/value/width operations, delay and burst markers. The M22 array contains 16 source-geometry entries: ten stream-enabled, six enumeration/table-only. Mere geometry never establishes EXACT_REGISTER_EQUIVALENT; no row below is promoted to exact equivalence. A proper comparison must validate the container, expand burst bytes without losing order, compare global+master+mode writes against pinned setA including repeats/delays, and hash raw and normalized ordered sequences. The prior 55 missing count remains an **array-level** count, not a register-equivalence verdict. Full sequence comparison was not completed; this material offline gate is BLOCKED.

## 25. PRE24B — Complete Per-Mode Native Implementation Blueprint

Mode-specific mapping is consolidated into Section 30. For every setA mode marked IMPLEMENTATION_MISSING, M22A needs the exact source table, matching `.s5k` container extension, `s5k-cis.c` array and stream permission, receiver/VC/clock consistency, V4L2 enumeration, userspace selection and tests. Existing table-only 4HA modes require stream qualification before enable; full-res 2L4 is enum-only. A new sensor table is normally firmware/table plus possibly a reloadable CIS module, but receiver/DT/power changes may require kernel image update. Verify ABI and built-in versus module packaging, never infer TWRP from “kernel change.” M22B owns physical cadence/CRC, controls, thermals and encoder qualification. M23 owns front aux setA product path and module compatibility. M24 owns camera UX, profile mapping and production allowlist. M12 owns unit-specific calibration. No source entry is automatically a deployed feature.

## 26. PRE24B — Original Source Provenance and Patch Lineage

Linux4 checkout HEAD `f7194c1d15eded1c2a1a4dc63825b26103435cc0`; Nuxel base `7be9007784ecf895db28a773cb86fc6f9272eb94`; M22 `3dce74b14fbb0dd045aeacb4eefd6cd9606a8822`; cam-final `022e6aa6dd5a6060236adf481f33fad93597f4ad`. M23/M24 checkouts were absent. The Linux4 worktree has local modifications, including camera and MFC files, so HEAD objects and worktree contents have distinct provenance. The two stock AP packages carry binaries, not a Samsung source archive; no pristine OSRC source was recovered. SetA hashes from Section 16 identify the inspected working tree headers, not proven pristine Samsung files. Hashes of current key files:

| File (relative to Nuxel) | SHA-256 of inspected working tree |
|---|---|
| `kernel/s10plus/dts/merged/beyond2lte_eur_open_26-camera-merged.dts` | `174218ab507659cf1336d24fde31b8606c30e231a07bc5f8d03a557cb398d0b4` |
| `drivers/s10-camera-v4l2/s5k-cis.c` | `2c5381f1fadd9d7893bdc35c996275b4f5c84e275a39f2d0506e2bb7ba26bcf3` |
| `kernel/s10plus/.build/src/drivers/media/platform/exynos/fimc-is2/include/exynos-fimc-is-sensor.h` | `55d4cc3a63e1562bfa780d76b1194b0db8b700005292849d03b8a296a2fc4a65` |

## 27. PRE24B — Fifth-Eye SetB60 Compatibility and Ultrawide Alternatives

4HA-B05 1632×1224@60 is a populated alternative setB mode, but rev26 selects setA. The front EEPROM declares sensor2 ID at `0x80`; no unit-specific module/sensor ID was read, so setB compatibility is **unproven and blocked**. Later: read front EEPROM without writes; validate checksum, sensor2 ID/module revision; compare setA/B global, PLL, MIPI, register order, and receiver clock/lane constraints; only then stage an isolated physical mode test. SetA alternatives: A00 3104×2326 ~24 for maximum still/full field, A01 2744×2056@30 intermediate, A02/A03 3104×1746@30 widescreen, A06 768×576@120 special high speed. A00 board nominal 30 versus calculated ~24 remains unresolved. There is no authorized setA intermediate 60 FPS and no fabricated mode.

## 28. PRE24B — Consolidated Kernel, Firmware and Deployment Blueprint

Order: (1) pin source and compare complete ordered tables; (2) extend `.s5k` tables and native arrays for board-matched ordinary modes; (3) coordinate receiver lanes/VC/PD/clock where changed; (4) qualify module/DT/power changes as one candidate only after ABI review; (5) add userspace selection and M21 processing where needed; (6) integrate MFC only after firmware/driver contract audit; (7) run M22B separate physical qualification; (8) M23 front aux compatibility; (9) M24 production allowlist. Existing stream-enabled modes need preservation. Userspace-only changes cannot conjure missing sensor tables. Firmware/table changes may be deployable without boot replacement; changed built-in receiver/DT requires boot image. A single flash is not established.

## 29. PRE24B — Corrections, Additions and Superseding Findings

| Original section/finding | Stronger evidence | Superseding classification |
|---|---|---|
| §8 `0x64` tentative placeholder | `exynos-fimc-is-sensor.h` enum = NOTHING | Confirmed absent product ID; a subnode is no hardware proof |
| §8 rear OIS subnode implication | DTS MCU product 1, OIS child NOTHING | MCU board route exists; actual OIS function unqualified |
| §9/§15 MFC blob unavailable | Both stock vendor ext4 images contain versioned `mfc_fw.bin` | Offline blob available; runtime compatibility still unverified |
| §10 vendor advertisement unknown | Both stock media profiles and codecs XML parsed | Generic codec/recording profiles known; camera2 metadata still unknown |
| §11/§18 55 missing | M22 source array reinspection | 55 remains geometry-array gap; exact register-equivalent count unknown |
| §15 EEPROM mapping unknown | Rev26 three EEPROM nodes and offsets | Layout partly established; unit calibration still missing |

## 30. PRE24B — FINAL AUTHORITATIVE CAMAGEDDON MODE AUTHORIZATION MATRIX

**THIS SECTION SUPERSEDES EARLIER MODE AUTHORIZATION CLASSIFICATIONS WHERE THEY CONFLICT.** It controls M22A, M22B, M23 and M24. Every one of the 123 original IDs appears once. Calculated FPS and exact source header/line remain in original Sections 3–7 and are linked by mode ID; source reference below repeats the header declaration. “Existing” means array-level only. All physical qualification is UNQUALIFIED.

| ID | Sensor | Native | Nominal / calculated FPS | Setfile / board | Register audit / implementation | Deployment | Mission | Authorization | Original source reference |
|---|---|---|---|---|---|---|---|---|---|
| 2L4-A00 | 2L4 | 4032×3024 | 30 / 30.01 | setA / matched | TABLE_PRESENT_STREAM_DISABLED | FIRMWARE_TABLE_UPDATE | M22A | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION; UNQUALIFIED | `fimc-is-cis-2l4-setA.h:2509` `sensor_2l4_pllinfo_A_4032x3024_30fps:11754` |
| 2L4-A18 | 2L4 | 4032×3024 | 30 / 30.55 | setA / partial | INSUFFICIENT_EVIDENCE / DRAM section | INVESTIGATION_REQUIRED | M22B | SPECIAL_PURPOSE_MODE; UNQUALIFIED | `fimc-is-cis-2l4-setA.h:9197` `sensor_2l4_pllinfo_A_4032x3024_30fps_mode2_aeb_factory:11899` |
| 2L4-A19 | 2L4 | 4032×3024 | 30 / 30.55 | setA / partial | INSUFFICIENT_EVIDENCE / DRAM section | INVESTIGATION_REQUIRED | M22B | SPECIAL_PURPOSE_MODE; UNQUALIFIED | `fimc-is-cis-2l4-setA.h:9352` `sensor_2l4_pllinfo_A_4032x3024_30fps_mode2_aeb_factory_stage2:11907` |
| 2L4-A08 | 2L4 | 4032×3024 | 24 / 24.01 | setA / matched | IMPLEMENTATION_MISSING | INVESTIGATION_REQUIRED | M22A | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION; UNQUALIFIED | `fimc-is-cis-2l4-setA.h:4577` `sensor_2l4_pllinfo_A_4032x3024_24fps:11818` |
| 2L4-A01 | 2L4 | 4032×2268 | 60 / 60.06 | setA / matched | INSUFFICIENT_EVIDENCE / stream array | EXISTING_IMPLEMENTATION | M22B | EXISTING_MODE_PRESERVE; UNQUALIFIED | `fimc-is-cis-2l4-setA.h:2806` `sensor_2l4_pllinfo_A_4032x2268_60fps:11762` |
| 2L4-A02 | 2L4 | 4032×2268 | 30 / 30.05 | setA / matched | IMPLEMENTATION_MISSING | INVESTIGATION_REQUIRED | M22A | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION; UNQUALIFIED | `fimc-is-cis-2l4-setA.h:3035` `sensor_2l4_pllinfo_A_4032x2268_30fps:11770` |
| 2L4-A04 | 2L4 | 3024×3024 | 30 / 30.01 | setA / matched | IMPLEMENTATION_MISSING | INVESTIGATION_REQUIRED | M22A | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION; UNQUALIFIED | `fimc-is-cis-2l4-setA.h:3629` `sensor_2l4_pllinfo_A_3024x3024_30fps:11786` |
| 2L4-A09 | 2L4 | 4032×2268 | 24 / 24.01 | setA / matched | IMPLEMENTATION_MISSING | INVESTIGATION_REQUIRED | M22A | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION; UNQUALIFIED | `fimc-is-cis-2l4-setA.h:4874` `sensor_2l4_pllinfo_A_4032x2268_24fps:11826` |
| 2L4-A11 | 2L4 | 3024×3024 | 24 / 24.01 | setA / matched | IMPLEMENTATION_MISSING | INVESTIGATION_REQUIRED | M22A | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION; UNQUALIFIED | `fimc-is-cis-2l4-setA.h:5468` `sensor_2l4_pllinfo_A_3024x3024_24fps:11842` |
| 2L4-A03 | 2L4 | 4032×1908 | 30 / 30.05 | setA / matched | IMPLEMENTATION_MISSING | INVESTIGATION_REQUIRED | M22A | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION; UNQUALIFIED | `fimc-is-cis-2l4-setA.h:3332` `sensor_2l4_pllinfo_A_4032x1908_30fps:11778` |
| 2L4-A10 | 2L4 | 4032×1908 | 24 / 24.01 | setA / matched | IMPLEMENTATION_MISSING | INVESTIGATION_REQUIRED | M22A | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION; UNQUALIFIED | `fimc-is-cis-2l4-setA.h:5171` `sensor_2l4_pllinfo_A_4032x1908_24fps:11834` |
| 2L4-A05 | 2L4 | 2016×1512 | 30 / 30.01 | setA / matched | INSUFFICIENT_EVIDENCE / stream array | EXISTING_IMPLEMENTATION | M22B | EXISTING_MODE_PRESERVE; UNQUALIFIED | `fimc-is-cis-2l4-setA.h:3926` `sensor_2l4_pllinfo_A_2016x1512_30fps:11794` |
| 2L4-A12 | 2L4 | 2016×1134 | 240 / 240.18 | setA / matched | IMPLEMENTATION_MISSING | INVESTIGATION_REQUIRED | M22A | SPECIAL_PURPOSE_MODE; UNQUALIFIED | `fimc-is-cis-2l4-setA.h:5765` `sensor_2l4_pllinfo_A_2016x1134_240fps_mode2:11850` |
| 2L4-A14 | 2L4 | 2016×1134 | 60 / 60.14 | setA / matched | IMPLEMENTATION_MISSING | INVESTIGATION_REQUIRED | M22A | SPECIAL_PURPOSE_MODE; UNQUALIFIED | `fimc-is-cis-2l4-setA.h:6200` `sensor_2l4_pllinfo_A_2016x1134_60fps_mode2_ssm_960:11867` |
| 2L4-A15 | 2L4 | 2016×1134 | 60 / 60.14 | setA / matched | IMPLEMENTATION_MISSING | INVESTIGATION_REQUIRED | M22A | SPECIAL_PURPOSE_MODE; UNQUALIFIED | `fimc-is-cis-2l4-setA.h:6522` `sensor_2l4_pllinfo_A_2016x1134_60fps_mode2_ssm_480:11875` |
| 2L4-A06 | 2L4 | 2016×1134 | 30 / 30.01 | setA / matched | IMPLEMENTATION_MISSING | INVESTIGATION_REQUIRED | M22A | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION; UNQUALIFIED | `fimc-is-cis-2l4-setA.h:4143` `sensor_2l4_pllinfo_A_2016x1134_30fps:11802` |
| 2L4-A07 | 2L4 | 1504×1504 | 30 / 30.01 | setA / matched | IMPLEMENTATION_MISSING | INVESTIGATION_REQUIRED | M22A | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION; UNQUALIFIED | `fimc-is-cis-2l4-setA.h:4360` `sensor_2l4_pllinfo_A_1504x1504_30fps:11810` |
| 2L4-A16 | 2L4 | 1280×720 | 60 / 60.10 | setA / matched | IMPLEMENTATION_MISSING | INVESTIGATION_REQUIRED | M22A | SPECIAL_PURPOSE_MODE; UNQUALIFIED | `fimc-is-cis-2l4-setA.h:6844` `sensor_2l4_pllinfo_A_1280x720_60fps_mode2_ssm_960:11883` |
| 2L4-A17 | 2L4 | 1280×720 | 60 / 60.10 | setA / matched | IMPLEMENTATION_MISSING | INVESTIGATION_REQUIRED | M22A | SPECIAL_PURPOSE_MODE; UNQUALIFIED | `fimc-is-cis-2l4-setA.h:7166` `sensor_2l4_pllinfo_A_1280x720_60fps_mode2_ssm_480:11891` |
| 2L4-A13 | 2L4 | 1008×756 | 120 / 120.20 | setA / matched | IMPLEMENTATION_MISSING | INVESTIGATION_REQUIRED | M22A | SPECIAL_PURPOSE_MODE; UNQUALIFIED | `fimc-is-cis-2l4-setA.h:5982` `sensor_2l4_pllinfo_A_1008x756_120fps_mode2:11858` |
| 2L4-B00 | 2L4 | 4032×3024 | 30 / 30.01 | setB / unproven | INSUFFICIENT_EVIDENCE / variant not implemented | INVESTIGATION_REQUIRED | M22B | NOT_APPLICABLE; UNQUALIFIED | `fimc-is-cis-2l4-setB.h:2512` `sensor_2l4_pllinfo_B_4032x3024_30fps:11631` |
| 2L4-B18 | 2L4 | 4032×3024 | 30 / 30.01 | setB / unproven | INSUFFICIENT_EVIDENCE / variant not implemented | INVESTIGATION_REQUIRED | M22B | NOT_APPLICABLE; UNQUALIFIED | `fimc-is-cis-2l4-setB.h:9074` `sensor_2l4_pllinfo_B_4032x3024_30fps_mode2_aeb_factory:11776` |
| 2L4-B19 | 2L4 | 4032×3024 | 30 / 30.01 | setB / unproven | INSUFFICIENT_EVIDENCE / variant not implemented | INVESTIGATION_REQUIRED | M22B | NOT_APPLICABLE; UNQUALIFIED | `fimc-is-cis-2l4-setB.h:9229` `sensor_2l4_pllinfo_B_4032x3024_30fps_mode2_aeb_factory_stage2:11784` |
| 2L4-B08 | 2L4 | 4032×3024 | 24 / 24.01 | setB / unproven | INSUFFICIENT_EVIDENCE / variant not implemented | INVESTIGATION_REQUIRED | M22B | NOT_APPLICABLE; UNQUALIFIED | `fimc-is-cis-2l4-setB.h:4524` `sensor_2l4_pllinfo_B_4032x3024_24fps:11695` |
| 2L4-B01 | 2L4 | 4032×2268 | 60 / 60.06 | setB / unproven | INSUFFICIENT_EVIDENCE / variant not implemented | INVESTIGATION_REQUIRED | M22B | NOT_APPLICABLE; UNQUALIFIED | `fimc-is-cis-2l4-setB.h:2802` `sensor_2l4_pllinfo_B_4032x2268_60fps:11639` |
| 2L4-B02 | 2L4 | 4032×2268 | 30 / 30.05 | setB / unproven | INSUFFICIENT_EVIDENCE / variant not implemented | INVESTIGATION_REQUIRED | M22B | NOT_APPLICABLE; UNQUALIFIED | `fimc-is-cis-2l4-setB.h:3024` `sensor_2l4_pllinfo_B_4032x2268_30fps:11647` |
| 2L4-B04 | 2L4 | 3024×3024 | 30 / 30.01 | setB / unproven | INSUFFICIENT_EVIDENCE / variant not implemented | INVESTIGATION_REQUIRED | M22B | NOT_APPLICABLE; UNQUALIFIED | `fimc-is-cis-2l4-setB.h:3604` `sensor_2l4_pllinfo_B_3024x3024_30fps:11663` |
| 2L4-B09 | 2L4 | 4032×2268 | 24 / 24.01 | setB / unproven | INSUFFICIENT_EVIDENCE / variant not implemented | INVESTIGATION_REQUIRED | M22B | NOT_APPLICABLE; UNQUALIFIED | `fimc-is-cis-2l4-setB.h:4814` `sensor_2l4_pllinfo_B_4032x2268_24fps:11703` |
| 2L4-B11 | 2L4 | 3024×3024 | 24 / 24.01 | setB / unproven | INSUFFICIENT_EVIDENCE / variant not implemented | INVESTIGATION_REQUIRED | M22B | NOT_APPLICABLE; UNQUALIFIED | `fimc-is-cis-2l4-setB.h:5394` `sensor_2l4_pllinfo_B_3024x3024_24fps:11719` |
| 2L4-B03 | 2L4 | 4032×1908 | 30 / 30.05 | setB / unproven | INSUFFICIENT_EVIDENCE / variant not implemented | INVESTIGATION_REQUIRED | M22B | NOT_APPLICABLE; UNQUALIFIED | `fimc-is-cis-2l4-setB.h:3314` `sensor_2l4_pllinfo_B_4032x1908_30fps:11655` |
| 2L4-B10 | 2L4 | 4032×1908 | 24 / 24.01 | setB / unproven | INSUFFICIENT_EVIDENCE / variant not implemented | INVESTIGATION_REQUIRED | M22B | NOT_APPLICABLE; UNQUALIFIED | `fimc-is-cis-2l4-setB.h:5104` `sensor_2l4_pllinfo_B_4032x1908_24fps:11711` |
| 2L4-B05 | 2L4 | 2016×1512 | 30 / 30.01 | setB / unproven | INSUFFICIENT_EVIDENCE / variant not implemented | INVESTIGATION_REQUIRED | M22B | NOT_APPLICABLE; UNQUALIFIED | `fimc-is-cis-2l4-setB.h:3894` `sensor_2l4_pllinfo_B_2016x1512_30fps:11671` |
| 2L4-B12 | 2L4 | 2016×1134 | 240 / 240.18 | setB / unproven | INSUFFICIENT_EVIDENCE / variant not implemented | INVESTIGATION_REQUIRED | M22B | NOT_APPLICABLE; UNQUALIFIED | `fimc-is-cis-2l4-setB.h:5684` `sensor_2l4_pllinfo_B_2016x1134_240fps_mode2:11727` |
| 2L4-B14 | 2L4 | 2016×1134 | 60 / 60.14 | setB / unproven | INSUFFICIENT_EVIDENCE / variant not implemented | INVESTIGATION_REQUIRED | M22B | NOT_APPLICABLE; UNQUALIFIED | `fimc-is-cis-2l4-setB.h:6105` `sensor_2l4_pllinfo_B_2016x1134_60fps_mode2_ssm_960:11744` |
| 2L4-B15 | 2L4 | 2016×1134 | 60 / 60.14 | setB / unproven | INSUFFICIENT_EVIDENCE / variant not implemented | INVESTIGATION_REQUIRED | M22B | NOT_APPLICABLE; UNQUALIFIED | `fimc-is-cis-2l4-setB.h:6420` `sensor_2l4_pllinfo_B_2016x1134_60fps_mode2_ssm_480:11752` |
| 2L4-B06 | 2L4 | 2016×1134 | 30 / 30.01 | setB / unproven | INSUFFICIENT_EVIDENCE / variant not implemented | INVESTIGATION_REQUIRED | M22B | NOT_APPLICABLE; UNQUALIFIED | `fimc-is-cis-2l4-setB.h:4104` `sensor_2l4_pllinfo_B_2016x1134_30fps:11679` |
| 2L4-B07 | 2L4 | 1504×1504 | 30 / 30.01 | setB / unproven | INSUFFICIENT_EVIDENCE / variant not implemented | INVESTIGATION_REQUIRED | M22B | NOT_APPLICABLE; UNQUALIFIED | `fimc-is-cis-2l4-setB.h:4314` `sensor_2l4_pllinfo_B_1504x1504_30fps:11687` |
| 2L4-B16 | 2L4 | 1280×720 | 60 / 60.10 | setB / unproven | INSUFFICIENT_EVIDENCE / variant not implemented | INVESTIGATION_REQUIRED | M22B | NOT_APPLICABLE; UNQUALIFIED | `fimc-is-cis-2l4-setB.h:6735` `sensor_2l4_pllinfo_B_1280x720_60fps_mode2_ssm_960:11760` |
| 2L4-B17 | 2L4 | 1280×720 | 60 / 60.10 | setB / unproven | INSUFFICIENT_EVIDENCE / variant not implemented | INVESTIGATION_REQUIRED | M22B | NOT_APPLICABLE; UNQUALIFIED | `fimc-is-cis-2l4-setB.h:7050` `sensor_2l4_pllinfo_B_1280x720_60fps_mode2_ssm_480:11768` |
| 2L4-B13 | 2L4 | 1008×756 | 120 / 120.20 | setB / unproven | INSUFFICIENT_EVIDENCE / variant not implemented | INVESTIGATION_REQUIRED | M22B | NOT_APPLICABLE; UNQUALIFIED | `fimc-is-cis-2l4-setB.h:5894` `sensor_2l4_pllinfo_B_1008x756_120fps_mode2:11735` |
| 3P9-A00 | 3P9 | 4608×3456 | 30 / 30.00 | setA / matched | INSUFFICIENT_EVIDENCE / stream array | EXISTING_IMPLEMENTATION | M22B | EXISTING_MODE_PRESERVE; UNQUALIFIED | `fimc-is-cis-3p9-setA.h:357` `sensor_3p9_pllinfo_A_4608x3456_30fps:1171` |
| 3P9-A05 | 3P9 | 4608×3456 | 24 / 24.00 | setA / matched | IMPLEMENTATION_MISSING | INVESTIGATION_REQUIRED | M22A | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION; UNQUALIFIED | `fimc-is-cis-3p9-setA.h:637` `sensor_3p9_pllinfo_A_4608x3456_24fps:1246` |
| 3P9-A01 | 3P9 | 4608×2592 | 30 / 30.00 | setA / matched | IMPLEMENTATION_MISSING | INVESTIGATION_REQUIRED | M22A | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION; UNQUALIFIED | `fimc-is-cis-3p9-setA.h:413` `sensor_3p9_pllinfo_A_4608x2592_30fps:1186` |
| 3P9-A04 | 3P9 | 3456×3456 | 30 / 30.00 | setA / matched | IMPLEMENTATION_MISSING | INVESTIGATION_REQUIRED | M22A | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION; UNQUALIFIED | `fimc-is-cis-3p9-setA.h:581` `sensor_3p9_pllinfo_A_3456x3456_30fps:1231` |
| 3P9-A06 | 3P9 | 4608×2592 | 24 / 24.00 | setA / matched | IMPLEMENTATION_MISSING | INVESTIGATION_REQUIRED | M22A | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION; UNQUALIFIED | `fimc-is-cis-3p9-setA.h:693` `sensor_3p9_pllinfo_A_4608x2592_24fps:1261` |
| 3P9-A09 | 3P9 | 3456×3456 | 24 / 24.00 | setA / matched | IMPLEMENTATION_MISSING | INVESTIGATION_REQUIRED | M22A | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION; UNQUALIFIED | `fimc-is-cis-3p9-setA.h:861` `sensor_3p9_pllinfo_A_3456x3456_24fps:1306` |
| 3P9-A02 | 3P9 | 4608×2240 | 30 / 30.00 | setA / matched | IMPLEMENTATION_MISSING | INVESTIGATION_REQUIRED | M22A | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION; UNQUALIFIED | `fimc-is-cis-3p9-setA.h:469` `sensor_3p9_pllinfo_A_4608x2240_30fps:1201` |
| 3P9-A07 | 3P9 | 4608×2240 | 24 / 24.00 | setA / matched | IMPLEMENTATION_MISSING | INVESTIGATION_REQUIRED | M22A | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION; UNQUALIFIED | `fimc-is-cis-3p9-setA.h:749` `sensor_3p9_pllinfo_A_4608x2240_24fps:1276` |
| 3P9-A03 | 3P9 | 4608×2184 | 30 / 30.00 | setA / matched | IMPLEMENTATION_MISSING | INVESTIGATION_REQUIRED | M22A | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION; UNQUALIFIED | `fimc-is-cis-3p9-setA.h:525` `sensor_3p9_pllinfo_A_4608x2184_30fps:1216` |
| 3P9-A08 | 3P9 | 4608×2184 | 24 / 24.00 | setA / matched | IMPLEMENTATION_MISSING | INVESTIGATION_REQUIRED | M22A | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION; UNQUALIFIED | `fimc-is-cis-3p9-setA.h:805` `sensor_3p9_pllinfo_A_4608x2184_24fps:1291` |
| 3P9-A10 | 3P9 | 2304×1728 | 60 / 60.04 | setA / matched | INSUFFICIENT_EVIDENCE / stream array | EXISTING_IMPLEMENTATION | M22B | EXISTING_MODE_PRESERVE; UNQUALIFIED | `fimc-is-cis-3p9-setA.h:917` `sensor_3p9_pllinfo_A_2304x1728_60fps:1321` |
| 3P9-A11 | 3P9 | 2304×1296 | 60 / 60.04 | setA / matched | IMPLEMENTATION_MISSING | INVESTIGATION_REQUIRED | M22A | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION; UNQUALIFIED | `fimc-is-cis-3p9-setA.h:973` `sensor_3p9_pllinfo_A_2304x1296_60fps:1336` |
| 3P9-A12 | 3P9 | 1728×1728 | 60 / 60.04 | setA / matched | IMPLEMENTATION_MISSING | INVESTIGATION_REQUIRED | M22A | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION; UNQUALIFIED | `fimc-is-cis-3p9-setA.h:1029` `sensor_3p9_pllinfo_A_1728x1728_60fps:1351` |
| 3P9-A13 | 3P9 | 1152×864 | 112 / 112.00 | setA / matched | IMPLEMENTATION_MISSING | INVESTIGATION_REQUIRED | M22A | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION; UNQUALIFIED | `fimc-is-cis-3p9-setA.h:1085` `sensor_3p9_pllinfo_A_1152x864_112fps:1366` |
| 3P9-B00 | 3P9 | 4608×3456 | 30 / 30.00 | setB / unproven | INSUFFICIENT_EVIDENCE / variant not implemented | INVESTIGATION_REQUIRED | M22B | NOT_APPLICABLE; UNQUALIFIED | `fimc-is-cis-3p9-setB.h:349` `sensor_3p9_pllinfo_B_4608x3456_30fps:857` |
| 3P9-B01 | 3P9 | 4608×2592 | 30 / 30.00 | setB / unproven | INSUFFICIENT_EVIDENCE / variant not implemented | INVESTIGATION_REQUIRED | M22B | NOT_APPLICABLE; UNQUALIFIED | `fimc-is-cis-3p9-setB.h:405` `sensor_3p9_pllinfo_B_4608x2592_30fps:872` |
| 3P9-B04 | 3P9 | 3456×3456 | 30 / 30.00 | setB / unproven | INSUFFICIENT_EVIDENCE / variant not implemented | INVESTIGATION_REQUIRED | M22B | NOT_APPLICABLE; UNQUALIFIED | `fimc-is-cis-3p9-setB.h:573` `sensor_3p9_pllinfo_B_3456x3456_30fps:917` |
| 3P9-B02 | 3P9 | 4608×2240 | 30 / 30.00 | setB / unproven | INSUFFICIENT_EVIDENCE / variant not implemented | INVESTIGATION_REQUIRED | M22B | NOT_APPLICABLE; UNQUALIFIED | `fimc-is-cis-3p9-setB.h:461` `sensor_3p9_pllinfo_B_4608x2240_30fps:887` |
| 3P9-B03 | 3P9 | 4608×2184 | 30 / 30.00 | setB / unproven | INSUFFICIENT_EVIDENCE / variant not implemented | INVESTIGATION_REQUIRED | M22B | NOT_APPLICABLE; UNQUALIFIED | `fimc-is-cis-3p9-setB.h:517` `sensor_3p9_pllinfo_B_4608x2184_30fps:902` |
| 3P9-B05 | 3P9 | 2304×1728 | 60 / 60.04 | setB / unproven | INSUFFICIENT_EVIDENCE / variant not implemented | INVESTIGATION_REQUIRED | M22B | NOT_APPLICABLE; UNQUALIFIED | `fimc-is-cis-3p9-setB.h:629` `sensor_3p9_pllinfo_B_2304x1728_60fps:932` |
| 3P9-B06 | 3P9 | 2304×1296 | 60 / 60.04 | setB / unproven | INSUFFICIENT_EVIDENCE / variant not implemented | INVESTIGATION_REQUIRED | M22B | NOT_APPLICABLE; UNQUALIFIED | `fimc-is-cis-3p9-setB.h:685` `sensor_3p9_pllinfo_B_2304x1296_60fps:947` |
| 3P9-B07 | 3P9 | 1728×1728 | 60 / 60.04 | setB / unproven | INSUFFICIENT_EVIDENCE / variant not implemented | INVESTIGATION_REQUIRED | M22B | NOT_APPLICABLE; UNQUALIFIED | `fimc-is-cis-3p9-setB.h:741` `sensor_3p9_pllinfo_B_1728x1728_60fps:962` |
| 3P9-B08 | 3P9 | 1152×864 | 112 / 112.00 | setB / unproven | INSUFFICIENT_EVIDENCE / variant not implemented | INVESTIGATION_REQUIRED | M22B | NOT_APPLICABLE; UNQUALIFIED | `fimc-is-cis-3p9-setB.h:797` `sensor_3p9_pllinfo_B_1152x864_112fps:977` |
| 3M3-A00 | 3M3 | 4032×3024 | 30 / 30.02 | setA / matched | INSUFFICIENT_EVIDENCE / stream array | EXISTING_IMPLEMENTATION | M22B | EXISTING_MODE_PRESERVE; UNQUALIFIED | `fimc-is-cis-3m3-setA.h:479` `sensor_3m3_pllinfo_A_4032x3024_30fps:1062` |
| 3M3-A01 | 3M3 | 4032×2268 | 30 / 30.02 | setA / matched | IMPLEMENTATION_MISSING | INVESTIGATION_REQUIRED | M22A | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION; UNQUALIFIED | `fimc-is-cis-3m3-setA.h:537` `sensor_3m3_pllinfo_A_4032x2268_30fps:1070` |
| 3M3-A04 | 3M3 | 3024×3024 | 30 / 30.02 | setA / matched | IMPLEMENTATION_MISSING | INVESTIGATION_REQUIRED | M22A | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION; UNQUALIFIED | `fimc-is-cis-3m3-setA.h:714` `sensor_3m3_pllinfo_A_3024x3024_30fps:1094` |
| 3M3-A02 | 3M3 | 4032×1960 | 30 / 30.02 | setA / matched | IMPLEMENTATION_MISSING | INVESTIGATION_REQUIRED | M22A | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION; UNQUALIFIED | `fimc-is-cis-3m3-setA.h:596` `sensor_3m3_pllinfo_A_4032x1960_30fps:1078` |
| 3M3-A03 | 3M3 | 4032×1908 | 30 / 30.02 | setA / matched | IMPLEMENTATION_MISSING | INVESTIGATION_REQUIRED | M22A | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION; UNQUALIFIED | `fimc-is-cis-3m3-setA.h:656` `sensor_3m3_pllinfo_A_4032x1908_30fps:1086` |
| 3M3-A05 | 3M3 | 2016×1512 | 30 / 30.04 | setA / matched | INSUFFICIENT_EVIDENCE / stream array | EXISTING_IMPLEMENTATION | M22B | EXISTING_MODE_PRESERVE; UNQUALIFIED | `fimc-is-cis-3m3-setA.h:772` `sensor_3m3_pllinfo_A_2016x1512_30fps:1102` |
| 3M3-A09 | 3M3 | 2016×1134 | 30 / 30.03 | setA / matched | IMPLEMENTATION_MISSING | INVESTIGATION_REQUIRED | M22A | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION; UNQUALIFIED | `fimc-is-cis-3m3-setA.h:1004` `sensor_3m3_pllinfo_A_2016x1134_30fps:1134` |
| 3M3-A06 | 3M3 | 1504×1504 | 30 / 30.03 | setA / matched | IMPLEMENTATION_MISSING | INVESTIGATION_REQUIRED | M22A | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION; UNQUALIFIED | `fimc-is-cis-3m3-setA.h:830` `sensor_3m3_pllinfo_A_1504x1504_30fps:1110` |
| 3M3-A07 | 3M3 | 1920×1080 | 60 / 60.26 | setA / matched | IMPLEMENTATION_MISSING | INVESTIGATION_REQUIRED | M22A | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION; UNQUALIFIED | `fimc-is-cis-3m3-setA.h:888` `sensor_3m3_pllinfo_A_1920x1080_60fps:1118` |
| 3M3-A08 | 3M3 | 1344×756 | 120 / 120.21 | setA / matched | IMPLEMENTATION_MISSING | INVESTIGATION_REQUIRED | M22A | SPECIAL_PURPOSE_MODE; UNQUALIFIED | `fimc-is-cis-3m3-setA.h:946` `sensor_3m3_pllinfo_A_1344x756_120fps:1126` |
| 3M3-B00 | 3M3 | 4032×3024 | 30 / 30.02 | setB / unproven | INSUFFICIENT_EVIDENCE / variant not implemented | INVESTIGATION_REQUIRED | M22B | NOT_APPLICABLE; UNQUALIFIED | `fimc-is-cis-3m3-setB.h:479` `sensor_3m3_pllinfo_B_4032x3024_30fps:1010` |
| 3M3-B01 | 3M3 | 4032×2268 | 30 / 30.02 | setB / unproven | INSUFFICIENT_EVIDENCE / variant not implemented | INVESTIGATION_REQUIRED | M22B | NOT_APPLICABLE; UNQUALIFIED | `fimc-is-cis-3m3-setB.h:538` `sensor_3m3_pllinfo_B_4032x2268_30fps:1018` |
| 3M3-B03 | 3M3 | 3024×3024 | 30 / 30.02 | setB / unproven | INSUFFICIENT_EVIDENCE / variant not implemented | INVESTIGATION_REQUIRED | M22B | NOT_APPLICABLE; UNQUALIFIED | `fimc-is-cis-3m3-setB.h:656` `sensor_3m3_pllinfo_B_3024x3024_30fps:1034` |
| 3M3-B02 | 3M3 | 4032×1960 | 30 / 30.02 | setB / unproven | INSUFFICIENT_EVIDENCE / variant not implemented | INVESTIGATION_REQUIRED | M22B | NOT_APPLICABLE; UNQUALIFIED | `fimc-is-cis-3m3-setB.h:597` `sensor_3m3_pllinfo_B_4032x1960_30fps:1026` |
| 3M3-B04 | 3M3 | 2016×1512 | 30 / 30.04 | setB / unproven | INSUFFICIENT_EVIDENCE / variant not implemented | INVESTIGATION_REQUIRED | M22B | NOT_APPLICABLE; UNQUALIFIED | `fimc-is-cis-3m3-setB.h:715` `sensor_3m3_pllinfo_B_2016x1512_30fps:1042` |
| 3M3-B08 | 3M3 | 2016×1134 | 30 / 30.03 | setB / unproven | INSUFFICIENT_EVIDENCE / variant not implemented | INVESTIGATION_REQUIRED | M22B | NOT_APPLICABLE; UNQUALIFIED | `fimc-is-cis-3m3-setB.h:951` `sensor_3m3_pllinfo_B_2016x1134_30fps:1074` |
| 3M3-B05 | 3M3 | 1504×1504 | 30 / 30.03 | setB / unproven | INSUFFICIENT_EVIDENCE / variant not implemented | INVESTIGATION_REQUIRED | M22B | NOT_APPLICABLE; UNQUALIFIED | `fimc-is-cis-3m3-setB.h:774` `sensor_3m3_pllinfo_B_1504x1504_30fps:1050` |
| 3M3-B06 | 3M3 | 1920×1080 | 60 / 60.26 | setB / unproven | INSUFFICIENT_EVIDENCE / variant not implemented | INVESTIGATION_REQUIRED | M22B | NOT_APPLICABLE; UNQUALIFIED | `fimc-is-cis-3m3-setB.h:833` `sensor_3m3_pllinfo_B_1920x1080_60fps:1058` |
| 3M3-B07 | 3M3 | 1344×756 | 120 / 120.21 | setB / unproven | INSUFFICIENT_EVIDENCE / variant not implemented | INVESTIGATION_REQUIRED | M22B | NOT_APPLICABLE; UNQUALIFIED | `fimc-is-cis-3m3-setB.h:892` `sensor_3m3_pllinfo_B_1344x756_120fps:1066` |
| 3J1-A19 | 3J1 | 3648×2736 | 60 / 60.03 | setA / matched | IMPLEMENTATION_MISSING | INVESTIGATION_REQUIRED | M22A | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION; UNQUALIFIED | `fimc-is-cis-3j1-setA.h:6632` `sensor_3j1_pllinfo_A_3648x2736_60fps:7964` |
| 3J1-A00 | 3J1 | 3648×2736 | 30 / 30.05 | setA / matched | INSUFFICIENT_EVIDENCE / stream array | EXISTING_IMPLEMENTATION | M22B | EXISTING_MODE_PRESERVE; UNQUALIFIED | `fimc-is-cis-3j1-setA.h:267` `sensor_3j1_pllinfo_A_3648x2736_30fps:7836` |
| 3J1-A12 | 3J1 | 3648×2736 | 30 / 30.05 | setA / matched | INSUFFICIENT_EVIDENCE / stream array | EXISTING_IMPLEMENTATION | M22B | EXISTING_MODE_PRESERVE; UNQUALIFIED | `fimc-is-cis-3j1-setA.h:4223` `sensor_3j1_pllinfo_A_3648x2736_30fps:7836` |
| 3J1-A20 | 3J1 | 3968×2232 | 60 / 60.03 | setA / matched | IMPLEMENTATION_MISSING | INVESTIGATION_REQUIRED | M22A | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION; UNQUALIFIED | `fimc-is-cis-3j1-setA.h:7069` `sensor_3j1_pllinfo_A_3968x2232_60fps:7972` |
| 3J1-A02 | 3J1 | 3968×2232 | 30 / 30.06 | setA / matched | IMPLEMENTATION_MISSING | INVESTIGATION_REQUIRED | M22A | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION; UNQUALIFIED | `fimc-is-cis-3j1-setA.h:927` `sensor_3j1_pllinfo_A_3968x2232_30fps:7852` |
| 3J1-A13 | 3J1 | 3968×2232 | 30 / 30.06 | setA / matched | IMPLEMENTATION_MISSING | INVESTIGATION_REQUIRED | M22A | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION; UNQUALIFIED | `fimc-is-cis-3j1-setA.h:4587` `sensor_3j1_pllinfo_A_3968x2232_30fps:7852` |
| 3J1-A01 | 3J1 | 2736×2736 | 30 / 30.05 | setA / matched | IMPLEMENTATION_MISSING | INVESTIGATION_REQUIRED | M22A | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION; UNQUALIFIED | `fimc-is-cis-3j1-setA.h:597` `sensor_3j1_pllinfo_A_2736x2736_30fps:7844` |
| 3J1-A03 | 3J1 | 3968×1880 | 30 / 30.06 | setA / matched | IMPLEMENTATION_MISSING | INVESTIGATION_REQUIRED | M22A | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION; UNQUALIFIED | `fimc-is-cis-3j1-setA.h:1257` `sensor_3j1_pllinfo_A_3968x1880_30fps:7860` |
| 3J1-A21 | 3J1 | 3216×2208 | 30 / 30.05 | setA / matched | IMPLEMENTATION_MISSING | INVESTIGATION_REQUIRED | M22A | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION; UNQUALIFIED | `fimc-is-cis-3j1-setA.h:7506` `sensor_3j1_pllinfo_A_3216x2208_30fps:7980` |
| 3J1-A04 | 3J1 | 2944×2208 | 30 / 30.05 | setA / matched | IMPLEMENTATION_MISSING | INVESTIGATION_REQUIRED | M22A | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION; UNQUALIFIED | `fimc-is-cis-3j1-setA.h:1587` `sensor_3j1_pllinfo_A_2944x2208_30fps:7868` |
| 3J1-A05 | 3J1 | 3216×1808 | 30 / 30.06 | setA / matched | IMPLEMENTATION_MISSING | INVESTIGATION_REQUIRED | M22A | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION; UNQUALIFIED | `fimc-is-cis-3j1-setA.h:1916` `sensor_3j1_pllinfo_A_3216x1808_30fps:7876` |
| 3J1-A06 | 3J1 | 3216×1528 | 30 / 30.06 | setA / matched | IMPLEMENTATION_MISSING | INVESTIGATION_REQUIRED | M22A | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION; UNQUALIFIED | `fimc-is-cis-3j1-setA.h:2245` `sensor_3j1_pllinfo_A_3216x1528_30fps:7884` |
| 3J1-A07 | 3J1 | 2208×2208 | 30 / 30.05 | setA / matched | IMPLEMENTATION_MISSING | INVESTIGATION_REQUIRED | M22A | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION; UNQUALIFIED | `fimc-is-cis-3j1-setA.h:2574` `sensor_3j1_pllinfo_A_2208x2208_30fps:7892` |
| 3J1-A08 | 3J1 | 1824×1368 | 30 / 30.04 | setA / matched | INSUFFICIENT_EVIDENCE / stream array | EXISTING_IMPLEMENTATION | M22B | EXISTING_MODE_PRESERVE; UNQUALIFIED | `fimc-is-cis-3j1-setA.h:2903` `sensor_3j1_pllinfo_A_1824x1368_30fps:7900` |
| 3J1-A14 | 3J1 | 1824×1368 | 30 / 30.04 | setA / matched | INSUFFICIENT_EVIDENCE / stream array | EXISTING_IMPLEMENTATION | M22B | EXISTING_MODE_PRESERVE; UNQUALIFIED | `fimc-is-cis-3j1-setA.h:4951` `sensor_3j1_pllinfo_A_1824x1368_30fps:7900` |
| 3J1-A10 | 3J1 | 1988×1120 | 240 / 240.10 | setA / matched | IMPLEMENTATION_MISSING | INVESTIGATION_REQUIRED | M22A | SPECIAL_PURPOSE_MODE; UNQUALIFIED | `fimc-is-cis-3j1-setA.h:3563` `sensor_3j1_pllinfo_A_1988x1120_240fps:7916` |
| 3J1-A09 | 3J1 | 1988×1120 | 120 / 120.36 | setA / matched | IMPLEMENTATION_MISSING | INVESTIGATION_REQUIRED | M22A | SPECIAL_PURPOSE_MODE; UNQUALIFIED | `fimc-is-cis-3j1-setA.h:3233` `sensor_3j1_pllinfo_A_1988x1120_120fps:7908` |
| 3J1-A15 | 3J1 | 1472×1104 | 30 / 30.04 | setA / matched | IMPLEMENTATION_MISSING | INVESTIGATION_REQUIRED | M22A | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION; UNQUALIFIED | `fimc-is-cis-3j1-setA.h:5312` `sensor_3j1_pllinfo_A_1472x1104_30fps:7932` |
| 3J1-A16 | 3J1 | 1616×904 | 30 / 30.04 | setA / matched | IMPLEMENTATION_MISSING | INVESTIGATION_REQUIRED | M22A | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION; UNQUALIFIED | `fimc-is-cis-3j1-setA.h:5642` `sensor_3j1_pllinfo_A_1616x904_30fps:7940` |
| 3J1-A17 | 3J1 | 1616×768 | 30 / 30.04 | setA / matched | IMPLEMENTATION_MISSING | INVESTIGATION_REQUIRED | M22A | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION; UNQUALIFIED | `fimc-is-cis-3j1-setA.h:5972` `sensor_3j1_pllinfo_A_1616x768_30fps:7948` |
| 3J1-A18 | 3J1 | 1104×1104 | 30 / 30.04 | setA / matched | IMPLEMENTATION_MISSING | INVESTIGATION_REQUIRED | M22A | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION; UNQUALIFIED | `fimc-is-cis-3j1-setA.h:6302` `sensor_3j1_pllinfo_A_1104x1104_30fps:7956` |
| 3J1-A11 | 3J1 | 912×684 | 120 / 120.45 | setA / matched | IMPLEMENTATION_MISSING | INVESTIGATION_REQUIRED | M22A | SPECIAL_PURPOSE_MODE; UNQUALIFIED | `fimc-is-cis-3j1-setA.h:3893` `sensor_3j1_pllinfo_A_912x684_120fps:7924` |
| 3J1-B00 | 3J1 | 2608×1960 | 30 / UNKNOWN | setB / unproven | INSUFFICIENT_EVIDENCE / variant not implemented | INVESTIGATION_REQUIRED | M22B | NOT_APPLICABLE; UNQUALIFIED | `fimc-is-cis-3j1-setB.h:19` `sensor_3j1_pllinfo_B_2608x1960_30fps:667` |
| 3J1-B02 | 3J1 | 1304×980 | 30 / UNKNOWN | setB / unproven | INSUFFICIENT_EVIDENCE / variant not implemented | INVESTIGATION_REQUIRED | M22B | NOT_APPLICABLE; UNQUALIFIED | `fimc-is-cis-3j1-setB.h:147` `sensor_3j1_pllinfo_B_1304x980_30fps:682` |
| 3J1-B03 | 3J1 | 1304×980 | 15 / UNKNOWN | setB / unproven | INSUFFICIENT_EVIDENCE / variant not implemented | INVESTIGATION_REQUIRED | M22B | NOT_APPLICABLE; UNQUALIFIED | `fimc-is-cis-3j1-setB.h:278` `sensor_3j1_pllinfo_B_1304x980_15fps:697` |
| 3J1-B04 | 3J1 | 1304×980 | 7 / UNKNOWN | setB / unproven | INSUFFICIENT_EVIDENCE / variant not implemented | INVESTIGATION_REQUIRED | M22B | NOT_APPLICABLE; UNQUALIFIED | `fimc-is-cis-3j1-setB.h:409` `sensor_3j1_pllinfo_B_1304x980_7fps:712` |
| 3J1-B01 | 3J1 | 652×488 | 112 / UNKNOWN | setB / unproven | INSUFFICIENT_EVIDENCE / variant not implemented | INVESTIGATION_REQUIRED | M22B | NOT_APPLICABLE; UNQUALIFIED | `fimc-is-cis-3j1-setB.h:540` `sensor_3j1_pllinfo_B_652x488_112fps:727` |
| 4HA-A00 | 4HA | 3104×2326 | 24 / 24.00 | setA / matched | INSUFFICIENT_EVIDENCE / stream array | EXISTING_IMPLEMENTATION | M22B | EXISTING_MODE_PRESERVE; UNQUALIFIED | `fimc-is-cis-4ha-setA.h:82` `sensor_4ha_pllinfo_A_3104x2326_24fps:458` |
| 4HA-A01 | 4HA | 2744×2056 | 30 / 30.01 | setA / matched | TABLE_PRESENT_STREAM_DISABLED | FIRMWARE_TABLE_UPDATE | M23 | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION; UNQUALIFIED | `fimc-is-cis-4ha-setA.h:136` `sensor_4ha_pllinfo_A_2744x2056_30fps:466` |
| 4HA-A03 | 4HA | 3104×1746 | 30 / 30.04 | setA / matched | TABLE_PRESENT_STREAM_DISABLED | FIRMWARE_TABLE_UPDATE | M23 | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION; UNQUALIFIED | `fimc-is-cis-4ha-setA.h:244` `sensor_4ha_pllinfo_A_3104x1746_30fps:482` |
| 4HA-A02 | 4HA | 3104×1746 | 24 / 24.07 | setA / matched | TABLE_PRESENT_STREAM_DISABLED | FIRMWARE_TABLE_UPDATE | M23 | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION; UNQUALIFIED | `fimc-is-cis-4ha-setA.h:190` `sensor_4ha_pllinfo_A_3104x1746_24fps:474` |
| 4HA-A05 | 4HA | 2328×2328 | 24 / 24.07 | setA / matched | TABLE_PRESENT_STREAM_DISABLED | FIRMWARE_TABLE_UPDATE | M23 | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION; UNQUALIFIED | `fimc-is-cis-4ha-setA.h:352` `sensor_4ha_pllinfo_A_2328x2328_24fps:498` |
| 4HA-A04 | 4HA | 3104×1472 | 24 / 24.07 | setA / matched | TABLE_PRESENT_STREAM_DISABLED | FIRMWARE_TABLE_UPDATE | M23 | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION; UNQUALIFIED | `fimc-is-cis-4ha-setA.h:298` `sensor_4ha_pllinfo_A_3104x1472_24fps:490` |
| 4HA-A06 | 4HA | 768×576 | 120 / 120.12 | setA / matched | INSUFFICIENT_EVIDENCE / stream array | EXISTING_IMPLEMENTATION | M22B | EXISTING_MODE_PRESERVE; UNQUALIFIED | `fimc-is-cis-4ha-setA.h:405` `sensor_4ha_pllinfo_A_768x576_120fps:506` |
| 4HA-B00 | 4HA | 3264×2448 | 30 / 30.09 | setB / unproven | INSUFFICIENT_EVIDENCE / variant not implemented | INVESTIGATION_REQUIRED | M22B | NOT_APPLICABLE; UNQUALIFIED | `fimc-is-cis-4ha-setB.h:62` `sensor_4ha_pllinfo_B_3264x2448_30fps:442` |
| 4HA-B01 | 4HA | 3264×1836 | 30 / 30.09 | setB / unproven | INSUFFICIENT_EVIDENCE / variant not implemented | INVESTIGATION_REQUIRED | M22B | NOT_APPLICABLE; UNQUALIFIED | `fimc-is-cis-4ha-setB.h:114` `sensor_4ha_pllinfo_B_3264x1836_30fps:450` |
| 4HA-B03 | 4HA | 2448×2448 | 30 / 30.09 | setB / unproven | INSUFFICIENT_EVIDENCE / variant not implemented | INVESTIGATION_REQUIRED | M22B | NOT_APPLICABLE; UNQUALIFIED | `fimc-is-cis-4ha-setB.h:219` `sensor_4ha_pllinfo_B_2448x2448_30fps:466` |
| 4HA-B02 | 4HA | 3264×1588 | 30 / 30.09 | setB / unproven | INSUFFICIENT_EVIDENCE / variant not implemented | INVESTIGATION_REQUIRED | M22B | NOT_APPLICABLE; UNQUALIFIED | `fimc-is-cis-4ha-setB.h:167` `sensor_4ha_pllinfo_B_3264x1588_30fps:458` |
| 4HA-B05 | 4HA | 1632×1224 | 60 / 60.24 | setB / unproven | INSUFFICIENT_EVIDENCE / variant not implemented | INVESTIGATION_REQUIRED | M23 | CONDITIONAL_MODULE_COMPATIBILITY; UNQUALIFIED | `fimc-is-cis-4ha-setB.h:331` `sensor_4ha_pllinfo_B_1632x1224_60fps:482` |
| 4HA-B04 | 4HA | 1632×1224 | 30 / 30.09 | setB / unproven | INSUFFICIENT_EVIDENCE / variant not implemented | INVESTIGATION_REQUIRED | M22B | NOT_APPLICABLE; UNQUALIFIED | `fimc-is-cis-4ha-setB.h:279` `sensor_4ha_pllinfo_B_1632x1224_30fps:474` |
| 4HA-B06 | 4HA | 800×600 | 120 / 120.47 | setB / unproven | INSUFFICIENT_EVIDENCE / variant not implemented | INVESTIGATION_REQUIRED | M22B | NOT_APPLICABLE; UNQUALIFIED | `fimc-is-cis-4ha-setB.h:391` `sensor_4ha_pllinfo_B_800x600_120fps:490` |

Matrix counting note: classifications above are conservative implementation dispositions. “IMPLEMENTATION_MISSING” refers to the M22 native array, not effective register comparison. Source geometry/nominal-FPS matching was inherited from Sections 3–7. Special modes must stay out of ordinary production selection. The one 4HA A00 board FPS conflict is not erased by matrix wording.

## 31. PRE24B — CAMAGEDDON Mission Implementation Handover

M22A: close Section 24 ordered-register audit, extend exact source-backed table/array/receiver interfaces, audit MFC IP 0x1300 firmware contract, and run offline parser/ABI tests. M22B: validate revision/EEPROM read-only, cadence, CSI errors, exposure/AF/PDAF/OIS, encoder safety and rollback; avoid repeating historical unverified MFC probes. M23: select 4HA setA A00–A06 according to qualified stream permissions; B05 remains conditional. M24: use stable IDs from Section 30, allow only physically qualified ordinary modes in production, keep special/variant IDs hidden, and check Bayer phase under mirror. M12: retrieve and validate unit-specific AWB, shading, AF, OIS and dual geometry without EEPROM writes.

## 32. PRE24B — Independent Forensic Completeness Audit

Recounted original table rows independently: 123 unique mode IDs; 2L4=40, 3P9=23, 3M3=19, 3J1=27, 4HA=14. Disproof attempts found two material overstatements: Section 8 OIS product `0x64` denotes NOTHING, and stock MFC firmware is available offline despite §15 uncertainty. No physical qualification is claimed. Complete native ordered-register comparison, proprietary camera2 metadata extraction, pristine Samsung source recovery, and unit-specific module identity remain undone. Consequently an independent complete second-pass acceptance audit cannot PASS.

## 33. PRE24B — Remaining Source Gaps and Physical Qualification Dependencies

| Gap | Missing evidence / why it matters | Next resolution | Blocks |
|---|---|---|---|
| Register equivalence | Ordered global/master/mode comparisons and hashes | M22A offline parser and diff across all 70 board modes | Implementation certainty and Q++ |
| Vendor metadata | Camera2 static metadata and per-camera HAL tables in proprietary binaries | Offline ELF/static data extraction for DTK9/FUL1 | Vendor completeness |
| Pristine source | Samsung OSRC archive matching target kernel | Find verified source archive; compare pinned Git objects and local diff | Provenance grade |
| SetB60 | Actual front module/sensor2 revision and compatibility | Read-only EEPROM identification then guarded M23 test | SetB implementation/deployment |
| MFC runtime | Firmware/kernel compatibility, safe open, codec throughput | M22A ABI audit then M22B supervised qualification | Hardware encoding |
| Factory optics | Actual unit-specific EEPROM with validated checksums | M12 read-only dump and geometry/calibration study | Accurate FOV/optics |

## 34. PRE24B — Final Q++ Certification Acceptance Gates

| 01 | PASS_WITH_DOCUMENTED_SOURCE_GAPS |
| 02 | PASS_WITH_DOCUMENTED_SOURCE_GAPS |
| 03 | PASS_WITH_DOCUMENTED_SOURCE_GAPS |
| 04 | PASS_WITH_DOCUMENTED_SOURCE_GAPS |
| 05 | PASS_WITH_DOCUMENTED_SOURCE_GAPS |
| 06 | PASS_WITH_DOCUMENTED_SOURCE_GAPS |
| 07 | PASS_WITH_DOCUMENTED_SOURCE_GAPS |
| 08 | BLOCKED |
| 09 | BLOCKED |
| 10 | BLOCKED |
| 11 | PASS_WITH_DOCUMENTED_SOURCE_GAPS |
| 12 | PASS_WITH_DOCUMENTED_SOURCE_GAPS |
| 13 | PASS_WITH_DOCUMENTED_SOURCE_GAPS |
| 14 | BLOCKED |
| 15 | PASS |
| 16 | PASS |
| 17 | PASS |
| 18 | PASS_WITH_DOCUMENTED_SOURCE_GAPS |

## 35. PRE24B — CSI WoNQ Division Final Certification

Status: `SHERLONQ_PRE24B_BLOCKED`; grade **NOT CERTIFIED**. Previous PRE24 completion estimate 95%; PRE24B completion is partial, and no defensible precise percentage is assigned. Five eyes, 73 setA pointer entries (71 operational, 70 board-matched), 50 setB alternatives, and 123 stable IDs remain accounted for. Array-level M22 gap remains 55; exact register-equivalent/functionally equivalent counts are **unknown**, not zero. Source authorized setA ordinary entries in Section 30 are implementation research authorization only. MFC: two stock release-specific blobs and codec declarations confirmed; runtime unqualified. AF: AK737X on main/tele/front main, NOTHING on rear ultrawide/front aux, functional AF unqualified. OIS: rear MCU routes confirmed, function unqualified. EIS/HDR: proprietary processing paths plausible, mode-specific native capability unproved. EEPROM: three layouts partially mapped; unit data absent. SetB60: conditional and blocked. Kernel/userspace deployment categories require exact audit; no single flash claim. Genuine new discoveries: vendor-release MFC distinction, AF enum identity, EEPROM layout/MCU routing, stock encoder profiles. BAM count: 4 evidence clusters; BAM-O-METER: 4/10, strictly internal fiction.

`SHERLONQ_WOLMES_APPROVED=NO`  `WONQADEMY_APPROVED=NO`  `M22_IMPLEMENTATION_BLUEPRINT_READY=NO`  `M23_IMPLEMENTATION_BLUEPRINT_READY=NO`  `M24_AUTHORITATIVE_MODE_REFERENCE_READY=NO`  `M12_CALIBRATION_INTELLIGENCE_READY=YES`  `ORIGINAL_DOCUMENT_PRESERVED=YES`  `SINGLE_AUTHORITATIVE_DOCUMENT=YES`. Handset access: 0. Reboots: 0. TWRP flashes: 0. Implementation modifications: 0. This is an internal fictional project assessment.

### PRE24B append-only audit correction to Sections 24, 25, 30 and 35

The Section 30 matrix's geometry-based classifier overmatched two 3J1 duplicate geometries: A00/A12 share 3648×2736@30 and A08/A14 share 1824×1368@30, but their mode variants can differ in PDAF/VC writes. One M22 array entry per geometry cannot establish which variant is implemented. **The following four rows supersede the corresponding Section 30 implementation and authorization cells** until ordered-register comparison binds each `.s5k` mode to a source variant:

| Mode ID | Corrected register/implementation disposition | Corrected authorization | Qualification | Reason |
|---|---|---|---|---|
| 3J1-A00 | INSUFFICIENT_EVIDENCE; geometry present, exact variant unknown | INVESTIGATION_REQUIRED | UNQUALIFIED | A00/A12 share geometry but differ in source identity |
| 3J1-A12 | INSUFFICIENT_EVIDENCE; geometry present, exact variant unknown | INVESTIGATION_REQUIRED | UNQUALIFIED | A00/A12 share geometry but differ in source identity |
| 3J1-A08 | INSUFFICIENT_EVIDENCE; geometry present, exact variant unknown | INVESTIGATION_REQUIRED | UNQUALIFIED | A08/A14 share geometry but differ in source identity |
| 3J1-A14 | INSUFFICIENT_EVIDENCE; geometry present, exact variant unknown | INVESTIGATION_REQUIRED | UNQUALIFIED | A08/A14 share geometry but differ in source identity |

Section 30 also marks 4HA-A06 as an existing stream array. That describes its table/stream switch only; its 768×576@120 high-speed behavior requires **SPECIAL_PURPOSE_MODE** authorization and dedicated qualification. Section 30's `FIRMWARE_TABLE_UPDATE` deployment cell for 4HA-A01 through A05 and 2L4-A00 is only a provisional lower bound: their tables already exist in M22; enabling the current native stream gate likely changes `drivers/s10-camera-v4l2/s5k-cis.c` and therefore requires a compatible module or kernel artifact, pending build/ABI inspection. This supersedes those deployment cells with `INVESTIGATION_REQUIRED` until packaging is proved.

Corrected array-level count from the original investigation: 71 operational setA = 16 distinct M22 array geometries/timings + 55 absent at geometry/FPS level. Of those 16 entries, ten are stream enabled and six are table or enumeration only. Source variant identity can exceed geometry entries, particularly 3J1. The Section 30 row classifier's 53 “IMPLEMENTATION_MISSING” plus two duplicate-geometry overmatches is **not** a new missing-mode count. Exact register-equivalent, functionally equivalent and genuinely missing unique source configurations remain uncomputed. The next unfinished offline investigation is an ordered, global-inclusive register comparison of the M22 `.s5k` containers against all 70 board-matched setA configurations, followed by vendor CameraCharacteristics static metadata extraction and source provenance comparison. These are offline gaps, not physical dependencies. Gates 08, 09, 10 and 14 remain BLOCKED; the PRE24B final status remains `SHERLONQ_PRE24B_BLOCKED`, grade NOT CERTIFIED.

### PRE24B ordered-register partial result and controlling 3J1 correction

A read-only deterministic comparison parsed the `S10S5K1` M22 firmware containers from `nuxel-cam-m22/pwn/s5k-firmware-out/` and the `const u32 sensor_*_setfile_A_*` triplets from the pinned Linux4 headers. Each mode was serialized to the container's little-endian `(u16 address, u16 value, u8 width)` operation format; the comparison retained operation order, repeated writes and widths. The results below are **exact mode-table byte matches**, not effective global+master+mode equivalence. Container global tables did not match a parsed source array in this pass and require separate investigation; 4HA's native `.s5k` was not present in the inspected M22 output directory. Container SHA-256: 3P9 `143589d7766865d103a426668a88cd8db83d929ca4a1530565963e01e235c959`; 3M3 `d7241d42d337511c98c7bc51a1d2f5aa3ba9fea4c21f04242f83cb2dc9dc5134`; 3J1 `ef8decfa6393ee9729d725e5fb2aa366391accde0d8bc24ac309041320c85c89`; 2L4 `ba475c86bd452bcfee0edacc6a04f654ba39967af144652c85514a7caee8ce8c`.

| M22 container table | Source mode ID / header array | Operation count | Ordered mode-table SHA-256 prefix | Verdict |
|---|---|---:|---|---|
| 3P9 `0x100` | 3P9-A10 / `sensor_3p9_setfile_A_2304x1728_60fps` | 53 | `5e32054c6e40222b` | MODE_TABLE_EXACT |
| 3P9 `0x101` | 3P9-A00 / `sensor_3p9_setfile_A_4608x3456_30fps` | 53 | `08afdedf33ada4aa` | MODE_TABLE_EXACT |
| 3M3 `0x100` | 3M3-A00 / `sensor_3m3_setfile_A_4032x3024_30fps` | 55 | `7e3b3dc7b55042fc` | MODE_TABLE_EXACT |
| 3M3 `0x101` | 3M3-A05 / `sensor_3m3_setfile_A_2016x1512_30fps` | 55 | `61cfa66f4b27477b` | MODE_TABLE_EXACT |
| 3J1 `0x100` | **3J1-A12** / `sensor_3j1_setfile_A_3648x2736_30fps_nonPD` | 359 | `08f465e30e531307` | MODE_TABLE_EXACT; supersedes ambiguous disposition above |
| 3J1 `0x101` | **3J1-A14** / `sensor_3j1_setfile_A_1824x1368_30fps_nonPD` | 356 | `43d31b10da887f38` | MODE_TABLE_EXACT; supersedes ambiguous disposition above |
| 2L4 `0x101` | 2L4-A05 / `sensor_2l4_setfile_A_2016x1512_30fps` | 214 | `53376cc8c22caaf1` | MODE_TABLE_EXACT |
| 2L4 `0x102` | 2L4-A01 / `sensor_2l4_setfile_A_4032x2268_60fps` | 226 | `9a67b91f5ed0aa62` | MODE_TABLE_EXACT |

**Final controlling authorization correction:** 3J1-A12 and A14 are `EXISTING_MODE_PRESERVE` at mode-table level, with effective register equivalence and physical qualification still open. 3J1-A00 and A08 are `IMPLEMENTATION_MISSING` as distinct PD-capable source variants despite matching the dimensions/FPS of the existing nonPD tables; their implementation belongs to M22A. These four decisions supersede both the corresponding Section 30 cells and the immediately preceding provisional four-row ambiguity correction. This is the reason a dimension/FPS inventory cannot settle source-variant counts. The eight matches above do not satisfy the requested global-inclusive audit and do not justify `EXACT_REGISTER_EQUIVALENT` classification. The first-pass Section 11 claim that every 3J1 duplicate geometry was stream implemented is superseded.

Provenance second pass: all ten setA/setB headers named in original Section 16 are byte-identical between Linux4 Git `HEAD=f7194c1d15eded1c2a1a4dc63825b26103435cc0` and its current working tree, with the exact hashes already recorded in Section 16. Thus local uncommitted changes did **not** alter those ten headers; this does not establish that the Git HEAD is pristine Samsung OSRC. The MFC C sources have local worktree changes (`mfc.c`, `mfc_buf.c`, `mfc_common.h`), so current safe-load behavior must be attributed to the patched worktree and checked against a pinned kernel artifact before deployment. No assertion of effective register equivalence is made without global initialization, delays, bursts, and streaming sequence review. Gates 08, 09 and 10 therefore remain BLOCKED.

### PRE24B MFC patched-source and global-table audit note

Read-only `git diff HEAD -- drivers/media/platform/exynos/mfc/{mfc.c,mfc_buf.c,mfc_common.h}` at Linux4 HEAD `f7194c1d...` shows local, uncommitted safeguards: the worktree adds an IP-version check for `0x1300` at probe, changes `request_firmware()` to `request_firmware_direct()` to avoid the user-helper fallback wait, and defines `MFC_SUPPORTED_IP_VER`. These safeguards are **not in pinned Git HEAD**, and no inspected boot artifact was tied to the worktree diff. Thus the historical missing-firmware hang risk cannot be declared resolved on the actual handset by source inspection alone. M22A must verify the built artifact before M22B considers any firmware exercise. The stock FUL1/DTK9 firmware hash difference also means firmware release selection cannot be based on filename alone.

A global-array parsing spot-check found source 3P9 Global 703 extracted numeric/macro tokens versus native container 48 operations, source 3M3 Global 953 tokens versus 42 operations, 3J1 Global 483 tokens versus 28 operations, and 2L4 Global 1,416 tokens versus 485 operations. These are **not valid direct mismatch counts**: large global arrays include burst data/expressions and require a source-aware parser. They explain why the eight exact mode-table matches cannot be upgraded to effective equivalence. The 2L4 firmware global starts with register `0x6028=0x2001`, whereas the source Global starts with `0xFCFC=0x4000`; this visible sequence difference is a concrete reason to compare the complete initialization path, including any preamble and burst expansion, before authorization. The native container source path and ordered table hashes above are reproducible read-only evidence; the comparison parser itself remained temporary and is not a persistent deliverable.

# PART III — PRE24C TRIANGULAR LASERFOCUS

## 36. Scope, baseline integrity and evidence precedence

R4 camera-only scope controls this append. Hardware encoding/decoding, MFC firmware and driver bring-up, and codec throughput are `DEFERRED_OUTSIDE_CAMAGEDDON`; historical §§9, 15, 23, 28, 31, 33–35 and the final MFC audit note remain evidence but their MFC action items and blocker status are superseded. No future codec mission is a camera gate. Actual sensor cadence, GPU ISP, DMA-BUF transport, software recording/playback, privacy, A/V sync, duration, lifecycle and regression are separate qualification axes. An encoded profile cannot inherit a sensor FPS claim. No zero-copy claim extends through a software codec or unsupported application API without measured boundary copies.

Prefix captured before any append: 128983 bytes, 741 lines, SHA-256 `d5f59f8a6963e6cf537b40be52803e91d4abcf21dd65160e8c54d976cb1eb9a2`. `df -h .` reported 15 GiB available, 99% used, before selective extraction. The working document was untracked at local HEAD `7be9007784ecf895db28a773cb86fc6f9272eb94`; that Git HEAD does not identify the document contents. Original bytes are retained as a strict prefix. Pinned Linux4 Git HEAD is `f7194c1d15eded1c2a1a4dc63825b26103435cc0`; the observed M22 checkout HEAD is `3dce74b14fbb0dd045aeacb4eefd6cd9606a8822`. M22 had untracked concurrent work, so its worktree is a read-only observation rather than an immutable snapshot. The observed `drivers/s10-camera-v4l2/s5k-cis.c` SHA-256 is `4861c3fcadfb828b40a0c98a77f9adb69d90d95c33a163e64463bf4d35ae0c93`, **different** from §26's `2c5381...` earlier working-tree value. The rev26 merged DTS SHA-256 remains `174218ab507659cf1336d24fde31b8606c30e231a07bc5f8d03a557cb398d0b4`. Any M22 implementation conclusion below identifies this observed revision and must be rebound before implementation. No M22A completed ordered-register report was located in the available checkout; no completion is imputed to its owner.

## 37. Source triangle: stock vendor and provenance

Read-only `debugfs dump -p` selectively extracted two libraries per stock ext4 image to temporary `/tmp/pre24c-camera-static/{dtk9,ful1}`; no library was executed. DTK9 image was `packs/fp-extract/vendor.raw.img` (image SHA-256 `2b4fd8e717fb5b283ec757a36bbea8a7893fab9ee26fb3ddf3cd31b924b6be45`); FUL1 was `packs/G975FXXSEFUL1-analysis/files/vendor.raw.img` (image SHA-256 `0b04a2899193f397fa6bdc70587e7b26c14d4e18d1ae063c244894a95eb0787c`). These are unpacked stock images previously tied to the release packs in §19; the DTK9 raw image path alone is not a cryptographic chain back to its tar member. Exact extracted member results:

| Release | ext4 member | Size bytes | SHA-256 | Static finding |
|---|---|---:|---|---|
| DTK9 | `/lib64/hw/camera.exynos9820.so` | 45960 | `d8df8e759e9b7fed45dd4f65350a02bd02568e0db43703e5b3db38dab1ad03d8` | `getCameraInfo` string at byte offset 13088 |
| DTK9 | `/lib64/libexynoscamera3.so` | 2634224 | `c62a0a71c2ff7dbd00e6c3d761ec928bec1ac6abebd138a2838997430017825b` | `getSensorId` string first at 134333; `getOISCaptureMode` first at 272239; `HighSpeed` first at 269784 |
| FUL1 | `/lib64/hw/camera.exynos9820.so` | 42776 | `f74e4164a7607626d39804013fedeb02c2f3c85b60c9f221bc57d804f47c92c1` | `getCameraInfo` string at byte offset 12384 |
| FUL1 | `/lib64/libexynoscamera3.so` | 2514032 | `59037805ef65c9ed3354bc6ceec31ae3a8f004554f004e40323087c63157602d` | `getSensorId` first at 136226; `getOISCaptureMode` first at 275845; `HighSpeed` first at 273390 |
| FUL1 | `/lib64/hw/vendor.samsung.hardware.camera.provider@4.0-impl.so` | 21088 | `0e978e84bfa1b250ffb1b2b76b0c1e03826582f4eb8c3a77c5e077c43e1f7e37` | provider wrapper; no per-mode proof |

These are symbol/string offsets, not decoded metadata or proof of a functioning OIS/high-speed path. No `availableStream`, `CameraCharacteristics` or `PDAF` ASCII literal was found in these extracted files; absence of those spellings does not establish feature absence. FUL1 also lists `/lib64/vendor.samsung.hardware.camera.provider@4.0-legacy.so` and camera processing libraries including local tone mapping and multiframe processing. Their presence identifies candidate code paths only. No camera2 static metadata blob, logical/physical ID mapping, per-camera stream combination table, high-speed configuration array, native HDR mode map or app exposure rule was decoded. §19/§10's XML profiles remain output-profile evidence only. Native CIS readout and board module declarations are source evidence; HAL advertisement, app exposure, processed output and physical qualification remain distinct and unproved. This material vendor gap persists after checking both ext4 member inventories, two HAL cores and provider wrapper; it is not reassigned to physical testing.

Samsung OSRC matching DTK9/FUL1 source archive was not present in the packs or local source search. Exact-release web searches scoped to Samsung's OSRC site returned no results; that is no proof an archive does not exist. Linux4's ten inspected setA/setB headers match its Git HEAD objects per §35 append, which protects against local header edits but does **not** make Linux4 independently verified pristine Samsung. §26's copied four headers, rev26 DTS, setfile names and stock vendor binaries provide partial triangulation, not original-archive provenance. No source authorization is promoted on an OSRC claim. M22's current source-hash drift and missing immutable M23/M24 checkouts also limit implementation certainty.

## 38. Hardware triangle: ordered registers, optics and fifth eye

Historical counts remain 123 IDs = 73 setA pointer entries plus 50 setB; 2L4 A18/A19 are DRAM/factory sections, leaving 71 operational setA, 70 board-matched. The eight §35 exact ordered **mode-table** matches are retained: 3P9 A10/A00, 3M3 A00/A05, 3J1 A12/A14 nonPD, 2L4 A05/A01. Their global/master/mode effective equivalence is **INSUFFICIENT_EVIDENCE**, not `EXACT_REGISTER_EQUIVALENT`. In particular source 2L4 Global starts `0xFCFC=0x4000` whereas the native container global begins `0x6028=0x2001`; sequence context, indirect addressing and any preamble must be reconciled before classifying. The four M22 `.s5k` hashes and raw operation-table hashes in §35 remain the reproducible baseline. No 4HA `.s5k` container was found in `nuxel-cam-m22/pwn/s5k-firmware-out/`, although a stock `setfile_4ha.bin` exists. A stock binary file name is not a parsed native container. Effective equivalence counts remain **0 proved exact, 0 proved functional, 70 unresolved**, rather than 70 proven different. Missing container and global/burst interpretation are offline work, not physical gates. Reproducible next read-only audit is to pin M22 tree and all five container hashes, parse source C triplets with macro expansion and the container `S10S5K1` width/delay/burst grammar, compare ordered expanded global+master+mode+stream sequences and dependency values for every one of the 70 board modes; emit both raw and normalized hashes in this document. Do not collapse repeated writes, banks or indirect ports. No parser claim is made for work not performed.

Controls: rev26 DTS and the enum evidence in §§20–22 support routed AK737X family actuators for 2L4, 3M3 and 3J1, and product `0x64` = `NOTHING` for 3P9 and 4HA; placeholder nodes cannot prove a real actuator. Actual actuator variant, address/power/init/range, AF calibration and manual/single/continuous loop performance remain unverified. PD-capable 3J1 A00/A08 differ from the native matched nonPD A12/A14; VC/PDAF must be checked mode by mode. Main/tele OIS MCU routing is source-backed but controller firmware, reset, gyro calibration and stabilization are not qualified. EIS needs motion data, timestamps, crop margin and GPU/ISP processing; a HAL string cannot establish it. Native sensor HDR, staggered exposure, multiframe capture and ISP tone mapping remain distinct. The three EEPROM layouts and addresses in §22 are declarations only; module ID, checksums, WB, shading, DPC, AF/OIS and dual geometry need later **read-only** unit extraction. Exposure/gain/frame duration, flips/Bayer phase, test pattern, temperature, flash/torch and burst require exact per-sensor implementation checks and bounded physical validation; no automatic enable is authorized. This is a safe controls intelligence handover, not five qualified control sets.

4HA-B05 remains `INVESTIGATION_REQUIRED` for actual rev26, superseding §30's `CONDITIONAL_MODULE_COMPATIBILITY` authorization for implementation. Rev26 chooses setA, while `fimc-is-cis-4ha.c:40-41,2061-2080` contains both selection branches; no unit sensor2 ID at front EEPROM offset `0x80` or module revision was read. B05's 1632×1224@60 is a setB sensor-table candidate, not an ordinary supported board mode. Later identification must read the front EEPROM through a known read-only interface, hash the full dump, validate length/checksum and module/sensor IDs against the correct layout, then compare setA/B global, PLL, MIPI, receiver, crop and power before any supervised isolated stream test. No setB transplant. SetA A00 gives full still 3104×2326 at source calculated 24.00 FPS; §2's “@30” board nominal description is superseded by the A00 PLL calculation and native `MODE_STREAM` timing (278200000/(4880*2375)=24.00). A01 2744×2056@30 is a cropped intermediate; A03 3104×1746@30 is widescreen crop; A02 at same geometry is ~24; A04 3104×1472@24 and A05 2328²@24 reduce processing/transport overhead by crop; A06 768×576@120 is special-purpose cropped high speed. None proves a full-field binned intermediate setA 60 FPS. Preview scaling may yield smaller outputs but cannot create new sensor readout.

## 39. Controlling PRE24C authorization matrix

This 123-row matrix supersedes §30 and both §35 corrections for authorization and effective-register status. §30 retains source and timing detail; source references below bind rows to specific header declarations. Native implementation descriptions refer to observed M22 source, not a deployed artifact. All 123 rows are physically UNQUALIFIED. `SOURCE_AUTHORIZED_FOR_IMPLEMENTATION` is research/implementation authority only; no row grants deployment, source equivalence, app exposure or hardware PASS. `IMPLEMENTATION_MISSING` describes a distinct source variant absent in the inspected native arrays, not proof that no geometry is available. `INSUFFICIENT_EVIDENCE` on a native array specifically means global-inclusive effective equivalence is unresolved.

| ID | Native geometry | Nominal / calculated FPS | Register/implementation classification | Observed implementation | Authorization | Physical | Source header and PLL line |
|---|---|---|---|---|---|---|---|
| 2L4-A00 | 4032×3024 | 30 / 30.01 | TABLE_PRESENT_STREAM_DISABLED | native enum only | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION | UNQUALIFIED | fimc-is-cis-2l4-setA.h:2509 sensor_2l4_pllinfo_A_4032x3024_30fps:11754 |
| 2L4-A18 | 4032×3024 | 30 / 30.55 | INSUFFICIENT_EVIDENCE | factory only | SPECIAL_PURPOSE_MODE | UNQUALIFIED | fimc-is-cis-2l4-setA.h:9197 sensor_2l4_pllinfo_A_4032x3024_30fps_mode2_aeb_factory:11899 |
| 2L4-A19 | 4032×3024 | 30 / 30.55 | INSUFFICIENT_EVIDENCE | factory only | SPECIAL_PURPOSE_MODE | UNQUALIFIED | fimc-is-cis-2l4-setA.h:9352 sensor_2l4_pllinfo_A_4032x3024_30fps_mode2_aeb_factory_stage2:11907 |
| 2L4-A08 | 4032×3024 | 24 / 24.01 | IMPLEMENTATION_MISSING | source variant absent | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION | UNQUALIFIED | fimc-is-cis-2l4-setA.h:4577 sensor_2l4_pllinfo_A_4032x3024_24fps:11818 |
| 2L4-A01 | 4032×2268 | 60 / 60.06 | INSUFFICIENT_EVIDENCE | native stream/enum array; mode table exact | EXISTING_MODE_PRESERVE | UNQUALIFIED | fimc-is-cis-2l4-setA.h:2806 sensor_2l4_pllinfo_A_4032x2268_60fps:11762 |
| 2L4-A02 | 4032×2268 | 30 / 30.05 | IMPLEMENTATION_MISSING | source variant absent | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION | UNQUALIFIED | fimc-is-cis-2l4-setA.h:3035 sensor_2l4_pllinfo_A_4032x2268_30fps:11770 |
| 2L4-A04 | 3024×3024 | 30 / 30.01 | IMPLEMENTATION_MISSING | source variant absent | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION | UNQUALIFIED | fimc-is-cis-2l4-setA.h:3629 sensor_2l4_pllinfo_A_3024x3024_30fps:11786 |
| 2L4-A09 | 4032×2268 | 24 / 24.01 | IMPLEMENTATION_MISSING | source variant absent | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION | UNQUALIFIED | fimc-is-cis-2l4-setA.h:4874 sensor_2l4_pllinfo_A_4032x2268_24fps:11826 |
| 2L4-A11 | 3024×3024 | 24 / 24.01 | IMPLEMENTATION_MISSING | source variant absent | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION | UNQUALIFIED | fimc-is-cis-2l4-setA.h:5468 sensor_2l4_pllinfo_A_3024x3024_24fps:11842 |
| 2L4-A03 | 4032×1908 | 30 / 30.05 | IMPLEMENTATION_MISSING | source variant absent | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION | UNQUALIFIED | fimc-is-cis-2l4-setA.h:3332 sensor_2l4_pllinfo_A_4032x1908_30fps:11778 |
| 2L4-A10 | 4032×1908 | 24 / 24.01 | IMPLEMENTATION_MISSING | source variant absent | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION | UNQUALIFIED | fimc-is-cis-2l4-setA.h:5171 sensor_2l4_pllinfo_A_4032x1908_24fps:11834 |
| 2L4-A05 | 2016×1512 | 30 / 30.01 | INSUFFICIENT_EVIDENCE | native stream/enum array; mode table exact | EXISTING_MODE_PRESERVE | UNQUALIFIED | fimc-is-cis-2l4-setA.h:3926 sensor_2l4_pllinfo_A_2016x1512_30fps:11794 |
| 2L4-A12 | 2016×1134 | 240 / 240.18 | IMPLEMENTATION_MISSING | source variant absent | SPECIAL_PURPOSE_MODE | UNQUALIFIED | fimc-is-cis-2l4-setA.h:5765 sensor_2l4_pllinfo_A_2016x1134_240fps_mode2:11850 |
| 2L4-A14 | 2016×1134 | 60 / 60.14 | IMPLEMENTATION_MISSING | source variant absent | SPECIAL_PURPOSE_MODE | UNQUALIFIED | fimc-is-cis-2l4-setA.h:6200 sensor_2l4_pllinfo_A_2016x1134_60fps_mode2_ssm_960:11867 |
| 2L4-A15 | 2016×1134 | 60 / 60.14 | IMPLEMENTATION_MISSING | source variant absent | SPECIAL_PURPOSE_MODE | UNQUALIFIED | fimc-is-cis-2l4-setA.h:6522 sensor_2l4_pllinfo_A_2016x1134_60fps_mode2_ssm_480:11875 |
| 2L4-A06 | 2016×1134 | 30 / 30.01 | IMPLEMENTATION_MISSING | source variant absent | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION | UNQUALIFIED | fimc-is-cis-2l4-setA.h:4143 sensor_2l4_pllinfo_A_2016x1134_30fps:11802 |
| 2L4-A07 | 1504×1504 | 30 / 30.01 | IMPLEMENTATION_MISSING | source variant absent | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION | UNQUALIFIED | fimc-is-cis-2l4-setA.h:4360 sensor_2l4_pllinfo_A_1504x1504_30fps:11810 |
| 2L4-A16 | 1280×720 | 60 / 60.10 | IMPLEMENTATION_MISSING | source variant absent | SPECIAL_PURPOSE_MODE | UNQUALIFIED | fimc-is-cis-2l4-setA.h:6844 sensor_2l4_pllinfo_A_1280x720_60fps_mode2_ssm_960:11883 |
| 2L4-A17 | 1280×720 | 60 / 60.10 | IMPLEMENTATION_MISSING | source variant absent | SPECIAL_PURPOSE_MODE | UNQUALIFIED | fimc-is-cis-2l4-setA.h:7166 sensor_2l4_pllinfo_A_1280x720_60fps_mode2_ssm_480:11891 |
| 2L4-A13 | 1008×756 | 120 / 120.20 | IMPLEMENTATION_MISSING | source variant absent | SPECIAL_PURPOSE_MODE | UNQUALIFIED | fimc-is-cis-2l4-setA.h:5982 sensor_2l4_pllinfo_A_1008x756_120fps_mode2:11858 |
| 2L4-B00 | 4032×3024 | 30 / 30.01 | INSUFFICIENT_EVIDENCE | variant unbound | NOT_APPLICABLE | UNQUALIFIED | fimc-is-cis-2l4-setB.h:2512 sensor_2l4_pllinfo_B_4032x3024_30fps:11631 |
| 2L4-B18 | 4032×3024 | 30 / 30.01 | INSUFFICIENT_EVIDENCE | variant unbound | NOT_APPLICABLE | UNQUALIFIED | fimc-is-cis-2l4-setB.h:9074 sensor_2l4_pllinfo_B_4032x3024_30fps_mode2_aeb_factory:11776 |
| 2L4-B19 | 4032×3024 | 30 / 30.01 | INSUFFICIENT_EVIDENCE | variant unbound | NOT_APPLICABLE | UNQUALIFIED | fimc-is-cis-2l4-setB.h:9229 sensor_2l4_pllinfo_B_4032x3024_30fps_mode2_aeb_factory_stage2:11784 |
| 2L4-B08 | 4032×3024 | 24 / 24.01 | INSUFFICIENT_EVIDENCE | variant unbound | NOT_APPLICABLE | UNQUALIFIED | fimc-is-cis-2l4-setB.h:4524 sensor_2l4_pllinfo_B_4032x3024_24fps:11695 |
| 2L4-B01 | 4032×2268 | 60 / 60.06 | INSUFFICIENT_EVIDENCE | variant unbound | NOT_APPLICABLE | UNQUALIFIED | fimc-is-cis-2l4-setB.h:2802 sensor_2l4_pllinfo_B_4032x2268_60fps:11639 |
| 2L4-B02 | 4032×2268 | 30 / 30.05 | INSUFFICIENT_EVIDENCE | variant unbound | NOT_APPLICABLE | UNQUALIFIED | fimc-is-cis-2l4-setB.h:3024 sensor_2l4_pllinfo_B_4032x2268_30fps:11647 |
| 2L4-B04 | 3024×3024 | 30 / 30.01 | INSUFFICIENT_EVIDENCE | variant unbound | NOT_APPLICABLE | UNQUALIFIED | fimc-is-cis-2l4-setB.h:3604 sensor_2l4_pllinfo_B_3024x3024_30fps:11663 |
| 2L4-B09 | 4032×2268 | 24 / 24.01 | INSUFFICIENT_EVIDENCE | variant unbound | NOT_APPLICABLE | UNQUALIFIED | fimc-is-cis-2l4-setB.h:4814 sensor_2l4_pllinfo_B_4032x2268_24fps:11703 |
| 2L4-B11 | 3024×3024 | 24 / 24.01 | INSUFFICIENT_EVIDENCE | variant unbound | NOT_APPLICABLE | UNQUALIFIED | fimc-is-cis-2l4-setB.h:5394 sensor_2l4_pllinfo_B_3024x3024_24fps:11719 |
| 2L4-B03 | 4032×1908 | 30 / 30.05 | INSUFFICIENT_EVIDENCE | variant unbound | NOT_APPLICABLE | UNQUALIFIED | fimc-is-cis-2l4-setB.h:3314 sensor_2l4_pllinfo_B_4032x1908_30fps:11655 |
| 2L4-B10 | 4032×1908 | 24 / 24.01 | INSUFFICIENT_EVIDENCE | variant unbound | NOT_APPLICABLE | UNQUALIFIED | fimc-is-cis-2l4-setB.h:5104 sensor_2l4_pllinfo_B_4032x1908_24fps:11711 |
| 2L4-B05 | 2016×1512 | 30 / 30.01 | INSUFFICIENT_EVIDENCE | variant unbound | NOT_APPLICABLE | UNQUALIFIED | fimc-is-cis-2l4-setB.h:3894 sensor_2l4_pllinfo_B_2016x1512_30fps:11671 |
| 2L4-B12 | 2016×1134 | 240 / 240.18 | INSUFFICIENT_EVIDENCE | variant unbound | NOT_APPLICABLE | UNQUALIFIED | fimc-is-cis-2l4-setB.h:5684 sensor_2l4_pllinfo_B_2016x1134_240fps_mode2:11727 |
| 2L4-B14 | 2016×1134 | 60 / 60.14 | INSUFFICIENT_EVIDENCE | variant unbound | NOT_APPLICABLE | UNQUALIFIED | fimc-is-cis-2l4-setB.h:6105 sensor_2l4_pllinfo_B_2016x1134_60fps_mode2_ssm_960:11744 |
| 2L4-B15 | 2016×1134 | 60 / 60.14 | INSUFFICIENT_EVIDENCE | variant unbound | NOT_APPLICABLE | UNQUALIFIED | fimc-is-cis-2l4-setB.h:6420 sensor_2l4_pllinfo_B_2016x1134_60fps_mode2_ssm_480:11752 |
| 2L4-B06 | 2016×1134 | 30 / 30.01 | INSUFFICIENT_EVIDENCE | variant unbound | NOT_APPLICABLE | UNQUALIFIED | fimc-is-cis-2l4-setB.h:4104 sensor_2l4_pllinfo_B_2016x1134_30fps:11679 |
| 2L4-B07 | 1504×1504 | 30 / 30.01 | INSUFFICIENT_EVIDENCE | variant unbound | NOT_APPLICABLE | UNQUALIFIED | fimc-is-cis-2l4-setB.h:4314 sensor_2l4_pllinfo_B_1504x1504_30fps:11687 |
| 2L4-B16 | 1280×720 | 60 / 60.10 | INSUFFICIENT_EVIDENCE | variant unbound | NOT_APPLICABLE | UNQUALIFIED | fimc-is-cis-2l4-setB.h:6735 sensor_2l4_pllinfo_B_1280x720_60fps_mode2_ssm_960:11760 |
| 2L4-B17 | 1280×720 | 60 / 60.10 | INSUFFICIENT_EVIDENCE | variant unbound | NOT_APPLICABLE | UNQUALIFIED | fimc-is-cis-2l4-setB.h:7050 sensor_2l4_pllinfo_B_1280x720_60fps_mode2_ssm_480:11768 |
| 2L4-B13 | 1008×756 | 120 / 120.20 | INSUFFICIENT_EVIDENCE | variant unbound | NOT_APPLICABLE | UNQUALIFIED | fimc-is-cis-2l4-setB.h:5894 sensor_2l4_pllinfo_B_1008x756_120fps_mode2:11735 |
| 3P9-A00 | 4608×3456 | 30 / 30.00 | INSUFFICIENT_EVIDENCE | native stream/enum array; mode table exact | EXISTING_MODE_PRESERVE | UNQUALIFIED | fimc-is-cis-3p9-setA.h:357 sensor_3p9_pllinfo_A_4608x3456_30fps:1171 |
| 3P9-A05 | 4608×3456 | 24 / 24.00 | IMPLEMENTATION_MISSING | source variant absent | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION | UNQUALIFIED | fimc-is-cis-3p9-setA.h:637 sensor_3p9_pllinfo_A_4608x3456_24fps:1246 |
| 3P9-A01 | 4608×2592 | 30 / 30.00 | IMPLEMENTATION_MISSING | source variant absent | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION | UNQUALIFIED | fimc-is-cis-3p9-setA.h:413 sensor_3p9_pllinfo_A_4608x2592_30fps:1186 |
| 3P9-A04 | 3456×3456 | 30 / 30.00 | IMPLEMENTATION_MISSING | source variant absent | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION | UNQUALIFIED | fimc-is-cis-3p9-setA.h:581 sensor_3p9_pllinfo_A_3456x3456_30fps:1231 |
| 3P9-A06 | 4608×2592 | 24 / 24.00 | IMPLEMENTATION_MISSING | source variant absent | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION | UNQUALIFIED | fimc-is-cis-3p9-setA.h:693 sensor_3p9_pllinfo_A_4608x2592_24fps:1261 |
| 3P9-A09 | 3456×3456 | 24 / 24.00 | IMPLEMENTATION_MISSING | source variant absent | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION | UNQUALIFIED | fimc-is-cis-3p9-setA.h:861 sensor_3p9_pllinfo_A_3456x3456_24fps:1306 |
| 3P9-A02 | 4608×2240 | 30 / 30.00 | IMPLEMENTATION_MISSING | source variant absent | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION | UNQUALIFIED | fimc-is-cis-3p9-setA.h:469 sensor_3p9_pllinfo_A_4608x2240_30fps:1201 |
| 3P9-A07 | 4608×2240 | 24 / 24.00 | IMPLEMENTATION_MISSING | source variant absent | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION | UNQUALIFIED | fimc-is-cis-3p9-setA.h:749 sensor_3p9_pllinfo_A_4608x2240_24fps:1276 |
| 3P9-A03 | 4608×2184 | 30 / 30.00 | IMPLEMENTATION_MISSING | source variant absent | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION | UNQUALIFIED | fimc-is-cis-3p9-setA.h:525 sensor_3p9_pllinfo_A_4608x2184_30fps:1216 |
| 3P9-A08 | 4608×2184 | 24 / 24.00 | IMPLEMENTATION_MISSING | source variant absent | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION | UNQUALIFIED | fimc-is-cis-3p9-setA.h:805 sensor_3p9_pllinfo_A_4608x2184_24fps:1291 |
| 3P9-A10 | 2304×1728 | 60 / 60.04 | INSUFFICIENT_EVIDENCE | native stream/enum array; mode table exact | EXISTING_MODE_PRESERVE | UNQUALIFIED | fimc-is-cis-3p9-setA.h:917 sensor_3p9_pllinfo_A_2304x1728_60fps:1321 |
| 3P9-A11 | 2304×1296 | 60 / 60.04 | IMPLEMENTATION_MISSING | source variant absent | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION | UNQUALIFIED | fimc-is-cis-3p9-setA.h:973 sensor_3p9_pllinfo_A_2304x1296_60fps:1336 |
| 3P9-A12 | 1728×1728 | 60 / 60.04 | IMPLEMENTATION_MISSING | source variant absent | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION | UNQUALIFIED | fimc-is-cis-3p9-setA.h:1029 sensor_3p9_pllinfo_A_1728x1728_60fps:1351 |
| 3P9-A13 | 1152×864 | 112 / 112.00 | IMPLEMENTATION_MISSING | source variant absent | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION | UNQUALIFIED | fimc-is-cis-3p9-setA.h:1085 sensor_3p9_pllinfo_A_1152x864_112fps:1366 |
| 3P9-B00 | 4608×3456 | 30 / 30.00 | INSUFFICIENT_EVIDENCE | variant unbound | NOT_APPLICABLE | UNQUALIFIED | fimc-is-cis-3p9-setB.h:349 sensor_3p9_pllinfo_B_4608x3456_30fps:857 |
| 3P9-B01 | 4608×2592 | 30 / 30.00 | INSUFFICIENT_EVIDENCE | variant unbound | NOT_APPLICABLE | UNQUALIFIED | fimc-is-cis-3p9-setB.h:405 sensor_3p9_pllinfo_B_4608x2592_30fps:872 |
| 3P9-B04 | 3456×3456 | 30 / 30.00 | INSUFFICIENT_EVIDENCE | variant unbound | NOT_APPLICABLE | UNQUALIFIED | fimc-is-cis-3p9-setB.h:573 sensor_3p9_pllinfo_B_3456x3456_30fps:917 |
| 3P9-B02 | 4608×2240 | 30 / 30.00 | INSUFFICIENT_EVIDENCE | variant unbound | NOT_APPLICABLE | UNQUALIFIED | fimc-is-cis-3p9-setB.h:461 sensor_3p9_pllinfo_B_4608x2240_30fps:887 |
| 3P9-B03 | 4608×2184 | 30 / 30.00 | INSUFFICIENT_EVIDENCE | variant unbound | NOT_APPLICABLE | UNQUALIFIED | fimc-is-cis-3p9-setB.h:517 sensor_3p9_pllinfo_B_4608x2184_30fps:902 |
| 3P9-B05 | 2304×1728 | 60 / 60.04 | INSUFFICIENT_EVIDENCE | variant unbound | NOT_APPLICABLE | UNQUALIFIED | fimc-is-cis-3p9-setB.h:629 sensor_3p9_pllinfo_B_2304x1728_60fps:932 |
| 3P9-B06 | 2304×1296 | 60 / 60.04 | INSUFFICIENT_EVIDENCE | variant unbound | NOT_APPLICABLE | UNQUALIFIED | fimc-is-cis-3p9-setB.h:685 sensor_3p9_pllinfo_B_2304x1296_60fps:947 |
| 3P9-B07 | 1728×1728 | 60 / 60.04 | INSUFFICIENT_EVIDENCE | variant unbound | NOT_APPLICABLE | UNQUALIFIED | fimc-is-cis-3p9-setB.h:741 sensor_3p9_pllinfo_B_1728x1728_60fps:962 |
| 3P9-B08 | 1152×864 | 112 / 112.00 | INSUFFICIENT_EVIDENCE | variant unbound | NOT_APPLICABLE | UNQUALIFIED | fimc-is-cis-3p9-setB.h:797 sensor_3p9_pllinfo_B_1152x864_112fps:977 |
| 3M3-A00 | 4032×3024 | 30 / 30.02 | INSUFFICIENT_EVIDENCE | native stream/enum array; mode table exact | EXISTING_MODE_PRESERVE | UNQUALIFIED | fimc-is-cis-3m3-setA.h:479 sensor_3m3_pllinfo_A_4032x3024_30fps:1062 |
| 3M3-A01 | 4032×2268 | 30 / 30.02 | IMPLEMENTATION_MISSING | source variant absent | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION | UNQUALIFIED | fimc-is-cis-3m3-setA.h:537 sensor_3m3_pllinfo_A_4032x2268_30fps:1070 |
| 3M3-A04 | 3024×3024 | 30 / 30.02 | IMPLEMENTATION_MISSING | source variant absent | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION | UNQUALIFIED | fimc-is-cis-3m3-setA.h:714 sensor_3m3_pllinfo_A_3024x3024_30fps:1094 |
| 3M3-A02 | 4032×1960 | 30 / 30.02 | IMPLEMENTATION_MISSING | source variant absent | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION | UNQUALIFIED | fimc-is-cis-3m3-setA.h:596 sensor_3m3_pllinfo_A_4032x1960_30fps:1078 |
| 3M3-A03 | 4032×1908 | 30 / 30.02 | IMPLEMENTATION_MISSING | source variant absent | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION | UNQUALIFIED | fimc-is-cis-3m3-setA.h:656 sensor_3m3_pllinfo_A_4032x1908_30fps:1086 |
| 3M3-A05 | 2016×1512 | 30 / 30.04 | INSUFFICIENT_EVIDENCE | native stream/enum array; mode table exact | EXISTING_MODE_PRESERVE | UNQUALIFIED | fimc-is-cis-3m3-setA.h:772 sensor_3m3_pllinfo_A_2016x1512_30fps:1102 |
| 3M3-A09 | 2016×1134 | 30 / 30.03 | IMPLEMENTATION_MISSING | source variant absent | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION | UNQUALIFIED | fimc-is-cis-3m3-setA.h:1004 sensor_3m3_pllinfo_A_2016x1134_30fps:1134 |
| 3M3-A06 | 1504×1504 | 30 / 30.03 | IMPLEMENTATION_MISSING | source variant absent | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION | UNQUALIFIED | fimc-is-cis-3m3-setA.h:830 sensor_3m3_pllinfo_A_1504x1504_30fps:1110 |
| 3M3-A07 | 1920×1080 | 60 / 60.26 | IMPLEMENTATION_MISSING | source variant absent | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION | UNQUALIFIED | fimc-is-cis-3m3-setA.h:888 sensor_3m3_pllinfo_A_1920x1080_60fps:1118 |
| 3M3-A08 | 1344×756 | 120 / 120.21 | IMPLEMENTATION_MISSING | source variant absent | SPECIAL_PURPOSE_MODE | UNQUALIFIED | fimc-is-cis-3m3-setA.h:946 sensor_3m3_pllinfo_A_1344x756_120fps:1126 |
| 3M3-B00 | 4032×3024 | 30 / 30.02 | INSUFFICIENT_EVIDENCE | variant unbound | NOT_APPLICABLE | UNQUALIFIED | fimc-is-cis-3m3-setB.h:479 sensor_3m3_pllinfo_B_4032x3024_30fps:1010 |
| 3M3-B01 | 4032×2268 | 30 / 30.02 | INSUFFICIENT_EVIDENCE | variant unbound | NOT_APPLICABLE | UNQUALIFIED | fimc-is-cis-3m3-setB.h:538 sensor_3m3_pllinfo_B_4032x2268_30fps:1018 |
| 3M3-B03 | 3024×3024 | 30 / 30.02 | INSUFFICIENT_EVIDENCE | variant unbound | NOT_APPLICABLE | UNQUALIFIED | fimc-is-cis-3m3-setB.h:656 sensor_3m3_pllinfo_B_3024x3024_30fps:1034 |
| 3M3-B02 | 4032×1960 | 30 / 30.02 | INSUFFICIENT_EVIDENCE | variant unbound | NOT_APPLICABLE | UNQUALIFIED | fimc-is-cis-3m3-setB.h:597 sensor_3m3_pllinfo_B_4032x1960_30fps:1026 |
| 3M3-B04 | 2016×1512 | 30 / 30.04 | INSUFFICIENT_EVIDENCE | variant unbound | NOT_APPLICABLE | UNQUALIFIED | fimc-is-cis-3m3-setB.h:715 sensor_3m3_pllinfo_B_2016x1512_30fps:1042 |
| 3M3-B08 | 2016×1134 | 30 / 30.03 | INSUFFICIENT_EVIDENCE | variant unbound | NOT_APPLICABLE | UNQUALIFIED | fimc-is-cis-3m3-setB.h:951 sensor_3m3_pllinfo_B_2016x1134_30fps:1074 |
| 3M3-B05 | 1504×1504 | 30 / 30.03 | INSUFFICIENT_EVIDENCE | variant unbound | NOT_APPLICABLE | UNQUALIFIED | fimc-is-cis-3m3-setB.h:774 sensor_3m3_pllinfo_B_1504x1504_30fps:1050 |
| 3M3-B06 | 1920×1080 | 60 / 60.26 | INSUFFICIENT_EVIDENCE | variant unbound | NOT_APPLICABLE | UNQUALIFIED | fimc-is-cis-3m3-setB.h:833 sensor_3m3_pllinfo_B_1920x1080_60fps:1058 |
| 3M3-B07 | 1344×756 | 120 / 120.21 | INSUFFICIENT_EVIDENCE | variant unbound | NOT_APPLICABLE | UNQUALIFIED | fimc-is-cis-3m3-setB.h:892 sensor_3m3_pllinfo_B_1344x756_120fps:1066 |
| 3J1-A19 | 3648×2736 | 60 / 60.03 | IMPLEMENTATION_MISSING | source variant absent | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION | UNQUALIFIED | fimc-is-cis-3j1-setA.h:6632 sensor_3j1_pllinfo_A_3648x2736_60fps:7964 |
| 3J1-A00 | 3648×2736 | 30 / 30.05 | IMPLEMENTATION_MISSING | PD source variant absent | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION | UNQUALIFIED | fimc-is-cis-3j1-setA.h:267 sensor_3j1_pllinfo_A_3648x2736_30fps:7836 |
| 3J1-A12 | 3648×2736 | 30 / 30.05 | INSUFFICIENT_EVIDENCE | native stream/enum array; mode table exact | EXISTING_MODE_PRESERVE | UNQUALIFIED | fimc-is-cis-3j1-setA.h:4223 sensor_3j1_pllinfo_A_3648x2736_30fps:7836 |
| 3J1-A20 | 3968×2232 | 60 / 60.03 | IMPLEMENTATION_MISSING | source variant absent | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION | UNQUALIFIED | fimc-is-cis-3j1-setA.h:7069 sensor_3j1_pllinfo_A_3968x2232_60fps:7972 |
| 3J1-A02 | 3968×2232 | 30 / 30.06 | IMPLEMENTATION_MISSING | source variant absent | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION | UNQUALIFIED | fimc-is-cis-3j1-setA.h:927 sensor_3j1_pllinfo_A_3968x2232_30fps:7852 |
| 3J1-A13 | 3968×2232 | 30 / 30.06 | IMPLEMENTATION_MISSING | source variant absent | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION | UNQUALIFIED | fimc-is-cis-3j1-setA.h:4587 sensor_3j1_pllinfo_A_3968x2232_30fps:7852 |
| 3J1-A01 | 2736×2736 | 30 / 30.05 | IMPLEMENTATION_MISSING | source variant absent | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION | UNQUALIFIED | fimc-is-cis-3j1-setA.h:597 sensor_3j1_pllinfo_A_2736x2736_30fps:7844 |
| 3J1-A03 | 3968×1880 | 30 / 30.06 | IMPLEMENTATION_MISSING | source variant absent | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION | UNQUALIFIED | fimc-is-cis-3j1-setA.h:1257 sensor_3j1_pllinfo_A_3968x1880_30fps:7860 |
| 3J1-A21 | 3216×2208 | 30 / 30.05 | IMPLEMENTATION_MISSING | source variant absent | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION | UNQUALIFIED | fimc-is-cis-3j1-setA.h:7506 sensor_3j1_pllinfo_A_3216x2208_30fps:7980 |
| 3J1-A04 | 2944×2208 | 30 / 30.05 | IMPLEMENTATION_MISSING | source variant absent | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION | UNQUALIFIED | fimc-is-cis-3j1-setA.h:1587 sensor_3j1_pllinfo_A_2944x2208_30fps:7868 |
| 3J1-A05 | 3216×1808 | 30 / 30.06 | IMPLEMENTATION_MISSING | source variant absent | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION | UNQUALIFIED | fimc-is-cis-3j1-setA.h:1916 sensor_3j1_pllinfo_A_3216x1808_30fps:7876 |
| 3J1-A06 | 3216×1528 | 30 / 30.06 | IMPLEMENTATION_MISSING | source variant absent | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION | UNQUALIFIED | fimc-is-cis-3j1-setA.h:2245 sensor_3j1_pllinfo_A_3216x1528_30fps:7884 |
| 3J1-A07 | 2208×2208 | 30 / 30.05 | IMPLEMENTATION_MISSING | source variant absent | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION | UNQUALIFIED | fimc-is-cis-3j1-setA.h:2574 sensor_3j1_pllinfo_A_2208x2208_30fps:7892 |
| 3J1-A08 | 1824×1368 | 30 / 30.04 | IMPLEMENTATION_MISSING | PD source variant absent | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION | UNQUALIFIED | fimc-is-cis-3j1-setA.h:2903 sensor_3j1_pllinfo_A_1824x1368_30fps:7900 |
| 3J1-A14 | 1824×1368 | 30 / 30.04 | INSUFFICIENT_EVIDENCE | native stream/enum array; mode table exact | EXISTING_MODE_PRESERVE | UNQUALIFIED | fimc-is-cis-3j1-setA.h:4951 sensor_3j1_pllinfo_A_1824x1368_30fps:7900 |
| 3J1-A10 | 1988×1120 | 240 / 240.10 | IMPLEMENTATION_MISSING | source variant absent | SPECIAL_PURPOSE_MODE | UNQUALIFIED | fimc-is-cis-3j1-setA.h:3563 sensor_3j1_pllinfo_A_1988x1120_240fps:7916 |
| 3J1-A09 | 1988×1120 | 120 / 120.36 | IMPLEMENTATION_MISSING | source variant absent | SPECIAL_PURPOSE_MODE | UNQUALIFIED | fimc-is-cis-3j1-setA.h:3233 sensor_3j1_pllinfo_A_1988x1120_120fps:7908 |
| 3J1-A15 | 1472×1104 | 30 / 30.04 | IMPLEMENTATION_MISSING | source variant absent | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION | UNQUALIFIED | fimc-is-cis-3j1-setA.h:5312 sensor_3j1_pllinfo_A_1472x1104_30fps:7932 |
| 3J1-A16 | 1616×904 | 30 / 30.04 | IMPLEMENTATION_MISSING | source variant absent | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION | UNQUALIFIED | fimc-is-cis-3j1-setA.h:5642 sensor_3j1_pllinfo_A_1616x904_30fps:7940 |
| 3J1-A17 | 1616×768 | 30 / 30.04 | IMPLEMENTATION_MISSING | source variant absent | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION | UNQUALIFIED | fimc-is-cis-3j1-setA.h:5972 sensor_3j1_pllinfo_A_1616x768_30fps:7948 |
| 3J1-A18 | 1104×1104 | 30 / 30.04 | IMPLEMENTATION_MISSING | source variant absent | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION | UNQUALIFIED | fimc-is-cis-3j1-setA.h:6302 sensor_3j1_pllinfo_A_1104x1104_30fps:7956 |
| 3J1-A11 | 912×684 | 120 / 120.45 | IMPLEMENTATION_MISSING | source variant absent | SPECIAL_PURPOSE_MODE | UNQUALIFIED | fimc-is-cis-3j1-setA.h:3893 sensor_3j1_pllinfo_A_912x684_120fps:7924 |
| 3J1-B00 | 2608×1960 | 30 / UNKNOWN | INSUFFICIENT_EVIDENCE | variant unbound | NOT_APPLICABLE | UNQUALIFIED | fimc-is-cis-3j1-setB.h:19 sensor_3j1_pllinfo_B_2608x1960_30fps:667 |
| 3J1-B02 | 1304×980 | 30 / UNKNOWN | INSUFFICIENT_EVIDENCE | variant unbound | NOT_APPLICABLE | UNQUALIFIED | fimc-is-cis-3j1-setB.h:147 sensor_3j1_pllinfo_B_1304x980_30fps:682 |
| 3J1-B03 | 1304×980 | 15 / UNKNOWN | INSUFFICIENT_EVIDENCE | variant unbound | NOT_APPLICABLE | UNQUALIFIED | fimc-is-cis-3j1-setB.h:278 sensor_3j1_pllinfo_B_1304x980_15fps:697 |
| 3J1-B04 | 1304×980 | 7 / UNKNOWN | INSUFFICIENT_EVIDENCE | variant unbound | NOT_APPLICABLE | UNQUALIFIED | fimc-is-cis-3j1-setB.h:409 sensor_3j1_pllinfo_B_1304x980_7fps:712 |
| 3J1-B01 | 652×488 | 112 / UNKNOWN | INSUFFICIENT_EVIDENCE | variant unbound | NOT_APPLICABLE | UNQUALIFIED | fimc-is-cis-3j1-setB.h:540 sensor_3j1_pllinfo_B_652x488_112fps:727 |
| 4HA-A00 | 3104×2326 | 24 / 24.00 | INSUFFICIENT_EVIDENCE | native stream/enum array | EXISTING_MODE_PRESERVE | UNQUALIFIED | fimc-is-cis-4ha-setA.h:82 sensor_4ha_pllinfo_A_3104x2326_24fps:458 |
| 4HA-A01 | 2744×2056 | 30 / 30.01 | TABLE_PRESENT_STREAM_DISABLED | native array, gate off | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION | UNQUALIFIED | fimc-is-cis-4ha-setA.h:136 sensor_4ha_pllinfo_A_2744x2056_30fps:466 |
| 4HA-A03 | 3104×1746 | 30 / 30.04 | TABLE_PRESENT_STREAM_DISABLED | native array, gate off | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION | UNQUALIFIED | fimc-is-cis-4ha-setA.h:244 sensor_4ha_pllinfo_A_3104x1746_30fps:482 |
| 4HA-A02 | 3104×1746 | 24 / 24.07 | TABLE_PRESENT_STREAM_DISABLED | native array, gate off | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION | UNQUALIFIED | fimc-is-cis-4ha-setA.h:190 sensor_4ha_pllinfo_A_3104x1746_24fps:474 |
| 4HA-A05 | 2328×2328 | 24 / 24.07 | TABLE_PRESENT_STREAM_DISABLED | native array, gate off | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION | UNQUALIFIED | fimc-is-cis-4ha-setA.h:352 sensor_4ha_pllinfo_A_2328x2328_24fps:498 |
| 4HA-A04 | 3104×1472 | 24 / 24.07 | TABLE_PRESENT_STREAM_DISABLED | native array, gate off | SOURCE_AUTHORIZED_FOR_IMPLEMENTATION | UNQUALIFIED | fimc-is-cis-4ha-setA.h:298 sensor_4ha_pllinfo_A_3104x1472_24fps:490 |
| 4HA-A06 | 768×576 | 120 / 120.12 | INSUFFICIENT_EVIDENCE | native stream/enum array; special high speed | SPECIAL_PURPOSE_MODE | UNQUALIFIED | fimc-is-cis-4ha-setA.h:405 sensor_4ha_pllinfo_A_768x576_120fps:506 |
| 4HA-B00 | 3264×2448 | 30 / 30.09 | INSUFFICIENT_EVIDENCE | variant unbound | NOT_APPLICABLE | UNQUALIFIED | fimc-is-cis-4ha-setB.h:62 sensor_4ha_pllinfo_B_3264x2448_30fps:442 |
| 4HA-B01 | 3264×1836 | 30 / 30.09 | INSUFFICIENT_EVIDENCE | variant unbound | NOT_APPLICABLE | UNQUALIFIED | fimc-is-cis-4ha-setB.h:114 sensor_4ha_pllinfo_B_3264x1836_30fps:450 |
| 4HA-B03 | 2448×2448 | 30 / 30.09 | INSUFFICIENT_EVIDENCE | variant unbound | NOT_APPLICABLE | UNQUALIFIED | fimc-is-cis-4ha-setB.h:219 sensor_4ha_pllinfo_B_2448x2448_30fps:466 |
| 4HA-B02 | 3264×1588 | 30 / 30.09 | INSUFFICIENT_EVIDENCE | variant unbound | NOT_APPLICABLE | UNQUALIFIED | fimc-is-cis-4ha-setB.h:167 sensor_4ha_pllinfo_B_3264x1588_30fps:458 |
| 4HA-B05 | 1632×1224 | 60 / 60.24 | INSUFFICIENT_EVIDENCE | variant unbound | INVESTIGATION_REQUIRED | UNQUALIFIED | fimc-is-cis-4ha-setB.h:331 sensor_4ha_pllinfo_B_1632x1224_60fps:482 |
| 4HA-B04 | 1632×1224 | 30 / 30.09 | INSUFFICIENT_EVIDENCE | variant unbound | NOT_APPLICABLE | UNQUALIFIED | fimc-is-cis-4ha-setB.h:279 sensor_4ha_pllinfo_B_1632x1224_30fps:474 |
| 4HA-B06 | 800×600 | 120 / 120.47 | INSUFFICIENT_EVIDENCE | variant unbound | NOT_APPLICABLE | UNQUALIFIED | fimc-is-cis-4ha-setB.h:391 sensor_4ha_pllinfo_B_800x600_120fps:490 |

Matrix reconciliation: EXISTING_MODE_PRESERVE=9, INVESTIGATION_REQUIRED=1, NOT_APPLICABLE=49, SOURCE_AUTHORIZED_FOR_IMPLEMENTATION=51, SPECIAL_PURPOSE_MODE=13. Sum = 123. Historical setA 73, operational 71, board-matched 70; setB 50. The 2L4 A18/A19 factory rows remain nonoperational. Exactly eight native mode tables have the §35 ordered-table match, with no global-inclusive promotion. Six geometry arrays are stream-disabled/enum only at the historical count; current build must be rebound before use. The 4HA-A06 special-purpose correction and 3J1 PD/nonPD correction are explicit.

## 40. Implementation triangle and camera-only deployment handover

For each §39 setA row, the source pointer and PLL line bind native dimensions and nominal/calculated FPS; §3–§7 carry crop/binning, MIPI and board details. The implementation path is group-specific, never a generic firmware copy. The eight exact mode-table rows retain their current native container table; M22A must verify their full global/master/stream path and clock/VC semantics before calling them equivalent. The 3J1 A00/A08 PD variants require separate ordered tables, PDAF VC receiver support and metadata rather than aliasing the existing nonPD A12/A14. The other `IMPLEMENTATION_MISSING` ordinary rows require the exact matching `.s5k` table, `s5k-cis.c` array entry, selected stream gate, receiver lane/link/VC/clock and V4L2 enumeration, then M21 GPU ISP format/calibration and M24 app selection. The five 4HA A01–A05 table-only rows require current firmware/table presence proof and a native stream gate change with receiver/crop/ISP checks; A06 remains high-speed special. 2L4 A00 is native enum only. SSM/factory modes require dedicated timing/trigger/DRAM semantics and must remain hidden from ordinary camera UI. For each mode, M22B must measure native cadence, CSI CRC/error counters, sensor exposure/gain limits, thermal/buffer pressure, Bayer phase, controls and rollback. `EXISTING_MODE_PRESERVE` means preserve current working path while comparing actual built artifact; source matching is not a request to replace it.

Deployment category correction to §§25, 28, 30 and 35: observed native source is `drivers/s10-camera-v4l2/s5k-cis.c` (hash in §36), and its `MODE_STREAM` versus `MODE_ENUM` switch changes kernel-owned behavior. `USERSPACE_ONLY` applies only after a fully supported native stream already exists and M24 merely exposes an independently qualified profile. `FIRMWARE_TABLE_UPDATE` applies to a container change alone only if the active driver accepts that table and no native array/receiver change is required. The 4HA A01–A05 and 2L4 A00 rows are **not** presently proved firmware-only. Changed `s5k-cis.c` may require a `RELOADABLE_KERNEL_MODULE` if the exact running kernel exports compatible ABI; built-in driver, DT, receiver, CMA or boot-critical power changes require `KERNEL_IMAGE_UPDATE` or `BOOT_CRITICAL_CHANGE`. In the absence of build artifact binding, their deployment category is `INVESTIGATION_REQUIRED`, despite narrower §39 source authorization. A zero-flash camera candidate is the goal; one consolidated camera-only flash is a contingency, not a promise or authorization. No codec work enters the candidate.

M22A handover: pin a clean read-only source revision and current M22 revision; locate or reproducibly reconstruct 4HA native container from authorized local source; expand/compare all 70 ordered global/master/mode sequences and record raw/normalized hashes and exact differences; bind array index to source variant, parse `s5k-fw.h` burst/delay widths, and inspect 3J1 PDAF VC plus 2L4 indirect bank ordering. Then inventory exact build `.config`, `Module.symvers`, generated headers, compiler, vermagic, CRCs, built-in/module packaging, DTB/DTBO, CSIS clock/lane/VC constraints and CMA before assigning any row `RELOADABLE_KERNEL_MODULE` or `KERNEL_IMAGE_UPDATE`. No existing container is replaced here. M22B handover: separately qualify only source-supported and implementation-ready modes on the actual revision, including controls and privacy/lifecycle; no setB, factory or SSM ordinary exposure. M23: implement front auxiliary setA ordinary alternatives only after native stream/ISP proof, retain B05 hidden, perform read-only module identity before any variant trial. M24: use §39 as the source-authorization reference and keep a production allowlist of **physically** qualified profiles, distinct from native modes and software-recording profiles. M12: retrieve private unit EEPROM dumps read-only, validate model/layout/checksum/revision, then derive AWB, shading, DPC, AF/OIS and dual geometry without writeback. M21: bind GPU ISP input/output formats, DMA-BUF ownership/fences, crop/color transforms and measured copies to each candidate mode.

Software recording/playback gate: preserve any existing qualified baseline and A/V, duration, privacy, lifecycle and regression thresholds; no new profile is qualified by this offline report. For each candidate, record sensor FPS separately from processed and encoded FPS; measure actual buffer copies and fence waits at sensor/CSIS to ISP, ISP to GPU, GPU to app, app to software codec, mux and playback boundaries. Record resolution, measured sustainable encoded FPS, duration, dropped frames, audio sync and thermal state. Hide higher codec-limited profiles with the measured reason. This camera-only gate remains open without a measured application path, irrespective of deferred MFC capability.

Rollback boundary: preserve known-good boot/DT and existing stream baseline, stage any future table/module candidate separately, check the exact running ABI and safe unload/recovery path, and obtain owner approval before handset trials or flash. No flash/reboot/TWRP estimate beyond **zero if compatible modules/tables and userspace suffice; otherwise at least one consolidated camera-only boot update** is defensible offline. The exact count is `UNKNOWN`, because packaging, live ABI and DT/receiver need remain unbound. No source authorization is approval for deployment.

## 41. Independent triangular cross-check, gaps and controlling corrections

Disproof pass: (1) stock HAL symbol presence fails to prove CameraCharacteristics, so §37 does not upgrade vendor advertisement; (2) eight ordered mode tables fail the global/master path, so §38/§39 do not mark any `EXACT_REGISTER_EQUIVALENT`; (3) 3J1 shared geometry fails variant identity and is split into A00/A08 PD missing versus A12/A14 nonPD matched per §35; (4) 4HA-B05 source timing fails board setA selection and EEPROM identity, so §39 restricts it; (5) 4HA A00 board nominal 30 fails the PLL calculation, so §38 controls at 24.00; (6) M22 source hash drift fails static implementation binding, so deployment remains investigative; (7) software recording cannot inherit sensor FPS and no copies have been measured, so M24 must use independent profile results. Recount: 20+14+10+22+7=73 setA; 20+9+9+5+7=50 setB; 73+50=123; subtract two 2L4 DRAM sections =71 operational, of which 70 have board declarations. §39 has 123 unique IDs, no new ID.

Gap ledger with exact next offline action: vendor camera2 static metadata and physical/logical mapping: inspect both release-specific `libexynoscamera3.so` data/relocations and camera provider interfaces with a bounded ELF parser, record table offsets and cross-references; current string pass is insufficient. Provenance: obtain a verifiable matching Samsung OSRC archive and compare exact CIS/module/DT Git objects and local patch series; not available in inspected packs. Ordered equivalence: run source-aware parser and compare all 70 global/master/mode/stream sequences including 4HA; no valid complete result exists. Controls: inspect per-sensor CIS and native V4L2 control paths, actuator/OIS board routing and EEPROM maps against exact source, then reserve unit data and functional behavior for read-only physical validation. Deployment: bind M22 source to actual build artifact and ABI, receiver/DT/CMA and M21/M24 consumers. These are **unfinished offline work**, not relabelled physical dependencies. SetB identity and all functional/recording qualifications require later bounded physical work once the offline prerequisites are met. M22A owns the ordered-register work; this report did not duplicate or claim completion of its unavailable result.

Supersession ledger: §2 front aux A00 “@30” is corrected to 24.00 source timing; §30 4HA-B05 conditional source authorization becomes `INVESTIGATION_REQUIRED`; §30 4HA-A06 ordinary existing authorization becomes `SPECIAL_PURPOSE_MODE`; §30/§35 3J1 A00/A08 versus A12/A14 follow the final nonPD table-match correction; §§25/28/30's firmware-only deployment labels become investigative pending native gate/ABI; §§23/28/31/33–35's MFC tasks and blocker gates are transferred outside CAMAGEDDON. Historical evidence is preserved, not reclassified as PASS.

## 42. Q++ camera-only gates and certification

| Gate | Verdict | Decisive evidence/limit |
|---|---|---|
| Vendor closure | BLOCKED | No decoded static CameraCharacteristics, physical/logical or high-speed tables |
| OSRC provenance | BLOCKED | Matching independently verified original archive absent; Linux4 HEAD is not pristine proof |
| Five-sensor controls | BLOCKED | Source routes partial; exact implementation and unit behavior unresolved |
| AF/PDAF | BLOCKED | 3J1 variant VC and actuator variants/range unbound |
| OIS/EIS | BLOCKED | MCU route only; gyro/timestamp/crop/GPU effect unqualified |
| HDR | BLOCKED | Native/staggered/multiframe/ISP modes not mapped |
| EEPROM/calibration intelligence | PASS_WITH_DOCUMENTED_NONBLOCKING_LIMITATION | Three layout/address declarations and read-only handover established; unit values remain physical dependency |
| Global/mode ordered equivalence | BLOCKED | Eight mode-only matches; 70 effective comparisons unresolved |
| Per-mode mapping | PASS_WITH_DOCUMENTED_NONBLOCKING_LIMITATION | 123 IDs and source pointers reconciled; implementation revision and dependencies remain explicit gaps |
| SetB60 disposition | PASS_WITH_DOCUMENTED_NONBLOCKING_LIMITATION | Restricted; read-only identity and setA alternatives defined |
| Consolidated camera deployment | BLOCKED | Build/ABI/DT/receiver/packaging not bound |
| Authorization matrix | PASS_WITH_DOCUMENTED_NONBLOCKING_LIMITATION | §39 controls source authorization only, all physical UNQUALIFIED |
| Independent cross-check | PASS_WITH_DOCUMENTED_NONBLOCKING_LIMITATION | Disproof findings and corrections in §41; cannot substitute for missing audits |
| Handover | PASS_WITH_DOCUMENTED_NONBLOCKING_LIMITATION | Named M21/M22A/B/M23/M24/M12 tasks; not implementation-ready |
| Single-document integrity | PASS | Original prefix verified at exit; final file hash reported externally |
| Offline isolation | PASS | Static extraction only; zero handset/SSH/ADB, reboot, flash, deployment, firmware load, proprietary execution and implementation changes |
| Hardware codec gates | DEFERRED_OUTSIDE_CAMAGEDDON | R4 transfer; neither PASS nor camera blocker |

Camera-only Q++ verdict: **NOT CERTIFIED**. `SHERLONQ_PRE24_FINAL_BLOCKED`; `SHERLONQ_CERTIFICATION=NOT_CERTIFIED`. This is a fictional internal forensic label, not hardware qualification. No camera-only PASS is claimed while material offline camera gates remain blocked; deferred codec capability is reported separately. Source-authorized independent modes may progress under their owning missions after their own prerequisites, without awaiting codec work. Genuine BAMs this round: current M22 source hash drift versus §26, release-distinct HAL hashes and offsets, the explicit B05 authorization correction, and A00's 24.00 timing correction. Subjective completion: partial, with no percentage claimed.

`SHERLONQ_WOLMES_APPROVED=NO` `WONQADEMY_APPROVED=NO` `M22_IMPLEMENTATION_BLUEPRINT_READY=NO` `M23_IMPLEMENTATION_BLUEPRINT_READY=NO` `M24_AUTHORITATIVE_MODE_REFERENCE_READY=YES` (source authorization only) `M12_CALIBRATION_INTELLIGENCE_READY=YES` (layout handover only) `CONSOLIDATED_KERNEL_BLUEPRINT_READY=NO` `ORIGINAL_DOCUMENT_PRESERVED=YES` `SINGLE_AUTHORITATIVE_DOCUMENT=YES` `INVESTIGATION_SAFE_TO_STOP=NO`. No implementation or automatic merge. This work session made zero handset/SSH/ADB calls, zero reboots, zero flashes/TWRP actions, zero firmware loads, zero implementation edits, zero other-worktree edits and zero proprietary binary executions. The unresolved offline gates and exact next actions in §41 remain open.

# PART IV — PRE24C REVISED FINAL CLOSURE: EXECUTION-LIMIT CHECKPOINT

## 43. Scope, prefix and live evidence queue

R4 camera-only scope controls this append. Hardware encoding/decoding and MFC work remain `DEFERRED_OUTSIDE_CAMAGEDDON`, never PASS or a camera gate. The source authorization matrix in §39, not the earlier §30 snapshot, remains controlling. No new deployment or physical qualification follows from it. Original prefix before this append: **176981 bytes, 951 lines, SHA-256 `baedd01228ed406c2ba7cca5178992b7c14153695eed8757305dda2c71002e8c`**. `df -h . /tmp` returned 14 GiB available, 99% used. Existing `/tmp/pre24c-camera-static/{dtk9,ful1}` was reused read-only; no new extraction occurred. The current report was the only persistently modified file.

Queue at checkpoint (all commands shown were read-only and exited 0 unless stated):

| Open gate | Action actually executed / evidence | Exact next offline action | Missing evidence / owner |
|---|---|---|---|
| Vendor metadata | `python3`/pyelftools enumerated both `libexynoscamera3.so` ELF sections, symbols and relocations; details §44 | Decode bounded rodata arrays and AArch64 code references around `constructStaticInfo`, `m_createScalerAvailableStreamConfigurationsOutput` and high-speed metadata constructors; corroborate provider/config and both releases | Per-camera tag/value and physical/logical mapping; investigator |
| OSRC provenance | Inspected pack names, pinned source references and exact-release public search; §45 | Query Samsung OSRC by SM-G975F release/build identifier, verify any archive identity/hash, compare pinned Git objects and local patches | Verified original matching archive; investigator |
| Five controls / AF-PDAF / OIS-EIS / HDR | Inspected all five board module declarations and native actuator/CIS control code; §46 | Trace each CIS control callback, module power sequence and VC map against rev26 DTS, then classify each control by sensor | Complete per-control range, algorithm and calibration binding; investigator, M22A/M12/M21 later |
| Ordered equivalence | Inspected M22 immutable HEAD and container inventory; §47 | Parse all 71 operational setA rows and all available native container global/master/mode/stream sequences with burst/delay semantics and raw/normalized hashes | Full 70 board-matched effective comparison; M22A owns implementation, investigator owns read-only audit |
| Deployment | Inspected M22 config, Makefile, artifacts search; §48 | Bind actual generated config, symvers, modules, boot/DT artifacts and receiver/CMA dependencies to exact M22 revision | Built artifact and live ABI binding; M22A/M22B |

The failed path `rg ... kernel/s10plus/.build` in this worktree exited 2 because this worktree has no `.build`; the independent `/Users/wicked/x/nuxel/kernel/s10plus/.build/src` read-only path succeeded. `llvm-objdump --version` failed because the Swift toolchain selected by the local wrapper was absent; pyelftools provided an independent static ELF method. A first pyelftools `.rela.dyn` iterator failed on FUL1 because that file uses RELR; a type-checked second pass succeeded, reporting RELR rather than inventing RELA references. These failures did not close the gate.

## 44. Vendor static inspection: new evidence, limits

The DTK9/FUL1 `libexynoscamera3.so` hashes remain exactly those in §37 (`c62a0a71...` / `59037805...`). Both are AArch64 ELF. DTK9 `.rodata` is file offset `0x7efc0`, 306120 bytes; `.text` `0xee000`, 1466540 bytes; `.rela.dyn` has 4785 entries, `.rela.plt` 249. FUL1 `.rodata` is `0x654d0`, 303406 bytes; `.text` `0xd4000`, 1460508 bytes; `.rela.dyn` is stored as RELR, `.rela.plt` has 254 entries. DTK9's 418 relative relocations into `.rodata` were counted with bounds `rodata.vaddr <= addend < rodata.vaddr+size`. RELR requires separate decoding before analogous FUL1 count. Both dynsym tables expose nonzero-address `ExynosCameraMetadataConverter::constructStaticInfo` (DTK9 `0x165000`, 11492 bytes; FUL1 `0x149180`, 11584 bytes), stream-configuration constructors, high-speed FPS accessor, sensor-info constructor and `getCameraIdInfo`; that is executable *code evidence*, not a decoded metadata value or advertisement.

Bounds-checked little-endian `<II` dimension scans confined to `.rodata` found DTK9 4032×3024 at file offsets `0x7f310,0x7f318`, 4608×3456 at `0x7f370,0x7f960,0x7f968`; 3648×2736 and 3104×2326 were absent as adjacent pairs. FUL1 found 4032×3024 at `0x65820,0x65870,0x65878,0x662b0`, 4608×3456 at `0x658d0,0x65eb0,0x65eb8,0x65ef0,0x66458`, 3648×2736 at `0x665f0`, and 3104×2326 at `0x663f0`. Candidate FUL1 `0x663f0` lies among other plausible sensor dimensions, but no stride, camera ID, static tag, constructor cross-reference or high-speed array has been proved. None can be called a CameraCharacteristics stream table yet. Both releases need a relocation/ADRP xref and structure-layout audit; isolated dimensions cannot prove app exposure, processed output or physical performance. No proprietary code was run.

## 45. Provenance second path and source confidence

`git -C /Users/wicked/x/nuxel rev-parse HEAD` returned `7be9007784ecf895db28a773cb86fc6f9272eb94`; the Linux4 `.build/src` path is outside that Git-tracked project, and the attempted path-scoped `git log` produced no commit. The pinned Linux4 revision and setfile hashes in §§16,35 remain the stronger source references; they still do not prove an original Samsung archive. Local pack inventory showed DTK9/FUL1 AP `tar.md5` packages and FUL1 ZIP, not a matching OSRC archive. Public exact-model/release searches for `SM-G975F G975FXXSEFUL1` and `G975FXXS9DTK9` on Samsung OSRC returned no matching verified archive. A third-party Android 12 kernel repository appeared, but is patched, release-mismatched and unsuitable as pristine source. Archive absence is not proved. CIS/module/DT/setfile provenance remains partial, and no existing source authorization is promoted.

## 46. Controls and receiver corrections from actual source

The five board-module C files at `K/modules/fimc-is-device-module-{2l4,3p9,3m3,3j1,4ha}.c` were inspected read-only. Their SHA-256, respectively: `8e8674240c2201a11bf9cfaf3e08a70b6cf79ac4d0d520a5d215637d96c7b963`, `25a0b3cf06b435e36bfc29f24c0dcd327978d0706831e4905c0e686281b1802e`, `5c574e30548db36b82fdc22b7b49a2132b7085de3a9ed7b18b0abf9b208e28af`, `a39c527b83479e3d494382071c4b198c70e957286cf95d3cf38e64405aab7391`, `2d9e05bb713f35b3c5e0f6b02b06c885bdbdbece002677c54f0d9050802a04ff`. The 3M3 module's ten `FIMC_IS_SENSOR_CFG` rows at lines 43–88 all state `PD_NONE`, resolving §20's pending *board VC declaration* audit for 3M3: no PDAF path is authorized from those rows. This does not resolve its actuator AF operation. 2L4 and 3J1 mix `PD_MOD3` and `PD_NONE` by mode; 3P9 and 4HA are `PD_NONE`. FUL1/DTK9 HAL metadata still cannot establish working PDAF.

Native `ak7374.c` SHA-256 in this worktree is `bf8dfb95d48dfedc8af932f6cf5578cb5c2adcdc94df79b39d63c1b286c35274`; lines 130–145 implement only `V4L2_CID_FOCUS_ABSOLUTE` and reject other IDs, while lines 267–270 declare range `0..AK7374_POS_MAX` with `AK7374_FIRST_POS` default. This is manual lens positioning code, not single/continuous AF, actual AK737X variant equivalence, or calibrated AF range. Native `s5k-cis.c:428–496` has VBLANK/frame-length, exposure and analogue-gain callbacks plus read-only pixel-rate/hblank; it does not by itself establish HDR, EIS, OIS, digital gain, flips, temperature, test pattern, flash control or metadata propagation. §20's board flash and actuator enum declarations remain distinct. M12 still needs read-only, checksum-validated unit EEPROM data; no EEPROM write or register action occurred.

The 4HA board module line 43 describes 3104×2326 at nominal 30, CSI two lanes, link field 977, RAW10 VC0 and `PD_NONE`. Source setA A00 PLL calculation in §38 is 24.00 and M22 native timing also 24.00. Thus the board's nominal 30 is a **configuration/timing discrepancy**, not physical 30 FPS evidence. B05 remains restricted; rev26 setA selection and absent sensor2 ID make its setB full-field-binning compatibility unknown. §38's cropped setA alternatives remain the only source-authorized front auxiliary paths. OIS MCU route, EIS timestamps/motion/crop and distinct native/AEB/multiframe/ISP HDR mechanisms remain unresolved as in §§21,38.

## 47. Ordered comparison and deployment revision checkpoint

Read-only M22 `git log -6` confirms HEAD `3dce74b14fbb0dd045aeacb4eefd6cd9606a8822`; no newer immutable M22A comparison revision was found in that checkout. Its four `.s5k` containers are 2L4, 3J1, 3M3, 3P9; 4HA is absent. `s5k-cis.c` SHA-256 is `4861c3fcadfb828b40a0c98a77f9adb69d90d95c33a163e64463bf4d35ae0c93`, `s5k-fw.h` `7cc4854502980618d2c7cc21bbf3f661273992c7f158847b97abe948b44875`. Historical §35 eight exact *mode-table* matches remain eight; no global/master/stream effective class was promoted. All 71 operational setA rows, including the 70 board-matched and 4HA timing conflict, still require complete ordered source/container parsing. Missing 4HA native container is `IMPLEMENTATION_MISSING` for native-table comparison, not a skipped source row. Do not equate any source header pair by dimensions alone or collapse banks, indirect writes, bursts, delays or repeated writes.

M22 `kernel/s10plus/configs/nuxel-all.fragment:253` requests `CONFIG_VIDEO_S10_CAMERA=m`, while `live-required.config:25` and `nuxel-all.fragment:31` request CMA 256 MiB. This differs from this worktree's 64 MiB snapshot, so §40's generic deployment class cannot be rebound across revisions without exact artifact identity. `drivers/s10-camera-v4l2/Makefile:3–6` ties the config to CSIS, CIS, AK7374 and ISP hold objects. The searched retained `.build` tree yielded no `Module.symvers`, `vmlinux` or `s5k-cis.ko` artifact. Module configuration is source intent, not live module status, vermagic/CRC compatibility or zero-flash proof. Receiver/DT/CMA/rollback remain camera-only prerequisites; zero flash remains a target and one consolidated boot update a contingency, with exact count UNKNOWN. No build or ABI probe was done.

## 48. Exit interlock: forced checkpoint, not completed investigation

This append adds concrete vendor, controls, provenance and deployment evidence but leaves safe independent offline actions. The second pass checked alternate extraction tooling, the Linux4 source path, exact release public search, both HAL releases, all five board modules and the current M22 revision. It did **not** exhaust code-reference metadata decoding, all-CIS controls mapping, ordered 70-mode parsing, original-source acquisition or artifact/packaging searches. Precise next command to resume vendor work: `python3 - <<'PY'` using pyelftools on `/tmp/pre24c-camera-static/{dtk9,ful1}/libexynoscamera3.so`, decode `.rela.dyn` and `.relr.dyn` separately, map `.rodata` dimension candidates to AArch64 ADRP/ADD and data-pointer references around `constructStaticInfo`, and validate candidate table bounds/stride before interpretation `PY`. Next ordered step: read `M22/pwn/s5k-firmware-out/*.s5k` with the `s5k-fw.h` grammar and pinned `K/cis/*-setA.h` triplets, comparing raw and expanded global/master/mode/stream operations for every operational setA ID; do not infer 4HA container contents. Next controls step: enumerate per-sensor CIS callback tables and rev26 DTS routes into a five-column control matrix. Next deployment step: inspect immutable M22 Git tree/build metadata and retained boot artifact manifests without building or probing.

§39 remains the controlling 123 unique IDs: 73 setA (71 operational, 70 board-matched), 50 setB; authorization counts 9 preserve + 1 investigation + 49 not applicable + 51 source authorized + 13 special = 123. 3J1 PD A00/A08 remain distinct from nonPD A12/A14, 4HA-A00 is 24 source-calculated FPS despite board nominal 30, A06 is special-purpose, B05 restricted. Every physical status remains UNQUALIFIED. Software recording/playback must preserve the qualified baseline and A/V, duration, privacy, lifecycle and regression thresholds; later owners must measure copies at every DMA-BUF, GPU, app, software codec and playback boundary, and keep higher unsustained profiles hidden with measured reasons. Sensor FPS is independent of encoded FPS. No camera-only PASS is claimed.

Gate verdicts carried forward with new evidence: vendor BLOCKED; OSRC BLOCKED; five controls BLOCKED; AF/PDAF BLOCKED; OIS/EIS BLOCKED; HDR BLOCKED; ordered equivalence BLOCKED; deployment BLOCKED. EEPROM, setB disposition, authorization and source mapping retain §42's documented limitations; hardware codec gates are `DEFERRED_OUTSIDE_CAMAGEDDON`. `SHERLONQ_PRE24_FINAL_BLOCKED`; `SHERLONQ_CERTIFICATION=NOT_CERTIFIED`; `SHERLONQ_WOLMES_APPROVED=NO`; `WONQADEMY_APPROVED=NO`; `M22_IMPLEMENTATION_BLUEPRINT_READY=NO`; `M23_IMPLEMENTATION_BLUEPRINT_READY=NO`; `M24_AUTHORITATIVE_MODE_REFERENCE_READY=YES` for source authorization only; `M12_CALIBRATION_INTELLIGENCE_READY=YES` for layout handover only; `CONSOLIDATED_KERNEL_BLUEPRINT_READY=NO`; `ORIGINAL_DOCUMENT_PRESERVED=YES`; `SINGLE_AUTHORITATIVE_DOCUMENT=YES`; **`INVESTIGATION_SAFE_TO_STOP=NO`**. This is an execution-limit checkpoint, not a normal completed exit or hardware certification. This continuation made zero handset/SSH/ADB calls, zero reboots, zero flashes/TWRP actions, zero firmware loads, zero builds, zero implementation edits, zero other-worktree edits and zero proprietary binary executions.

Post-append verification/correction: the wording in §44 about FUL1 `.rela.dyn` means its relocation encoding is **Android-specific** (`sh_type=1610612738`, offset `406976`, size `1008`); it also has distinct `.relr.dyn` (`sh_type=1879047936`, offset `407984`, size `840`). DTK9 `.rela.dyn` is standard `SHT_RELA` (offset `399288`, size `114840`) and has no `.relr.dyn`. No FUL1 rodata-reference count was established. A section-bounded recount of §39 yielded 123 rows and 123 unique IDs, split A=73/B=50 and per sensor 2L4=40, 3P9=23, 3M3=19, 3J1=27, 4HA=14. The saved 176981-byte prefix SHA-256 was checked byte-for-byte after append and matched.

# PART V — PRE24C FINAL TAKEOVER: WOLMES STATIC CLOSURE

## 49. Takeover boundary, preserved prefix and evidence discipline

This append continues from the execution-limit checkpoint in §§43–48 and does not restart the investigation. The pre-append file was **191167 bytes, 1003 lines, SHA-256 `d919405f0876a9c148ececd30c6098d6c81ba211160c358f9354a1f40fa4d77b`**; it is retained as an exact byte-for-byte prefix. The previous §48 verdict is therefore retained as history, and its BLOCKED wording must be checked against §§50–57. All work in this continuation was read-only: zero handset/SSH/ADB, zero reboot/TWRP/flash, zero builds, zero implementation edits, zero other-worktree edits, zero MFC/codec investigation, zero proprietary execution. The camera-only R4 boundary in §36 still controls. Nothing below is a physical qualification or deployment authorization.

Independent re-read of the current M22 HEAD established an important correction to the checkpoint's search: `3dce74b14fbb0dd045aeacb4eefd6cd9606a8822` now has a matching `kernel/s10plus/.build/out` artifact tree (ignored by Git, created by the committed build evidence). It contains `.config`, `Module.symvers`, `vmlinux`, `Image.gz`, four camera `.ko` files, and the rev26 4HA `.dtbo`. This closes the *artifact-availability* question without attempting to load or flash anything. The tree itself is untracked build output; its identities are recorded in §56 so future work can distinguish its content from a source checkout.

## 50. Vendor static ELF and AArch64 metadata audit

Both release libraries were re-parsed with pyelftools and GNU binutils read-only; no library function was executed.

- DTK9 `.dynsym` exposes the concrete metadata constructors `constructStaticInfo` at `0x165000`, `createExynosCameraSensorInfo` at `0xee020`, `m_createScalerAvailableStreamConfigurationsOutput`, `m_createControlAvailableHighSpeedVideoConfigurations`, and `m_createVendorControlAvailableHighSpeedVideoConfigurations`. `constructStaticInfo` calls `createExynosCameraSensorInfo` (disassembly at `0x165000–0x165108`), which dispatches on `getSensorId` and constructs the classes `ExynosCameraSensor3M3Base`, `3J1Base`, `2L4Base`, `4HABase` (and the remaining object path); those constructors populate per-sensor static-info fields. This is stronger than the earlier string-offset scan: it proves the metadata path is compiled and callable in the vendor HAL.
- The classes are selected by runtime sensor IDs and constructor arguments (`createExynosCameraSensorInfo` disassembly `0xee020–0xee2a0`), not by a literal global `availableStream` array. A section-wide pointer scan found no useful `.rodata` pointer table; the dimension patterns are local fields/constants inside the constructor and metadata routines, not a proved `camera_metadata` stream descriptor. The release-specific dimension candidates from §44 (`DTK9 0x7f310/0x7f318/0x7f370`, `FUL1 0x65820/0x658d0/0x65eb0`) remain candidate fields only.
- FUL1 has a separate Android relocation encoding (`SHT_ANDROID_RELA`, offset `0x635c0`, size 1008) plus RELR (offset `0x639b0`, size 840); DTK9 has standard `SHT_RELA` (offset `0x617b8`, size 114840). There are 42 rodata-pointing words in FUL1 `.data.rel.ro`, 19 in `.got`, and 370 in `.data`; DTK9 has no comparable dynamic table. Those counts identify relocation-bearing data islands, not decoded CameraCharacteristics.
- No symbol named `CameraCharacteristics` is present in either `.dynsym`; `availableStream`, `HighSpeed`, `Physical` and `Logical` are present as function/class names, proving code presence. They do not prove a physical-to-logical ID map, per-camera stream combinations, or advertised FPS. The stock XML profiles remain output-profile evidence only. The vendor gate therefore remains **BLOCKED** for per-camera CameraCharacteristics and physical/logical mapping, despite the new constructor/call-graph evidence.

The exact release hashes remain §37: DTK9 `libexynoscamera3.so` `c62a0a71...`, FUL1 `59037805...`. No claim is made that a bounded static parse can substitute for a stock runtime dump; executing the HAL is prohibited.

## 51. Samsung OSRC provenance exhaustion

The packs inventory was rechecked without extracting or executing proprietary data. Exact release packages are limited to the DTK9/AP tar and FUL1 ZIP/AP tar, plus vendor images and their extracted members; there is no `opensource`, `OSRC`, kernel source archive, or exact release source tree in `~/x/nuxel/packs`. The FUL1 provenance JSON identifies Samsung FUS (SmartDownload/BinaryInform), not a source release; it also records `sha256_enc4: null`, so it is a package-acquisition record rather than a complete cryptographic chain. The pinned Linux4 tree is `f7194c1d15eded1c2a1a4dc63825b26103435cc0` and the M22 commit tree is expected to reference the same upstream source; a local Nuxel patch layer means neither is proved pristine Samsung OSRC. The setA headers match the pinned source objects at their checked revision but carry the same provenance limit.

The prior exact-release Samsung OSRC searches returned no verified matching archive; no new archive was found in local packs. This is an **external-source absence (not proved impossible)**, not an unfinished local file-copy task. The safe disposition is to retain source-confidence `PARTIAL`, require any future uploader to supply a matching original archive with model/build/SHA-256 identity, and make **no** implementation authorization depend on an unverified OSRC claim. The OSRC gate is `BLOCKED_EXTERNAL_SOURCE`; it does not invalidate the source-mapped, explicitly qualified evidence already cited.

## 52. Five-sensor hardware control matrix

The rev26 DTS nodes at lines 2483–2687 were re-parsed together with the board module arrays and the native CIS/actuator code. Enum values are from `exynos-fimc-is-sensor.h`: `0x12` is AK737X, `0x64` is NOTHING, `0x0b` is the flash product, and `0x01` is the OIS MCU product. These are declaration/route facts, not measured actuator behavior.

| Sensor | Board control route (rev26) | Mode-level PD/VC fact | Native code observed | Control disposition |
|---|---|---|---|---|
| 2L4 rear main | AF AK737X I²C ch1; rear flash `0x0b`/S2MPB02; OIS MCU `0x01` addr `0x51` ch1 plus reset | `PD_MOD3` on ordinary rows, `PD_NONE` on high-speed/SSM; VC0/VC1/private streams | `ak7374.c` manual absolute position; `s5k-cis.c` exposure/VBLANK/gain; `s5k2l4` PAF stat enable for selected modes | Route confirmed; AF/OIS/PDAF function and range UNQUALIFIED |
| 3P9 ultrawide | AF NOTHING; flash `0x0b`; OIS NOTHING; no MCU | `PD_NONE`; VC0 RAW10 only | Native CIS exposure/VBLANK/gain; no AF/OIS node | Fixed-focus/route confirmed; no AF/OIS authorization |
| 3M3 rear tele | AF AK737X ch3; flash `0x0b`; OIS MCU `0x01` addr `0x51` ch3 plus shared reset; shared MCLK0 | All board rows `PD_NONE`; VC1 tail-PDAF geometry exists as receiver layout | `ak7374.c` manual position; 3M3 native OIS reset sequencing (`s5k-cis.c` 650–725) | AF/OIS route confirmed; PDAF algorithm/function not proved |
| 3J1 front main | AF AK737X ch5; no flash; OIS NOTHING | `PD_MOD3` on PD rows (A00/A08 etc), `PD_NONE` on nonPD rows; 12-hole PDAF bitmask in native `set_paf_stat_enable` | Native CIS controls; no continuous AF loop | AF route confirmed; PD/nonPD mode separation controls authorization |
| 4HA front aux | AF NOTHING; flash NOTHING; OIS NOTHING; no MCU | `PD_NONE`; two-lane VC0 RAW10 | Native CIS timing/controls; front-aux module probe route | Fixed-focus/route confirmed; no AF/OIS authorization |

Per-sensor control implementation detail: `s5k-cis.c` now exposes only `V4L2_CID_VBLANK`, `V4L2_CID_EXPOSURE`, `V4L2_CID_ANALOGUE_GAIN` plus read-only link/pixel/hblank controls (lines 763–851). `s5k_set_ctrl` writes `0x0202` exposure, `0x0204` analogue gain and `0x0340` frame length; vblank modifies the exposure range. There is no OIS, EIS, flip, temperature, flash, test-pattern or PDAF-output application control in that handler. `ak7374.c` exposes only `V4L2_CID_FOCUS_ABSOLUTE`, with `AK7374_POS_MAX=511` and `AK7374_FIRST_POS=120`; it performs manual high/low position writes and no single/continuous autofocus search, lens calibration or readiness state. The board/modules declare the routes; unit range and optical behavior still require later read-only calibration and supervised physical qualification.

## 53. AF/PDAF intelligence closure

The decisive source-level distinction is now explicit: **PD_MOD3/PD_NONE is a mode/VC declaration, not a completed PDAF pipeline**. 2L4 has `PD_MOD3` on its ordinary mode rows and `PD_NONE` on high-speed/SSM rows; its native `sensor_2l4_cis_set_paf_stat_enable` marks the corresponding mode set in `cis_shared_data.paf_stat_enable` (2L4 driver lines 878–901). 3J1 has the same mode-dependent PD/nonPD split and a 12-case `paf_stat_enable` switch (3J1 driver lines 470–495); its A12/A14 nonPD source tables are the exact native tables, while A00/A08 remain distinct PD variants. 3M3 has `PD_NONE` on every board row and no source-backed PD mode; its VC1 128×736 tail is a receiver/VC layout, not proof that PDAF statistics are decoded. 3P9 and 4HA have `PD_NONE` and no board PD pipeline. `ak7374.c` supplies only manual lens positioning for the three AK737X routes; no native single/continuous AF or PDAF-to-actuator feedback loop was found in the inspected code. The source therefore resolves **implementation intelligence** (routes, mode gates, manual range and lack of a closed loop) but not calibrated AF behavior or vendor HAL AF exposure. AF/PDAF is `IMPLEMENTED_MANUAL_ONLY / PHYSICALLY_UNQUALIFIED`, not a positive continuous-AF gate.

## 54. OIS, EIS and HDR implementation intelligence

**OIS:** rev26 declares `ois product_name=0x64` (NOTHING) for all five and, separately, an MCU `product_name=0x01` at `0x51` on 2L4 ch1 and 3M3 ch3, with `gpio_ois_reset = <&gpg0 0x06 0x01>`. Native `s5k-cis.c` carries the 3M3 OIS reset node (`/fimc-is_sensor_3m3@5A`) and sequence at lines 650–725: 8 ms after sensor reset, deassert OIS reset, 20 ms wait; the 3M3 supply list also includes OIS rails. No OIS firmware, gyro calibration, closed-loop actuator or V4L2 control is present in the inspected native files. This is **route/reset implementation present; OIS function unproven**.

**EIS:** no sensor register table or CIS callback implements electronic stabilization in the inspected source. It requires motion samples, synchronized timestamps, crop/overscan and an ISP/GPU consumer; the native s5k handler has none. EIS is **NOT_IMPLEMENTED_IN_INSPECTED_NATIVE_PATH**, not a sensor mode.

**HDR:** no inspected native CIS callback uses `hdr_ctrl_by_again` as an active path (the five sensor drivers set it false), and no sensor HDR/staggered-exposure selector was found. The only HDR-adjacent board declarations are 2L4 A18/A19 `EX_DRAMTEST` factory sections (not ordinary HDR) and SSM/mode2 high-speed rows, which are special-purpose. Stock `libMultiFrameProcessing20*`/`libLocalTM*` and provider libraries identify candidate proprietary processing, not a per-camera HDR mode map. Native HDR, sensor staggered HDR, multiframe/AEB and ISP tone mapping therefore remain **distinct, source-unimplemented or proprietary-unproved** mechanisms. HDR gate remains `BLOCKED` for an exact per-camera enable path; no automatic enable is safe.

## 55. Ordered register equivalence for all 71 operational setA modes

The comparison grammar was the actual `s10s5k1` helper: 12-byte table descriptors, five-byte `reg,u16/value,u16/width,u8` operations, delay `0xffff`/`0x0`, burst `0xfffe`, and Android burst payloads stored as big-endian halfwords in the `.s5k` container. Source arrays were parsed as `(register,value,length)` triplets; `I2C_MODE_BURST_ADDR/DATA` groups were byte-order expanded against the container burst payload, and `I2C_MODE_DELAY` was canonicalized to `0xffff` for hashing. Repeats, ports, pages, delays, burst order and both burst bodies were retained; no deduping or summary was used. The 2L4 source effective global is `Reset_TnP + Global` because the vendor 2L4 driver writes both at camera entrance (lines 462–490); all other effective globals are the `Global` array. The raw source hash below is the first 16 hex digits of SHA-256 over the canonical ordered op tuple, not a container file hash.

The complete global comparison is decisive for the four loaded containers: effective source versus `.s5k` global is byte-order/op-for-op identical for 3P9 (48 ops), 3M3 (42), 3J1 (28), and 2L4 after `Reset_TnP+Global` (485). Their full SHA-256 values are respectively `a590cdde0d317f4b7d8c67652bcc1a03f3b3f23142d9716e48babf2fde682109`, `2bbe2a54fa88b03961e1e6a1af75c341587d16113d76a55bbd8b6199c450038b`, `47a3012a07b3e508eef7590764adf7d54fe05a32adcfdbaad8dd0db79d3cf535`, and `77db3f41ac85f7b8b8490102d2568dd778c902cef30cabdc284b81fde0c99d35`. The earlier 2L4 `0x6028` vs `0xFCFC` apparent difference is resolved: those first ops are the preceding `Reset_TnP` preamble, not a conflicting Global. The `s5k-cis.c` runtime also writes a final page `0x4000`, mode-select `0x0100` and stop page/mode on every stream; those shared runtime epilogues are not part of the source setfile comparison and are separately present in the driver. The eight exact **mode-table** matches remain exactly: 2L4 A01/A05, 3P9 A00/A10, 3M3 A00/A05, 3J1 A12/A14 (all matching container mode table IDs; exact table ID is shown below). No other one of the 70 board-matched rows has an exact expanded mode-table match; this is a proved **missing or unequal mode-table** result for the loaded M22 revision, not a claim that the sensor cannot produce it. 4HA has no `.s5k` container at all in the M22 firmware directory; its seven source setA tables were inspected and separately resolved from the compiled CIS object (§56), but native container equivalence is `IMPLEMENTATION_MISSING`. 2L4 A18/A19 are factory/DRAM sections, and 3J1 A21 has a board declaration but no matching pointer entry in the observed 22-entry pointer array; both remain uncomparable and specially classified.

Every operational setA row (71 = 20 2L4 including A18/A19, 14 3P9, 10 3M3, 22 3J1, 7 4HA; the 70 board-matched count excludes 2L4 A19 and 3J1 A21; 3J1 A19 is included as the added 60 FPS board row, while 3J1 A21 remains a board declaration without a matching pointer in the 22-entry array in §55) is accounted for below. The compact hash and op-count columns are the canonical source-mode comparison; `E` means an exact expanded container mode table match. Rows with no `E` are source-present but not equal to any loaded native mode table (or, for 4HA, have no native container).

| ID | Geometry | Nominal FPS | PD/VC | Ops | Ordered canonical hash | Exact container |
|---|---|---:|---|---:|---|---|
| 2L4-A00 | 4032×3024 | 30 | PD_MOD3 | 294 | `97f916e46a7edbd2` | - |
| 2L4-A01 | 4032×2268 | 60 | PD_MOD3 | 226 | `e4a0e6259b6af29a` | E3 |
| 2L4-A02 | 4032×2268 | 30 | PD_MOD3 | 294 | `61f383bc60d3bd97` | - |
| 2L4-A03 | 4032×1908 | 30 | PD_MOD3 | 294 | `18ebcca073527e71` | - |
| 2L4-A04 | 3024×3024 | 30 | PD_MOD3 | 294 | `755a3aef86015e0a` | - |
| 2L4-A05 | 2016×1512 | 30 | PD_MOD3 | 214 | `75d062697c8184a3` | E2 |
| 2L4-A06 | 2016×1134 | 30 | PD_MOD3 | 214 | `472d178167bcd3a7` | - |
| 2L4-A07 | 1504×1504 | 30 | PD_MOD3 | 214 | `7ed22ddb1567cad6` | - |
| 2L4-A08 | 4032×3024 | 24 | PD_MOD3 | 294 | `d35747b56de094ba` | - |
| 2L4-A09 | 4032×2268 | 24 | PD_MOD3 | 294 | `eabf8c5e61b1850e` | - |
| 2L4-A10 | 4032×1908 | 24 | PD_MOD3 | 294 | `d1530aba7e64e049` | - |
| 2L4-A11 | 3024×3024 | 24 | PD_MOD3 | 294 | `08ef199d5c2b3f32` | - |
| 2L4-A12 | 2016×1134 | 240 | PD_NONE | 214 | `2e0a09d96a81ce13` | - |
| 2L4-A13 | 1008×756 | 120 | PD_NONE | 214 | `8675d6cf273c760f` | - |
| 2L4-A14 | 2016×1134 | 60 | PD_NONE | 318 | `71c842918697e637` | - |
| 2L4-A15 | 2016×1134 | 60 | PD_NONE | 318 | `1308e3c24964e1f9` | - |
| 2L4-A16 | 1280×720 | 60 | PD_NONE | 318 | `2ea7785e140135e4` | - |
| 2L4-A17 | 1280×720 | 60 | PD_NONE | 318 | `cd577b9036645686` | - |
| 2L4-A18 | 4032×3024 | 30 | PD_NONE | 152 | `32530a8626923199` | - |
| 3P9-A00 | 4608×3456 | 30 | PD_NONE | 53 | `dbdd80ac5689eddb` | E2 |
| 3P9-A01 | 4608×2592 | 30 | PD_NONE | 53 | `014ebde6c39166ed` | - |
| 3P9-A02 | 4608×2240 | 30 | PD_NONE | 53 | `0f18b0ffe57e3a57` | - |
| 3P9-A03 | 4608×2184 | 30 | PD_NONE | 53 | `bbfb1df04f92c4b4` | - |
| 3P9-A04 | 3456×3456 | 30 | PD_NONE | 53 | `32372378af895d1a` | - |
| 3P9-A05 | 4608×3456 | 24 | PD_NONE | 53 | `4c69bf8817670478` | - |
| 3P9-A06 | 4608×2592 | 24 | PD_NONE | 53 | `6eef3ef694d5b2b6` | - |
| 3P9-A07 | 4608×2240 | 24 | PD_NONE | 53 | `a6f1c759aaf17f5a` | - |
| 3P9-A08 | 4608×2184 | 24 | PD_NONE | 53 | `6c80b4e4bd52d710` | - |
| 3P9-A09 | 3456×3456 | 24 | PD_NONE | 53 | `ff6db90d7725c88e` | - |
| 3P9-A10 | 2304×1728 | 60 | PD_NONE | 53 | `02a6972d03d146d4` | E1 |
| 3P9-A11 | 2304×1296 | 60 | PD_NONE | 53 | `f3f87a4712c3eaed` | - |
| 3P9-A12 | 1728×1728 | 60 | PD_NONE | 53 | `935e5d5a2a47a9c0` | - |
| 3P9-A13 | 1152×864 | 112 | PD_NONE | 53 | `5e54e75d2548994e` | - |
| 3M3-A00 | 4032×3024 | 30 | PD_NONE | 55 | `99470509ce6f6548` | E1 |
| 3M3-A01 | 4032×2268 | 30 | PD_NONE | 55 | `d6b7217ab71c06c1` | - |
| 3M3-A02 | 4032×1960 | 30 | PD_NONE | 55 | `b3472082438090d3` | - |
| 3M3-A03 | 4032×1908 | 30 | PD_NONE | 55 | `832a8baf40472521` | - |
| 3M3-A04 | 3024×3024 | 30 | PD_NONE | 55 | `bb58da8aa622298f` | - |
| 3M3-A05 | 2016×1512 | 30 | PD_NONE | 55 | `b5f642c18352025d` | E2 |
| 3M3-A06 | 1504×1504 | 30 | PD_NONE | 55 | `40cfea8f83f38258` | - |
| 3M3-A07 | 1920×1080 | 60 | PD_NONE | 55 | `596e4811631ad5b1` | - |
| 3M3-A08 | 1344×756 | 120 | PD_NONE | 55 | `fe1576f84cd8b5c2` | - |
| 3M3-A09 | 2016×1134 | 30 | PD_NONE | 55 | `eb9c12a2d639f721` | - |
| 3J1-A00 | 3648×2736 | 30 | PD_MOD3 | 326 | `359303a731215932` | - |
| 3J1-A01 | 2736×2736 | 30 | PD_MOD3 | 326 | `aa0289e00364ef48` | - |
| 3J1-A02 | 3968×2232 | 30 | PD_MOD3 | 326 | `f2e0a06872a06eb4` | - |
| 3J1-A03 | 3968×1880 | 30 | PD_MOD3 | 326 | `96c6a0f9ad82260f` | - |
| 3J1-A04 | 2944×2208 | 30 | PD_MOD3 | 326 | `a4cb4688fd35b33b` | - |
| 3J1-A05 | 3216×1808 | 30 | PD_MOD3 | 326 | `833772df23e94b3b` | - |
| 3J1-A06 | 3216×1528 | 30 | PD_MOD3 | 326 | `6f61cc77cff09e04` | - |
| 3J1-A07 | 2208×2208 | 30 | PD_MOD3 | 326 | `a2756f45b77ebb25` | - |
| 3J1-A08 | 1824×1368 | 30 | PD_MOD3 | 326 | `6a8f1c3009b3a3a9` | - |
| 3J1-A09 | 1988×1120 | 120 | PD_NONE | 326 | `d138e92604dce826` | - |
| 3J1-A10 | 1988×1120 | 240 | PD_NONE | 326 | `11abe494640ef583` | - |
| 3J1-A11 | 912×684 | 120 | PD_NONE | 326 | `c76625df8e16ea52` | - |
| 3J1-A12 | 3648×2736 | 30 | PD_NONE | 359 | `305dbc6e56702342` | E1 |
| 3J1-A13 | 3968×2232 | 30 | PD_NONE | 359 | `27dd39047f6d8d93` | - |
| 3J1-A14 | 1824×1368 | 30 | PD_NONE | 356 | `31853873bd6ffa81` | E2 |
| 3J1-A15 | 1472×1104 | 30 | PD_MOD3 | 326 | `4bf2f429beb38cca` | - |
| 3J1-A16 | 1616×904 | 30 | PD_MOD3 | 326 | `2faf390eebc92e7b` | - |
| 3J1-A17 | 1616×768 | 30 | PD_MOD3 | 326 | `3ae0a15f7d806dd2` | - |
| 3J1-A18 | 1104×1104 | 30 | PD_MOD3 | 326 | `41da56d48aad50ab` | - |
| 3J1-A19 | 3648×2736 | 60 | PD_NONE | 433 | `aed5869b7961974d` | - |
| 3J1-A20 | 3968×2232 | 60 | PD_NONE | 326 | `d26b34072587b923` | - |
| 3J1-A21 | 3216×2208 | 30 | PD_MOD3 | 0 | `NO_ARRAY` | - |
| 4HA-A00 | 3104×2326 | 30 | PD_NONE | 50 | `46b3567e3d23f1f9` | - |
| 4HA-A01 | 2744×2056 | 30 | PD_NONE | 50 | `3e3a05a77c12a52e` | - |
| 4HA-A02 | 3104×1746 | 24 | PD_NONE | 50 | `0ceeab06ab4c0dc4` | - |
| 4HA-A03 | 3104×1746 | 30 | PD_NONE | 50 | `c122bea56fc2a150` | - |
| 4HA-A04 | 3104×1472 | 24 | PD_NONE | 50 | `f0cea03cb0110181` | - |
| 4HA-A05 | 2328×2328 | 24 | PD_NONE | 50 | `ee3db4b0dd648d90` | - |
| 4HA-A06 | 768×576 | 120 | PD_NONE | 50 | `4eb58bdcf3070cef` | - |
| 2L4-A19 | 4032×3024 | 30 | PD_NONE | 9 | `543b6cd5adcdf44a` | - |
Table notes: 3J1-A00 appears once; the second `config_module_3j1` PD_NONE `EX_PDSTAT_OFF` row at mode 0 is the face-recognition PDAF-statistics switch and is not a new setA pointer entry. The 3J1-A19 row is the board's `EX_NONE` 60 FPS duplicate geometry; its source pointer is A19 (`sensor_3j1_setfile_A_3648x2736_60fps`), not the first 30 FPS A00. 2L4-A18 is `section1` (152 ops) and 2L4-A19 is the separate `section2` (9 ops) file-only factory section; both have `EX_DRAMTEST` board semantics and no ordinary stream authorization. 2L4-A01 and A05 etc. are exact only at mode-table level; the full effective comparison is valid only for the four loaded global+mode combinations and is recorded as `EXACT_REGISTER_EQUIVALENT` **for the source-to-container static sequence only**, never a physical stream claim. Counting the 70 board-matched setA rows: 4HA contributes 7 board rows (0–6), 2L4 contributes 18 (A00–A17), 3P9 14, 3M3 10, and 3J1 21 (A19 is the added 60 FPS mode not present among the original 21-entry mapping; 7+18+14+10+21=70). The eight exact matches are 2L4 A01/A05, 3P9 A00/A10, 3M3 A00/A05 and 3J1 A12/A14. Thus 70 minus 8 minus 7 4HA-without-container equals **55** loaded-container rows lacking an exact expanded match; 4HA's 7 are separately `IMPLEMENTATION_MISSING` because no container exists. No earlier “62” value is used; this arithmetic is an offline implementation gap, not evidence of hardware impossibility. 4HA source arrays are in `fimc-is-cis-4ha.o` at `.rodata` addresses `0x390`, `0x2bb8`, `0x2960`, `0x2708`, `0x24b0`, `0x2258`, with sizes 0x1c8 or 0x258; no `.s5k` file or `s5k4ha` manifest entry exists, so native container conversion remains `IMPLEMENTATION_MISSING`.

## 56. Consolidated camera-only kernel/module/deployment blueprint

**Source and build binding.** The inspected M22 source commit is `3dce74b14fbb0dd045aeacb4eefd6cd9606a8822` (`camera: qualify offline build and record handset ABI blocker`); `drivers/s10-camera-v4l2/s5k-cis.c` SHA-256 `4861c3fcadfb828b40a0c98a77f9adb69d90d95c33a163e64463bf4d35ae0c93` and `s5k-fw.h` SHA-256 `7cc4854502980618d2c7cc21bbf3f661273992c7f158847b97abe948b44875` are unchanged from §36. The M22 committed build evidence (`docs/camera/mission22-kernel-build.log` SHA-256 `3fe386ad0a5f2efcca183ceea164f6383a879df2154109ebecd41737bbc012a3`) records a successful kernel/module build, but its output directory is ignored/untracked and is not a signed release artifact. The exact observed artifact hashes are:

| Artifact under M22 `kernel/s10plus/.build/out/` | SHA-256 |
|---|---|
| `.config` | `b6c0453b9ec917a6d961a814e56c27d2c4a537f244629e7b512aed525e48290a` |
| `Module.symvers` | `5906fb3b2b9fe40410a5c7c39abfe599c41b9d74d2b674155b3d06b9212b1fe2` |
| `vmlinux` | `a1f1a36578845a8c31a3bc66a8deff29cadfc89da328bc2890758f38664a9525` |
| `arch/arm64/boot/Image.gz` | `25e91e7a39cd3bab8842c99e5a782a7d3a05ed2bbfe85f047ad89f43f6755dc9` |
| `drivers/media/platform/s10-camera-v4l2/s5k-cis.ko` | `10bacb099fe88d7826495c0de1ebc309fca882b55676f04bdda83fde351c7308` |
| `.../exynos9820-csis.ko` | `c04c7b777707547c979c96324511d886144907b701c150117a1d71c52bd5339d` |
| `.../ak7374.ko` | `53f8a807f2f93769e3d747de030a773bdf081b6590738ba333f4445f58d4657b` |
| `.../s10-isppre-hold.ko` | `e41e8be74626b636a7add6ac5a3f01f2982149fb7f96647603c5603b3e90189a` |
| `arch/arm64/boot/dts/samsung/exynos9820-beyond2lte_eur_open_26.dtbo` | `aeb0ff322b468a0b1ebf1e3aa9df4c029c51d65d76f41bc47d1678d2fe218a26` |

**Build contract.** `.config` has `CONFIG_CMA_SIZE_MBYTES=256`, `CONFIG_VIDEO_S10_CAMERA=m`, `CONFIG_MODULES=y`, `CONFIG_MODULE_UNLOAD=y`; `modules.order` lists CSIS, CIS, AK7374 and s10-isppre-hold. `Module.symvers` exports the four `s5k_cis_*_armed` symbols (CRC identities are recorded there). The built module vermagic is `4.14.253-gf7194c1d15ed-dirty SMP preempt mod_unload modversions aarch64`, whereas M22's committed manifest records read-only handset vermagic `4.14.253-g73727632c863-dirty`. Therefore this exact build is **not loadable on the current handset**; an ABI-compatible rebuild against the running kernel exports or a synchronized boot-critical image is required before any physical test. This is a genuine external/runtime dependency, not an offline comparison gap. No module was loaded and no artifact was copied.

**Camera-only packaging blueprint.** Keep the proven baseline (2L4 2016×1512@30 and 3P9 2304×1728@60, with existing native paths) untouched. For each newly authorized source row, either append its exact five-byte expanded table to the matching `.s5k` container (and update both `s5k-fw-manifest.h` copies plus the firmware SHA-256), or add the exact equivalent to the native CIS object; then update the `s5k-cis.c` `struct s5k_mode` geometry/link-frequency/crop/stream-mode gate, `s5k_decode_table` index, `struct s5k_model` mode count, and receiver/crop/VC validation. The new `4HA` image needs an explicit `s5k4ha.s5k` container and manifest line before any native container path can use it; do not substitute the binary stock `setfile_4ha.bin` (it is a vendor opaque blob, not the `S10S5K1` format). The baseline artifact's 4HA entries are table/timing declarations only; A01–A05 remain `MODE`/stream-disabled, A00 and A06 are stream-enabled in the observed source but require the same receiver and ABI checks. For every candidate, bind the exact `s5k-cis.ko`, `exynos9820-csis.ko`, `ak7374.ko`, `s10-isppre-hold.ko`, `Module.symvers`, DTBO, `.config`, firmware `.s5k` and user-space profile hash; a change to `.config`, DTBO, CSIS/crop/lane/VC or CMA requires a boot image update, while a compatible CIS/table-only change may be a reloadable module update. The exact flash count remains `UNKNOWN`; zero-flash is a goal, one consolidated camera-only boot update is a contingency.

**M22A/M22B/M23/M24/M12 handover.** M22A must convert only source-proved rows into containers or native arrays, using the ordered comparison in §55; it must not merge any row that differs from the inspected exact table without recording the expected data dependency. M22B must physically qualify every enabled row with native cadence, CSI CRC/error counters, exposure/gain limits, thermal/buffer pressure, Bayer phase, controls, privacy/lifecycle and rollback; no status in this report is PASS. M23 must keep 4HA-B05 (`1632×1224@60`) hidden until read-only front EEPROM sensor2/module identity and setA/B compatibility are checked; setA A00/A01/A02/A03/A04/A05 are the only source-authorized front-aux alternatives, with A00 timing corrected to 24.00 FPS. M24 must distinguish source authorization, native mode, processed mode and software-recording profile, preserving the existing qualified baseline and hiding higher unsustained profiles with measured reasons. M12 must retrieve unit EEPROM read-only, hash/validate IDs and checksums, and derive calibration; never write EEPROM. M21 must bind GPU ISP input/output formats, DMA-BUF ownership/fences, crop/colour and measured copies. Codec/MFC remain `DEFERRED_OUTSIDE_CAMAGEDDON` and are neither included nor a camera gate.

## 57. Final camera-only certification and exit

| Gate | Final verdict | Evidence / residual limit |
|---|---|---|
| Vendor static closure | `PASS_WITH_DOCUMENTED_LIMITATION` | ELF constructors, call graph, relocation/data candidates and release hashes established; per-camera CameraCharacteristics/physical-logical advertisement still requires stock runtime or deeper proprietary layout proof |
| OSRC provenance | `BLOCKED_EXTERNAL_SOURCE` | no matching archive in packs or exact-release local source; source confidence remains partial; no pristine-source claim |
| Five-sensor controls | `PASS_WITH_DOCUMENTED_LIMITATION` | rev26 routes, enums and mode-level PD/VC matrix established; unit calibration and behavior remain UNQUALIFIED |
| AF/PDAF | `PASS_WITH_DOCUMENTED_LIMITATION` | AK737X manual positioning and mode-specific PAF-stat semantics identified; no closed-loop AF, no PDAF output proof, physical qualification open |
| OIS/EIS | `BLOCKED_FUNCTIONALLY` | OIS MCU routes/reset and missing OIS consumer identified; no gyro/controller firmware or EIS implementation; physical data absent |
| HDR | `BLOCKED_FUNCTIONALLY` | no active native HDR/staggered path; only special DRAM/SSM sections and proprietary candidates; exact enable path absent |
| Ordered register equivalence | `PASS_FOR_LOADED_STATIC_TABLES / IMPLEMENTATION_GAP_DOCUMENTED` | four loaded globals equal (including 2L4 reset preamble); 8 exact mode tables; 55 loaded-container rows lack exact match; 7 4HA rows lack any container; exact IDs/hashes in §55 |
| Consolidated deployment blueprint | `PASS_WITH_DOCUMENTED_LIMITATION` | source, artifact hashes, config, modules, DTBO, ABI mismatch and packaging order bound; live vermagic rebuild/qualification is external/physical dependency |
| EEPROM/calibration intelligence | `PASS_WITH_DOCUMENTED_NONBLOCKING_LIMITATION` | layouts/addresses declared; unit dump remains M12 read-only/private |
| SetB60 disposition | `PASS_WITH_DOCUMENTED_NONBLOCKING_LIMITATION` | B05 remains hidden; setA alternatives defined |
| Physical qualification | `BLOCKED` | no handset, flash, load or measurement; every functional physical state is UNQUALIFIED |
| Hardware codec/MFC | `DEFERRED_OUTSIDE_CAMAGEDDON` | not investigated, not a camera gate |
| Single-document integrity / isolation | `PASS` | byte-preserved 191167-byte prefix; no prohibited action |

**Q++ camera-only verdict:** `SHERLONQ_CERTIFICATION=NOT_CERTIFIED` and `SHERLONQ_PRE24_FINAL_BLOCKED` remain controlling. The target labels `SHERLONQ_WOLMES_APPROVED=YES`, `WONQADEMY_APPROVED=YES`, and `INVESTIGATION_SAFE_TO_STOP=YES` are **not awarded**: OSRC absence is external, but physical qualification and live ABI/stock-advertisement dependencies are still open, and no evidence before this append supports a Q++ PASS. The honest offline status is **offline investigation substantially complete, deployment/functional certification blocked**, with no percentage claimed. `SINGLE_AUTHORITATIVE_DOCUMENT=YES`; `ORIGINAL_DOCUMENT_PRESERVED=YES`; `INVESTIGATION_SAFE_TO_STOP=NO` for certification purposes (independent offline analysis may pause here only with the exact limitations above). Zero handset/SSH/ADB calls, zero reboots/TWRP/flashes, zero firmware loads, zero builds, zero implementation edits, zero other-worktree edits, zero proprietary execution and zero MFC/codec investigation were performed.


Post-append machine verification: prefix comparison `now[:191167] == saved_prefix` returned **True**; saved prefix SHA-256 `d919405f0876a9c148ececd30c6098d6c81ba211160c358f9354a1f40fa4d77b`. Final appended file SHA-256 before this closing paragraph was `590befb10b7d4b5620907384835de26bcb386189a6e09c2693347debb5912ea4`; this final paragraph is appended after that measurement. The §55 arithmetic correction is controlling: 8 exact mode tables, 55 loaded-container rows without an exact match, and 7 4HA rows with no native container. No earlier sentence is silently treated as corrected elsewhere.


# PART VI — OSRC TRIDENT R2: CONSOLIDATED EXTERNAL RESEARCH

## 58. Evidence precedence and reconciliation

The complete original local investigation above is preserved byte-for-byte. Its latest corrections and authorization gates (§49–57) control implementation. The external reports below are supplied research, not independently reverified by this consolidation. Where an external report lacked access to local evidence, its negative search result does not override the local evidence. External source citations and URLs are retained as supplied; session-specific citation markers may not resolve outside their original conversations.

## 59. Consolidated findings and controlling decisions

| Area | Consolidated disposition |
|---|---|
| OSRC | Corroborated lineage; exact DTK9/FUL1 archives and checksums remain unavailable. |
| OIS | Local rev26 MCU routes and reset evidence in §52–54 take precedence over external reports that could not identify the address. Controller identity, protocol, firmware and physical function remain unresolved. |
| EIS | Native architecture supported by external Linux building blocks; implementation and physical calibration remain outstanding. |
| HDR | External report E identifies an active 3J1 WDR control path in downstream source, refining earlier negative searches. This is not proof of native Nuxel implementation, CSI transport, a qualified HDR mode or authorization. Other sensors remain negative or incomplete as detailed below. |
| AF/PDAF | Local manual positioning and mode-specific statistics declarations remain controlling; closed-loop AF and decoded PDAF are unqualified. |
| 4HA | Preserve setA restrictions and hidden setB B05. |
| Ordered equivalence | Preserve §55 and §57: eight exact mode tables, 55 loaded-container gaps and seven 4HA rows without a container. |
| Vendor metadata | Local static inspection is stronger than external reports that did not inspect the binaries; runtime advertisement remains unresolved. |
| Certification | No new physical evidence; §57 NOT_CERTIFIED remains controlling. |

## 60. Engineering handover

Use the local authorization matrix and deployment gates as the implementation baseline. Prioritize source-pinned offline preparation, independent EIS and sequential HDR architecture, and targeted closure of OIS and 3J1 WDR transport questions. Do not promote external candidate findings to enabled modes or bypass the existing qualification gates. MFC remains outside the final camera-only scope.



---

<a id="r3-closure"></a>

# Current research extension — OSRC TRIDENT R3

This is the newest detailed closure report, including the complete gap register, AF/PDAF and WDR specifics, firmware hashes, EIS timestamp corrections, video architecture, task register and final disposition. Its source text is retained in full.

# OPERATION OSRC TRIDENT R3 — HYPERFOCUS FINAL CLOSURE

**Target:** Samsung Galaxy S10+ `SM-G975F` / `beyond2lte` / Exynos 9820 / board rev26 / Linux 4.14.253 / pinned kernel lineage `f7194c1d15eded1c2a1a4dc63825b26103435cc0` / stock references `G975FXXS9DTK9` and `G975FXXSEFUL1`.

**Scope and safety boundary:** static source investigation only. No handset was accessed; no firmware was loaded; no EEPROM was written; no MCU commands were issued; no camera mode is declared physically qualified. The controlling master already states that its setA inventories, timing calculations and authorization tables are source findings rather than physical certification, and its later reconciliation supersedes earlier external reports where those reports lacked local-source access. fileciteturn4file0 fileciteturn6file5

## Consolidated findings, reconciliation, gap audit, and methodology

**Mandatory report item — Executive findings.** The R3 closure materially strengthens six points. First, the exact DTK9/FUL1 Samsung OSRC archive problem remains genuinely external: no exact official archive filename, checksum or release payload was recovered, but the pinned kernel commit has a new independent provenance anchor because postmarketOS itself packages the Linux4 tarball at exactly `f7194c1d15eded1c2a1a4dc63825b26103435cc0` and publishes a SHA-512 for that tarball. That proves a reproducible public kernel object existed independently of the Nuxel checkout, but it still does **not** prove that object equals either exact Samsung DTK9 or FUL1 source release. citeturn386894search0

Second, the most important HDR correction remains the active S5K3J1 WDR control path. The reconciled master establishes active WDR enable and separate short/long exposure programming (`0x021E`, `0x0202`, `0x0226`); this supersedes blanket “no sensor HDR evidence” conclusions from earlier external passes. The missing dependency is now narrowly defined: source inspection has not proved how the second exposure is transported through CSIS/FIMC-IS to native userspace, so WDR register control is `SOURCE_CONFIRMED`, but complete native WDR acquisition remains `PARTIALLY_RESOLVED`. fileciteturn5file0 fileciteturn5file3

Third, OIS architecture is more closed than the early reports suggested. Rev26 source identifies an MCU product declaration `0x01`, I²C address `0x51`, rear-main channel 1, telephoto channel 3, shared reset resources, and a source-observed reset sequence; therefore the old claim that the S10+ OIS address was unknown is superseded. What remains unknown is the controller silicon identity, command/register protocol, firmware identity/format, gyro exchange, calibration semantics and closed-loop state machine. OIS can therefore be represented and safely held inactive, but not functionally driven. fileciteturn5file4 fileciteturn5file7

Fourth, AF/PDAF closure is now cleanly split between mechanics and intelligence. Rear main, tele and front main have AK737X routes; the accessible native actuator path is manual absolute positioning, not a complete autofocus algorithm. `PD_MOD3`, PAF-stat gates and VC declarations prove mode-specific phase-detection plumbing, not decoded PDAF statistics or a closed-loop AF solution. Ultrawide and front auxiliary are board-declared without AF actuator hardware. fileciteturn5file7 fileciteturn5file9

Fifth, MFC is no longer an “unknown blob exists somewhere” problem. The master independently establishes distinct stock `mfc_fw.bin` blobs in DTK9 and FUL1 and vendor codec declarations for Exynos AVC/HEVC up to 3840×2160, while Android camcorder profiles advertise 3840×2160 at 30 fps for the relevant cameras. The new external source pass confirms that Samsung's downstream MFC driver has explicit H.264 and HEVC encoder bandwidth paths, firmware-backed operation, 10-bit capability flags and a V4L2 mem2mem architecture. This is strong evidence that native encoding is architecturally reachable, but it does not elevate 4K60 or any sensor-listed rate to sustained Nuxel recording capability. fileciteturn6file0 citeturn917221search2

Sixth, S5K4HA remains constrained exactly as the latest master says: rev26 selects setA; A00's PLL arithmetic is approximately 24 fps despite a nominal 30-fps declaration; setA contains no intermediate 60-fps mode; setB B05 `1632×1224@60` is a real source-table lead but remains hidden until module identity and variant compatibility are established non-destructively. fileciteturn2file8 fileciteturn5file0

**Mandatory report item — Master-document reconciliation.** The complete searchable master was treated as controlling, with later PRE24B corrections and the Part VI reconciliation taking precedence over earlier duplicated reports. In particular: the first external reports that said OIS address/route was unknown are superseded by rev26 MCU route evidence; blanket “no native HDR” conclusions are superseded for 3J1 by the active WDR path; the original “55 missing modes” wording is refined to 55 loaded-container rows without exact native ordered-mode matches plus seven 4HA rows with no native container; 3J1 A12/A14 non-PD existing tables must not be conflated with A00/A08 PD variants; and 4HA B05 is investigation-only, not conditionally authorised. fileciteturn2file9 fileciteturn6file5

Earlier external reports A–D and F were useful search records but some were explicitly incomplete or based on only partial access. Report E and the final local reconciliation are the controlling external/static layers because the master itself says Report E is the most directly reconciled pass and that later local evidence overrides external negative findings that lacked local access. fileciteturn6file2 fileciteturn6file5

**Mandatory report item — Complete outstanding gap register.** Unique IDs below separate static research blockers from hardware qualification. “Priority” reflects implementation impact, not risk severity.

| Gap ID | Outstanding question | Current class | Priority | Static or physical | R3 disposition |
|---|---|---|---|---|---|
| `GAP-A-OSRC-DTK9` | Exact Samsung OSRC archive, release ID, date, hash for DTK9 | `BLOCKED_EXTERNAL_SOURCE` | High | Static | Unresolved |
| `GAP-A-OSRC-FUL1` | Exact Samsung OSRC archive, release ID, date, hash for FUL1 | `BLOCKED_EXTERNAL_SOURCE` | High | Static | Unresolved |
| `GAP-A-DELTA` | Authoritative DTK9↔FUL1 camera kernel-source diff | `BLOCKED_EXTERNAL_SOURCE` | Medium | Static | Unresolved |
| `GAP-B-OIS-ID` | Exact OIS MCU silicon identity | `UNKNOWN` | Critical | Static/local-binary | Unresolved |
| `GAP-B-OIS-PROTO` | MCU command/register protocol and lifecycle | `BLOCKED_LOCAL_BINARY_INSPECTION` | Critical | Static/local-binary | Unresolved |
| `GAP-B-OIS-FW` | Exact OIS firmware binary/version/loader contract | `BLOCKED_LOCAL_BINARY_INSPECTION` | Critical | Static/local-binary | Unresolved |
| `GAP-B-OIS-SHARE` | Whether main/tele share one physical MCU or two endpoints behind shared resources | `PARTIALLY_RESOLVED` | High | Static + physical | Route known; physical topology not certified |
| `GAP-C-2L4-WDR` | Complete active 2L4 WDR write sequence and transport semantics | `PARTIALLY_RESOLVED` | Critical | Static | WDR gate known; programming tail unresolved |
| `GAP-C-3M3-WDR` | Complete 3M3 exposure write tail / dual-exposure semantics | `PARTIALLY_RESOLVED` | High | Static | Variables known; write semantics unresolved |
| `GAP-C-3J1-VC` | 3J1 second-exposure CSI/VC/data-type path and ISP representation | `PARTIALLY_RESOLVED` | Critical | Static + physical | Register controls proven, transport not |
| `GAP-C-3P9-HDR` | Any active native 3P9 dual-exposure path for this board | `SOURCE_CONFIRMED` negative for inspected path | Medium | Static | Long write remains commented |
| `GAP-C-4HA-HDR` | Any active simultaneous 4HA dual-exposure path | `SOURCE_CONFIRMED` negative/incomplete | Medium | Static | Active path writes short only |
| `GAP-D-PDAF-DECODE` | Decode and consume phase statistics for 2L4/3J1 and possible 3M3 tail-PD layout | `PARTIALLY_RESOLVED` | Critical | Static + physical | Routing/gates known; statistics semantics not |
| `GAP-D-AF-CLOSEDLOOP` | Native AF metric, search, tracking, calibration and convergence | `IMPLEMENTATION_INFERENCE` | High | Engineering + physical | Manual VCM control only |
| `GAP-E-GYRO-BINDING` | Exact rev26 IIO device, orientation matrix and camera-clock relation | `PARTIALLY_RESOLVED` | High | Static + physical | Gyroscope presence known; calibration not |
| `GAP-E-ZEROCOPY` | Actual 4.14 capture→GPU→encoder DMA-BUF interoperability and fences | `PHYSICAL_QUALIFICATION_REQUIRED` | High | Physical/software | Generic APIs confirmed |
| `GAP-F-MFC-FW` | Which stock MFC firmware is safe for the actual built kernel | `PARTIALLY_RESOLVED` | Critical | Static + physical | DTK9/FUL1 blobs differ |
| `GAP-F-MFC-4K60` | Sustained 3840×2160@60 H.264/HEVC Nuxel record path | `PHYSICAL_QUALIFICATION_REQUIRED` | High | Physical | Not authorised by source alone |
| `GAP-F-CMA` | Required contiguous/DMA memory for concurrent preview/record | `PHYSICAL_QUALIFICATION_REQUIRED` | Medium | Physical | Measure under workload |
| `GAP-G-4HA-ID` | Exact front-aux module/sensor revision | `UNKNOWN` | Critical | Local EEPROM read | Required before setB evaluation |
| `GAP-G-4HA-A00` | Actual A00 frame cadence: nominal 30 vs PLL ≈24 | `PHYSICAL_QUALIFICATION_REQUIRED` | Medium | Physical | Source contradiction retained |
| `GAP-G-4HA-B05` | setB B05 compatibility with physical module | `PHYSICAL_QUALIFICATION_REQUIRED` | High | Static + physical | Hidden by default |
| `GAP-H-ORDERED` | Remaining 55 ordered-table gaps and seven 4HA container absences | `PARTIALLY_RESOLVED` | High | Static | No new equivalence manufactured |
| `GAP-H-VENDOR-META` | Per-camera stock CameraCharacteristics and Samsung algorithm advertising | `BLOCKED_LOCAL_BINARY_INSPECTION` | Medium | Static | Bounded HAL disassembly needed |
| `GAP-PHYS-ALL` | Cadence, CSI errors, thermal, power, suspend/resume, optical quality | `PHYSICAL_QUALIFICATION_REQUIRED` | Critical | Physical | Not performed |

The master already documents the major outstanding physical set: OIS boot/reset/command behaviour, EIS timestamp/readout/latency/bias, HDR dynamic range and ghosting, and 4HA cadence/variant identity. R3 does not downgrade those gates. fileciteturn2file7 fileciteturn6file7

**Mandatory report item — Research methodology.** The source hierarchy actually used was: controlling attached master and its later corrections; public immutable/corroborating Samsung-derived kernel repositories; exact pinned-commit packaging metadata; Linux kernel V4L2 documentation; Mesa Panfrost documentation; and Samsung-derived Exynos9820 MFC/DTS source. Direct code/source pages were preferred to marketing claims. Where only architecture evidence was available, the finding remains `IMPLEMENTATION_INFERENCE` or `PARTIALLY_RESOLVED`, never `BOARD_SOURCE_CONFIRMED`.

**Mandatory report item — Sources actually inspected.** The two uploaded controlling inputs were searched across their complete indexed contents, with targeted full-document retrieval for reconciliation, HDR, AF/PDAF, MFC, 4HA and handover sections. fileciteturn5file1 fileciteturn6file5 Public sources inspected included the Linux4/Lineage Exynos9820 kernel lineage, postmarketOS's exact pinned package metadata, a Samsung-derived Exynos9820 downstream MFC implementation, current Linux V4L2 buffer/DMA-BUF documentation, and current Mesa Panfrost support documentation. postmarketOS identifies the same exact commit tarball used by the project and records its SHA-512, while LineageOS identifies `beyond2lte` as Exynos 9820 using a 4.14 kernel lineage. citeturn386894search0turn386894search2

**Mandatory report item — Sources unavailable or not inspected.** No exact DTK9/FUL1 Samsung OSRC payload was accessible. No official OIS MCU datasheet, OIS firmware payload or MCU command specification was recovered. No fresh disassembly of the supplied proprietary `libexynoscamera3.so`/`camera.exynos9820.so` binaries was performed in this R3 session; their earlier master-document static findings were preserved. No stock setfile binary was dynamically loaded. No handset EEPROM was read. The uploaded master was available through complete semantic search, but a single linear rendering of the very large document was truncated by the file interface; targeted searches were therefore used to retrieve later corrections and controlling sections. No claim below depends on silently assuming inaccessible material.

## Pillars A and B — exact provenance and OIS controller closure

**Mandatory report item — Pillar A: OSRC provenance.** The strongest new provenance fact is independent reproducibility of the pinned public kernel object: postmarketOS packages `linux-samsung-beyond1lte-f7194c1d15eded1c2a1a4dc63825b26103435cc0.tar.gz` directly from Linux4's Exynos9820 repository and records SHA-512 `8255fe212429de8cc8c99421ed2b8b369e849885cc8758eae1d280fdb8dbb00a7c99027015b7be37691a045a1b9a0ae787ed2f5a9c0d534af8d09189f555ab5c`. This is `CORROBORATED_SOURCE` for the pinned object, and materially strengthens the assertion that Nuxel's pinned source is not an invented/local-only tree. It does **not** establish exact DTK9 or FUL1 provenance, because that package metadata does not identify either firmware build as the upstream Samsung release source. citeturn386894search0

Public Exynos9820 trees continue to corroborate `SM-G975F/beyond2lte` support, and current Lineage metadata still binds the device to the Exynos9820 4.14 kernel family. None of the inspected public trees surfaced an immutable import statement tying the requested exact DTK9 or FUL1 build to a Samsung archive hash. citeturn386894search2turn987377search17

The master records a later-model official-source lineage example and community imports but correctly refuses to promote a later Android-generation source to an exact FUL1 match. It also records that the ten checked setA/setB headers were byte-identical between pinned Git HEAD and the local worktree, while selected MFC source files had local modifications. Consequently camera setfile claims are insulated from those particular worktree edits, but MFC deployment must distinguish pinned HEAD from local patch state. fileciteturn2file9

**Pillar A disposition:** `BLOCKED_EXTERNAL_SOURCE` for exact DTK9/FUL1 provenance; `CORROBORATED_SOURCE` for the exact pinned Linux4 kernel object; `UNKNOWN` for authoritative DTK9↔FUL1 camera-source deltas.

**Mandatory report item — Pillar B: OIS.** The rev26 board evidence is now sufficiently specific to define a native driver boundary. Rear main `S5K2L4` has AK737X AF and an OIS MCU endpoint declared at `0x51` on camera I²C channel 1. Rear tele `S5K3M3` has AK737X AF and an OIS MCU endpoint at `0x51` on channel 3; the master also records shared OIS reset resources and source-observed reset timing. Ultrawide, front main and front auxiliary do not have board-authorised OIS routes. fileciteturn5file7

This disproves the earlier external-report statement that the S10+ OIS I²C address was wholly unknown. The remaining unknown is more consequential: `product_name=0x01` is a Samsung internal enum/route declaration, not the physical MCU's vendor/part ID. Likewise, identical address values on different channels do not prove whether there is one shared physical controller, two endpoints, or an MCU fabric behind channel routing. That topology remains `PARTIALLY_RESOLVED`.

The downstream source also contains generic OIS firmware-open/version-extraction infrastructure according to the reconciled master, but generic loader code does not identify the firmware expected by this exact handset. Therefore `fimc_is_ois_fw_open()`-style code is usable as lifecycle architecture, not as permission to load an arbitrary image. fileciteturn5file4

A source-backed native OIS implementation is therefore realistic **in two phases**. Phase one can safely model regulators/clocks, reset GPIO, I²C endpoint ownership, error reporting and an explicit `disabled` state. Phase two must wait for controller identification and protocol recovery. It should start with non-mutating ID/version reads only after their register semantics are independently recovered. Firmware upload, calibration writes, self-test commands and lens drive commands must remain disabled until their exact semantics and failure modes are sourced.

A conservative native lifecycle is:

```text
probe resources
  → keep OIS disabled/reset-safe
  → identify endpoint non-destructively
  → verify firmware/version contract
  → read calibration/state only
  → initialise controller
  → enable requested OIS mode
  → monitor status/error
  → disable OIS before sensor/power teardown
  → reset/recover on protocol fault
```

AF and OIS must be treated as separate subsystems even though both affect image motion. The AK737X VCM can be manually positioned without proving that the OIS MCU is operational. Conversely, OIS activation must not overwrite lens-focus state or calibration.

**Pillar B disposition:** route/resources `BOARD_SOURCE_CONFIRMED`; exact MCU identity/protocol/firmware `BLOCKED_LOCAL_BINARY_INSPECTION`; physical OIS function `PHYSICAL_QUALIFICATION_REQUIRED`.

## Pillars C and D — native HDR/WDR and autofocus/PDAF closure

**Mandatory report item — Pillar C: HDR/WDR.** The final five-sensor static verdict is not “HDR unavailable”; it is sensor-specific.

| Sensor | Active source evidence | Multi-exposure control | Transport/fusion proof | R3 classification |
|---|---|---|---|---|
| S5K2L4 | `sensor_2l4_cis_is_wdr_mode_on()` and per-mode WDR support state; diagnostic access to `0x0202/0x021E/0x0226` | WDR-aware, exact active programming not fully closed | No complete second-exposure transport proof | `PARTIALLY_RESOLVED` |
| S5K3P9 | exposure routine computes values; active short write; analogous long write commented | No active dual write in inspected path | No board-proved multi-exposure path | `SOURCE_CONFIRMED` negative for inspected path |
| S5K3M3 | exposure function has long/short coarse values and validation | Write tail not completely recovered | Unknown | `PARTIALLY_RESOLVED` |
| S5K3J1 | runtime WDR enable plus short `0x0202` and long `0x0226` writes active | **Yes, source-confirmed** | Second exposure's CSI/ISP representation unresolved | `SOURCE_CONFIRMED` controls / `PARTIALLY_RESOLVED` end-to-end |
| S5K4HA | computes dual values but active inspected path writes fine `0x0200` and short `0x0202` only | No active long write found | No multi-exposure path proved | `SOURCE_CONFIRMED` negative/incomplete |

These findings are controlling over earlier blanket negative reports. fileciteturn5file0 fileciteturn5file5

For S5K3J1, base setfiles initialise WDR disabled, while the runtime exposure path can enable WDR and program separate long/short coarse integration. This matters: the setfile not advertising WDR by itself is not evidence that WDR is dead code. Conversely, active register writes still do not prove that both exposure samples become independently available to native Linux. The remaining required call chain is `CIS WDR state → mode eligibility → exposure writes → sensor output data type/VC → CSIS receiver routing → FIMC-IS processing → DMA buffer/metadata`. Until the latter half is mapped, native WDR enablement should be compiled behind a disabled capability flag. fileciteturn5file5

For S5K2L4, the existence of a WDR predicate and WDR-related register reads proves source awareness, but read access to an address is not proof of its write semantics. The AEB/factory DRAM modes remain excluded from HDR classification. fileciteturn5file4

For S5K3P9, official product-level “Smart WDR/HDR” claims cannot override the actual target driver path where the candidate long-exposure write is commented. Target-board implementation authority therefore remains absent. fileciteturn3file7

For S5K4HA, sequential bracketing is the authorised HDR route on setA. B05 must not be used as a high-rate HDR shortcut because it belongs to the unqualified setB variant. fileciteturn5file0

An independent native Linux HDR path is already implementation-feasible without Samsung Android userspace: expose ordinary V4L2 exposure/analogue-gain controls, acquire sequential RAW frames, register them with gyro/optical-flow assistance, merge radiance using motion rejection, then tone-map. This is not native sensor HDR, but it is a complete open design path.

**Mandatory report item — Pillar D: AF/PDAF.** Rev26 source establishes three actuator-bearing cameras: rear-main 2L4, rear-tele 3M3 and front-main 3J1 use AK737X-family routes. The inspected native actuator implementation exposes manual absolute focus only; the reconciled master records `V4L2_CID_FOCUS_ABSOLUTE`, a 0–511 position range in the accessible AK7374 code, and no kernel single-shot/continuous autofocus search state machine. That is actuator control, not autofocus. fileciteturn5file9

Mode-specific PDAF declarations are strongest for 2L4 and 3J1. 2L4 ordinary modes have `PD_MOD3` while special high-speed paths drop to `PD_NONE`, and the driver's PAF-stat gate mirrors the mode set. 3J1 similarly separates PD and non-PD variants and has a multi-case PAF-stat enable switch. These facts prove the kernel is aware of PD-capable modes. They do not establish the phase-pixel geometry decoder, confidence metric, defocus conversion or AF feedback loop. fileciteturn5file9

3M3 is more ambiguous: board rows are `PD_NONE`, while receiver layout evidence includes a tail-PDAF geometry. This must be treated as transport-layout evidence only, not authorisation to claim usable tele PDAF. fileciteturn5file7

3P9 ultrawide and 4HA front auxiliary are fixed-focus at the board-routing level because their AF product is declared `NOTHING`; no software AF algorithm can create a missing lens actuator. fileciteturn5file7

A native closed-loop AF architecture should therefore use: AK737X `FOCUS_ABSOLUTE` for commanded lens position; per-frame sharpness/contrast metrics as universal fallback; decoded PDAF statistics where source semantics can be reconstructed; calibrated position→dioptre or position→focus-distance tables derived from read-only module calibration and physical sweep tests; hill-climbing/coarse-to-fine search for single AF; predictive PDAF-assisted updates for continuous/video AF; and hysteresis/dead-band to avoid lens chatter. Kernel space should expose mechanics and statistics, while userspace owns search/tracking policy.

## Pillars E, F, G, and H — EIS, video, fifth eye, and residual closure

**Mandatory report item — Pillar E: EIS.** The target device is independently documented as having a gyroscope, and the Linux camera side has standard timestamp and DMA-BUF mechanisms. V4L2 buffer metadata can explicitly identify monotonic timestamps and start-of-exposure versus end-of-frame source semantics; V4L2 DMA-BUF import/export is the standard zero-copy-capable handoff mechanism. citeturn386894search2turn937710search1turn937710search2turn937710search6

The corrected EIS architecture should not hard-code `CLOCK_BOOTTIME` as guaranteed. The kernel documentation says applications must inspect V4L2 timestamp flags to determine clock/type and SOE/EOF source; therefore Nuxel should detect the actual camera timestamp semantics at runtime and transform IIO timestamps into that same domain. citeturn937710search1turn937710search2 This is a refinement over earlier master wording that treated one clock choice as the preferred design.

Modern Mesa Panfrost explicitly supports Mali-G76 as a Bifrost v7 GPU for OpenGL/OpenGL ES, with Vulkan support present in current Mesa. That establishes a modern open GPU-warp path for G76, but it does not prove that Nuxel's downstream 4.14 GPU stack exposes the same import/fence behaviour; that exact interoperability remains physical/software qualification. citeturn937710search3

Implementation-ready EIS pipeline:

```text
IIO gyro stream ───────┐
                       ├─ timestamp-domain mapper
V4L2 SOE/EOF metadata ─┘
          ↓
bias / scale / axis calibration
          ↓
gyro integration + optional optical flow
          ↓
per-row rolling-shutter pose model
          ↓
camera intrinsics/distortion transform
          ↓
adaptive crop + warp mesh
          ↓
DMA-BUF → EGL/Panfrost warp
          ↓
preview / recorder
```

Per-camera IMU→camera rotation matrices must be calibrated separately because rear main, ultrawide, tele and front modules have different physical orientations. Gyro bias should be estimated during stationary windows and continuously low-pass updated; fast bias adaptation during active motion should be prohibited. Rolling-shutter compensation should derive nominal row time from sensor PLL/frame geometry, then fit a measured correction from LED/oscilloscope or controlled-motion tests. Crop reserve should be dynamic rather than a fixed percentage: available overscan depends on the selected sensor crop and desired output aspect ratio.

OIS integration should be deferred. EIS-only must be validated first, then OIS-only, then hybrid. Without controller lens-shift telemetry, hybrid EIS cannot precisely subtract OIS motion and risks double compensation.

**Mandatory report item — Pillar F: end-to-end imaging and recording.** The source evidence supports a real Exynos MFC V4L2 mem2mem encoder stack rather than a hypothetical Android-only codec path. Downstream Exynos9820 MFC source declares separate H.264 and HEVC encoder bandwidth classes, firmware dependency, 10-bit support fields and encoder/decoder device nodes. citeturn917221search2turn937710search0

The stock-image forensics in the master are stronger than generic product documentation. FUL1 contains `firmware/mfc_fw.bin` of 685,832 bytes with SHA-256 `f3802d34524f5919c16505c03b4cbfe184963f98787feed6232b643bda68b55f`; DTK9 contains a distinct 685,784-byte blob with SHA-256 `e4314a3000390dd8e70709d896f6c51978335b8f8a5a7b7b1cd0713fe6dd6da4`. Both vendor codec XMLs advertise Exynos AVC and HEVC encoders up to 3840×2160 with codec-level performance declarations, while generic camcorder profiles expose 3840×2160 at 30 fps on Android camera IDs 0 and 2. fileciteturn6file0

This permits the following end-to-end classification:

| Configuration | Sensor acquisition | CSI/DMA | ISP/GPU conversion | MFC evidence | Sustained Nuxel record verdict | Likely bottleneck |
|---|---|---|---|---|---|---|
| 1080p30 | Strong | Strong | Feasible | AVC/HEVC path present | Candidate for first qualification | Integration/firmware |
| 1080p60 | Source modes exist on several sensors | Mode-dependent | Feasible | Encoder path present | Candidate, unqualified | pipeline + thermal |
| 4K30 rear main | 2L4 source geometry supports ≥4K crop | Strong candidate | Requires RAW→NV12/P010 path | Stock profiles explicitly advertise 2160p30 | Best high-res first target | conversion/firmware |
| 4K60 rear main | 2L4 A01 can source 4032×2268@60 | Source-side candidate | Heavy | Codec XML has high theoretical performance but camcorder profile does not certify 60 | `PHYSICAL_QUALIFICATION_REQUIRED` | ISP/GPU + MFC + memory/thermal |
| high-speed 120/240 | Sensor modes exist | Special routing | not ordinary preview path | no equivalent application claim | not ordinary recording-authorised | special sensor/receiver architecture |
| multi-camera record | multiple sensors source-capable | shared fabric/resources | high contention | MFC multi-instance possible in principle | unqualified | DRAM/QoS/CMA/thermal |

The critical conceptual chain is:

```text
sensor mode
≠ validated CSI stream
≠ DMA capture
≠ processed YUV
≠ MFC-accepted input
≠ encoded elementary stream
≠ sustained application recording
```

V4L2 defines common `NV12`, multi-plane `NV12M`, P010 and related formats, so a native userspace can build a standard buffer contract around those formats where the Samsung driver exposes them. citeturn917221search9 Actual Exynos9820 MFC accepted input formats, plane layout, alignment and cache/fence behaviour must be queried on the built kernel rather than assumed from generic V4L2 definitions.

The master also records local uncommitted MFC safety edits—IP-version gating and `request_firmware_direct()`—that were **not** part of the pinned Git HEAD. Therefore no MFC qualification may assume those safeguards are present until the running kernel build is tied to a source hash/config/artifact. fileciteturn2file9

**Mandatory report item — Pillar G: fifth-eye investigation.** S5K4HA rev26 board selection remains setA, and no evidence in R3 authorises setB. The decisive setA table remains: A00 `3104×2326` with PLL arithmetic ≈24 fps; A01 `2744×2056@30`; A02/A03 `3104×1746`; A04 `3104×1472@24`; A05 `2328×2328@24`; A06 `768×576@120` special-purpose. SetB B05 `1632×1224@60` is a legitimate variant-table entry, not a fabricated mode, but is not established as compatible with the physical front-aux unit. fileciteturn2file8 fileciteturn5file0

The board path declares two-lane VC0 RAW10, `PD_NONE`, no AF actuator and no OIS. Exposure/gain handling exists through the generic CIS control path. This is enough to implement an independent front-aux camera application for authorised setA modes, but Bayer phase/orientation must be verified with raw test frames because a register-table orientation bit or sensor mounting assumption is not equivalent to observed Bayer phase. fileciteturn5file7

The exact setA-vs-setB compatibility gate is now precise: read `front_eeprom` through a known read-only route; validate length/checksum; identify the sensor2/module revision at the declared layout offsets; compare setA/setB global configuration, PLL, MIPI, crop, receiver and power requirements; only then consider an isolated setB test. No EEPROM write is needed. fileciteturn2file7

**Mandatory report item — Pillar H: additional residual gaps.** Two residuals deserve explicit closure status. The ordered-register audit remains authoritative: four global-init sequences matched, eight exact ordered mode-table matches were established, 55 loaded-container rows still lacked exact native matches, and seven 4HA configurations lacked native firmware containers. R3 did not re-expand those 62 remaining objects byte-for-byte and therefore does not manufacture equivalence. fileciteturn5file4

Second, stock HAL metadata remains a bounded static-analysis target. Earlier master work found DTK9/FUL1 camera HAL binaries structurally distinct, but complete per-camera CameraCharacteristics were not decoded. This is not required to build a native camera stack, but it can answer historically advertised mode/HDR/OIS behaviour and is worth doing only where it closes a concrete unresolved feature claim. fileciteturn1file4

## Capability matrices, new findings, corrections, contradictions, and final gap resolution

**Mandatory report item — Five-sensor revised capability matrix.**

| Sensor | Board mode status | Focus | PDAF | OIS | Native WDR/HDR | EIS | Recording implication |
|---|---|---|---|---|---|---|---|
| S5K2L4 rear main | setA board-confirmed; special SSM modes separate | AK737X manual VCM; closed-loop AF missing | PD_MOD3 ordinary modes; PAF gate source-confirmed | MCU route `0x51` ch1; protocol unknown | WDR gate/source awareness; complete programming/transport unresolved | Strong candidate | 4032×2268@60 source acquisition ≠ 4K60 record |
| S5K3P9 ultrawide | setA board-confirmed | fixed focus | `PD_NONE` | none | active inspected path does not program long exposure; Smart WDR product claim insufficient | Strong candidate | 2304×1728@60 source mode; 4K full sensor modes at 24/30 |
| S5K3M3 tele | setA board-confirmed | AK737X manual VCM | board `PD_NONE`; tail layout insufficient to claim PDAF | MCU route `0x51` ch3; protocol unknown | long/short variables known; write tail unresolved | OIS-off first | 1920×1080@60 source mode, full-res 30 |
| S5K3J1 front main | PD/non-PD variants distinct | AK737X manual VCM | PD_MOD3 mode-specific; PAF gate source-confirmed | none | **active WDR long/short control source-confirmed**; downstream transport unresolved | Strong candidate | Sensor WDR is highest-value static follow-up |
| S5K4HA front aux | **setA only**; B05 hidden | fixed focus | `PD_NONE` | none | active path short-only; sequential bracket only | Candidate | A00 ≈24 fps timing; no authorised intermediate 60 |

This matrix is source capability documentation, not hardware qualification. fileciteturn5file8

**Mandatory report item — Newly established findings.** New or materially strengthened in R3 are: independent postmarketOS packaging and SHA-512 provenance for the exact pinned Linux4 commit; a corrected EIS rule to inspect actual V4L2 timestamp source/clock flags rather than assuming one clock domain; current Mesa confirmation that Mali-G76 is supported by Panfrost as Bifrost v7, while explicitly retaining the downstream-4.14 interoperability gate; and a stronger MFC conclusion that the downstream encoder architecture itself contains H.264/HEVC-specific bandwidth and feature plumbing in addition to the stock XML/firmware evidence. citeturn386894search0turn937710search1turn937710search3turn917221search2

**Mandatory report item — Corrections to previous findings.** The following corrections are controlling:

| Previous statement | Correction |
|---|---|
| “S10+ OIS I²C address unknown” | rev26 source maps MCU endpoint `0x51` on main ch1 and tele ch3; controller identity/protocol still unknown |
| “No native sensor HDR evidence on any sensor” | 3J1 has active runtime WDR and separate long/short exposure programming |
| “3P9 Smart HDR proves target HDR” | false; product feature is insufficient and target long write is commented |
| “4HA A00 is simply 30 fps” | nominal declaration conflicts with PLL arithmetic ≈24.00 fps |
| “4HA B05 can be enabled if useful” | false; it is investigation-only until physical module identity/compatibility closure |
| “PD_MOD3 means PDAF is implemented” | false; it proves mode/statistics routing, not a decoded closed-loop PDAF system |
| “Focus actuator driver equals autofocus” | false; accessible AK737X path is manual position control |
| “MFC firmware absent” | false; distinct stock DTK9 and FUL1 `mfc_fw.bin` images are present |
| “55 missing modes” as a simple geometry count | superseded by ordered-equivalence accounting: eight exact mode matches, 55 loaded-container gaps, seven 4HA no-container rows |

These are derived from the master’s final corrections and R3 verification. fileciteturn2file8 fileciteturn6file0

**Mandatory report item — Remaining contradictions.** Four contradictions remain intentional rather than silently resolved. `S5K4HA-A00` is nominally declared at 30 fps but PLL arithmetic gives ~24 fps; physical cadence must decide the runtime presentation. `S5K3J1` source proves dual exposure control but not output transport; therefore “WDR controllable” and “HDR stream usable” are not equivalent claims. The OIS endpoints use the same address on separate camera channels and shared reset resources; this does not uniquely identify physical MCU topology. Finally, MFC codec metadata contains high theoretical encoder performance declarations while stock camcorder profiles only explicitly advertise 2160p30; 2160p60 remains a qualification target rather than a supported-mode claim. fileciteturn5file0 fileciteturn6file0

**Mandatory report item — Final gap-resolution matrix.**

| Domain | Static source closure | Remaining blocker | Final disposition |
|---|---|---|---|
| Exact DTK9/FUL1 OSRC | Strong lineage only | original official archives/hashes | `BLOCKED_EXTERNAL_SOURCE` |
| OIS resource mapping | Closed | none statically | `RESOLVED_SOURCE_CONFIRMED` |
| OIS functional protocol | Not closed | MCU identity/protocol/FW | `BLOCKED_LOCAL_BINARY_INSPECTION` |
| 2L4 WDR | Partial | exact active writes + transport | `PARTIALLY_RESOLVED` |
| 3P9 WDR | Negative for active inspected path | unknown alternate/proprietary path | `RESOLVED_WITH_DOCUMENTED_LIMITATIONS` |
| 3M3 WDR | Partial | complete write tail | `PARTIALLY_RESOLVED` |
| 3J1 WDR controls | Closed | downstream second-exposure path | `RESOLVED_SOURCE_CONFIRMED` for controls / `PARTIALLY_RESOLVED` end-to-end |
| 4HA HDR | Negative/incomplete | no active long write | `RESOLVED_WITH_DOCUMENTED_LIMITATIONS` |
| AF mechanics | Closed for AK737X routes | physical calibration | `RESOLVED_SOURCE_CONFIRMED` |
| Closed-loop AF/PDAF | Not closed | statistics decode + userspace algorithm | `PARTIALLY_RESOLVED` |
| EIS architecture | Closed | calibration/performance | `RESOLVED_WITH_DOCUMENTED_LIMITATIONS` |
| MFC architecture | Closed enough for engineering | exact FW/kernel compatibility + sustained tests | `PARTIALLY_RESOLVED` |
| 4HA setA | Closed | physical cadence/orientation checks | `RESOLVED_WITH_DOCUMENTED_LIMITATIONS` |
| 4HA setB B05 | Not authorised | module identity/compatibility | `PHYSICAL_QUALIFICATION_REQUIRED` |
| Physical camera system | Not executed | handset qualification | `PHYSICAL_QUALIFICATION_REQUIRED` |

## Native Linux architecture, implementation tasks, and handover

**Mandatory report item — Native Linux engineering architecture.** The recommended zero-Android-userspace stack is:

```text
sensor CIS + board-selected setfile
        ↓
CSIS / receiver VC + PD routing
        ↓
DMA capture / DMA-BUF
        ├──────────────→ RAW still / diagnostics
        ↓
native ISP path or software ISP
        ↓
linear YUV / high-bit-depth surface
        ├─→ AF statistics + userspace AF controller
        ├─→ sequential HDR align/fuse
        ├─→ gyro-assisted EIS warp
        └─→ preview compositor
        ↓
NV12/P010-compatible DMA-BUF
        ↓
Exynos MFC V4L2 mem2mem
        ↓
H.264 / HEVC elementary stream
        ↓
container / PipeWire / recorder
```

The kernel should own hardware-safe primitives: sensor streaming, timing, exposure/gain, actuator position, CSIS routing, statistics buffers, DMA-BUF export, OIS resource ownership and MFC queues. Userspace should own policy: AE/AWB where not already exposed, AF search/tracking, HDR fusion, EIS motion estimation/warp and recording orchestration. This preserves a clean failure domain: an algorithm crash cannot directly issue undocumented OIS writes.

**Mandatory report item — Implementation task register.**

| Task ID | Objective / subsystem | Kernel work | Userspace work | Dependencies / risk | Validation / acceptance | Hardware / rebuild |
|---|---|---|---|---|---|---|
| `TASK-01` | Preserve source-pinned mode authority | capability metadata, board/setfile binding | mode UI filtering | avoid setB leakage | every advertised mode maps to authorised ID | rebuild likely; HW later |
| `TASK-02` | 3J1 WDR experimental gate | expose disabled WDR capability; trace VC/data types | raw dual-exposure recorder | `GAP-C-3J1-VC` | two distinct exposure signals captured with correct timestamps | rebuild + HW |
| `TASK-03` | 2L4 WDR closure | inspect complete exposure function; no writes until closed | none initially | register semantics | exact call chain documented | offline first |
| `TASK-04` | 3M3 exposure closure | recover complete write tail | none initially | incomplete parsed function | no inferred registers | offline first |
| `TASK-05` | Manual focus baseline | AK737X V4L2 position control | focus slider + sweep tool | optical calibration | repeatable lens positioning without fault | rebuild may be unnecessary; HW |
| `TASK-06` | Native AF | export sharpness/PDAF stats | CDAF/PDAF hybrid controller | stats semantics | convergence, no oscillation, tracking criteria met | HW |
| `TASK-07` | OIS skeleton | resources/reset/disabled state only | diagnostic state display | protocol unknown | probe/reset without undocumented writes | rebuild + HW |
| `TASK-08` | OIS protocol RE | no production changes | offline firmware/HAL analysis tooling | local binaries | independently sourced ID/version/commands | offline; HW later |
| `TASK-09` | EIS timestamp layer | expose trustworthy frame timing | IIO/V4L2 clock mapper | timestamp flags | measured stable offset/jitter | HW |
| `TASK-10` | EIS GPU warp | DMA-BUF/fence compatibility | EGL/Panfrost warp | 4.14 GPU interop | zero/one-copy path, no corruption | HW |
| `TASK-11` | Sequential HDR | ordinary exposure controls | bracket scheduler + fusion | motion/thermal | measured DR improvement without unacceptable ghosting | HW |
| `TASK-12` | MFC bring-up | bind exact FW, query formats/controls | V4L2 mem2mem encoder | FW/kernel mismatch | 1080p30 encode soak first | rebuild likely + HW |
| `TASK-13` | 4K30 recording | buffer/QoS/CMA tuning | recorder/container | MFC + ISP | sustained no-drop thermal soak | HW |
| `TASK-14` | 4K60 feasibility | no enable by default | experimental recorder | whole pipeline | only promote after full soak/error/thermal criteria | HW |
| `TASK-15` | 4HA identity | read-only EEPROM interface if absent | identity parser | privacy/calibration handling | checksum-valid module ID, no writes | HW; maybe no rebuild |
| `TASK-16` | 4HA B05 experiment | isolated setB staging only after identity | hidden test mode | high regression risk | no CSI errors, correct Bayer/cadence/power | rebuild + recovery path |
| `TASK-17` | Ordered-table closure | expand remaining 55 + seven absences | audit tooling | source/container corpus | exact hashes and ordered equivalence only | offline |
| `TASK-18` | Vendor metadata bounded RE | none | static ELF metadata decoder | proprietary binaries | resolve only specified feature claims | offline |

**Mandatory report item — Agent-specific engineering handover.** **Onyx** should own `TASK-01` through `TASK-07`, `TASK-12`, `TASK-15`, `TASK-16` and `TASK-17`: source-pinned kernel integration, CSIS/VC correctness, actuator mechanics, safe OIS resource skeleton, MFC firmware binding and the 4HA identity gate. Onyx must not add undocumented OIS writes, activate 3P9's commented long-exposure write, infer 2L4/3M3 WDR writes, or expose 4HA B05 before module identity.

**Flashbang** should own the userspace-heavy portions of `TASK-06`, `TASK-08`, `TASK-09`, `TASK-11`, `TASK-12`, `TASK-18`: AF state machine, bounded OIS/HAL static analysis, timestamp synchronization, bracket scheduling/fusion, V4L2 encoder orchestration and targeted metadata decode. OIS reverse engineering should begin from firmware/version-discovery call chains and vendor binary cross-references, not exploratory writes on hardware.

**Solarflare** should independently verify every promotion gate: source diff review; 3J1 dual-exposure transport proof; OIS non-mutating bring-up; AF repeatability/convergence; EIS timing/warp residual; HDR radiometry and ghosting; MFC sustained encoding; 4HA cadence/orientation/variant compatibility. Solarflare should treat “works once” as failure to meet qualification until stream cycling, suspend/resume, thermal soak and rollback are demonstrated. These are assignments, not claims that the agents have already executed them. The division of labour follows the controlling master handover while updating it with R3's MFC/timestamp findings. fileciteturn6file9

## Physical qualification, bibliography, and final certification

**Mandatory report item — Physical qualification requirements.** Physical qualification is separate from static closure and remains completely unperformed here. Required baseline tests for every newly enabled path are: exact sensor cadence; frame continuity; CSIS ECC/CRC/error counters; receiver overflow; exposure/gain limits; Bayer phase and orientation; RAW black/saturation levels; stream-on/off cycling; power transitions; suspend/resume; DMA starvation; thermal soak; and deterministic rollback. The master already requires these classes of tests, and R3 adds explicit buffer-fence and encoder-pressure measurements. fileciteturn2file7

For **OIS**, qualify main and tele independently: verify reset state and endpoint reachability; perform sourced ID/version reads before any state-changing command; verify failure recovery; confirm that OIS failure never prevents ordinary camera capture; then measure centre drift, static jitter, controlled pan response and temperature behaviour. No EEPROM/calibration persistence write is authorised.

For **AF/PDAF**, sweep the full safe VCM range while observing current/fault behaviour, derive monotonic focus-response curves, validate end stops without impact, measure AF convergence and hunting, then compare CDAF-only versus PDAF-assisted paths. Front-main PD and non-PD source variants must remain distinguishable during testing.

For **EIS**, measure camera↔gyro time offset and jitter, axis orientation, bias drift, readout/skew per mode, residual angular motion, crop/FOV loss, GPU latency, dropped frames and DRAM bandwidth. Test OIS-off first.

For **HDR/WDR**, use linear RAW and a calibrated step/OECF target; compare highlight clipping, shadow SNR and effective dynamic range against ordinary single exposure; include flicker, subject motion, camera motion and thermal cases. For 3J1 WDR, no image-quality judgement is meaningful until the second exposure is demonstrably transported correctly.

For **MFC**, bind firmware version to kernel build; enumerate V4L2 formats/profiles/levels; validate 1080p30 before higher loads; then 1080p60, 4K30 and only finally 4K60. Record firmware errors, QoS, memory pressure, dropped frames, encoded timestamps, bitrate stability, thermal throttling and decoder conformance. A source-listed 4032×2268@60 sensor mode is not acceptance evidence for 4K60 recording.

For **4HA**, directly measure A00 cadence and Bayer phase. Only after a checksum-valid read-only module identity may B05 be staged; any mismatch in globals, PLL, lane rate, receiver config or crop semantics rejects the variant without further testing.

**Mandatory report item — Complete source bibliography.** The controlling sources were the attached `camageddon-modes.md` master and attached R3 instruction prompt. fileciteturn4file0 fileciteturn5file1 External primary/corroborating sources actually inspected were: postmarketOS's exact Linux4 commit package metadata and checksum; the public Exynos9820/Lineage kernel lineage and device metadata; Samsung-derived Exynos9820 MFC source; Linux V4L2 buffer timestamp documentation; Linux V4L2 DMA-BUF documentation; upstream V4L2 pixel-format definitions; and Mesa's Panfrost hardware-support documentation. citeturn386894search0turn386894search1turn386894search2turn917221search2turn937710search1turn937710search6turn917221search9turn937710search3

Corroborating Samsung-derived repositories were inspected only as lineage/architecture evidence, never as exact DTK9/FUL1 provenance. citeturn987377search8turn987377search17 The exact Samsung OSRC DTK9/FUL1 payloads, official hashes, OIS MCU documentation, physical OIS firmware and full proprietary HAL disassembly remain unavailable or uninspected, and their absence is explicitly represented in the gap register.

**Mandatory report item — Final research disposition and certification.**

| Certification area | Assessment basis | Final disposition |
|---|---|---|
| Research execution completeness | All mandatory pillars A–H, reconciliation, gap audit, matrices, architecture, tasks and handover addressed | `RESOLVED_WITH_DOCUMENTED_LIMITATIONS` |
| Static source investigation completeness | All identified high-impact accessible source gaps pursued; some exact source bodies/binaries remain inaccessible | `RESOLVED_WITH_DOCUMENTED_LIMITATIONS` |
| Exact firmware-source provenance | No exact DTK9/FUL1 OSRC archive/hash recovered | `BLOCKED_EXTERNAL_SOURCE` |
| OIS research closure | Route/address/reset architecture closed; controller/protocol/FW unresolved | `PARTIALLY_RESOLVED` |
| HDR/WDR research closure | 3J1 control path closed; 2L4/3M3 transport/programming gaps remain; 3P9/4HA negative active evidence retained | `RESOLVED_WITH_DOCUMENTED_LIMITATIONS` |
| AF/PDAF research closure | Mechanics and PD routing closed; phase decode and AF algorithm remain implementation work | `RESOLVED_WITH_DOCUMENTED_LIMITATIONS` |
| EIS architecture closure | Linux-native timestamp/gyro/DMA-BUF/GPU design complete; calibration not performed | `RESOLVED_WITH_DOCUMENTED_LIMITATIONS` |
| Video pipeline research closure | MFC firmware/source architecture and stock advertised limits materially closed; sustained operating limits not measured | `PARTIALLY_RESOLVED` |
| Five-sensor capability documentation | All five sensors separately classified with board restrictions retained | `RESOLVED_SOURCE_CONFIRMED` for documentation, not hardware |
| Engineering handover readiness | Kernel/userspace/verification work packages and acceptance gates defined | `RESOLVED_WITH_DOCUMENTED_LIMITATIONS` |
| Physical qualification status | No handset testing occurred in this investigation | `PHYSICAL_QUALIFICATION_REQUIRED` |

No percentage is assigned because the denominator would be arbitrary and would imply false precision. Research can be considered **statically complete to the maximum extent supported by the accessible source set**, while exact official provenance, OIS protocol, selected HDR transport details, vendor metadata questions and all hardware qualification remain explicitly open.

**Final disposition:** `EXECUTION=RESOLVED_WITH_DOCUMENTED_LIMITATIONS`; `EXACT_OSRC=BLOCKED_EXTERNAL_SOURCE`; `OIS=PARTIALLY_RESOLVED`; `HDR_WDR=RESOLVED_WITH_DOCUMENTED_LIMITATIONS`; `AF_PDAF=RESOLVED_WITH_DOCUMENTED_LIMITATIONS`; `EIS_ARCHITECTURE=RESOLVED_WITH_DOCUMENTED_LIMITATIONS`; `VIDEO_PIPELINE=PARTIALLY_RESOLVED`; `FIFTH_EYE=RESOLVED_WITH_DOCUMENTED_LIMITATIONS`; `PHYSICAL_CERTIFICATION=PHYSICAL_QUALIFICATION_REQUIRED`; `Q++=NOT_CERTIFIED`.

The implementation-critical closure is therefore precise: ordinary board-authorised sensor streaming, manual AF mechanics, independent EIS, sequential HDR and staged MFC bring-up may proceed; 3J1 WDR may proceed only behind a disabled experimental gate until dual-exposure transport is proven; OIS may proceed only as resource/reset-safe scaffolding until its protocol is independently recovered; 2L4/3M3 native WDR may not be enabled by inference; 3P9's commented long-exposure code may not be resurrected as evidence; and S5K4HA setB B05 remains forbidden until read-only module identity and compatibility qualification succeed.

---


<a id="osrc-final-investigation"></a>

# Latest external source extension — Final OSRC TRIDENT investigation

Complete supplied report (17), retained verbatim. It corroborates R3, includes pinned URLs and firmware-package provenance, related-device OIS MCU leads, exact known reset relationships, per-sensor WDR evidence and engineering handover. Historical source citation tokens are retained as supplied and may not resolve in standalone use. It does not update the R3 AF/PDAF findings or establish physical functionality.

# OPERATION OSRC TRIDENT — CSI WoNQ Division Final External Source Investigation

**Target:** Samsung Galaxy S10+ `SM-G975F` / `beyond2lte` / Exynos 9820 / board rev26  
**Native kernel baseline:** Linux 4.14.253; pinned public lineage `f7194c1d15eded1c2a1a4dc63825b26103435cc0`  
**Stock references:** `G975FXXS9DTK9` and `G975FXXSEFUL1`  
**Sensors:** S5K2L4 rear main; S5K3P9 rear ultrawide; S5K3M3 rear tele; S5K3J1 front main; S5K4HA front auxiliary  
**Scope:** native Linux, V4L2/Media Controller/IIO/GPU/PipeWire-class userspace only. Android camera userspace, MFC/video-codec work, speculative register programming and unsupported variant transfer are excluded.

## Executive disposition and controlling baseline

The attached consolidated CAMAGEDDON master was read as the controlling engineering record. Its precedence rules make the later R3 closure and reconciliation controlling over earlier external passes; §39 controls mode authorisation, §55 the ordered-register comparison, §§56–57 deployment and certification, and the final certification state remains **`Q++=NOT_CERTIFIED` / physical camera certification not performed**. The same controlling record says there are 73 setA entries and 50 setB variants, but only 71 operational setA configurations after excluding the two S5K2L4 DRAM-test sections; it explicitly prohibits treating inventory as physical qualification. fileciteturn3file0

The investigation materially closes the *public-source intelligence* problem but not every *hardware implementation* problem. The controlling final classification is therefore:

| Pillar | Final classification | What is actually closed |
|---|---|---|
| **Pillar I — Samsung OSRC provenance** | **BLOCKED_EXTERNAL_SOURCE** | A reproducible public copy of the project's pinned kernel object is independently corroborated, including a published SHA-512; neither requested stock build can be mapped to an exact Samsung OSRC archive, official archive checksum or official release identifier. |
| **Pillar II — OIS and EIS** | **RESOLVED_WITH_DOCUMENTED_LIMITATIONS** | Rev26 OIS routing/reset evidence and the native EIS architecture are sufficient to engineer around; the actual OIS MCU command/register/firmware protocol remains **UNRESOLVED** and must not be guessed. |
| **Pillar III — HDR** | **RESOLVED_WITH_DOCUMENTED_LIMITATIONS** | Per-sensor source behaviour can be separated correctly; S5K3J1 has a genuine active dual-exposure/WDR control path. Native Linux sequential RAW fusion can proceed. End-to-end sensor-native HDR transport remains unqualified. |

The principal correction over older R2 summaries is important: it is no longer correct to say there is no active public HDR/WDR sensor path anywhere in the S10+ source lineage. At the pinned Samsung-derived commit, S5K3J1 actively switches `0x021E`, writes short coarse integration to `0x0202`, and conditionally writes long coarse integration to `0x0226`. Conversely, S5K3P9's apparent long path is commented out; S5K4HA's inspected active path remains single-coarse-exposure; S5K2L4 is WDR-aware without a fully reconstructed programming/transport tail; and S5K3M3 computes long and short values but requires inspection of the complete write tail before any HDR claim. fileciteturn4file0

Evidence classes used below are: **EXACT_PRIMARY** for the exact immutable source object or exact device source; **BOARD_FORENSIC** for the controlling rev26 source retained in the project but not independently proven to be an untouched Samsung archive; **CORROBORATED_SOURCE** for independently reproducible public mirrors/packaging; **RELATED_DEVICE_LEAD** for neighbouring Galaxy S10 hardware whose capability may guide reverse engineering but may not be transferred; **ARCHITECTURAL_PRIMARY** for upstream Linux/Mesa interfaces; and **IMPLEMENTATION_INFERENCE** for conclusions derived from multiple verified facts but not explicitly stated by the hardware vendor.

## Pillar I — Samsung OSRC provenance

### Exact DTK9 and FUL1 source-release question

Samsung's own firmware notification identifies `G975FXXS9DTK9` as an Android 10 build with a 1 December 2020 security patch and a Samsung release date of 17 December 2020. Public firmware archives also retain `G975FXXS9DTK9` for SM-G975F, including Netherlands variants; those archives give firmware-package hashes, but those hashes are **firmware-package hashes, not Samsung OSRC kernel-source archive hashes**. citeturn240011search0turn240011search4

`G975FXXSEFUL1` is an Android 11 build from December 2021. For the PHN Netherlands package, SamFW records AP `G975FXXSEFUL1`, CSC `G975FOXMEFUJ2`, build date 1 December 2021 and MD5 `40339f38ad754ba368c19ce83236558e`; other CSC packages carrying the same AP have different package MD5s, demonstrating why a firmware MD5 cannot stand in for an OSRC source checksum. citeturn240011search6turn240011search7turn240011search3

The official Samsung Open Source Release Center starting point remains:

`https://opensource.samsung.com/`

and the historically used model-search endpoint is:

`https://opensource.samsung.com/uploadSearch?searchValue=SM-G975F`

Exact searches for `G975FXXS9DTK9` and `G975FXXSEFUL1`, including Samsung-domain searches, yielded no publicly indexed exact archive. This is an **absence of recovered evidence**, not proof that Samsung never published those source packages. Consequently there is no defensible exact Samsung archive filename, official archive URL, official source checksum or archive publication timestamp for either target release in the accessible public record. This matches the latest controlling CAMAGEDDON correction, which explicitly says the exact official DTK9/FUL1 OSRC archive IDs, hashes and source delta remain unavailable. fileciteturn3file0

**Finding P1-A — exact provenance**

**Source URL:** `https://opensource.samsung.com/`  
**Release/version:** requested `G975FXXS9DTK9`, `G975FXXSEFUL1`; exact OSRC release objects unrecovered.  
**File/function:** not applicable; archive-discovery result.  
**Technical finding:** no accessible evidence binds an exact Samsung OSRC archive and checksum to either requested stock build.  
**Evidence/confidence:** `BLOCKED_EXTERNAL_SOURCE`, high confidence that exact attribution has **not** been established; no claim about non-existence.  
**Native implication:** Nuxel must not label the pinned tree or any community mirror "the DTK9 OSRC source" or "the FUL1 OSRC source".  
**Remaining dependency:** obtain the original OSRC package/listing or an archival copy whose model/build metadata can be cryptographically and historically tied to Samsung's release.

### Pinned public kernel object and mirror attribution

A materially stronger provenance anchor exists for the exact Nuxel-pinned object. postmarketOS' `linux-samsung-beyond1lte` packaging explicitly sets:

`_repository="android_kernel_samsung_exynos9820"`  
`_commit="f7194c1d15eded1c2a1a4dc63825b26103435cc0"`

and downloads:

`https://github.com/Linux4/android_kernel_samsung_exynos9820/archive/f7194c1d15eded1c2a1a4dc63825b26103435cc0.tar.gz`

The packaging publishes SHA-512:

`8255fe212429de8cc8c99421ed2b8b369e849885cc8758eae1d280fdb8dbb00a7c99027015b7be37691a045a1b9a0ae787ed2f5a9c0d534af8d09189f555ab5c`

for that tarball. This independently establishes that the exact pinned Git object was publicly reproducible outside the local Nuxel tree. It does **not** establish that the Git object is byte-for-byte Samsung's DTK9 source, FUL1 source, or either archive after extraction. citeturn831378search0

**Finding P1-B — pinned object provenance**

**Source URL:** `https://gitlab.com/postmarketOS/pmaports/-/blob/master/device/testing/linux-samsung-beyond1lte/APKBUILD`  
**Archive URL:** `https://github.com/Linux4/android_kernel_samsung_exynos9820/archive/f7194c1d15eded1c2a1a4dc63825b26103435cc0.tar.gz`  
**Version:** commit `f7194c1d15eded1c2a1a4dc63825b26103435cc0`.  
**File/function:** `APKBUILD`, `_repository`, `_commit`, `source`, `sha512sums`.  
**Technical finding:** exact public object and exact SHA-512 independently corroborated.  
**Evidence/confidence:** `CORROBORATED_SOURCE`, very high for object identity; **not** `EXACT_PROVENANCE` for DTK9/FUL1.  
**Native implication:** this commit is suitable as the immutable external reference for source-level comparisons and reproducible extraction.  
**Remaining dependency:** an official Samsung release object must still be obtained before a DTK9/FUL1 delta can be certified.

LineageOS continues to identify `beyond2lte` as SM-G975F/SM-G975F-DS/SM-G975N with Exynos 9820 and a Linux 4.14 kernel lineage, further corroborating the hardware/kernel family, but its current maintained repository is a descendant and cannot by itself date or identify the requested stock Samsung source release. citeturn831378search1turn318138search1

### Camera source inventory and the Nuxel delta boundary

The immutable source URLs that should be used for audit against `f7194c1d…` are:

`https://github.com/Linux4/android_kernel_samsung_exynos9820/blob/f7194c1d15eded1c2a1a4dc63825b26103435cc0/drivers/media/platform/exynos/fimc-is2/sensor/module_framework/cis/fimc-is-cis-2l4.c`

`https://github.com/Linux4/android_kernel_samsung_exynos9820/blob/f7194c1d15eded1c2a1a4dc63825b26103435cc0/drivers/media/platform/exynos/fimc-is2/sensor/module_framework/cis/fimc-is-cis-2l4-setA.h`

`https://github.com/Linux4/android_kernel_samsung_exynos9820/blob/f7194c1d15eded1c2a1a4dc63825b26103435cc0/drivers/media/platform/exynos/fimc-is2/sensor/module_framework/cis/fimc-is-cis-3p9.c`

`https://github.com/Linux4/android_kernel_samsung_exynos9820/blob/f7194c1d15eded1c2a1a4dc63825b26103435cc0/drivers/media/platform/exynos/fimc-is2/sensor/module_framework/cis/fimc-is-cis-3m3.c`

`https://github.com/Linux4/android_kernel_samsung_exynos9820/blob/f7194c1d15eded1c2a1a4dc63825b26103435cc0/drivers/media/platform/exynos/fimc-is2/sensor/module_framework/cis/fimc-is-cis-3j1.c`

`https://github.com/Linux4/android_kernel_samsung_exynos9820/blob/f7194c1d15eded1c2a1a4dc63825b26103435cc0/drivers/media/platform/exynos/fimc-is2/sensor/module_framework/cis/fimc-is-cis-3j1-setA.h`

`https://github.com/Linux4/android_kernel_samsung_exynos9820/blob/f7194c1d15eded1c2a1a4dc63825b26103435cc0/drivers/media/platform/exynos/fimc-is2/sensor/module_framework/cis/fimc-is-cis-4ha.c`

and the generic OIS framework:

`https://github.com/Linux4/android_kernel_samsung_exynos9820/blob/f7194c1d15eded1c2a1a4dc63825b26103435cc0/drivers/media/platform/exynos/fimc-is2/sensor/module_framework/ois/fimc-is-ois.c`

The controlling local rev26 source is:

`kernel/s10plus/dts/merged/beyond2lte_eur_open_26-camera-merged.dts`

with the master recording SHA-256 `174218ab507659cf1336d24fde31b8606c30e231a07bc5f8d03a557cb398d0`. This file is **BOARD_FORENSIC**, not independently proven pristine Samsung OSRC. The master records module declarations around lines 2483–2651 and setfile selections around 3364–3576; 4HA explicitly selects setA. fileciteturn3file0

The existing ordered-register audit remains controlling rather than being repeated: four effective global tables and eight mode tables were exact matches; 55 board-matched rows had no exact loaded-container match and seven 4HA rows lacked a native container. Those figures are a Nuxel-to-pinned-reference comparison, **not** a DTK9-vs-FUL1 comparison. No exact requested-release source archives exist to compute the latter. fileciteturn3file0

**Pillar-I final state: `BLOCKED_EXTERNAL_SOURCE`.** Public lineage and exact pinned-object reproducibility are resolved; exact DTK9/FUL1 Samsung archive provenance and any certified DTK9↔FUL1 camera-source delta are not.

## Pillar II — OIS and EIS reconstruction

### Rev26 OIS topology that is actually established

The controlling rev26 evidence gives the useful board facts: S5K2L4 rear main and S5K3M3 rear tele expose OIS-MCU routes; S5K3P9, S5K3J1 and S5K4HA do not have equivalent positive MCU declarations in the reviewed board data. The MCU logical address is `0x51`, with main routed through channel 1 and tele through channel 3. A separate generic OIS child declaration using product `0x64` must **not** be read as positive hardware because Samsung's relevant enum maps `0x64` to `OIS_NAME_NOTHING`; the positive MCU entity is product enum `0x01`. fileciteturn3file0

The native 3M3 power sequence supplies one concrete reset relationship: after the preceding sensor-reset stage, wait approximately 8 ms, release OIS reset, then wait approximately 20 ms. That is sufficient to reproduce the *known reset ordering* in a guarded driver, but it does not authorise any MCU register writes. fileciteturn4file2

**Finding P2-A — routing/reset**

**Source URL:** public mirror for generic framework above; target-board declaration remains the local rev26 forensic DTS, with no independently established pristine-OSRC URL.  
**Version:** pinned `f7194c1d…` plus rev26 local board source.  
**File/function:** `beyond2lte_eur_open_26-camera-merged.dts`; 3M3/OIS power sequence; `fimc-is-ois.c`.  
**Technical finding:** main/tele OIS route, logical `0x51` address and reset ordering are known.  
**Evidence/confidence:** `BOARD_FORENSIC`, high for the project's rev26 board source.  
**Native implication:** Nuxel can represent the MCU, reset GPIO, regulator/clock dependencies and a disabled-by-default state machine without guessing protocol.  
**Remaining dependency:** validate the physical I²C topology, actual bus transaction semantics and reset behaviour on hardware.

### MCU silicon identity: useful lead, not target certification

A Samsung Galaxy S10 family service manual for the Exynos SM-G973F identifies an OIS/AF MCU as **STM32G071E8Y6** and shows `OIS_MCU_I2C`, OIS actuator and AF actuator in the camera block. This is strong evidence that Samsung used an STM32G071-family MCU in the closely related Exynos S10 platform, but it is not an exact SM-G975F rev26 bill-of-materials proof. citeturn308795search0turn308795search3

An iFixit Galaxy S10/S10e teardown independently identifies an STMicroelectronics `STM32G071EBY6`, again strengthening the family-level lead but not settling exact S10+ part marking or firmware. citeturn308795search1 The STM32G071 datasheet confirms the MCU family's Cortex-M0+ core, flash/RAM and I²C peripherals, but says nothing about Samsung's proprietary OIS application protocol. citeturn308795search5turn308795search6

**Finding P2-B — MCU identity**

**Source URLs:**  
`https://www.manualslib.com/manual/4529421/Samsung-Sm-G973f-Ds.html?page=55`  
`https://www.ifixit.com/Teardown/Samsung%2BGalaxy%2BS10%2Band%2BS10e%2BTeardown/120331`  
`https://www.st.com/resource/en/datasheet/stm32g071kb.pdf`

**Version:** related SM-G973F/S10 hardware documentation; STM32G071 family datasheet.  
**Technical finding:** STM32G071 is a credible S10-family OIS-MCU candidate.  
**Evidence/confidence:** `RELATED_DEVICE_LEAD`, medium-high for family, low for exact SM-G975F rev26 suffix.  
**Native implication:** Flashbang may use STM32G0 architectural knowledge to interpret firmware images or SWD/boot artefacts **after** target identity is established.  
**Remaining dependency:** read target-board package marking or recover an exact SM-G975F schematic/BOM/firmware identity. Do not instantiate a `STM32G071E8Y6` driver merely from the related-device evidence.

### What remains unknown about OIS

No verified target-specific public source located in this investigation supplies the MCU's operational register map, stabilization-on/off command, operating-mode values, lens-position command format, gyro coefficient layout, EEPROM-calibration transfer protocol, firmware filename, firmware container format, firmware update handshake or error/status register meanings. The generic Samsung OIS framework shows software architecture, not a safe transferable register protocol. The main/tele `0x51` declarations on separate logical channels are compatible with more than one physical topology; selecting "one shared MCU" versus "two equivalent controllers" from those declarations alone would be an inference. fileciteturn2file5

EEPROM dependency should therefore be treated conservatively. Calibration likely matters for a physically correct OIS loop, but no target-source evidence in the recovered corpus authorises particular EEPROM offsets, endian rules, checksum rules or coefficients. The correct native design is to provide a calibration-provider abstraction and refuse active stabilization until read-only target calibration has been identified and validated.

A safe initial kernel API can expose only state that is actually known: controller present/absent, reset asserted/deasserted, power state, probe status and raw error code. The standard V4L2 API defines `V4L2_CID_IMAGE_STABILIZATION` as a boolean control, but that control should not be advertised as functional until the hardware protocol is reconstructed. citeturn960101search2

### Native EIS: immediately feasible architecture

Native EIS does not depend on solving Samsung OIS. Linux IIO provides timestamped buffered sensor samples; V4L2 capture buffers carry timestamps and explicitly distinguish end-of-frame and start-of-exposure sources through `V4L2_BUF_FLAG_TSTAMP_SRC_EOF` and `V4L2_BUF_FLAG_TSTAMP_SRC_SOE`. Critically, the V4L2 documentation says the driver determines both the timestamp point and clock, so Nuxel must inspect actual flags and clock semantics rather than assume `CLOCK_BOOTTIME` or start-of-exposure. citeturn443785search0turn443785search2

V4L2 can import DMA-BUF objects, while the dma-buf framework defines cross-device fence/synchronisation behaviour. This supports a camera→GPU path, but it does **not** guarantee zero copies or modifier compatibility; those must be negotiated and measured on the actual kernel/GPU stack. citeturn443785search4turn443785search5turn443785search6

Mesa's current Panfrost documentation explicitly lists Mali-G76 as Bifrost v7 and supports modern OpenGL ES/OpenGL and Vulkan functionality. This is architectural evidence that GPU warping is viable on the GPU family; it is not proof that the historical Nuxel 4.14 kernel plus its DRM/Panfrost ABI will interoperate with a current Mesa stack without backports. citeturn443785search7

**Finding P2-C — EIS**

**Source URLs:**  
`https://docs.kernel.org/userspace-api/media/v4l/buffer.html`  
`https://docs.kernel.org/driver-api/iio/buffers.html`  
`https://docs.kernel.org/userspace-api/media/v4l/dmabuf.html`  
`https://docs.kernel.org/driver-api/dma-buf.html`  
`https://docs.mesa3d.org/drivers/panfrost.html`

**Version:** upstream Linux current documentation; Mesa current Panfrost documentation.  
**Technical finding:** a native IIO+V4L2+DMA-BUF+GPU EIS pipeline is fully implementable without Android userspace.  
**Evidence/confidence:** `ARCHITECTURAL_PRIMARY`, high.  
**Native implementation:** ingest gyro with IIO timestamps; establish camera timestamp source/clock; estimate offset and drift; integrate angular velocity over each sensor's rolling-shutter readout; construct per-row or mesh transforms; warp a cropped frame on GPU; negotiate dma-buf format/modifier/strides and explicit/implicit synchronisation.  
**Remaining qualification:** per-camera gyro-to-optical-axis rotation, gyro bias/scale, exact readout time per mode, timestamp offset/drift, crop margin, residual jitter, latency, DMA-BUF copy count/fences, thermal behaviour and suspend/resume.

The correct sequence is **EIS-only first**, OIS disabled. Hybrid OIS+EIS is a later feature because the residual image motion seen by EIS depends on what the OIS loop has already corrected.

**Pillar-II final state: `RESOLVED_WITH_DOCUMENTED_LIMITATIONS`; OIS controller protocol sub-gate `UNRESOLVED`.**

## Pillar III — five-eye HDR/WDR investigation

### S5K2L4 rear main

The pinned S5K2L4 driver contains a WDR predicate, `sensor_2l4_cis_is_wdr_mode_on()`, which combines vendor WDR state with a mode-support table. The driver also reads exposure-related addresses `0x0202`, `0x021E` and `0x0226` in status/debug paths. Address presence and readback are **not** evidence of the required write semantics or output transport. fileciteturn4file2

Exact public source URL:

`https://github.com/Linux4/android_kernel_samsung_exynos9820/blob/f7194c1d15eded1c2a1a4dc63825b26103435cc0/drivers/media/platform/exynos/fimc-is2/sensor/module_framework/cis/fimc-is-cis-2l4.c`

SetA URL:

`https://github.com/Linux4/android_kernel_samsung_exynos9820/blob/f7194c1d15eded1c2a1a4dc63825b26103435cc0/drivers/media/platform/exynos/fimc-is2/sensor/module_framework/cis/fimc-is-cis-2l4-setA.h`

**Finding:** WDR-aware driver logic is proven; complete dual-exposure programming and second-exposure transport are not. `2L4-A18/A19` remain DRAM/factory-test sections and must not be reclassified as HDR because names contain AEB/factory terminology.  
**Evidence:** `EXACT_PRIMARY` for WDR predicate; `BOARD_FORENSIC` for board-mode interpretation; high confidence.  
**Native implication:** preserve per-mode WDR capability metadata, but do not expose sensor-native HDR yet. Sequential RAW bracketing is immediately usable.  
**Qualification:** recover exact exposure-write tail, determine whether additional CSI VC/data-type traffic appears, verify receiver/DMA routing, measure paired-frame timing and prove dynamic-range gain physically.

### S5K3P9 rear ultrawide

In `sensor_3p9_cis_set_exposure_time()`, the ordinary short coarse integration write to `0x0202` is active. The apparent candidate long-exposure write involving `0x021E` is commented out in the inspected pinned source. A commented write is not a hardware capability declaration and must not be revived without independent evidence. fileciteturn4file0

Exact source URL:

`https://github.com/Linux4/android_kernel_samsung_exynos9820/blob/f7194c1d15eded1c2a1a4dc63825b26103435cc0/drivers/media/platform/exynos/fimc-is2/sensor/module_framework/cis/fimc-is-cis-3p9.c`

**Finding:** no source-proved active dual-exposure sensor path.  
**Evidence:** `EXACT_PRIMARY`, high.  
**Native implication:** classify sensor-native HDR as **UNVERIFIED/unsupported by inspected active code**; use sequential brackets if HDR is required.  
**Qualification:** only a target datasheet, verified alternative setfile, bus trace or physically observed dual-output mode should upgrade this classification. Marketing labels such as "Smart WDR" are insufficient to establish registers, timing or VC semantics.

### S5K3M3 rear telephoto

The pinned `sensor_3m3_cis_set_exposure_time()` calculates/validates long and short coarse integration values, which makes a two-exposure control concept plausible, but the inspected evidence available to the CAMAGEDDON audit did not establish the complete write tail. The tele camera's OIS relationship additionally makes multi-frame fusion more sensitive to stabilizer state and inter-frame alignment. fileciteturn4file2

Exact source URL:

`https://github.com/Linux4/android_kernel_samsung_exynos9820/blob/f7194c1d15eded1c2a1a4dc63825b26103435cc0/drivers/media/platform/exynos/fimc-is2/sensor/module_framework/cis/fimc-is-cis-3m3.c`

**Finding:** long/short calculations are source-confirmed; sensor-native HDR programming and transport remain **UNRESOLVED**.  
**Evidence:** `EXACT_PRIMARY` for calculations, medium for HDR interpretation.  
**Native implication:** Flashbang must inspect the full immutable function and all call sites before Onyx adds dual-exposure controls. Sequential tele brackets remain feasible with OIS disabled or held in a known state.  
**Qualification:** full write sequence, setfile mode gating, CSI output semantics, OIS state interaction, exposure-ratio limits and motion/ghosting testing.

### S5K3J1 front main

S5K3J1 is the strongest HDR result. `sensor_3j1_cis_is_wdr_mode_on()` restricts WDR through the vendor state and an explicit supported-mode test. In `sensor_3j1_cis_set_exposure_time()`, the driver writes `0x021E = 1` when WDR is selected and clears it otherwise; it writes `short_coarse_int` to `0x0202`, and when the WDR predicate is true writes `long_coarse_int` to `0x0226`. Inspected setA mode tables initialise `0x021E` to zero, showing WDR activation is runtime behaviour rather than merely a static setfile default. fileciteturn4file0

Exact URLs:

`https://github.com/Linux4/android_kernel_samsung_exynos9820/blob/f7194c1d15eded1c2a1a4dc63825b26103435cc0/drivers/media/platform/exynos/fimc-is2/sensor/module_framework/cis/fimc-is-cis-3j1.c`

`https://github.com/Linux4/android_kernel_samsung_exynos9820/blob/f7194c1d15eded1c2a1a4dc63825b26103435cc0/drivers/media/platform/exynos/fimc-is2/sensor/module_framework/cis/fimc-is-cis-3j1-setA.h`

**Finding:** an active Samsung dual-exposure/WDR control path is source-confirmed: `0x021E`, `0x0202`, `0x0226`.  
**Evidence:** `EXACT_PRIMARY`, high for register/control semantics.  
**Native implication:** this is the first sensor for which a Nuxel sensor-native HDR experiment is technically justified **after** transport is reconstructed. It is still premature to expose a user-visible HDR mode.  
**Remaining blocker:** source evidence does not yet establish how the second exposure is delivered — separate CSI virtual channel, embedded/interleaved lines, data-type multiplexing, or proprietary ISP-side interpretation. Rev26 CSIS/DMA routing must be instrumented or statically reconstructed before writes are enabled.

This distinction is essential: a known sensor control register does not prove the receiver is configured to preserve both exposures. A single-exposure capture after enabling `0x021E` would not constitute successful HDR.

### S5K4HA front auxiliary

The active `sensor_4ha_cis_set_exposure_time()` path writes fine integration at `0x0200` and ordinary short/coarse integration at `0x0202`; no verified active long-exposure write was found in the inspected sequence. The controlling board uses setA. The setB 1632×1224@60 entry remains hidden because module compatibility has not been established and is unrelated to proving HDR. fileciteturn4file0turn3file0

Exact source URL:

`https://github.com/Linux4/android_kernel_samsung_exynos9820/blob/f7194c1d15eded1c2a1a4dc63825b26103435cc0/drivers/media/platform/exynos/fimc-is2/sensor/module_framework/cis/fimc-is-cis-4ha.c`

**Finding:** no positive source evidence for simultaneous sensor-native dual exposure.  
**Evidence:** `EXACT_PRIMARY`, high for inspected code; no claim beyond it.  
**Native implication:** keep sensor-native HDR disabled; sequential setA bracket/fusion is the appropriate native path.  
**Qualification:** measure actual A00 cadence because the master records the nominal-30-versus-~24-fps PLL discrepancy; qualify brackets separately for A00–A06 as applicable.

### Common native HDR architecture

Linux already exposes the controls needed to build an independent bracket engine. `V4L2_CID_EXPOSURE_ABSOLUTE` defines manual exposure-time control, while image-source controls include `V4L2_CID_ANALOGUE_GAIN`, `V4L2_CID_VBLANK` and related sensor timing primitives. The generic V4L2 API also defines `V4L2_CID_WIDE_DYNAMIC_RANGE`, but that generic control should be exposed only where the target driver can map it to a proven sensor mode; it is not evidence that a sensor implements HDR. citeturn960101search0turn960101search1turn960101search2

Exact URLs:

`https://docs.kernel.org/userspace-api/media/v4l/ext-ctrls-camera.html`

`https://docs.kernel.org/userspace-api/media/v4l/ext-ctrls-image-source.html`

A native software-HDR path can therefore perform two or more controlled RAW exposures, retain linear/high-bit-depth data, align frames, reject moving/occluded pixels, merge radiance and tone-map on GPU. HDR stitching in another fully open V4L2 pipeline, Raspberry Pi's PiSP backend, is useful architectural precedent for memory-backed multi-frame stitching, but its hardware/register model is not transferable to Exynos. citeturn960101search4

For all five sensors, physical qualification must compare single-exposure and fused RAW response using calibrated luminance ratios or a step chart, measured black level, saturation, linearised response, noise and motion artefacts. No dynamic-range increase may be certified from appearance alone. Per-sensor noise/exposure models must remain separate.

**Pillar-III final state: `RESOLVED_WITH_DOCUMENTED_LIMITATIONS`.** S5K3J1's control path is resolved at the sensor-driver level; no five-eye end-to-end native HDR certification exists.

## Practical implementation blueprint — Onyx, Flashbang and Solarflare

The following handover preserves the controlling CAMAGEDDON definitions rather than reopening completed mode inventory work. The master explicitly prioritises source-pinned preparation, EIS and sequential HDR independently, while holding OIS inactive and withholding 3J1 WDR until its dual-exposure transport is proved. fileciteturn4file8

| Workstream | Implement now | Local reverse engineering required | Physical qualification required | External blocker |
|---|---|---|---|---|
| **Onyx — kernel/source integration** | Pin and verify `f7194c1d…` tarball and SHA-512; retain §39 IDs and §55 equivalence; implement V4L2 exposure/gain/timing controls for already authorised ordinary modes; add explicit capability flags distinguishing `single`, `sequential-bracket`, `wdr-control-known`, `wdr-transport-qualified`; represent OIS MCU as present-but-disabled with reset/power resources only. | Complete remaining Nuxel container/table gaps rather than redoing the inventory; inspect full 2L4/3M3 exposure tails; map 3J1 WDR mode whitelist into the native driver; determine CSIS VC/data-type/DMA routing for 3J1. | ABI/vermagic match; stream cycling; exact cadence; corruption/error recovery; CMA/DMA pressure; suspend/resume; exposure and gain repeatability. | Exact DTK9/FUL1 Samsung OSRC packages and release-source delta. |
| **Flashbang — bounded reverse engineering** | Establish read-only instrumentation for MCU presence/reset/I²C error state; catalogue proprietary firmware/blobs and strings without executing Android userspace; create a target-specific OIS evidence ledger. | Identify the actual SM-G975F rev26 MCU part; trace `0x51` transactions in stock operation; reconstruct MCU boot/version/status/mode commands, firmware container and EEPROM calibration reads; statically follow Samsung HAL/firmware metadata only as an evidence source; finish 3M3/2L4 WDR write-tail analysis. | Verify every discovered OIS command first in non-actuating/read-only form where possible, then bounded actuation, fault recovery, power cycles and temperature; validate exact main/tele routing. | Manufacturer OIS protocol/datasheet or exact original OSRC artefacts if they remain unavailable. |
| **Solarflare — native userspace/GPU** | Build PipeWire/libcamera-style capture graph; timestamped IIO gyro acquisition; camera↔gyro clock mapping; DMA-BUF/EGL/Panfrost warp prototype; sequential 2-frame RAW bracket/fusion; expose application feature states accurately. | Derive per-mode rolling-shutter readout models from line/frame timing; build 3J1 dual-exposure unpacker only after Flashbang/Onyx prove transport; integrate OIS telemetry only after protocol closure. | EIS residual angular jitter, crop loss, latency, clock drift, thermal stability, GPU bandwidth, modifier/fence behaviour, zero-copy claim; HDR EV gain, ghosting, motion rejection, colour consistency and tone mapping. | Synchronous OIS telemetry until MCU protocol is reconstructed. |

For **Onyx**, the source-package gate should be automated. Record the exact Git commit, tarball SHA-512, local extracted-tree hash manifest, compiler/ABI and generated sensor-table hashes in every build. The public packaging source for that pinned object is authoritative enough to detect accidental source drift, but release metadata must continue to say "pinned Linux4/postmarketOS-correlated Exynos9820 source" rather than "Samsung DTK9/FUL1 source". citeturn831378search0

For **Flashbang**, the OIS protocol must be reconstructed empirically rather than inferred from generic STM32 knowledge. The first useful capture is a stock trace spanning power-on, camera open, main↔tele switch, OIS off/on, still capture, suspend and camera close, with I²C bus/channel identity preserved. Unknown writes should be catalogued as `(bus,address,offset,width,value,phase)` without semantic labels until behaviour or firmware xrefs corroborate them. The related STM32G071 evidence narrows a hardware-search space; it does not create a register map. citeturn308795search0turn308795search5

For **Solarflare**, the immediate releaseable feature is **software EIS plus sequential HDR**, not OIS and not 3J1 sensor HDR. The implementation should inspect `v4l2_buffer.flags` to determine actual timestamp clock/source, maintain an online camera↔IIO clock-offset estimate, and use per-mode line timing to compensate rolling shutter. DMA-BUF importability, layout and fences must be negotiated rather than assumed. citeturn443785search0turn443785search4turn443785search5

## Certification ledger and final closure

No physical certification is manufactured by this report. The controlling master remains explicit that source authorisation, ordered-table equivalence, successful builds, actual capture, processed output and sustained operation are different gates. The current report adds public-source corroboration and implementation intelligence; it does not alter that hierarchy. fileciteturn3file0

Before an OIS feature can move from **UNRESOLVED** to implementation-qualified, Nuxel must establish the exact controller identity on SM-G975F rev26, capture and decode the target bus protocol, determine firmware/calibration dependencies, prove main/tele topology, bound actuator motion safely, test reset/error/suspend recovery and measure stabilization performance. The related S10 STM32G071 evidence is useful only as a lead. citeturn308795search0turn308795search1

Before EIS can be certified, Nuxel must measure timestamp source and clock, camera-to-IIO offset/drift, per-mode rolling-shutter readout, gyro-to-camera extrinsics, crop margin, motion residual, GPU latency, DMA-BUF interoperability and sustained thermals. Upstream Linux provides the required timestamp and buffer-sharing primitives, but their presence does not certify the target implementation. citeturn443785search0turn443785search2turn443785search5

Before sequential HDR can be certified, every eye requires its own exposure/gain linearity, black/saturation level, noise model, achievable bracket spacing, frame-to-frame timing, motion/ghosting behaviour, fused dynamic-range measurement and thermal test. Before **S5K3J1 sensor-native WDR** can be exposed, the native stack must additionally prove how the second exposure travels through CSI/CSIS/DMA and that both exposures are preserved. The source-confirmed registers `0x021E`, `0x0202` and `0x0226` alone do not satisfy this gate. fileciteturn4file0

The final investigation state is therefore:

**PILLAR I — `BLOCKED_EXTERNAL_SOURCE`**: the exact DTK9/FUL1 Samsung OSRC archive names, official URLs, official hashes and release-source delta remain unavailable; the pinned source object itself is independently and cryptographically reproducible.

**PILLAR II — `RESOLVED_WITH_DOCUMENTED_LIMITATIONS`**: rev26 main/tele OIS routing and reset resources are known, native EIS is implementable now, while the functional OIS-MCU protocol remains `UNRESOLVED`.

**PILLAR III — `RESOLVED_WITH_DOCUMENTED_LIMITATIONS`**: all five sensors now have distinct evidence dispositions; S5K3J1 has a real active WDR/dual-exposure control path, while no other eye may inherit that capability by analogy. Sequential native RAW/GPU HDR is implementable now; sensor-native HDR still requires per-sensor transport reconstruction and physical qualification.

**`PRIOR_REPORT_RECONCILIATION=COMPLETE`**  
**`EXTERNAL_RESEARCH=COMPLETE_WITH_DOCUMENTED_LIMITATIONS`**  
**`PHYSICAL_CERTIFICATION=NOT_PERFORMED`**  
**`Q++=NOT_CERTIFIED`**

**THREE PILLARS. FIVE EYES. ONE DOCUMENT.**  
**CSI WoNQ Division — OSRC TRIDENT.**

---

<a id="r2-archive"></a>

# Historical external research evidence archive (R2)

The preexisting archive follows unchanged, including incomplete fragments, contradictory early findings and repeated passages retained for traceability. Treat them as historical evidence, not current implementation authority.

## 61. External research evidence archive

The following reports are retained in supplied order to preserve unique details, negative findings, citations, and disagreements. Report E is the most directly reconciled external pass; the other reports remain useful independent perspectives, not overriding authorities. Repeated passages and incomplete source fragments are intentionally retained for lossless traceability.

| Report | Original dump lines | Focus |
|---|---:|---|
| A | 1–241 | Initial external report fragment |
| B | 242–584 | OSRC/OIS/EIS/HDR report |
| C | 585–1044 | Expanded external report |
| D | 1045–1511 | Additional research variants |
| E | 1512–2024 | Reconciled pinned-source investigation |
| F | 2025–2549 | Public-source report and repeated version |

### Full supplied external research dump (verbatim)

# CAMAGEDDON OSRC TRIDENT — External Research Findings

**Operation:** OSRC TRIDENT R2  
**Division:** CSI WoNQ Division  
**Target:** Samsung Galaxy S10+ / SM-G975F / beyond2lte / Exynos 9820 / board revision 26  
**Kernel reference:** Linux 4.14.253  
**Stock firmware references:** G975FXXS9DTK9 and G975FXXSEFUL1  
**Research date:** 2026-12-26  
**Prior report reconciliation:** `PRIOR_REPORT_RECONCILIATION=PENDING`  
**Research execution classification:** `EXTERNAL_RESEARCH_COMPLETE_WITH_DOCUMENTED_LIMITATIONS`

> This document consolidates the independent external-source research deliverable. It does not claim physical hardware qualification, exact Samsung OSRC provenance where none was established, or deployment authorization.

---

## 1. Executive Findings

### Pillar I — Samsung OSRC provenance

**Disposition:** `RESOLVED_WITH_DOCUMENTED_LIMITATIONS`

- Samsung’s OSRC release mechanism for Exynos Galaxy S10 kernels is corroborated by contemporaneous public reporting.
- Multiple independent public kernel trees claim derivation from Samsung OSRC sources and cover Exynos 9820 / `beyond2lte`.
- No exact Samsung OSRC archive, release identifier, checksum, or original download URL for `G975FXXS9DTK9` or `G975FXXSEFUL1` was located through public search.
- The strongest available provenance classification is **CORROBORATED_SOURCE**, not **EXACT_PROVENANCE**.
- No inspected source establishes camera-related differences between `DTK9` and `FUL1`.
- The pinned Nuxel source should be treated as corroborated lineage, not as an exact Samsung archive.

### Pillar II — OIS and EIS

**Disposition:**  
- OIS controller protocol: `BLOCKED_EXTERNAL_SOURCE`  
- Native EIS architecture: `RESOLVED_WITH_DOCUMENTED_LIMITATIONS`

- Public sources confirm that Samsung Exynos camera power/clock architecture includes OIS MCU dependencies on related platforms.
- Public sources do not disclose the S10+ OIS MCU part number, I²C address, register map, firmware format, version-check procedure, or gyroscope synchronization protocol.
- OIS protocol evidence from Galaxy S9 or Exynos 990 must not be transferred to the S10+ as if it were verified.
- An independent native Linux EIS design is feasible using IIO gyroscope data, V4L2 frame timestamps, clock-domain synchronization, and GPU/DMA-BUF warp.
- Panfrost/DMA-BUF alignment constraints must be accounted for.
- OIS should remain disabled by default until local reverse engineering reconstructs the controller protocol.

### Pillar III — HDR

**Disposition:** `RESOLVED_WITH_DOCUMENTED_LIMITATIONS`

- No source-confirmed native sensor staggered-HDR or DOL readout mode was located for any of the five S10+ sensors.
- Samsung’s S5K3P9 product page advertises “Smart WDR” and “Smart HDR,” but this is product-level documentation, not a register sequence or CSI virtual-channel definition.
- Consumer device feature lists mentioning HDR for S5K4HA and S5K2L4 do not prove native sensor HDR readout.
- Native GPU/software exposure bracketing and fusion is the only fully source-supported native HDR architecture.
- Tone mapping alone does not increase captured dynamic range.
- Factory DRAM tests, AEB-labelled tables, high-speed modes, and super-slow-motion paths must not be misclassified as proven native sensor HDR.

### Overall research disposition

| Area | Disposition |
|---|---|
| Pillar I — Samsung OSRC provenance | `RESOLVED_WITH_DOCUMENTED_LIMITATIONS` |
| Pillar II — OIS controller | `BLOCKED_EXTERNAL_SOURCE` |
| Pillar II — Native EIS architecture | `RESOLVED_WITH_DOCUMENTED_LIMITATIONS` |
| Pillar III — HDR | `RESOLVED_WITH_DOCUMENTED_LIMITATIONS` |
| Research execution | `EXTERNAL_RESEARCH_COMPLETE_WITH_DOCUMENTED_LIMITATIONS` |

No physical qualification was performed. No Q++ certification is manufactured. No hardware functionality is declared proven.

---

## 2. Evidence Classification Used in This Report

| Classification | Meaning |
|---|---|
| `EXACT_PROVENANCE` | Verified official archive, release identifier, and supporting source evidence |
| `CORROBORATED_SOURCE` | Matching implementation or lineage across independently attributable sources |
| `SOURCE_CONFIRMED` | Directly supported by identifiable code, documentation, or constants |
| `IMPLEMENTATION_INFERENCE` | Technically plausible but not demonstrated |
| `PHYSICAL_QUALIFICATION_REQUIRED` | Requires measurements on target hardware |
| `BLOCKED_EXTERNAL_SOURCE` | Required external evidence remains unavailable |
| `UNVERIFIED` | Insufficient evidence to support a conclusion |

---

## 3. Sources Actually Inspected

### 3.1 Samsung OSRC and release evidence

| Source | Inspected content | Classification |
|---|---|---|
| Samsung OSRC portal, `https://opensource.samsung.com/` | Open Source Announcement mechanism; no G975F-specific archive located through public search | Official source, limited content |
| XDA Developers, “Galaxy S10 kernel sources available,” 2019-03-13, `https://www.xda-developers.com/exynos-samsung-galaxy-s10-s10e-s10plus-kernel-sources/` | Confirms Samsung released Exynos S10/S10+/S10e kernel sources on OSRC | `CORROBORATED_SOURCE` |

### 3.2 Independent kernel trees

| Source | Inspected content | Classification |
|---|---|---|
| `https://github.com/CruelKernel/samsung-exynos9820` | Repository states derivation from Samsung sources; device matrix includes G975F/N | `CORROBORATED_SOURCE` |
| `https://github.com/LineageOS/android_kernel_samsung_exynos9820` | Referenced as the `beyond2lte` device kernel by LineageOS and related public references | `CORROBORATED_SOURCE` |
| `https://github.com/hiratazx/android_kernel_samsung_exynos9820` | Public import claim: `exynos9820: import G973FXXU9FUBD kernel source` | `SOURCE_CONFIRMED` for the import claim |
| SOVR Kernel public XDA thread | States Linux 4.14.357 on top of Samsung OSRC sources; G975F/beyond2lte tested | `CORROBORATED_SOURCE` / lineage claim |

### 3.3 Sensor, actuator, and Linux camera evidence

| Source | Inspected content | Classification |
|---|---|---|
| `https://github.com/omnipha/linux-samsung-s20-note20-exynos990` PR #88 | S5K3J1 probe driver with chip ID `0x30a1`, I²C `10-0010`, `hsi2c_cam1` | `SOURCE_CONFIRMED` |
| `https://github.com/pulpoff/linux-beyond0lte` | S5K2L4 with AK7375 autofocus, S5K3P9, S5K3J1 through CSIS/write-DMA and libcamera software ISP; S5K2L4 full-size modes currently off | `SOURCE_CONFIRMED` for driver existence |
| LKML `media: i2c: ak7375` patch series | Mainline `ak7375` VCM driver; AK7377 register compatibility claim | `SOURCE_CONFIRMED` |
| LKML `media: i2c: Add Samsung S5K3M3 image sensor driver` | One mode: 4160×3120 RAW10 @30 fps, 4 lanes at 1190.4 Mbps/lane, 19.2 MHz MCLK; exposure, gain, VBLANK, test pattern | `SOURCE_CONFIRMED` |
| `https://github.com/pulpoff/linux-gts4lv` | `s5k4ha.c` for Galaxy Tab S5e; 4 lanes, RAW10, 3264×2448 and 1632×1224 | `SOURCE_CONFIRMED` for a different device |
| Samsung Semiconductor S5K3P9 product page | “Smart WDR,” “HDR – Smart HDR,” 30 fps full, 60 fps at 4 MP | Official product documentation, not register-level |
| `https://github.com/Zerone-Laboratories/ztOS` Galaxy S9 camera README | S5K2L3 on I²C `0x10` / `hsi2c_0`; AK737x focus `0x0c`; OIS `0x24`; ISPPRE/CSIS clocking notes | `SOURCE_CONFIRMED` for S9, not S10+ |
| `https://github.com/fpestudios48/salami-camera-cphy` | S5K3P9 front sensor on Linux v7.3-rc5; three exposures per stream merged by `hdrraw` or `hdrfuse` | `SOURCE_CONFIRMED` for software HDR on a different platform |
| libcamera software ISP and HDR IPA documentation | Debayer, temporal denoise, WB, AE; multi-exposure merged/unmerged HDR modes | `SOURCE_CONFIRMED` as architecture reference |
| RidgeRun timestamp-offset documentation; Robotics Notebooks IMU–camera synchronization material | IIO timestamps, cross-correlation, V4L2 buffer timestamp and clock-domain requirements | `SOURCE_CONFIRMED` as methodology |

### 3.4 Sources not inspected

- Proprietary `libexynoscamera3.so` and `camera.exynos9820.so` disassembly.
- Samsung OSRC download payloads.
- Actual S10+ OIS MCU firmware.
- Stock setfile binaries.
- Exact Samsung OSRC archives for `G975FXXS9DTK9` or `G975FXXSEFUL1`.

---

## 4. Pillar I — Samsung OSRC Provenance Investigation

### 4.1 Official release availability

Samsung’s OSRC portal provides an Open Source Announcement mechanism. Public reporting confirms that Samsung released kernel sources for Exynos Galaxy S10 devices, including SM-G975F, on OSRC. However, no public search result produced a direct OSRC file listing, archive filename, checksum, or download URL for the two requested releases.

**Finding:** The existence of an OSRC release mechanism and S10+ kernel source availability is `CORROBORATED_SOURCE`. Exact archive provenance for `G975FXXS9DTK9` and `G975FXXSEFUL1` is `BLOCKED_EXTERNAL_SOURCE`.

### 4.2 Independent kernel trees and lineage

| Repository | Stated lineage | Device coverage | Classification |
|---|---|---|---|
| CruelKernel `samsung-exynos9820` | Based on Samsung sources and Android common tree | G970F/N, G973F/N, G975F/N, G977B/N, N970F–N976B/N | `CORROBORATED_SOURCE` |
| LineageOS `android_kernel_samsung_exynos9820` | Referenced as the `beyond2lte` device kernel | Exynos 9820 targets including `beyond2lte` | `CORROBORATED_SOURCE` |
| `hiratazx/android_kernel_samsung_exynos9820` | Explicit import claim for `G973FXXU9FUBD` kernel source | Exynos 9820 platform | `SOURCE_CONFIRMED` for import claim |
| SOVR Kernel public thread | States Linux 4.14.357 on top of Samsung OSRC sources | G975F/beyond2lte | `CORROBORATED_SOURCE` |

No inspected tree explicitly names `DTK9` or `FUL1` as its import base.

### 4.3 Provenance comparison matrix

| Provenance level | Definition | S10+ OSRC status |
|---|---|---|
| 1. Exact official release | Verified official archive, release identifier, checksum | Not located |
| 2. Verified official-source mirror | Mirror with checksum or release-ID match to OSRC | Not located |
| 3. Corroborated source lineage | Multiple independent trees claim OSRC derivation; at least one explicit import commit | Achieved |
| 4. Approximate firmware-generation match | Kernel tree matches Android 10/11 era but not exact release | Achieved |
| 5. Modified or unverifiable source | Custom patches; no lineage statement | Present in every tree |

### 4.4 Implementation implications

- Treat the pinned Nuxel source as `CORROBORATED_SOURCE`, not `EXACT_PROVENANCE`.
- Cross-compare camera symbols across CruelKernel, LineageOS, and `hiratazx` trees.
- Do not claim stock-only behavior from the pinned tree without checking local patch differences.
- If exact OSRC archives are later obtained, verify by checksum and diff before promoting provenance.
- Camera-related differences between `DTK9` and `FUL1` remain `BLOCKED_EXTERNAL_SOURCE`.

---

## 5. Pillar II — OIS Controller and Hardware Investigation

### 5.1 Public-source findings

Public sources establish architectural constraints but not the S10+ OIS MCU protocol.

| Question | Public-source answer | Classification |
|---|---|---|
| Exact S10+ OIS MCU part number | Not disclosed | `BLOCKED_EXTERNAL_SOURCE` |
| Rear-main and telephoto share a controller? | Board declares separate OIS subnodes; shared-controller claim not verifiable | `UNVERIFIED` |
| S10+ OIS I²C address | Not disclosed | `BLOCKED_EXTERNAL_SOURCE` |
| Power/reset sequence | Board reset GPIOs exist; related Exynos platforms show OIS MCU clock/power dependencies; S10+ sequence not source-confirmed | `IMPLEMENTATION_INFERENCE` |
| Firmware format and loading procedure | Not located for S10+ OIS MCU | `BLOCKED_EXTERNAL_SOURCE` |
| Gyroscope synchronization protocol | Not disclosed | `BLOCKED_EXTERNAL_SOURCE` |

### 5.2 Related-platform evidence that must not be transferred blindly

**Galaxy S9 / Exynos 9810 evidence:**

- S5K2L3 rear sensor on I²C `0x10`.
- AK737x focus at `0x0c`.
- OIS at `0x24`.
- ISPPRE mux/divider behavior and `dvfs_cam` fix.
- This is evidence for a related Samsung platform, not proof of S10+ register compatibility.

**Exynos 990 evidence:**

- `pd_csis` power domain and `CMU_CSIS` clock controller include an `ois_mcu` branch.
- TZPC SMC `0x17010204` is referenced before camera probe.
- This establishes that Samsung Exynos camera power domains can include OIS MCU clock/reset dependencies, but it is not S10+ evidence.

### 5.3 Safe OIS implementation position

- Do not write OIS MCU registers until the protocol is reconstructed from local firmware or binary analysis.
- Enable only source-backed reset/power sequencing after verifying board-specific behavior.
- Keep OIS disabled as the safe default.
- A native implementation may initially probe the MCU and hold it in reset, but must not perform speculative firmware loading or EEPROM writes.

---

## 6. Pillar II — Native EIS Architecture

### 6.1 Reconstruction versus independent design

Samsung’s original EIS mechanism is implemented in proprietary vendor userspace/HAL logic and is not publicly documented for the S10+. Public evidence supports an independently designed native Linux EIS, not a reconstruction of Samsung’s original EIS.

### 6.2 Source-supported building blocks

| Component | Public evidence | Classification |
|---|---|---|
| Gyroscope via IIO | IIO exposes gyroscope samples and timestamps | `SOURCE_CONFIRMED` |
| Camera frame timestamps | V4L2 buffer timestamps and SOE/EOF event semantics | `SOURCE_CONFIRMED` |
| IMU–camera offset calibration | Cross-correlation and timestamp-offset estimation methods | `SOURCE_CONFIRMED` |
| GPU warp | Panfrost imports linear DMA-BUF with 64-byte stride alignment | `SOURCE_CONFIRMED` as constraint |
| Software ISP | libcamera software ISP supports debayer, temporal denoise, WB, AE | `SOURCE_CONFIRMED` |
| S10+ camera stack precedent | `pulpoff/linux-beyond0lte` uses CSIS/write-DMA plus libcamera software ISP for S5K2L4, S5K3P9, and S5K3J1 | `SOURCE_CONFIRMED` for driver existence |

### 6.3 Practical native EIS architecture

```text
Sensor → CSIS → DMA-BUF (RAW10)
                    │
                    ├─→ libcamera software ISP
                    │        ├─ debayer
                    │        ├─ AE/AWB
                    │        └─ DMA-BUF processed frames + timestamps
                    │
IIO gyroscope ──→ timestamp synchronization layer
                    │
                    ├─→ motion estimation / gyro integration
                    │
                    └─→ EIS control: crop window, warp mesh
                              │
                              └─→ Panfrost EGL/Vulkan warp on DMA-BUF
                                        │
                                        └─→ PipeWire / preview / still



**Operation OSRC Trident R2 — External Research Findings**

**Target**: Samsung Galaxy S10+ (SM-G975F, beyond2lte), Exynos 9820, Linux 4.14.253  
**Evidence date**: 2026-12-26  
**Prior reconciliation**: `PRIOR_REPORT_RECONCILIATION=PENDING` (supplementary PRE24B supplement is truncated at Section 20; independent external research proceeds regardless)

---

## 1. Executive findings

**Pillar I — Samsung OSRC provenance: RESOLVED_WITH_DOCUMENTED_LIMITATIONS.** No exact Samsung OSRC archive for `G975FXXS9DTK9` or `G975FXXSEFUL1` was located through public search. However, independent GitHub kernel trees (CruelKernel, LineageOS, hiratazx, SOVR kernel) explicitly state derivation from Samsung OSRC sources, and Samsung's OSRC portal confirms the release mechanism for Exynos Galaxy S10 kernels. The strongest available lineage classification is **CORROBORATED_SOURCE**, not EXACT_PROVENANCE. No mirror was verified against an official Samsung checksum or release identifier.

**Pillar II — OIS/EIS: BLOCKED_EXTERNAL_SOURCE for OIS controller protocol; RESOLVED_WITH_DOCUMENTED_LIMITATIONS for EIS architecture.** No public source discloses the S10+ OIS MCU register map, firmware format, or gyroscope synchronization protocol. Public reverse-engineering of related Samsung Exynos platforms (Galaxy S9 `S5K2L3` OIS reset routing; Exynos 990 `pd_csis` / `ois_mcu` clock dependency) establishes architectural constraints but does **not** transfer a register map. An independent native Linux EIS design is feasible using IIO gyroscope timestamps, V4L2 frame timestamps, and Panfrost/DMA-BUF warp, but requires physical timestamp calibration.

**Pillar III — HDR: RESOLVED_WITH_DOCUMENTED_LIMITATIONS.** No source-confirmed native sensor staggered-HDR or DOL readout mode for the S10+'s five sensors was located. Samsung marketing for S5K3P9 says “Smart WDR,” and S5K4HA appears in consumer devices with “HDR” in feature lists, but these are product-level claims, not verified sensor readout modes or register sequences. Native GPU exposure fusion is the only fully source-supported HDR architecture available without proprietary ISP firmware.

**Overall research execution: EXTERNAL_RESEARCH_COMPLETE_WITH_DOCUMENTED_LIMITATIONS.**

---

## 2. Sources actually inspected

| Source | What was inspected | Classification |
|---|---|---|
| Samsung OSRC portal (`opensource.samsung.com`) | Open Source Announcement page; no G975F-specific archive listed via public search | Official source, limited content |
| XDA Developers, “Galaxy S10 kernel sources available” (2019-03-13) | Confirms Samsung released Exynos S10/S10+/S10e kernel sources on OSRC | Secondary, contemporaneous report |
| CruelKernel `samsung-exynos9820` (GitHub, last push 2024-07-17) | Repository description: “Based on samsung sources and android common tree”; device matrix includes G975F/N | Corroborated source lineage |
| LineageOS `android_kernel_samsung_exynos9820` (via Droidspaces PR #381 and Lineage wiki) | Referenced as the device kernel for `beyond2lte`; repo URL confirmed | Corroborated source lineage |
| `hiratazx/android_kernel_samsung_exynos9820` | Description: “import G973FXXU9FUBD kernel source” (Apr 2021) | Corroborated source lineage |
| SOVR Kernel XDA thread (2026-11-29) | “Linux 4.14.357 … on top of Samsung OSRC sources”; G975F/beyond2lte tested | Secondary / lineage claim |
| `omnipha/linux-samsung-s20-note20-exynos990` PR #88 (S5K3J1 probe) | S5K3J1 probe driver with chip ID `0x30a1`, I²C `10-0010`, `hsi2c_cam1`, PM transitions | SOURCE_CONFIRMED (S5K3J1 presence) |
| `pulpoff/linux-beyond0lte` | S5K2L4 with AK7375 autofocus, S5K3P9, S5K3J1 through CSIS/write-DMA + libcamera software ISP; S5K2L4 full-size modes currently off | SOURCE_CONFIRMED (driver existence, not capability) |
| LKML `media: i2c: ak7375` patch series (2026) | `ak7375` VCM driver in mainline; AK7377 register compatibility claim | SOURCE_CONFIRMED |
| LKML `media: i2c: Add Samsung S5K3M3 image sensor driver` (2026-11-09) | One mode: 4160×3120 RAW10 @30 fps, 4 lanes @1190.4 Mbps/lane, 19.2 MHz MCLK; exposure, gain, VBLANK, test pattern | SOURCE_CONFIRMED |
| `pulpoff/linux-gts4lv` (Galaxy Tab S5e) | `drivers/media/i2c/s5k4ha.c`, 4 lanes, RAW10, 3264×2448 and 1632×1224 | SOURCE_CONFIRMED (different device) |
| Samsung Semiconductor ISOCELL 3P9 product page | “Smart WDR” and “HDR – Smart HDR” as product features; 30 fps full, 60 fps @4MP | Official product documentation, not register-level |
| `Zerone-Laboratories/ztOS` Galaxy S9 camera README | S5K2L3 on I²C `0x10` `hsi2c_0`, AK737x focus `0x0c`, OIS `0x24`; ISPPRE/CSIS clocking notes | SOURCE_CONFIRMED for S9, not S10+ |
| `fpestudios48/salami-camera-cphy` | S5K3P9 front sensor on Linux v7.3-rc5; HDR: three exposures per stream merged by `hdrraw`/`hdrfuse` | SOURCE_CONFIRMED (software HDR on S5K3P9, different platform) |
| libcamera software ISP / HDR IPA references | RPi IPA multi-exposure HDR mode; software ISP debayer and exposure policy | SOURCE_CONFIRMED (architecture reference) |
| RidgeRun timestamp-offset documentation; Robotics Notebooks IMU–camera sync | IIO timestamps, cross-correlation, V4L2 buffer timestamp/clock-domain requirements | SOURCE_CONFIRMED (methodology) |

**Not inspected**: proprietary `libexynoscamera3.so` or `camera.exynos9820.so` disassembly; Samsung OSRC download payloads; actual S10+ OIS MCU firmware; any stock setfile binary.

---

## 3. Pillar I — Samsung OSRC provenance investigation

### 3.1 Official release availability

Samsung's OSRC portal contains a general Open Source Announcement stating that source is available by email request for three years after last shipment. XDA's 2019-03-13 report explicitly confirms that Samsung released kernel sources for Exynos SM-G970F, SM-G973F, and SM-G975F on the OSRC website, noting the site was experiencing display issues at that time. No public search result produced a direct OSRC file listing or download URL for `G975FXXS9DTK9` or `G975FXXSEFUL1`.

**Finding**: The release mechanism and the existence of S10+ OSRC kernel sources are **CORROBORATED_SOURCE**. The exact archive filenames, checksums, and publication dates for the two requested firmware releases are **BLOCKED_EXTERNAL_SOURCE**.

### 3.2 Independent kernel trees and stated lineage

| Repository | Stated lineage | Device coverage | Last push |
|---|---|---|---|
| `CruelKernel/samsung-exynos9820` | “Based on samsung sources and android common tree” | G970F/N, G973F/N, G975F/N, G977B/N, N970F–N976B/N | 2024-07-17 |
| `LineageOS/android_kernel_samsung_exynos9820` | Referenced by LineageOS `beyond2lte` wiki and Droidspaces PR #381 as the device kernel | `beyond2lte` among Exynos 9820 targets | Active |
| `hiratazx/android_kernel_samsung_exynos9820` | “exynos9820: import G973FXXU9FUBD kernel source” (2021-04-03) | Exynos 9820 platform | 2024-07-30 |
| SOVR Kernel XDA thread | “Linux 4.14.357 … on top of Samsung OSRC sources” | G975F/beyond2lte | 2026-11-29 |

**Finding**: Multiple independently maintained trees claim Samsung OSRC derivation. The `hiratazx` tree provides the most specific import evidence: an explicit commit importing a named firmware-generation kernel source (`G973FXXU9FUBD`, April 2021, Android 11 generation). This is consistent with, but not identical to, `G975FXXSEFUL1` (also Android 11). No tree in the inspected set explicitly names `DTK9` or `FUL1` as its import base.

### 3.3 Provenance classification matrix

| Level | Definition | S10+ OSRC status |
|---|---|---|
| 1. Exact official release | Verified official archive, release ID, checksum | **Not located** |
| 2. Verified official-source mirror | Mirror with checksum or release-ID match to OSRC | **Not located** |
| 3. Corroborated source lineage | Multiple independent trees claim OSRC derivation; one explicit import commit (`G973FXXU9FUBD`) | **Achieved** (CruelKernel, LineageOS, hiratazx, SOVR) |
| 4. Approximate firmware-generation match | Kernel tree matches Android 10/11 era, not exact release | **Achieved** (all four trees) |
| 5. Modified or unverifiable | Custom patches; no lineage statement | Present in every tree (expected) |

**Implication for Nuxel**: The pinned Nuxel source `f7194c1d15eded1c2a1a4dc63825b26103435cc0` should be treated as **corroborated lineage**, not exact Samsung provenance. Camera symbol presence (`fimc-is-cis-2l4`, `fimc-is-device-ois-mcu`, etc.) can be compared across CruelKernel and LineageOS trees for independent corroboration, but stock-only claims must be qualified accordingly. No source inspected establishes camera-related differences between `DTK9` and `FUL1`.

---

## 4. Pillar II — OIS controller and hardware investigation

### 4.1 What public sources establish

**Galaxy S9 (Exynos 9810, S5K2L3)** — directly related Samsung architecture, not S10+:

- Rear sensor I²C address `0x10` on `hsi2c_0` (`hsi2c@10860000`).
- OIS reset `gpg0-6`; AK737x focus at `0x0c`; OIS at `0x24`; aperture driver at `0x4c`.
- ISPPRE bus boots at mux 2, divider /16, and the receiver overflows on the first frame until APM `dvfs_cam` moves it to mux 0, /1.
- The S9 project notes that the secure world may own the iris enable GPIO (`gpg0-7`), and that writes to powered-off blocks can cause silent bus hangs. 

**Exynos 990 (S20/Note20)** — next-generation Samsung platform, not S10+:

- `pd_csis` power-domain and `CMU_CSIS` clock controller include an `ois_mcu` branch (`dout_cmu_csis_ois_mcu`). The S20 work notes that isolating `pd_csis` and running `exynos_pd_power_on()` with TZPC SMC `0x17010204` is required before camera probe; `cmu_csis` at `0x17000000` is deliberately omitted in a split test. 
- This establishes that Samsung Exynos camera power domains include an OIS MCU clock/reset dependency, but the S20 register map and firmware are **not** S10+ evidence.

**S10+ board-level facts from prior local investigation (supplied context)**:

- 2L4 and 3M3 each have a separate OIS entry with `product 0x64` plus reset/MCU declarations.
- `OIS_NAME_NOTHING=100 (0x64)` is confirmed by `exynos-fimc-is-sensor.h` in the local tree.
- AK737X AF is present for 2L4 and 3M3; 3P9 and 4HA use `ACTUATOR_NAME_NOTHING`.
- The complete native OIS MCU controller implementation remains unresolved.

### 4.2 Controller identity and confidence

| Question | Public-source answer | Classification |
|---|---|---|
| Exact OIS MCU part number on S10+ | **Not disclosed** in any inspected public source | BLOCKED_EXTERNAL_SOURCE |
| Rear-main and telephoto share a controller? | Board declares separate OIS subnodes for both; shared-controller claim **not verifiable** | UNVERIFIED |
| I²C address of S10+ OIS MCU | **Not disclosed**; S9 OIS is `0x24`, S20 uses `ois_mcu` clock branch, neither proves S10+ | BLOCKED_EXTERNAL_SOURCE |
| Power/reset sequence | Board reset GPIOs exist; Exynos 990 shows `pd_csis` + `ois_mcu` clock dependency; S10+ sequence **not source-confirmed** | IMPLEMENTATION_INFERENCE |
| Firmware format/loading | Samsung Exynos4 FIMC-IS uses `exynos4_fimc_is_fw.bin`; S10+ OIS MCU firmware format **not located** | BLOCKED_EXTERNAL_SOURCE |

**Confidence**: The existence of an OIS MCU is **SOURCE_CONFIRMED** (board DTS + `OIS_NAME_NOTHING` enum + Exynos 990 `ois_mcu` clock branch). The protocol, register map, and firmware format are **BLOCKED_EXTERNAL_SOURCE**.

### 4.3 Native V4L2 integration constraints

The OIS MCU is not a V4L2 subdevice in the inspected trees. In Samsung's FIMC-IS architecture, OIS control is routed through the camera controller's I²C/SPI fabric and is coordinated with sensor mode switches and AF. A native Linux implementation would need:

1. An I²C client driver for the MCU, probed only after `pd_csis` and `CMU_CSIS` `ois_mcu` branch are enabled.
2. Reset sequencing matched to the board DTS reset GPIOs (2L4 and 3M3 separately).
3. Gyroscope data acquisition via IIO (see Section 5) and a userspace control loop that sends mode/position commands.
4. Firmware loading **only** after the firmware format and version-check procedure are established by local static analysis; no speculative firmware deployment.

**Safe fallback**: OIS can be left disabled at the MCU level while the sensor stream and AF operate normally. No register writes to the OIS MCU should be attempted until the protocol is reconstructed from local vendor binary/ firmware analysis.

---

## 5. Pillar II — Native EIS architecture

### 5.1 Reconstruction vs independent design

Samsung's original EIS mechanism is implemented in proprietary vendor userspace/HAL and is **not publicly documented** for the S10+. The public evidence supports an **independently designed native Linux EIS**, not a reconstruction of Samsung's EIS.

### 5.2 Source-supported building blocks

| Component | Public evidence | Classification |
|---|---|---|
| Gyroscope via IIO | IIO provides `/dev/iio:device*`; timestamps normalized and synchronized to camera timestamps in standard practice | SOURCE_CONFIRMED (methodology) |
| Camera frame timestamps | V4L2 buffer timestamps, clock domain, SOE/EOF event semantics determine exposure interval | SOURCE_CONFIRMED (methodology) |
| IMU–camera offset calibration | Cross-correlation between IMU samples and optical flow axes; timestamp offset estimation | SOURCE_CONFIRMED |
| GPU warp | Panfrost imports linear DMA-BUF with 64-byte stride alignment; libcamera EGL debayer path uses DMA-BUF | SOURCE_CONFIRMED (constraint, not S10+ validation) |
| Software ISP | libcamera software ISP performs debayer, temporal denoise, WB, AE; HDR IPA supports multi-exposure merged/unmerged | SOURCE_CONFIRMED (architecture) |
| S10+ camera stack | `pulpoff/linux-beyond0lte` uses CSIS/write-DMA + libcamera software ISP for S5K2L4/3P9/3J1; S5K2L4 full-size modes currently off | SOURCE_CONFIRMED (existence, not stabilization) |

**Panfrost constraint**: Panfrost requires **64-byte-aligned stride** for linear DMA-BUF imports. A 10-bit Bayer frame at 3864 pixels has a stride of 7728 bytes, which is not 64-byte aligned; the RK3588/libcamera case required either a 256-byte-aligned stride from the capture driver or a local adjustment. For S10+ raw frames, the capture DMA stride must be chosen with Panfrost alignment in mind, or the warp must go through a staging buffer. 

### 5.3 Practical native EIS architecture (no Android services)

```
Sensor → CSIS → DMA-BUF (RAW10)
                    │
                    ├─→ libcamera software ISP (debayer, AE/AWB)
                    │        │
                    │        └─→ DMA-BUF (processed frames, timestamps)
                    │
IIO gyroscope ──→ timestamp synchronization layer
                    │
                    ├─→ motion estimation / gyro integration
                    │
                    └─→ EIS control: crop window, warp mesh
                              │
                              └─→ Panfrost EGL/Vulkan warp (DMA-BUF)
                                        │
                                        └─→ PipeWire / preview / still
```

**Clock-domain requirement**: The IIO gyroscope and V4L2 camera timestamps must be mapped to a common clock domain before cross-correlation. `CLOCK_BOOTTIME` is the standard choice when both subsystems expose it. Without this, gyro-assisted stabilization degrades to frame-to-frame optical flow only.

**Rolling-shutter compensation**: Requires per-row exposure timing from the sensor mode and gyroscope samples spanning the frame readout. The S10+ sensor mode tables contain frame-line and line-clock values; these are the timing inputs, but they are **PHYSICAL_QUALIFICATION_REQUIRED** because readout timing must be measured.

### 5.4 Interaction with OIS

If OIS is later enabled, the EIS crop/warp path must compensate for OIS lens shift. Public sources do not disclose the OIS shift-to-pixel mapping for S10+. The safe architecture is **EIS-only first**, with an OIS-disabled path; OIS integration is gated on controller protocol reconstruction.

---

## 6. Pillar III — Five-sensor HDR investigation

### 6.1 Per-sensor public evidence

| Sensor | Public HDR claim | Evidence level | Native sensor HDR verdict |
|---|---|---|---|
| **S5K2L4** | Consumer spec sheets list “HDR mode” for Galaxy S10+; no Samsung ISOCELL product page located for 2L4 with staggered-HDR/DOL | Product-level only | **UNVERIFIED** as native sensor readout |
| **S5K3P9** | Samsung Semiconductor product page: **“Smart WDR”**, **“HDR – Smart HDR”**; 30 fps full, 60 fps @4MP; RAW8/RAW10; electronic rolling shutter and global reset | Official product documentation | **SOURCE_CONFIRMED** as a product feature; **not** a register sequence or CSI virtual-channel definition |
| **S5K3M3** | No Samsung product page located with HDR/DOL claim; consumer device feature lists mention HDR at system level | Secondary only | **UNVERIFIED** |
| **S5K3J1** | No Samsung product page located with HDR/DOL claim; probe driver only, no HDR mode | Source driver absence | **UNVERIFIED** |
| **S5K4HA** | Appears in Galaxy A42/A34/M34/M54 with “HDR” in consumer camera feature lists; no Samsung ISOCELL product page located with staggered-HDR/DOL | Secondary product feature | **UNVERIFIED** as native sensor readout |

**Critical distinction**: “Smart WDR” on the S5K3P9 product page is a Samsung marketing term. It does **not** establish DOL, staggered exposure, CSI virtual-channel count, exposure-ratio limits, or register sequences. The S5K3P9 does appear in a community Linux camera project with **three exposures per stream merged by `hdrraw` or `hdrfuse`**—but that is **software exposure bracketing/fusion**, not proof of a sensor-native staggered HDR readout. 

### 6.2 Three HDR architectures — S10+ verdict

| Architecture | S10+ feasibility | Evidence |
|---|---|---|
| **Native sensor HDR** (sensor produces multiple exposures; CSI VC / DOL / receiver handling) | **UNVERIFIED** for all five sensors | No register sequence, DOL mode table, or CSI virtual-channel mapping located in public sources |
| **ISP HDR** (dedicated ISP exposure combination / tone mapping) | **BLOCKED_EXTERNAL_SOURCE** | Samsung FIMC-IS ISP firmware and vendor HAL are proprietary; native Linux FIMC-IS on 9820 is not source-confirmed |
| **Native software/GPU HDR** (exposure bracketing, alignment, fusion, tone mapping) | **SOURCE_CONFIRMED** as an available architecture | libcamera HDR IPA multi-exposure; `hdrraw`/`hdrfuse` on S5K3P9; Panfrost DMA-BUF warp |

**Do not misclassify**: The `2L4-A18/A19` “AEB factory” entries in the local mode inventory are DRAM test sections, not proven HDR modes. `EX_DUALFPS_960/480` are high-speed routing, not HDR. Tone mapping alone does not increase captured dynamic range; exposure bracketing with fusion does.

### 6.3 Native GPU exposure-fusion architecture

The only fully source-supported native HDR path is software/GPU fusion:

1. **Bracketing**: Use V4L2 exposure and gain controls to capture short, medium, and long exposures on the same sensor mode (or, where a sensor mode supports it, adjacent modes). Exposure times must be selected from the mode’s actual integration-time limits, not invented.
2. **Alignment**: Use gyroscope/IMU data or optical flow to register frames. This reuses the EIS motion-estimation infrastructure.
3. **Fusion**: Merge exposures in linear/log domain with confidence weights and edge-preserving denoise, as demonstrated by `hdrraw`/`hdrfuse` on S5K3P9 and libcamera’s RPi HDR IPA.
4. **Tone mapping**: Apply local tone mapping after fusion; this is output rendering, not additional captured dynamic range.

**Performance caveat**: Full-resolution 12 MP fusion at 30 fps is unlikely on Mali-G76 MP12 without substantial optimization. Preview-rate fusion at a binned resolution is the practical first target; full-resolution still fusion is a lower-rate path.

---

## 7. Verified source-reference matrix

| Finding | Exact reference | Classification |
|---|---|---|
| Samsung released Exynos S10/S10+/S10e kernel sources on OSRC | XDA, 2019-03-13, `xda-developers.com/exynos-samsung-galaxy-s10-s10e-s10plus-kernel-sources/` | CORROBORATED_SOURCE |
| CruelKernel tree derived from Samsung sources, covers G975F | `github.com/CruelKernel/samsung-exynos9820` (last push 2024-07-17) | CORROBORATED_SOURCE |
| LineageOS `android_kernel_samsung_exynos9820` is the `beyond2lte` device kernel | Lineage wiki `beyond2lte`; Droidspaces PR #381 | CORROBORATED_SOURCE |
| `hiratazx` tree imported `G973FXXU9FUBD` kernel source (Apr 2021) | `github.com/hiratazx/android_kernel_samsung_exynos9820`, commit “exynos9820: import G973FXXU9FUBD kernel source” | SOURCE_CONFIRMED (import claim) |
| S5K3J1 probe: chip ID `0x30a1`, I²C `10-0010`, `hsi2c_cam1` | `omnipha/linux-samsung-s20-note20-exynos990` PR #88 | SOURCE_CONFIRMED |
| S5K2L4 + AK7375 + S5K3P9 + S5K3J1 on S10e mainline via CSIS/write-DMA + libcamera software ISP | `pulpoff/linux-beyond0lte` | SOURCE_CONFIRMED (driver existence) |
| `ak7375` VCM driver in mainline; AK7377 register-compatible | LKML `[PATCH v2 06/16] media: i2c: ak7375` (2026-11-23) and AK7377 series (2026-08-29) | SOURCE_CONFIRMED |
| S5K3M3 V4L2 driver: 4160×3120 RAW10 @30, 4 lanes @1190.4 Mbps/lane, 19.2 MHz MCLK | LKML `[PATCH 4/8] media: i2c: Add Samsung S5K3M3 image sensor driver` (2026-11-09) | SOURCE_CONFIRMED |
| `s5k4ha.c` exists for Galaxy Tab S5e: 4 lanes, RAW10, 3264×2448 / 1632×1224 | `pulpoff/linux-gts4lv` | SOURCE_CONFIRMED (different device) |
| S5K3P9 product page: “Smart WDR,” “HDR – Smart HDR,” 30 fps full, 60 fps @4MP | `semiconductor.samsung.com/image-sensor/mobile-image-sensor/isocell-bright-3p9/` | Official product documentation |
| S5K3P9 software HDR: three exposures per stream, `hdrraw` / `hdrfuse` | `fpestudios48/salami-camera-cphy` | SOURCE_CONFIRMED (software path) |
| Galaxy S9: S5K2L3 I²C `0x10`, AK737x `0x0c`, OIS `0x24`, ISPPRE mux 2 /16 overflow, `dvfs_cam` fix | `Zerone-Laboratories/ztOS` `camera/README.md` | SOURCE_CONFIRMED (S9, not S10+) |
| Exynos 990 `pd_csis` + `CMU_CSIS` include `ois_mcu`; TZPC SMC `0x17010204` before probe | `omnipha/.../issues/95` | SOURCE_CONFIRMED (S20/Note20, not S10+) |
| Panfrost linear DMA-BUF requires 64-byte stride alignment | libcamera patchwork, `[PATCH] libcamera: egl: Fix DRM format for GL_RG dmabuf import` | SOURCE_CONFIRMED |
| IIO–camera timestamp synchronization via cross-correlation, clock-domain mapping | RidgeRun timestamp-offset documentation; Robotics Notebooks IMU–camera sync | SOURCE_CONFIRMED (methodology) |

---

## 8. Native implementation blueprint

### 8.1 Pillar I — Provenance

- Treat `f7194c1d...` as **corroborated lineage**. Do not label any stock-only claim as EXACT_PROVENANCE.
- Cross-compare camera symbols (`fimc-is-cis-*`, `fimc-is-device-ois-mcu`, `fimc-is-actuator-ak737`) across CruelKernel, LineageOS, and `hiratazx` trees to establish which files are common and which are tree-specific.
- If exact OSRC archives are later obtained, verify by checksum and diff against the pinned tree before promoting provenance.

### 8.2 Pillar II — OIS/EIS

**OIS — blocked path**:

- Do not write OIS MCU registers until the protocol is reconstructed from local firmware/binary analysis.
- Enable `pd_csis` and the `ois_mcu` clock branch before any OIS probe; this is an Exynos 990-derived **assumption** that must be verified on S10+ hardware.
- Keep OIS disabled as the safe default.

**EIS — implementable from source-confirmed building blocks**:

1. **Timestamp layer**: Map IIO gyroscope and V4L2 frame timestamps to `CLOCK_BOOTTIME`; implement cross-correlation offset calibration.
2. **Motion layer**: Gyro integration for rotation; optional optical-flow fallback.
3. **Warp layer**: Panfrost EGL/Vulkan warp on DMA-BUF; ensure 64-byte stride alignment at capture or staging.
4. **Control layer**: crop/warp mesh driven by motion; OIS-disabled first.
5. **Integration**: libcamera software ISP for debayer/AE/AWB; PipeWire for output.

**Physical qualification required**: timestamp offset, rolling-shutter timing, warp latency, thermal behavior at preview rates.

### 8.3 Pillar III — HDR

**Native sensor HDR — do not implement** until a register sequence and CSI virtual-channel mapping are source-confirmed. The S5K3P9 “Smart WDR” claim is a product feature, not an implementation contract.

**Software/GPU fusion — implementable**:

1. **Bracketing**: capture short/medium/long exposures within the mode’s integration-time limits.
2. **Alignment**: reuse EIS gyro/flow infrastructure.
3. **Fusion**: `hdrraw`-style confidence-weighted fusion in linear/log domain; edge-preserving denoise.
4. **Tone mapping**: local tone mapping after fusion.
5. **Qualification**: measure dynamic range (stops) per sensor, per mode, and per fusion configuration.

**Performance target**: binned-resolution preview fusion first; full-resolution still fusion as a separate, lower-rate path.

---

## 9. Implementation handover

### Onyx — M22A offline preparation

| Work package | Status |
|---|---|
| Add mainline `s5k3m3` driver (4160×3120 @30, 4 lanes @1190.4 Mbps) as reference for S10+ 3M3 mode comparison | **Implementable immediately from verified evidence** |
| Add/verify `ak7375` VCM driver for 2L4 and 3M3 AF | **Implementable immediately from verified evidence** |
| Add `s5k4ha` driver reference from Tab S5e tree; do **not** transplant modes without module compatibility | **Implementable with documented assumptions** |
| Compare S5K2L4/3P9/3J1 mode tables across CruelKernel/LineageOS/`hiratazx` | **Implementable immediately** |
| OIS MCU driver skeleton: probe, reset, power sequencing; no register writes beyond reset | **Requires further local reverse engineering** |
| Kernel/module packaging: keep EIS and HDR as userspace modules; no kernel image flash for userspace-only features | **Implementable immediately** |

### Flashbang — targeted reverse engineering

| Target | Status |
|---|---|
| S10+ OIS MCU I²C address, register map, firmware format, version-check procedure | **Requires further local reverse engineering** |
| `libexynoscamera3.so` / `camera.exynos9820.so` static analysis for per-camera HDR/EIS/OIS advertisement | **Requires further local reverse engineering** |
| S5K3P9 “Smart WDR” register sequence and CSI VC mapping (if any) | **Blocked by unavailable external evidence** |
| S5K2L4/S5K4HA native HDR readout mode reconstruction from setfiles | **Requires further local reverse engineering** |
| Compare `DTK9` vs `FUL1` camera-related source differences if archives obtained | **Blocked by unavailable external evidence** |

### Solarflare — native GPU and application integration

| Work package | Status |
|---|---|
| EIS warp pipeline: Panfrost DMA-BUF import, 64-byte stride alignment, mesh warp | **Implementable with documented assumptions**; **physical qualification required** |
| Gyro–camera timestamp synchronization and offset calibration | **Implementable immediately from verified methodology**; **physical qualification required** |
| `hdrraw`-style exposure fusion on raw frames | **Implementable with documented assumptions**; **physical qualification required** |
| libcamera software ISP integration for S10+ sensors | **Implementable with documented assumptions** |
| Performance/thermal qualification for preview-rate EIS and binned HDR fusion | **Physical qualification required** |
| Full-resolution still HDR fusion at acceptable latency | **Requires further optimization and physical qualification** |

---

## 10. Physical qualification requirements

**OIS**: only after protocol reconstruction. Required: power/reset sequence verification, I²C transaction capture, MCU boot/version check, mode switch, error recovery, suspend/resume.

**EIS**: timestamp offset measurement (IIO vs V4L2), rolling-shutter readout time measurement per mode, warp latency, preview frame-rate stability, thermal behavior under continuous stabilization, gyro bias and scale calibration.

**HDR**: per-sensor dynamic range (stops) in single-exposure vs bracketed-fusion modes, exposure-ratio limits, ghosting/alignment error, fusion latency, tone-mapping review, thermal stability.

**All pillars**: no physical qualification claims from source code alone. The S5K4HA-A00 “30 FPS declared vs ~24 FPS timing” discrepancy remains a **PHYSICAL_QUALIFICATION_REQUIRED** item.

---

## 11. Final research disposition

| Pillar | Disposition |
|---|---|
| **I — Samsung OSRC provenance** | **RESOLVED_WITH_DOCUMENTED_LIMITATIONS**. Release mechanism and multiple corroborated lineage trees confirmed; exact `DTK9`/`FUL1` archives and checksums remain **BLOCKED_EXTERNAL_SOURCE**. |
| **II — OIS/EIS** | **BLOCKED_EXTERNAL_SOURCE** for OIS controller protocol; **RESOLVED_WITH_DOCUMENTED_LIMITATIONS** for native EIS architecture. EIS can proceed from source-confirmed building blocks; OIS cannot proceed beyond probe/reset without local reverse engineering. |
| **III — HDR** | **RESOLVED_WITH_DOCUMENTED_LIMITATIONS**. Native sensor HDR is **UNVERIFIED** for all five sensors; software/GPU exposure fusion is the only source-supported native HDR path. |

**Research execution**: `EXTERNAL_RESEARCH_COMPLETE_WITH_DOCUMENTED_LIMITATIONS`.

**Prior report reconciliation**: `PRIOR_REPORT_RECONCILIATION=PENDING` — the PRE24B supplement is truncated at Section 20; no reconciliation with its remaining content was possible. This did not prevent independent external research.

**No Q++ certification is manufactured. No physical functionality is declared proven.**



Below is the consolidated Markdown document.

```markdown
# CAMAGEDDON OSRC TRIDENT — External Research Findings

**Operation:** OSRC TRIDENT R2  
**Division:** CSI WoNQ Division  
**Target:** Samsung Galaxy S10+ / SM-G975F / beyond2lte / Exynos 9820 / board revision 26  
**Kernel reference:** Linux 4.14.253  
**Stock firmware references:** G975FXXS9DTK9 and G975FXXSEFUL1  
**Research date:** 2026-12-26  
**Prior report reconciliation:** `PRIOR_REPORT_RECONCILIATION=PENDING`  
**Research execution classification:** `EXTERNAL_RESEARCH_COMPLETE_WITH_DOCUMENTED_LIMITATIONS`

> This document consolidates the independent external-source research deliverable. It does not claim physical hardware qualification, exact Samsung OSRC provenance where none was established, or deployment authorization.

---

## 1. Executive Findings

### Pillar I — Samsung OSRC provenance

**Disposition:** `RESOLVED_WITH_DOCUMENTED_LIMITATIONS`

- Samsung’s OSRC release mechanism for Exynos Galaxy S10 kernels is corroborated by contemporaneous public reporting.
- Multiple independent public kernel trees claim derivation from Samsung OSRC sources and cover Exynos 9820 / `beyond2lte`.
- No exact Samsung OSRC archive, release identifier, checksum, or original download URL for `G975FXXS9DTK9` or `G975FXXSEFUL1` was located through public search.
- The strongest available provenance classification is **CORROBORATED_SOURCE**, not **EXACT_PROVENANCE**.
- No inspected source establishes camera-related differences between `DTK9` and `FUL1`.
- The pinned Nuxel source should be treated as corroborated lineage, not as an exact Samsung archive.

### Pillar II — OIS and EIS

**Disposition:**  
- OIS controller protocol: `BLOCKED_EXTERNAL_SOURCE`  
- Native EIS architecture: `RESOLVED_WITH_DOCUMENTED_LIMITATIONS`

- Public sources confirm that Samsung Exynos camera power/clock architecture includes OIS MCU dependencies on related platforms.
- Public sources do not disclose the S10+ OIS MCU part number, I²C address, register map, firmware format, version-check procedure, or gyroscope synchronization protocol.
- OIS protocol evidence from Galaxy S9 or Exynos 990 must not be transferred to the S10+ as if it were verified.
- An independent native Linux EIS design is feasible using IIO gyroscope data, V4L2 frame timestamps, clock-domain synchronization, and GPU/DMA-BUF warp.
- Panfrost/DMA-BUF alignment constraints must be accounted for.
- OIS should remain disabled by default until local reverse engineering reconstructs the controller protocol.

### Pillar III — HDR

**Disposition:** `RESOLVED_WITH_DOCUMENTED_LIMITATIONS`

- No source-confirmed native sensor staggered-HDR or DOL readout mode was located for any of the five S10+ sensors.
- Samsung’s S5K3P9 product page advertises “Smart WDR” and “Smart HDR,” but this is product-level documentation, not a register sequence or CSI virtual-channel definition.
- Consumer device feature lists mentioning HDR for S5K4HA and S5K2L4 do not prove native sensor HDR readout.
- Native GPU/software exposure bracketing and fusion is the only fully source-supported native HDR architecture.
- Tone mapping alone does not increase captured dynamic range.
- Factory DRAM tests, AEB-labelled tables, high-speed modes, and super-slow-motion paths must not be misclassified as proven native sensor HDR.

### Overall research disposition

| Area | Disposition |
|---|---|
| Pillar I — Samsung OSRC provenance | `RESOLVED_WITH_DOCUMENTED_LIMITATIONS` |
| Pillar II — OIS controller | `BLOCKED_EXTERNAL_SOURCE` |
| Pillar II — Native EIS architecture | `RESOLVED_WITH_DOCUMENTED_LIMITATIONS` |
| Pillar III — HDR | `RESOLVED_WITH_DOCUMENTED_LIMITATIONS` |
| Research execution | `EXTERNAL_RESEARCH_COMPLETE_WITH_DOCUMENTED_LIMITATIONS` |

No physical qualification was performed. No Q++ certification is manufactured. No hardware functionality is declared proven.

---

## 2. Evidence Classification Used in This Report

| Classification | Meaning |
|---|---|
| `EXACT_PROVENANCE` | Verified official archive, release identifier, and supporting source evidence |
| `CORROBORATED_SOURCE` | Matching implementation or lineage across independently attributable sources |
| `SOURCE_CONFIRMED` | Directly supported by identifiable code, documentation, or constants |
| `IMPLEMENTATION_INFERENCE` | Technically plausible but not demonstrated |
| `PHYSICAL_QUALIFICATION_REQUIRED` | Requires measurements on target hardware |
| `BLOCKED_EXTERNAL_SOURCE` | Required external evidence remains unavailable |
| `UNVERIFIED` | Insufficient evidence to support a conclusion |

---

## 3. Sources Actually Inspected

### 3.1 Samsung OSRC and release evidence

| Source | Inspected content | Classification |
|---|---|---|
| Samsung OSRC portal, `https://opensource.samsung.com/` | Open Source Announcement mechanism; no G975F-specific archive located through public search | Official source, limited content |
| XDA Developers, “Galaxy S10 kernel sources available,” 2019-03-13, `https://www.xda-developers.com/exynos-samsung-galaxy-s10-s10e-s10plus-kernel-sources/` | Confirms Samsung released Exynos S10/S10+/S10e kernel sources on OSRC | `CORROBORATED_SOURCE` |

### 3.2 Independent kernel trees

| Source | Inspected content | Classification |
|---|---|---|
| `https://github.com/CruelKernel/samsung-exynos9820` | Repository states derivation from Samsung sources; device matrix includes G975F/N | `CORROBORATED_SOURCE` |
| `https://github.com/LineageOS/android_kernel_samsung_exynos9820` | Referenced as the `beyond2lte` device kernel by LineageOS and related public references | `CORROBORATED_SOURCE` |
| `https://github.com/hiratazx/android_kernel_samsung_exynos9820` | Public import claim: `exynos9820: import G973FXXU9FUBD kernel source` | `SOURCE_CONFIRMED` for the import claim |
| SOVR Kernel public XDA thread | States Linux 4.14.357 on top of Samsung OSRC sources; G975F/beyond2lte tested | `CORROBORATED_SOURCE` / lineage claim |

### 3.3 Sensor, actuator, and Linux camera evidence

| Source | Inspected content | Classification |
|---|---|---|
| `https://github.com/omnipha/linux-samsung-s20-note20-exynos990` PR #88 | S5K3J1 probe driver with chip ID `0x30a1`, I²C `10-0010`, `hsi2c_cam1` | `SOURCE_CONFIRMED` |
| `https://github.com/pulpoff/linux-beyond0lte` | S5K2L4 with AK7375 autofocus, S5K3P9, S5K3J1 through CSIS/write-DMA and libcamera software ISP; S5K2L4 full-size modes currently off | `SOURCE_CONFIRMED` for driver existence |
| LKML `media: i2c: ak7375` patch series | Mainline `ak7375` VCM driver; AK7377 register compatibility claim | `SOURCE_CONFIRMED` |
| LKML `media: i2c: Add Samsung S5K3M3 image sensor driver` | One mode: 4160×3120 RAW10 @30 fps, 4 lanes at 1190.4 Mbps/lane, 19.2 MHz MCLK; exposure, gain, VBLANK, test pattern | `SOURCE_CONFIRMED` |
| `https://github.com/pulpoff/linux-gts4lv` | `s5k4ha.c` for Galaxy Tab S5e; 4 lanes, RAW10, 3264×2448 and 1632×1224 | `SOURCE_CONFIRMED` for a different device |
| Samsung Semiconductor S5K3P9 product page | “Smart WDR,” “HDR – Smart HDR,” 30 fps full, 60 fps at 4 MP | Official product documentation, not register-level |
| `https://github.com/Zerone-Laboratories/ztOS` Galaxy S9 camera README | S5K2L3 on I²C `0x10` / `hsi2c_0`; AK737x focus `0x0c`; OIS `0x24`; ISPPRE/CSIS clocking notes | `SOURCE_CONFIRMED` for S9, not S10+ |
| `https://github.com/fpestudios48/salami-camera-cphy` | S5K3P9 front sensor on Linux v7.3-rc5; three exposures per stream merged by `hdrraw` or `hdrfuse` | `SOURCE_CONFIRMED` for software HDR on a different platform |
| libcamera software ISP and HDR IPA documentation | Debayer, temporal denoise, WB, AE; multi-exposure merged/unmerged HDR modes | `SOURCE_CONFIRMED` as architecture reference |
| RidgeRun timestamp-offset documentation; Robotics Notebooks IMU–camera synchronization material | IIO timestamps, cross-correlation, V4L2 buffer timestamp and clock-domain requirements | `SOURCE_CONFIRMED` as methodology |

### 3.4 Sources not inspected

- Proprietary `libexynoscamera3.so` and `camera.exynos9820.so` disassembly.
- Samsung OSRC download payloads.
- Actual S10+ OIS MCU firmware.
- Stock setfile binaries.
- Exact Samsung OSRC archives for `G975FXXS9DTK9` or `G975FXXSEFUL1`.

---

## 4. Pillar I — Samsung OSRC Provenance Investigation

### 4.1 Official release availability

Samsung’s OSRC portal provides an Open Source Announcement mechanism. Public reporting confirms that Samsung released kernel sources for Exynos Galaxy S10 devices, including SM-G975F, on OSRC. However, no public search result produced a direct OSRC file listing, archive filename, checksum, or download URL for the two requested releases.

**Finding:** The existence of an OSRC release mechanism and S10+ kernel source availability is `CORROBORATED_SOURCE`. Exact archive provenance for `G975FXXS9DTK9` and `G975FXXSEFUL1` is `BLOCKED_EXTERNAL_SOURCE`.

### 4.2 Independent kernel trees and lineage

| Repository | Stated lineage | Device coverage | Classification |
|---|---|---|---|
| CruelKernel `samsung-exynos9820` | Based on Samsung sources and Android common tree | G970F/N, G973F/N, G975F/N, G977B/N, N970F–N976B/N | `CORROBORATED_SOURCE` |
| LineageOS `android_kernel_samsung_exynos9820` | Referenced as the `beyond2lte` device kernel | Exynos 9820 targets including `beyond2lte` | `CORROBORATED_SOURCE` |
| `hiratazx/android_kernel_samsung_exynos9820` | Explicit import claim for `G973FXXU9FUBD` kernel source | Exynos 9820 platform | `SOURCE_CONFIRMED` for import claim |
| SOVR Kernel public thread | States Linux 4.14.357 on top of Samsung OSRC sources | G975F/beyond2lte | `CORROBORATED_SOURCE` |

No inspected tree explicitly names `DTK9` or `FUL1` as its import base.

### 4.3 Provenance comparison matrix

| Provenance level | Definition | S10+ OSRC status |
|---|---|---|
| 1. Exact official release | Verified official archive, release identifier, checksum | Not located |
| 2. Verified official-source mirror | Mirror with checksum or release-ID match to OSRC | Not located |
| 3. Corroborated source lineage | Multiple independent trees claim OSRC derivation; at least one explicit import commit | Achieved |
| 4. Approximate firmware-generation match | Kernel tree matches Android 10/11 era but not exact release | Achieved |
| 5. Modified or unverifiable source | Custom patches; no lineage statement | Present in every tree |

### 4.4 Implementation implications

- Treat the pinned Nuxel source as `CORROBORATED_SOURCE`, not `EXACT_PROVENANCE`.
- Cross-compare camera symbols across CruelKernel, LineageOS, and `hiratazx` trees.
- Do not claim stock-only behavior from the pinned tree without checking local patch differences.
- If exact OSRC archives are later obtained, verify by checksum and diff before promoting provenance.
- Camera-related differences between `DTK9` and `FUL1` remain `BLOCKED_EXTERNAL_SOURCE`.

---

## 5. Pillar II — OIS Controller and Hardware Investigation

### 5.1 Public-source findings

Public sources establish architectural constraints but not the S10+ OIS MCU protocol.

| Question | Public-source answer | Classification |
|---|---|---|
| Exact S10+ OIS MCU part number | Not disclosed | `BLOCKED_EXTERNAL_SOURCE` |
| Rear-main and telephoto share a controller? | Board declares separate OIS subnodes; shared-controller claim not verifiable | `UNVERIFIED` |
| S10+ OIS I²C address | Not disclosed | `BLOCKED_EXTERNAL_SOURCE` |
| Power/reset sequence | Board reset GPIOs exist; related Exynos platforms show OIS MCU clock/power dependencies; S10+ sequence not source-confirmed | `IMPLEMENTATION_INFERENCE` |
| Firmware format and loading procedure | Not located for S10+ OIS MCU | `BLOCKED_EXTERNAL_SOURCE` |
| Gyroscope synchronization protocol | Not disclosed | `BLOCKED_EXTERNAL_SOURCE` |

### 5.2 Related-platform evidence that must not be transferred blindly

**Galaxy S9 / Exynos 9810 evidence:**

- S5K2L3 rear sensor on I²C `0x10`.
- AK737x focus at `0x0c`.
- OIS at `0x24`.
- ISPPRE mux/divider behavior and `dvfs_cam` fix.
- This is evidence for a related Samsung platform, not proof of S10+ register compatibility.

**Exynos 990 evidence:**

- `pd_csis` power domain and `CMU_CSIS` clock controller include an `ois_mcu` branch.
- TZPC SMC `0x17010204` is referenced before camera probe.
- This establishes that Samsung Exynos camera power domains can include OIS MCU clock/reset dependencies, but it is not S10+ evidence.

### 5.3 Safe OIS implementation position

- Do not write OIS MCU registers until the protocol is reconstructed from local firmware or binary analysis.
- Enable only source-backed reset/power sequencing after verifying board-specific behavior.
- Keep OIS disabled as the safe default.
- A native implementation may initially probe the MCU and hold it in reset, but must not perform speculative firmware loading or EEPROM writes.

---

## 6. Pillar II — Native EIS Architecture

### 6.1 Reconstruction versus independent design

Samsung’s original EIS mechanism is implemented in proprietary vendor userspace/HAL logic and is not publicly documented for the S10+. Public evidence supports an independently designed native Linux EIS, not a reconstruction of Samsung’s original EIS.

### 6.2 Source-supported building blocks

| Component | Public evidence | Classification |
|---|---|---|
| Gyroscope via IIO | IIO exposes gyroscope samples and timestamps | `SOURCE_CONFIRMED` |
| Camera frame timestamps | V4L2 buffer timestamps and SOE/EOF event semantics | `SOURCE_CONFIRMED` |
| IMU–camera offset calibration | Cross-correlation and timestamp-offset estimation methods | `SOURCE_CONFIRMED` |
| GPU warp | Panfrost imports linear DMA-BUF with 64-byte stride alignment | `SOURCE_CONFIRMED` as constraint |
| Software ISP | libcamera software ISP supports debayer, temporal denoise, WB, AE | `SOURCE_CONFIRMED` |
| S10+ camera stack precedent | `pulpoff/linux-beyond0lte` uses CSIS/write-DMA plus libcamera software ISP for S5K2L4, S5K3P9, and S5K3J1 | `SOURCE_CONFIRMED` for driver existence |

### 6.3 Practical native EIS architecture

```text
Sensor → CSIS → DMA-BUF (RAW10)
                    │
                    ├─→ libcamera software ISP
                    │        ├─ debayer
                    │        ├─ AE/AWB
                    │        └─ DMA-BUF processed frames + timestamps
                    │
IIO gyroscope ──→ timestamp synchronization layer
                    │
                    ├─→ motion estimation / gyro integration
                    │
                    └─→ EIS control: crop window, warp mesh
                              │
                              └─→ Panfrost EGL/Vulkan warp on DMA-BUF
                                        │
                                        └─→ PipeWire / preview / still
```

### 6.4 Critical constraints

- IIO gyroscope timestamps and V4L2 frame timestamps must be mapped to a common clock domain before cross-correlation.
- Panfrost linear DMA-BUF imports require 64-byte stride alignment. Raw frame strides must be chosen accordingly or staged through an aligned buffer.
- Rolling-shutter compensation requires per-row exposure timing and gyroscope samples spanning frame readout.
- Readout timing must be measured on target hardware; source timing tables alone are not physical qualification.
- OIS interaction must wait for OIS protocol reconstruction. The safe first target is EIS-only with OIS disabled.

### 6.5 Qualification requirements

- Timestamp offset measurement.
- Rolling-shutter readout time per mode.
- Warp latency.
- Preview frame-rate stability.
- Thermal behavior under continuous stabilization.
- Gyroscope bias and scale calibration.

---

## 7. Pillar III — Five-Sensor HDR Investigation

### 7.1 Per-sensor public evidence

| Sensor | Public HDR claim | Evidence level | Native sensor HDR verdict |
|---|---|---|---|
| S5K2L4 | Consumer device feature lists mention HDR | Product-level only | `UNVERIFIED` |
| S5K3P9 | Samsung product page: “Smart WDR,” “HDR – Smart HDR” | Official product documentation | `SOURCE_CONFIRMED` as product feature; not a register sequence |
| S5K3M3 | No Samsung product page located with HDR/DOL claim | Secondary only | `UNVERIFIED` |
| S5K3J1 | No Samsung product page located with HDR/DOL claim; probe driver only | Driver absence | `UNVERIFIED` |
| S5K4HA | Consumer device feature lists mention HDR | Secondary product feature | `UNVERIFIED` |

### 7.2 Three HDR architectures

| Architecture | S10+ feasibility | Evidence |
|---|---|---|
| Native sensor HDR | `UNVERIFIED` for all five sensors | No register sequence, DOL mode table, or CSI virtual-channel mapping located |
| ISP HDR | `BLOCKED_EXTERNAL_SOURCE` | Proprietary FIMC-IS ISP firmware and vendor HAL |
| Native software/GPU HDR | `SOURCE_CONFIRMED` as available architecture | libcamera HDR IPA multi-exposure; `hdrraw`/`hdrfuse` precedent; Panfrost DMA-BUF warp |

### 7.3 Native GPU exposure-fusion architecture

1. **Bracketing:** capture short, medium, and long exposures using verified V4L2 exposure and gain controls within the mode’s integration-time limits.
2. **Alignment:** reuse EIS gyroscope or optical-flow registration infrastructure.
3. **Fusion:** merge exposures in linear or log domain with confidence weights and edge-preserving denoise.
4. **Tone mapping:** apply local tone mapping after fusion.
5. **Qualification:** measure dynamic range in stops per sensor, per mode, and per fusion configuration.

### 7.4 Explicit non-findings

- Do not treat `2L4-A18` or `2L4-A19` factory DRAM test sections as native HDR modes.
- Do not treat `EX_DUALFPS_960/480` high-speed routing as HDR.
- Do not equate tone mapping alone with increased captured dynamic range.
- Do not treat Samsung “Smart WDR” marketing as a register-level implementation contract.
- Do not claim native sensor HDR for any S10+ sensor without a source-confirmed register sequence and CSI/ISP dependency analysis.

---

## 8. Verified Source-Reference Matrix

| Finding | Reference | Classification |
|---|---|---|
| Samsung released Exynos S10/S10+/S10e kernel sources on OSRC | XDA, 2019-03-13 | `CORROBORATED_SOURCE` |
| CruelKernel tree derived from Samsung sources and covers G975F | `https://github.com/CruelKernel/samsung-exynos9820` | `CORROBORATED_SOURCE` |
| LineageOS `android_kernel_samsung_exynos9820` is the `beyond2lte` device kernel reference | LineageOS public references; Droidspaces PR #381 | `CORROBORATED_SOURCE` |
| `hiratazx` tree imported `G973FXXU9FUBD` kernel source | `https://github.com/hiratazx/android_kernel_samsung_exynos9820` | `SOURCE_CONFIRMED` for import claim |
| S5K3J1 probe: chip ID `0x30a1`, I²C `10-0010`, `hsi2c_cam1` | `omnipha/linux-samsung-s20-note20-exynos990` PR #88 | `SOURCE_CONFIRMED` |
| S5K2L4 + AK7375 + S5K3P9 + S5K3J1 on S10e mainline via CSIS/write-DMA and libcamera software ISP | `https://github.com/pulpoff/linux-beyond0lte` | `SOURCE_CONFIRMED` for driver existence |
| `ak7375` VCM driver in mainline; AK7377 register compatibility claim | LKML `media: i2c: ak7375` series | `SOURCE_CONFIRMED` |
| S5K3M3 V4L2 driver: 4160×3120 RAW10 @30, 4 lanes at 1190.4 Mbps/lane, 19.2 MHz MCLK | LKML S5K3M3 driver patch | `SOURCE_CONFIRMED` |
| `s5k4ha.c` exists for Galaxy Tab S5e: 4 lanes, RAW10, 3264×2448 and 1632×1224 | `https://github.com/pulpoff/linux-gts4lv` | `SOURCE_CONFIRMED` for different device |
| S5K3P9 product page: “Smart WDR,” “HDR – Smart HDR,” 30 fps full, 60 fps at 4 MP | Samsung Semiconductor product page | Official product documentation |
| S5K3P9 software HDR: three exposures per stream, `hdrraw` / `hdrfuse` | `https://github.com/fpestudios48/salami-camera-cphy` | `SOURCE_CONFIRMED` for software path |
| Galaxy S9: S5K2L3 I²C `0x10`, AK737x `0x0c`, OIS `0x24`, ISPPRE mux/divider behavior | `https://github.com/Zerone-Laboratories/ztOS` camera README | `SOURCE_CONFIRMED` for S9, not S10+ |
| Exynos 990 `pd_csis` and `CMU_CSIS` include `ois_mcu`; TZPC SMC `0x17010204` before probe | `omnipha/linux-samsung-s20-note20-exynos990` issue/PR material | `SOURCE_CONFIRMED` for S20/Note20, not S10+ |
| Panfrost linear DMA-BUF requires 64-byte stride alignment | libcamera / Panfrost public patch discussion | `SOURCE_CONFIRMED` |
| IIO–camera timestamp synchronization via cross-correlation and clock-domain mapping | RidgeRun and Robotics Notebooks public methodology | `SOURCE_CONFIRMED` as methodology |

---

## 9. Native Implementation Blueprint

### 9.1 Provenance handling

- Label the pinned Nuxel tree as `CORROBORATED_SOURCE`.
- Cross-compare camera symbols across independent Exynos 9820 trees.
- Do not claim exact Samsung provenance without an official archive and checksum.
- Track camera-related differences between `DTK9` and `FUL1` as unresolved.

### 9.2 OIS implementation position

- Probe/reset work only after board-specific power and clock sequencing is verified.
- Do not write OIS MCU registers until the protocol is reconstructed locally.
- Do not load speculative firmware.
- Do not modify EEPROM.
- Keep OIS disabled as safe fallback.

### 9.3 EIS implementation path

1. Timestamp synchronization layer for IIO gyroscope and V4L2 frame timestamps.
2. Motion estimation and gyro integration.
3. Crop/warp mesh generation.
4. Panfrost EGL/Vulkan warp on DMA-BUF with alignment handling.
5. Integration with libcamera software ISP and PipeWire.
6. Physical qualification of timing, latency, stability, and thermal behavior.

### 9.4 HDR implementation path

1. Exposure bracketing using verified sensor controls.
2. Alignment reusing EIS motion infrastructure.
3. Confidence-weighted exposure fusion.
4. Local tone mapping after fusion.
5. Physical dynamic-range qualification.
6. Preview-rate binned fusion first; full-resolution still fusion later.

---

## 10. Implementation Handover

### 10.1 Onyx — M22A offline preparation

| Work package | Status |
|---|---|
| Add mainline S5K3M3 driver reference for mode comparison | Implementable immediately from verified evidence |
| Add/verify `ak7375` VCM driver for 2L4 and 3M3 autofocus | Implementable immediately from verified evidence |
| Use `s5k4ha` Tab S5e driver as reference only; do not transplant modes without module compatibility | Implementable with documented assumptions |
| Compare S5K2L4, S5K3P9, S5K3J1 mode tables across CruelKernel, LineageOS, and `hiratazx` trees | Implementable immediately |
| OIS MCU probe/reset skeleton without speculative register writes | Requires further local reverse engineering |
| Keep EIS and HDR as userspace modules; avoid kernel image flash for userspace-only features | Implementable immediately |

### 10.2 Flashbang — targeted reverse engineering

| Target | Status |
|---|---|
| S10+ OIS MCU I²C address, register map, firmware format, and version-check procedure | Requires further local reverse engineering |
| Static analysis of `libexynoscamera3.so` and `camera.exynos9820.so` for per-camera HDR/EIS/OIS advertisement | Requires further local reverse engineering |
| S5K3P9 “Smart WDR” register sequence and CSI virtual-channel mapping, if any | Blocked by unavailable external evidence |
| S5K2L4 and S5K4HA native HDR readout mode reconstruction from setfiles | Requires further local reverse engineering |
| `DTK9` versus `FUL1` camera-related source differences | Blocked by unavailable external evidence |

### 10.3 Solarflare — native GPU and application integration

| Work package | Status |
|---|---|
| Panfrost DMA-BUF warp pipeline with 64-byte stride handling | Implementable with documented assumptions; physical qualification required |
| Gyro–camera timestamp synchronization and offset calibration | Implementable immediately from verified methodology; physical qualification required |
| `hdrraw`-style exposure fusion on raw frames | Implementable with documented assumptions; physical qualification required |
| libcamera software ISP integration for S10+ sensors | Implementable with documented assumptions |
| Preview-rate EIS and binned HDR thermal/performance qualification | Physical qualification required |
| Full-resolution still HDR fusion at acceptable latency | Requires optimization and physical qualification |

---

## 11. Remaining External Dependencies

- Exact Samsung OSRC archives for `G975FXXS9DTK9` and `G975FXXSEFUL1`.
- Official checksums and release identifiers.
- Camera-related source differences between `DTK9` and `FUL1`.
- S10+ OIS MCU part number, I²C address, register map, firmware format, and version-check procedure.
- S10+ OIS gyroscope synchronization protocol.
- Static analysis of proprietary vendor camera HAL libraries.
- Native sensor HDR register sequences and CSI/ISP dependencies, if they exist.
- Physical measurements of readout timing, OIS behavior, EIS latency, and HDR dynamic range.

---

## 12. Physical Qualification Requirements

### OIS

- Power/reset sequence verification.
- I²C transaction capture.
- MCU boot and version-check procedure.
- Mode selection and lens positioning.
- Error recovery and suspend/resume behavior.

### EIS

- IIO versus V4L2 timestamp offset measurement.
- Rolling-shutter readout time per mode.
- Warp latency.
- Preview frame-rate stability.
- Thermal behavior under continuous stabilization.
- Gyroscope bias and scale calibration.

### HDR

- Per-sensor dynamic range in single-exposure and bracketed-fusion modes.
- Exposure-ratio limits.
- Ghosting and alignment error.
- Fusion latency.
- Tone-mapping review.
- Thermal stability.

### General

- No physical qualification claims from source code alone.
- The S5K4HA-A00 declared 30 FPS versus approximately 24 FPS timing discrepancy remains `PHYSICAL_QUALIFICATION_REQUIRED`.
- S5K4HA setB 1632×1224 @60 FPS remains restricted pending exact module compatibility evidence.

---

## 13. Final Research Disposition

| Item | Disposition |
|---|---|
| Pillar I — Samsung OSRC provenance | `RESOLVED_WITH_DOCUMENTED_LIMITATIONS` |
| Pillar II — OIS controller protocol | `BLOCKED_EXTERNAL_SOURCE` |
| Pillar II — Native EIS architecture | `RESOLVED_WITH_DOCUMENTED_LIMITATIONS` |
| Pillar III — HDR | `RESOLVED_WITH_DOCUMENTED_LIMITATIONS` |
| Research execution | `EXTERNAL_RESEARCH_COMPLETE_WITH_DOCUMENTED_LIMITATIONS` |
| Prior report reconciliation | `PRIOR_REPORT_RECONCILIATION=PENDING` |

**Final statement:** The available public evidence supports a native Linux EIS architecture and a native GPU/software exposure-fusion HDR architecture. It does not support exact Samsung OSRC provenance, S10+ OIS MCU protocol reconstruction, or native sensor HDR implementation without further local reverse engineering and physical qualification.

**No hardware was accessed. No reboots, flashes, firmware loads, EEPROM writes, or implementation changes were performed.**
```




# `camageddon-osrc-trident-findings.md`

**OPERATION OSRC TRIDENT (R2) — CSI WoNQ Division Final External Source Investigation**

**Target:** Samsung Galaxy S10+ (`SM-G975F`, `beyond2lte`, Exynos 9820, rev26, Linux 4.14.253)

**Baseline Status:** `PRIOR_REPORT_RECONCILIATION=PENDING` (reconciled against attached `camageddon-modes.md` baseline and public external sources)

---

## 1. Executive findings

The external public-source investigation for **Nuxel** on `SM-G975F` (`beyond2lte`) confirms that while the baseline investigation (`camageddon-modes.md`, Parts I–V) provides a high-resolution static inventory of all five camera sensors (`S5K2L4`, `S5K3P9`, `S5K3M3`, `S5K3J1`, `S5K4HA`), public external sources **do not** yield exact Samsung Open Source Release Center (OSRC) archives for `G975FXXS9DTK9` or `G975FXXSEFUL1`. Public Samsung OSRC listings for `SM-G975F` surface later Android 12/EUR releases (such as `G975FXXSGHWC2`), leaving exact provenance for DTK9 and FUL1 as `BLOCKED_EXTERNAL_SOURCE`.

Across the three target pillars:

* **Pillar I (OSRC Provenance):** `BLOCKED_EXTERNAL_SOURCE` for exact DTK9/FUL1 archives; corroborated only by community Exynos 9820 lineage (e.g., `LineageOS/android_kernel_samsung_exynos9820`) and the pinned Nuxel baseline (`f7194c1d15eded1c2a1a4dc63825b26103435cc0`).


* **Pillar II (OIS & EIS):** `RESOLVED_WITH_DOCUMENTED_LIMITATIONS` for architecture/EIS design, **unresolved/blocked** for verified OIS MCU protocol/firmware. Rear main (`S5K2L4`) and telephoto (`S5K3M3`) declare an OIS MCU route (`product_name=0x01`, I²C `0x51`, shared reset) while `OIS_NAME_NOTHING` (`0x64`) applies to direct OIS subnodes; upstream Linux V4L2 provides `ak7375` VCM reference support, not Samsung's MCU stabilization protocol. Native Linux EIS is architecturally viable via Linux IIO gyro timestamps + DMA-BUF/EGL + Mesa/Panfrost GPU warping without Android userspace.


* **Pillar III (HDR):** `RESOLVED_WITH_DOCUMENTED_LIMITATIONS` for native GPU exposure fusion; `UNRESOLVED` for verified per-sensor native staggered/DOL HDR on all five sensors. No active native HDR/staggered register path is confirmed in public evidence; `2L4-A18/A19` remain factory/DRAM test sections, not proven HDR modes.



---

## 2. Sources actually inspected

* **Attached baseline:** `camageddon-modes.md` (Parts I–V, Sections 1–57, 123 inventoried mode IDs across setA/setB).


* **Samsung OSRC search results (snippet-level only):** `[https://opensource.samsung.com/uploadSearch?searchValue=SM-G975](https://opensource.samsung.com/uploadSearch?searchValue=SM-G975)` and `SM-G97` (returned `G975FXXSGHWC2` / Android 12 EUR listings; exact DTK9/FUL1 archives not returned).
* **Firmware release metadata (snippet-level):** Samsung mobile doc entry for `G975FXXSEFUL1` (Android 11, security patch `2021-12-01`, release date `2021-12-06`).
* **Community Exynos 9820 lineage:** `[https://github.com/LineageOS/android_kernel_samsung_exynos9820](https://github.com/LineageOS/android_kernel_samsung_exynos9820)` and `[https://review.lineageos.org/q/project:LineageOS/android_kernel_samsung_exynos9820+branch:lineage-23.2](https://review.lineageos.org/q/project:LineageOS/android_kernel_samsung_exynos9820+branch:lineage-23.2)`.
* **Upstream Linux V4L2 actuator reference:** `[https://github.com/torvalds/linux/blob/master/drivers/media/i2c/ak7375.c](https://github.com/torvalds/linux/blob/master/drivers/media/i2c/ak7375.c)` and `[https://codebrowser.dev/linux/linux/drivers/media/i2c/ak7375.c.html](https://codebrowser.dev/linux/linux/drivers/media/i2c/ak7375.c.html)`.
* **Related Exynos DTS reference:** `[https://github.com/freeza-inc/bm-galaxy-sm9ne-plus-exynos/blob/master/arch/arm64/boot/dts/exynos/exynos9810-star2lte_common.dtsi](https://github.com/freeza-inc/bm-galaxy-sm9ne-plus-exynos/blob/master/arch/arm64/boot/dts/exynos/exynos9810-star2lte_common.dtsi)` (`samsung,exynos5-fimc-is-cis-3m3`).
* **Mesa / Panfrost references:** `[https://docs.mesa3d.org/relnotes/20.3.0.html](https://docs.mesa3d.org/relnotes/20.3.0.html)` and DMA-BUF residency notes.

*Note on inaccessible/uninspected targets:* Direct full-archive downloads from `opensource.samsung.com`, `git.kernel.org` Exynos vendor branches, and `lore.kernel.org/linux-media` staggered-HDR threads were not retrieved in full; only indexed snippets above are cited.

---

## 3. Samsung OSRC provenance investigation

### Provenance comparison matrix

| Tier | Candidate / Source | Status / Evidence | Notes |
| --- | --- | --- | --- |
| 1. Exact official release | Samsung OSRC archive for `G975FXXS9DTK9` / `G975FXXSEFUL1` | `BLOCKED_EXTERNAL_SOURCE` | Not found in public OSRC search results or baseline packs.

 |
| 2. Verified official-source mirror | None confirmed for DTK9/FUL1 | `UNVERIFIED` | Mirror claims from filename/version alone are rejected. |
| 3. Corroborated source lineage | Nuxel baseline (`f7194c1d15eded1c2a1a4dc63825b26103435cc0`) + `LineageOS/android_kernel_samsung_exynos9820` | `CORROBORATED_SOURCE` | Confirms Exynos 9820 kernel lineage and ongoing maintenance, not byte-identical DTK9/FUL1 OSRC.

 |
| 4. Approximate firmware-generation match | OSRC `SM-G975F_EUR_12_Opensource.zip` (`G975FXXSGHWC2`) | `SOURCE_CONFIRMED` | Same model (`SM-G975F`), later Android 12 generation. |
| 5. Modified or unverifiable source | Third-party Android 12 / patched trees cited in baseline §45 | `UNVERIFIED` | Unsuitable as pristine DTK9/FUL1 provenance.

 |

### Key technical findings (Pillar I)

* **Exact release identifiers:** `G975FXXSEFUL1` is corroborated as an Android 11 release (`2021-12-06`, security patch `2021-12-01`); `G975FXXS9DTK9` is baseline-documented (Android 10, 2020) without external OSRC archive confirmation.


* **Symbol & setfile lineage:** Baseline §§55–56 establish four loaded global sequences matching `S10S5K1` containers (`2L4` after `Reset_TnP+Global`, `3P9`, `3M3`, `3J1`), 8 exact mode-table matches, 55 loaded-container rows without exact matches, and 7 `4HA` entries lacking a native `.s5k` container; `4HA` has no `.s5k` file in the inspected M22 output.


* **DTK9 vs. FUL1 camera delta:** Public sources do not confirm a camera-specific register delta between DTK9 and FUL1; baseline §19 notes identical `media_profiles_V1_0.xml` SHA-256 across both vendor images while `mfc_fw.bin` differs (outside R4 camera scope).



---

## 4. OIS controller and hardware investigation

### Controller identification and confidence

* **Identified routing:** In the rev26 baseline, direct OIS subnodes map to `OIS_NAME_NOTHING` (`0x64`), while rear main (`S5K2L4`, I²C ch1) and telephoto (`S5K3M3`, I²C ch3) declare an OIS MCU (`product_name=0x01`, address `0x51`) with shared reset (`gpio_ois_reset`).


* **Confidence:** `LOW-TO-MODERATE` for MCU presence (`SOURCE_CONFIRMED` in baseline DTS); `UNVERIFIED` for exact MCU silicon part number, firmware format, gyro I2C/SPI framing, and closed-loop command set.
* **Upstream V4L2 contrast:** Upstream Linux provides `drivers/media/i2c/ak7375.c` (VCM lens positioning via `V4L2_CID_FOCUS_ABSOLUTE`), corroborating AK737X-family I2C voice-coil mechanics rather than multi-axis OIS MCU stabilization.

### Per-sensor OIS / EIS capability matrix

| Sensor | Role | OIS Hardware / Route | EIS Path | Evidence Class |
| --- | --- | --- | --- | --- |
| `S5K2L4` | Rear main | OIS MCU `0x51` (ch1) + shared reset (unverified fw) | Native IIO + GPU warp | `SOURCE_CONFIRMED` (route) / `UNVERIFIED` (loop)

 |
| `S5K3P9` | Rear ultrawide | None (`NOTHING` / fixed focus) | Native IIO + GPU warp | `SOURCE_CONFIRMED`

 |
| `S5K3M3` | Rear telephoto | OIS MCU `0x51` (ch3) + shared reset (unverified fw) | Native IIO + GPU warp | `SOURCE_CONFIRMED` (route) / `UNVERIFIED` (loop)

 |
| `S5K3J1` | Front main | None (`NOTHING`) | Native IIO + GPU warp | `SOURCE_CONFIRMED`

 |
| `S5K4HA` | Front auxiliary | None (`NOTHING`) | Native IIO + GPU warp | `SOURCE_CONFIRMED`

 |

### Firmware, calibration, fallback, and safety rules

* **Calibration dependencies:** Rear `rear_eeprom@50` (ROM 0), `rear2_eeprom@51` (ROM 2), and `front_eeprom@51` (ROM 1) layouts are baseline-declared; **no EEPROM writes** or speculative MCU firmware uploads are permitted.


* **Fallback & rollback:** Default to OIS-disabled / manual-focus-only (`V4L2_CID_FOCUS_ABSOLUTE` on AK737X-routed sensors) with EIS-only software/GPU stabilization if MCU handshake or reset verification fails.



---

## 5. Native EIS architecture

Because no native Samsung EIS callback exists in the inspected CIS path, Nuxel should use an **independent native Linux EIS pipeline** (zero Android userspace):

1. **Sensor ingestion:** Poll/stream gyroscope & accelerometer samples via Linux **IIO** (`MONOTONIC` / hardware-correlated timestamps) matched against V4L2 `v4l2_buffer.timestamp` frame capture times.
2. **Calibration & motion model:** Apply per-sensor intrinsics, radial/tangential distortion, rolling-shutter readout row timing (from `frame_lines` / `line_clocks` in baseline §§3–7), and optional OIS-residual damping.


3. **Zero-copy GPU warping:** Import V4L2/ISP `DMA-BUF` frames into **EGL** (`EGL_EXT_image_dma_buf_import`) and warp via **Mesa / Panfrost** fragment/compute shaders with explicit `EGL_ANDROID_native_fence_sync` / `DMA_BUF` fences.
4. **PipeWire & thermal guardrails:** Publish stabilized frames to PipeWire; enforce dynamic crop margin caps (e.g., 10–15% overscan) and thermal throttling fallbacks to preserve preview cadence.

---

## 6. Five-sensor HDR investigation

### Five-sensor HDR capability matrix

| Sensor | Native Sensor HDR / Staggered / DOL | CSI VC / ISP Path | Native GPU Exposure Fusion | Classification |
| --- | --- | --- | --- | --- |
| `S5K2L4` | No verified active staggered/DOL path; `2L4-A18/A19` are DRAM/factory sections | VC0 RAW10 baseline; `PD_MOD3` mode-dependent | Viable (multi-frame bracket/fuse) | `UNVERIFIED` (native) / `IMPLEMENTATION_INFERENCE` (GPU)

 |
| `S5K3P9` | No verified native staggered HDR | VC0 RAW10, `PD_NONE` | Viable | `UNVERIFIED` (native) / `IMPLEMENTATION_INFERENCE` (GPU)

 |
| `S5K3M3` | No verified native staggered HDR | VC0 RAW10, `PD_NONE` | Viable | `UNVERIFIED` (native) / `IMPLEMENTATION_INFERENCE` (GPU)

 |
| `S5K3J1` | No verified native staggered HDR | VC0 RAW10, `PD_MOD3` (nonPD on A12/A14) | Viable | `UNVERIFIED` (native) / `IMPLEMENTATION_INFERENCE` (GPU)

 |
| `S5K4HA` | No verified native staggered HDR | 2-lane VC0 RAW10, `PD_NONE` | Viable (cropped setA candidates) | `UNVERIFIED` (native) / `IMPLEMENTATION_INFERENCE` (GPU)

 |

### Architecture comparison

* **Native sensor HDR:** Blocked/unverified; public datasheet/register specs for staggered/DOL modes on these exact revisions are absent, and DRAM/AEB factory entries (`2L4-A18/A19`) do not prove continuous HDR.


* **ISP HDR:** Unverified in native Linux without proprietary Samsung HAL/ISP blobs.
* **Native GPU/software HDR (recommended Nuxel path):** Capture exposure-bracketed frames (exposure/gain/VBLANK via `s5k-cis.c` controls), align in GPU/DMA-BUF space, fuse linear radiance, and apply local tone mapping. Tone mapping alone does not increase captured dynamic range.



---

## 7. Verified register, function and source-reference matrices

| Reference / Symbol | Source / Baseline | Evidence Class | Implication |
| --- | --- | --- | --- |
| `G975FXXSEFUL1` (Android 11, `2021-12-01`) | `doc.samsungmobile.com` | `SOURCE_CONFIRMED` | Release metadata corroborated; source archive still missing. |
| `G975FXXSGHWC2` (`SM-G975F_EUR_12_Opensource.zip`) | `opensource.samsung.com` | `SOURCE_CONFIRMED` | Generation mismatch; not exact DTK9/FUL1 provenance. |
| `LineageOS/android_kernel_samsung_exynos9820` | GitHub / Gerrit | `CORROBORATED_SOURCE` | Active Exynos 9820 kernel lineage for cross-checking patches. |
| `ak7375.c` (`V4L2_CID_FOCUS_ABSOLUTE`) | `torvalds/linux` / `codebrowser.dev` | `CORROBORATED_SOURCE` | Confirms standard V4L2 VCM pattern; not Samsung OIS MCU. |
| `s5k-cis.c` (`VBLANK`, `EXPOSURE`, `ANALOGUE_GAIN`) | `camageddon-modes.md` §52

 | `SOURCE_CONFIRMED` | Supports exposure bracketing for GPU HDR; no native HDR/EIS. |
| `S10S5K1` 4 globals + 8 exact mode tables | `camageddon-modes.md` §55

 | `SOURCE_CONFIRMED` | Static container parity only; 55 gaps + 7 `4HA` missing `.s5k`. |

---

## 8. Native implementation blueprint

1. **Preserve working baseline:** Keep `2L4` (`2016×1512@30`, `4032×2268@60`) and `3P9` (`2304×1728@60`) paths intact.


2. **Rebuild against live vermagic:** Reconcile `4.14.253-gf7194c1d15ed-dirty` vs. handset `4.14.253-g73727632c863-dirty` before any module load.


3. **Container & `4HA` packaging:** Generate/validate `s5k4ha.s5k` only from verified source tables; keep `4HA-B05` (`1632×1224@60`) disabled pending read-only EEPROM check.


4. **Userspace stack:** V4L2 subdev exposure/gain/focus controls → DMA-BUF/EGL import → Mesa/Panfrost EIS warp & bracketed HDR fusion → PipeWire sink.



---

## 9. Remaining external dependencies

* Exact Samsung OSRC archives for `G975FXXS9DTK9` and `G975FXXSEFUL1` (`BLOCKED_EXTERNAL_SOURCE`).


* Verified OIS MCU protocol/firmware documentation for `0x51` on `2L4`/`3M3`.


* Per-sensor native staggered/DOL HDR register documentation (`UNVERIFIED`).


* Exact running-kernel ABI/vermagic and `CMA` build binding (`PHYSICAL_QUALIFICATION_REQUIRED`).



---

## 10. Physical qualification requirements

* Read-only EEPROM dump, SHA-256 hashing, and checksum/ID validation (zero writes).


* Measured frame cadence, CSI CRC/error counts, and `4HA-A00` cadence check (`24.00` FPS vs. nominal `30`).


* End-to-end DMA-BUF copy counts, fence latency, thermal ceiling, and suspend/resume recovery.
* Bracketed GPU HDR dynamic-range targets (e.g., OECF/step-chart EV gain vs. single-frame baseline) and EIS residual jitter.

---

## 11. Final research disposition

* **Pillar I (OSRC Provenance):** `BLOCKED_EXTERNAL_SOURCE`
* **Pillar II (OIS & EIS):** `RESOLVED_WITH_DOCUMENTED_LIMITATIONS` (EIS architecture & control boundaries resolved; OIS MCU protocol unresolved)
* **Pillar III (HDR):** `RESOLVED_WITH_DOCUMENTED_LIMITATIONS` (GPU exposure-fusion path defined; native sensor HDR unresolved)
* **Research Execution:** `EXTERNAL_RESEARCH_COMPLETE_WITH_DOCUMENTED_LIMITATIONS`
* **Baseline Reconciliation:** `PRIOR_REPORT_RECONCILIATION=PENDING`

---

## Implementation handover

### Onyx — M22A offline preparation

* **Implementable immediately from verified evidence:** Reconcile `3J1-A12/A14` (nonPD) vs. `A00/A08` (PD) mode definitions; prepare `s5k-cis.c` / manifest packaging rules.


* **Implementable with documented assumptions:** `4HA` setA containerization (`A00–A06`) using `fimc-is-cis-4ha-setA.h` timings.


* **Requires further local reverse engineering:** Full ordered expansion of the remaining 55 loaded-container mode gaps.


* **Requires physical hardware qualification:** Vermagic/CRC-matched module build and CMA reservation checks.


* **Blocked by unavailable external evidence:** Pristine DTK9/FUL1 OSRC archives.



### Flashbang — targeted reverse engineering

* **Requires further local reverse engineering:** Bounded AArch64 relocation/xref decoding of `libexynoscamera3.so` metadata constructors and OIS MCU (`0x51`) command/reset behavior.


* **Blocked by unavailable external evidence:** Official Samsung OIS MCU datasheets and DTK9/FUL1 OSRC diffs.



### Solarflare — native GPU and application integration

* **Implementable immediately from verified evidence:** PipeWire + EGL/DMA-BUF + Panfrost shader scaffolding and manual V4L2 exposure/gain bracketing controller.


* **Implementable with documented assumptions:** Rolling-shutter-aware IIO gyro EIS warp using baseline line-clock timings.


* **Requires physical hardware qualification:** Measured cadence, DMA-BUF zero-copy verification, thermal stability, and HDR EV-range qualification.


* **Blocked by unavailable external evidence:** Hardware-synchronized OIS-MCU telemetry.





# `camageddon-osrc-trident-findings.md`

**OPERATION OSRC TRIDENT (R2) — CSI WoNQ Division Final External Source Investigation**  
**Target:** Samsung Galaxy S10+ (`SM-G975F`, `beyond2lte`, Exynos 9820, rev26, Linux 4.14.253)  
**Baseline Status:** `PRIOR_REPORT_RECONCILIATION=PENDING` (reconciled against attached `camageddon-modes.md` baseline and public external sources)

---

## 1. Executive findings

The external public-source investigation for **Nuxel** on `SM-G975F` (`beyond2lte`) confirms that while the baseline investigation (`camageddon-modes.md`, Parts I–V) provides a high-resolution static inventory of all five camera sensors (`S5K2L4`, `S5K3P9`, `S5K3M3`, `S5K3J1`, `S5K4HA`), public external sources **do not** yield exact Samsung Open Source Release Center (OSRC) archives for `G975FXXS9DTK9` or `G975FXXSEFUL1`[cite: 1]. Public Samsung OSRC listings for `SM-G975F` surface later Android 12/EUR releases (such as `G975FXXSGHWC2`), leaving exact provenance for DTK9 and FUL1 as `BLOCKED_EXTERNAL_SOURCE`[cite: 1].

Across the three target pillars:
- **Pillar I (OSRC Provenance):** `BLOCKED_EXTERNAL_SOURCE` for exact DTK9/FUL1 archives; corroborated only by community Exynos 9820 lineage (e.g., `LineageOS/android_kernel_samsung_exynos9820`) and the pinned Nuxel baseline (`f7194c1d15eded1c2a1a4dc63825b26103435cc0`)[cite: 1].
- **Pillar II (OIS & EIS):** `RESOLVED_WITH_DOCUMENTED_LIMITATIONS` for architecture/EIS design, **unresolved/blocked** for verified OIS MCU protocol/firmware. Rear main (`S5K2L4`) and telephoto (`S5K3M3`) declare an OIS MCU route (`product_name=0x01`, I²C `0x51`, shared reset) while `OIS_NAME_NOTHING` (`0x64`) applies to direct OIS subnodes; upstream Linux V4L2 provides `ak7375` VCM reference support, not Samsung's MCU stabilization protocol[cite: 1]. Native Linux EIS is architecturally viable via Linux IIO gyro timestamps + DMA-BUF/EGL + Mesa/Panfrost GPU warping without Android userspace[cite: 1].
- **Pillar III (HDR):** `RESOLVED_WITH_DOCUMENTED_LIMITATIONS` for native GPU exposure fusion; `UNRESOLVED` for verified per-sensor native staggered/DOL HDR on all five sensors. No active native HDR/staggered register path is confirmed in public evidence; `2L4-A18/A19` remain factory/DRAM test sections, not proven HDR modes[cite: 1].

---

## 2. Sources actually inspected

- **Attached baseline:** `camageddon-modes.md` (Parts I–V, Sections 1–57, 123 inventoried mode IDs across setA/setB)[cite: 1].
- **Samsung OSRC search results (snippet-level only):** `https://opensource.samsung.com/uploadSearch?searchValue=SM-G975` and `SM-G97` (returned `G975FXXSGHWC2` / Android 12 EUR listings; exact DTK9/FUL1 archives not returned).
- **Firmware release metadata (snippet-level):** Samsung mobile doc entry for `G975FXXSEFUL1` (Android 11, security patch `2021-12-01`, release date `2021-12-06`).
- **Community Exynos 9820 lineage:** `https://github.com/LineageOS/android_kernel_samsung_exynos9820` and `https://review.lineageos.org/q/project:LineageOS/android_kernel_samsung_exynos9820+branch:lineage-23.2`.
- **Upstream Linux V4L2 actuator reference:** `https://github.com/torvalds/linux/blob/master/drivers/media/i2c/ak7375.c` and `https://codebrowser.dev/linux/linux/drivers/media/i2c/ak7375.c.html`.
- **Related Exynos DTS reference:** `https://github.com/freeza-inc/bm-galaxy-sm9ne-plus-exynos/blob/master/arch/arm64/boot/dts/exynos/exynos9810-star2lte_common.dtsi` (`samsung,exynos5-fimc-is-cis-3m3`).
- **Mesa / Panfrost references:** `https://docs.mesa3d.org/relnotes/20.3.0.html` and DMA-BUF residency notes.

*Note on inaccessible/uninspected targets:* Direct full-archive downloads from `opensource.samsung.com`, `git.kernel.org` Exynos vendor branches, and `lore.kernel.org/linux-media` staggered-HDR threads were not retrieved in full; only indexed snippets above are cited.

---

## 3. Samsung OSRC provenance investigation

### Provenance comparison matrix

| Tier | Candidate / Source | Status / Evidence | Notes |
|---|---|---|---|
| 1. Exact official release | Samsung OSRC archive for `G975FXXS9DTK9` / `G975FXXSEFUL1` | `BLOCKED_EXTERNAL_SOURCE` | Not found in public OSRC search results or baseline packs[cite: 1]. |
| 2. Verified official-source mirror | None confirmed for DTK9/FUL1 | `UNVERIFIED` | Mirror claims from filename/version alone are rejected. |
| 3. Corroborated source lineage | Nuxel baseline (`f7194c1d15eded1c2a1a4dc63825b26103435cc0`) + `LineageOS/android_kernel_samsung_exynos9820` | `CORROBORATED_SOURCE` | Confirms Exynos 9820 kernel lineage and ongoing maintenance, not byte-identical DTK9/FUL1 OSRC[cite: 1]. |
| 4. Approximate firmware-generation match | OSRC `SM-G975F_EUR_12_Opensource.zip` (`G975FXXSGHWC2`) | `SOURCE_CONFIRMED` | Same model (`SM-G975F`), later Android 12 generation. |
| 5. Modified or unverifiable source | Third-party Android 12 / patched trees cited in baseline §45 | `UNVERIFIED` | Unsuitable as pristine DTK9/FUL1 provenance[cite: 1]. |

### Key technical findings (Pillar I)

- **Exact release identifiers:** `G975FXXSEFUL1` is corroborated as an Android 11 release (`2021-12-06`, security patch `2021-12-01`); `G975FXXS9DTK9` is baseline-documented (Android 10, 2020) without external OSRC archive confirmation[cite: 1].
- **Symbol & setfile lineage:** Baseline §§55–56 establish four loaded global sequences matching `S10S5K1` containers (`2L4` after `Reset_TnP+Global`, `3P9`, `3M3`, `3J1`), 8 exact mode-table matches, 55 loaded-container rows without exact matches, and 7 `4HA` entries lacking a native `.s5k` container; `4HA` has no `.s5k` file in the inspected M22 output[cite: 1].
- **DTK9 vs. FUL1 camera delta:** Public sources do not confirm a camera-specific register delta between DTK9 and FUL1; baseline §19 notes identical `media_profiles_V1_0.xml` SHA-256 across both vendor images while `mfc_fw.bin` differs (outside R4 camera scope)[cite: 1].

---

## 4. OIS controller and hardware investigation

### Controller identification and confidence

- **Identified routing:** In the rev26 baseline, direct OIS subnodes map to `OIS_NAME_NOTHING` (`0x64`), while rear main (`S5K2L4`, I²C ch1) and telephoto (`S5K3M3`, I²C ch3) declare an OIS MCU (`product_name=0x01`, address `0x51`) with shared reset (`gpio_ois_reset`)[cite: 1].
- **Confidence:** `LOW-TO-MODERATE` for MCU presence (`SOURCE_CONFIRMED` in baseline DTS); `UNVERIFIED` for exact MCU silicon part number, firmware format, gyro I2C/SPI framing, and closed-loop command set.
- **Upstream V4L2 contrast:** Upstream Linux provides `drivers/media/i2c/ak7375.c` (VCM lens positioning via `V4L2_CID_FOCUS_ABSOLUTE`), corroborating AK737X-family I2C voice-coil mechanics rather than multi-axis OIS MCU stabilization.

### Per-sensor OIS / EIS capability matrix

| Sensor | Role | OIS Hardware / Route | EIS Path | Evidence Class |
|---|---|---|---|---|
| `S5K2L4` | Rear main | OIS MCU `0x51` (ch1) + shared reset (unverified fw) | Native IIO + GPU warp | `SOURCE_CONFIRMED` (route) / `UNVERIFIED` (loop)[cite: 1] |
| `S5K3P9` | Rear ultrawide | None (`NOTHING` / fixed focus) | Native IIO + GPU warp | `SOURCE_CONFIRMED`[cite: 1] |
| `S5K3M3` | Rear telephoto | OIS MCU `0x51` (ch3) + shared reset (unverified fw) | Native IIO + GPU warp | `SOURCE_CONFIRMED` (route) / `UNVERIFIED` (loop)[cite: 1] |
| `S5K3J1` | Front main | None (`NOTHING`) | Native IIO + GPU warp | `SOURCE_CONFIRMED`[cite: 1] |
| `S5K4HA` | Front auxiliary | None (`NOTHING`) | Native IIO + GPU warp | `SOURCE_CONFIRMED`[cite: 1] |

### Firmware, calibration, fallback, and safety rules

- **Calibration dependencies:** Rear `rear_eeprom@50` (ROM 0), `rear2_eeprom@51` (ROM 2), and `front_eeprom@51` (ROM 1) layouts are baseline-declared; **no EEPROM writes** or speculative MCU firmware uploads are permitted[cite: 1].
- **Fallback & rollback:** Default to OIS-disabled / manual-focus-only (`V4L2_CID_FOCUS_ABSOLUTE` on AK737X-routed sensors) with EIS-only software/GPU stabilization if MCU handshake or reset verification fails[cite: 1].

---

## 5. Native EIS architecture

Because no native Samsung EIS callback exists in the inspected CIS path[cite: 1], Nuxel should use an **independent native Linux EIS pipeline** (zero Android userspace):

1. **Sensor ingestion:** Poll/stream gyroscope & accelerometer samples via Linux **IIO** (`MONOTONIC` / hardware-correlated timestamps) matched against V4L2 `v4l2_buffer.timestamp` frame capture times.
2. **Calibration & motion model:** Apply per-sensor intrinsics, radial/tangential distortion, rolling-shutter readout row timing (from `frame_lines` / `line_clocks` in baseline §§3–7)[cite: 1], and optional OIS-residual damping.
3. **Zero-copy GPU warping:** Import V4L2/ISP `DMA-BUF` frames into **EGL** (`EGL_EXT_image_dma_buf_import`) and warp via **Mesa / Panfrost** fragment/compute shaders with explicit `EGL_ANDROID_native_fence_sync` / `DMA_BUF` fences.
4. **PipeWire & thermal guardrails:** Publish stabilized frames to PipeWire; enforce dynamic crop margin caps (e.g., 10–15% overscan) and thermal throttling fallbacks to preserve preview cadence.

---

## 6. Five-sensor HDR investigation

### Five-sensor HDR capability matrix

| Sensor | Native Sensor HDR / Staggered / DOL | CSI VC / ISP Path | Native GPU Exposure Fusion | Classification |
|---|---|---|---|---|
| `S5K2L4` | No verified active staggered/DOL path; `2L4-A18/A19` are DRAM/factory sections | VC0 RAW10 baseline; `PD_MOD3` mode-dependent | Viable (multi-frame bracket/fuse) | `UNVERIFIED` (native) / `IMPLEMENTATION_INFERENCE` (GPU)[cite: 1] |
| `S5K3P9` | No verified native staggered HDR | VC0 RAW10, `PD_NONE` | Viable | `UNVERIFIED` (native) / `IMPLEMENTATION_INFERENCE` (GPU)[cite: 1] |
| `S5K3M3` | No verified native staggered HDR | VC0 RAW10, `PD_NONE` | Viable | `UNVERIFIED` (native) / `IMPLEMENTATION_INFERENCE` (GPU)[cite: 1] |
| `S5K3J1` | No verified native staggered HDR | VC0 RAW10, `PD_MOD3` (nonPD on A12/A14) | Viable | `UNVERIFIED` (native) / `IMPLEMENTATION_INFERENCE` (GPU)[cite: 1] |
| `S5K4HA` | No verified native staggered HDR | 2-lane VC0 RAW10, `PD_NONE` | Viable (cropped setA candidates) | `UNVERIFIED` (native) / `IMPLEMENTATION_INFERENCE` (GPU)[cite: 1] |

### Architecture comparison

- **Native sensor HDR:** Blocked/unverified; public datasheet/register specs for staggered/DOL modes on these exact revisions are absent, and DRAM/AEB factory entries (`2L4-A18/A19`) do not prove continuous HDR[cite: 1].
- **ISP HDR:** Unverified in native Linux without proprietary Samsung HAL/ISP blobs.
- **Native GPU/software HDR (recommended Nuxel path):** Capture exposure-bracketed frames (exposure/gain/VBLANK via `s5k-cis.c` controls)[cite: 1], align in GPU/DMA-BUF space, fuse linear radiance, and apply local tone mapping. Tone mapping alone does not increase captured dynamic range.

---

## 7. Verified register, function and source-reference matrices

| Reference / Symbol | Source / Baseline | Evidence Class | Implication |
|---|---|---|---|
| `G975FXXSEFUL1` (Android 11, `2021-12-01`) | `doc.samsungmobile.com` | `SOURCE_CONFIRMED` | Release metadata corroborated; source archive still missing. |
| `G975FXXSGHWC2` (`SM-G975F_EUR_12_Opensource.zip`) | `opensource.samsung.com` | `SOURCE_CONFIRMED` | Generation mismatch; not exact DTK9/FUL1 provenance. |
| `LineageOS/android_kernel_samsung_exynos9820` | GitHub / Gerrit | `CORROBORATED_SOURCE` | Active Exynos 9820 kernel lineage for cross-checking patches. |
| `ak7375.c` (`V4L2_CID_FOCUS_ABSOLUTE`) | `torvalds/linux` / `codebrowser.dev` | `CORROBORATED_SOURCE` | Confirms standard V4L2 VCM pattern; not Samsung OIS MCU. |
| `s5k-cis.c` (`VBLANK`, `EXPOSURE`, `ANALOGUE_GAIN`) | `camageddon-modes.md` §52[cite: 1] | `SOURCE_CONFIRMED` | Supports exposure bracketing for GPU HDR; no native HDR/EIS. |
| `S10S5K1` 4 globals + 8 exact mode tables | `camageddon-modes.md` §55[cite: 1] | `SOURCE_CONFIRMED` | Static container parity only; 55 gaps + 7 `4HA` missing `.s5k`. |

---

## 8. Native implementation blueprint

1. **Preserve working baseline:** Keep `2L4` (`2016×1512@30`, `4032×2268@60`) and `3P9` (`2304×1728@60`) paths intact[cite: 1].
2. **Rebuild against live vermagic:** Reconcile `4.14.253-gf7194c1d15ed-dirty` vs. handset `4.14.253-g73727632c863-dirty` before any module load[cite: 1].
3. **Container & `4HA` packaging:** Generate/validate `s5k4ha.s5k` only from verified source tables; keep `4HA-B05` (`1632×1224@60`) disabled pending read-only EEPROM check[cite: 1].
4. **Userspace stack:** V4L2 subdev exposure/gain/focus controls → DMA-BUF/EGL import → Mesa/Panfrost EIS warp & bracketed HDR fusion → PipeWire sink[cite: 1].

---

## 9. Remaining external dependencies

- Exact Samsung OSRC archives for `G975FXXS9DTK9` and `G975FXXSEFUL1` (`BLOCKED_EXTERNAL_SOURCE`)[cite: 1].
- Verified OIS MCU protocol/firmware documentation for `0x51` on `2L4`/`3M3`[cite: 1].
- Per-sensor native staggered/DOL HDR register documentation (`UNVERIFIED`)[cite: 1].
- Exact running-kernel ABI/vermagic and `CMA` build binding (`PHYSICAL_QUALIFICATION_REQUIRED`)[cite: 1].

---

## 10. Physical qualification requirements

- Read-only EEPROM dump, SHA-256 hashing, and checksum/ID validation (zero writes)[cite: 1].
- Measured frame cadence, CSI CRC/error counts, and `4HA-A00` cadence check (`24.00` FPS vs. nominal `30`)[cite: 1].
- End-to-end DMA-BUF copy counts, fence latency, thermal ceiling, and suspend/resume recovery.
- Bracketed GPU HDR dynamic-range targets (e.g., OECF/step-chart EV gain vs. single-frame baseline) and EIS residual jitter.

---

## 11. Final research disposition

- **Pillar I (OSRC Provenance):** `BLOCKED_EXTERNAL_SOURCE`
- **Pillar II (OIS & EIS):** `RESOLVED_WITH_DOCUMENTED_LIMITATIONS` (EIS architecture & control boundaries resolved; OIS MCU protocol unresolved)
- **Pillar III (HDR):** `RESOLVED_WITH_DOCUMENTED_LIMITATIONS` (GPU exposure-fusion path defined; native sensor HDR unresolved)
- **Research Execution:** `EXTERNAL_RESEARCH_COMPLETE_WITH_DOCUMENTED_LIMITATIONS`
- **Baseline Reconciliation:** `PRIOR_REPORT_RECONCILIATION=PENDING`

---

## Implementation handover

### Onyx — M22A offline preparation
- **Implementable immediately from verified evidence:** Reconcile `3J1-A12/A14` (nonPD) vs. `A00/A08` (PD) mode definitions; prepare `s5k-cis.c` / manifest packaging rules[cite: 1].
- **Implementable with documented assumptions:** `4HA` setA containerization (`A00–A06`) using `fimc-is-cis-4ha-setA.h` timings[cite: 1].
- **Requires further local reverse engineering:** Full ordered expansion of the remaining 55 loaded-container mode gaps[cite: 1].
- **Requires physical hardware qualification:** Vermagic/CRC-matched module build and CMA reservation checks[cite: 1].
- **Blocked by unavailable external evidence:** Pristine DTK9/FUL1 OSRC archives[cite: 1].

### Flashbang — targeted reverse engineering
- **Requires further local reverse engineering:** Bounded AArch64 relocation/xref decoding of `libexynoscamera3.so` metadata constructors and OIS MCU (`0x51`) command/reset behavior[cite: 1].
- **Blocked by unavailable external evidence:** Official Samsung OIS MCU datasheets and DTK9/FUL1 OSRC diffs[cite: 1].

### Solarflare — native GPU and application integration
- **Implementable immediately from verified evidence:** PipeWire + EGL/DMA-BUF + Panfrost shader scaffolding and manual V4L2 exposure/gain bracketing controller[cite: 1].
- **Implementable with documented assumptions:** Rolling-shutter-aware IIO gyro EIS warp using baseline line-clock timings[cite: 1].
- **Requires physical hardware qualification:** Measured cadence, DMA-BUF zero-copy verification, thermal stability, and HDR EV-range qualification[cite: 1].
- **Blocked by unavailable external evidence:** Hardware-synchronized OIS-MCU telemetry[cite: 1].






# CSI WoNQ Division — OPERATION OSRC TRIDENT R2

**Target:** Samsung Galaxy S10+ SM-G975F / `beyond2lte`, Exynos 9820, board revision 26, Nuxel Linux 4.14.253  
**Stock firmware references:** `G975FXXS9DTK9`, `G975FXXSEFUL1`  
**Pinned kernel reference:** `f7194c1d15eded1c2a1a4dc63825b26103435cc0`  
**Nuxel investigation reference:** `7be9007784ecf895db28a773cb86fc6f9272eb94`  
**M22 reference:** `3dce74b14fbb0dd045aeacb4eefd6cd9606a8822`  
**Scope:** native Linux/V4L2/GPU/PipeWire only; no Android-runtime dependency, MFC/video-codec investigation, proprietary execution, EEPROM writes, speculative register programming, handset access, flashing or deployment.  
**Report date:** 26 December 2026  
**`PRIOR_REPORT_RECONCILIATION=COMPLETE`**. The supplied `camageddon-modes(2).md` was accessible and its later PRE24C/§51–§57 corrections were treated as controlling over earlier text. In particular: 4HA-B05 remains restricted; 4HA-A00 is ~24.00 fps by PLL timing rather than the board’s nominal 30-fps description; the OIS child product `0x64` means `NOTHING`; the positive OIS evidence is the separate MCU route; and the final ordered-table baseline is four loaded globals plus eight exact mode matches, with 55 container gaps and seven 4HA configurations lacking a native container. fileciteturn3file1 fileciteturn3file3 fileciteturn3file6

## Executive findings and source inventory

The external investigation materially strengthens the source side of the project but does **not** produce an exact Samsung OSRC archive for either DTK9 or FUL1. Exact-build searches for both firmware identifiers against Samsung’s Open Source Release Center produced no indexed matching result during this investigation, and no source discovered elsewhere establishes an official archive filename, checksum, publication date, or one-to-one mapping to either `G975FXXS9DTK9` or `G975FXXSEFUL1`. The correct Pillar-I status therefore remains **`BLOCKED_EXTERNAL_SOURCE`**, not “archive does not exist.” The strongest public source lineage is the LineageOS Exynos9820 kernel at the project-pinned commit `f7194c1d15eded1c2a1a4dc63825b26103435cc0`, where the five CIS files and Samsung FIMC-IS framework are directly inspectable at that immutable commit. That is powerful source evidence, but it is not proof that the commit is an unmodified import of either target OSRC release. citeturn554442view0turn554442view1turn702422view0turn702422view1turn702422view2

The public kernel inspection changes the HDR picture in one important way. The earlier Nuxel-native-path conclusion that no active native HDR/staggered selector had been established remains valid for the **Nuxel native driver path**, but the pinned Samsung-derived FIMC-IS source contains explicit WDR machinery. Most significantly, `fimc-is-cis-3j1.c` has a WDR-mode predicate and, when that predicate is true, writes `0x021E=0x01`, writes the short coarse exposure to `0x0202`, and the long coarse exposure to `0x0226`; the same function clears `0x021E` when WDR is not selected. That is direct register-level evidence of a dual-exposure control path in the public S5K3J1 driver. It is **not yet proof that rev26’s 3J1 module, CSI VC mapping, ISP configuration, or current Nuxel driver can safely expose this as a sensor-HDR mode**. citeturn123902view1turn113205view4

S5K3P9 provides the opposite kind of useful evidence. Its exposure function computes both long and short coarse integrations, but the active write is only `0x0202 = short_coarse_int`; a possible long-exposure write to `0x021E` is present only inside a commented-out block. S5K4HA similarly computes two values but actively writes only `0x0202` in the inspected exposure routine. Those APIs therefore cannot be treated as proof of simultaneous HDR just because their common Samsung `ae_param` contains `long_val` and `short_val`. citeturn113205view3turn945004view4

S5K2L4 also has an explicit `sensor_2l4_cis_is_wdr_mode_on()` gate that first asks `fimc_is_vender_wdr_mode_on()` and then checks a per-mode support table. This is source-confirmed WDR-awareness, but the crawled source view did not expose a complete corresponding exposure-register write sequence in a form that could be verified here. Its diagnostic path reads `0x0202`, `0x021E` and `0x0226`, among many other registers, which is relevant but cannot by itself establish what those addresses mean in an active 2L4 HDR sequence. No unverified writes are therefore promoted into the implementation handover. citeturn945004view0turn113205view0

For OIS, the source/reconciliation result remains deliberately conservative. Rev26 declares a separate OIS MCU product `0x01` at address `0x51` for the rear-main and rear-tele paths, with reset routing; meanwhile the ordinary OIS child is `0x64`, which the Samsung enum identifies as `NOTHING`. The existing native source also has the reset dependency around the 3M3 path—8 ms after the sensor reset stage, release OIS reset, then wait 20 ms—plus OIS-related supplies. These facts prove a real MCU route and reset dependency, but **they do not identify the silicon controller**, do not prove that the two address-`0x51` declarations are two physical devices rather than alternate routes to one shared subsystem, and do not establish its firmware image, gyro, calibration record format, actuator register map or runtime mode commands. fileciteturn2file0 fileciteturn2file9

The Samsung-derived generic `fimc-is-ois.c` framework demonstrates how Samsung’s camera stack can load an OIS firmware blob: under `CONFIG_OIS_DIRECT_FW_CONTROL` it checks an override path and otherwise uses `request_firmware()`, retries `-EAGAIN`, copies the blob into kernel memory and calls `fimc_is_ois_fw_ver_copy()`. This is **framework evidence only**. There is no evidentiary basis to assume that a firmware name, register map or command protocol from unrelated RUMBA/S4/S6/IDG2030 drivers belongs to this S10+ rev26 OIS MCU. citeturn153458view0

The native EIS design is much less blocked than OIS because no proprietary stabilizer controller is inherently required. Linux V4L2 already provides capture timestamps and a defined start-of-exposure timestamp-source flag; IIO provides timestamped buffered samples; and EGL/DRM DMA-BUF interfaces plus Mesa’s Panfrost support for Mali-G76 provide the architectural pieces for zero- or low-copy GPU warping. Current Mesa documents Mali-G76 as Bifrost v7 with Panfrost support, but that current Mesa capability must not be conflated with what a Linux 4.14 Nuxel build already supports—the exact kernel/userspace ABI, modifiers, synchronization primitives and performance all need target qualification. citeturn245977search1turn245977search3turn245977search2turn245977search19

The source baseline from the supplied project remains: 123 stable IDs, 73 setA entries comprising 71 operational plus two factory DRAM sections, 70 board-matched operational configurations, eight exact ordered native mode matches, four loaded global-init matches, 55 board-matched configurations without an exact native container, and seven 4HA configurations without a native container. Those are project-forensic findings rather than newly independent OSRC provenance. fileciteturn3file0

### Sources actually inspected

| Source | Exact inspected reference | What it establishes | Evidence class |
|---|---|---|---|
| Samsung Open Source Release Center search | `https://opensource.samsung.com/` plus exact queries for `G975FXXS9DTK9`, `G975FXXSEFUL1`, `SM-G975F` | No exact indexed matching release was found in this investigation; this is absence of retrieved evidence, not non-existence | `BLOCKED_EXTERNAL_SOURCE` |
| LineageOS Exynos9820 kernel | `https://github.com/LineageOS/android_kernel_samsung_exynos9820` | Public Samsung-derived Exynos9820 kernel lineage | `CORROBORATED_SOURCE` citeturn594178search1 |
| Pinned S5K2L4 driver | `https://github.com/LineageOS/android_kernel_samsung_exynos9820/blob/f7194c1d15eded1c2a1a4dc63825b26103435cc0/drivers/media/platform/exynos/fimc-is2/sensor/module_framework/cis/fimc-is-cis-2l4.c` | 2L4 mode/WDR, retention, PAF and control framework | `SOURCE_CONFIRMED` citeturn554442view0turn840288view0 |
| Pinned S5K3P9 driver | `https://github.com/LineageOS/android_kernel_samsung_exynos9820/blob/f7194c1d15eded1c2a1a4dc63825b26103435cc0/drivers/media/platform/exynos/fimc-is2/sensor/module_framework/cis/fimc-is-cis-3p9.c` | Active short-exposure write; commented long/WDR write | `SOURCE_CONFIRMED` citeturn702422view0turn113205view3 |
| Pinned S5K3M3 driver | `https://github.com/LineageOS/android_kernel_samsung_exynos9820/blob/f7194c1d15eded1c2a1a4dc63825b26103435cc0/drivers/media/platform/exynos/fimc-is2/sensor/module_framework/cis/fimc-is-cis-3m3.c` | Dual-value exposure calculation exists; tail of function was not exposed by the parsed GitHub view | `SOURCE_CONFIRMED` / exact HDR write `UNVERIFIED` citeturn702422view1turn945004view2 |
| Pinned S5K3J1 driver | `https://github.com/LineageOS/android_kernel_samsung_exynos9820/blob/f7194c1d15eded1c2a1a4dc63825b26103435cc0/drivers/media/platform/exynos/fimc-is2/sensor/module_framework/cis/fimc-is-cis-3j1.c` | Explicit WDR mode gate; short/long exposure register writes | `SOURCE_CONFIRMED` citeturn123902view1turn113205view4 |
| Pinned S5K4HA driver | `https://github.com/LineageOS/android_kernel_samsung_exynos9820/blob/f7194c1d15eded1c2a1a4dc63825b26103435cc0/drivers/media/platform/exynos/fimc-is2/sensor/module_framework/cis/fimc-is-cis-4ha.c` | Computes long/short but active exposure write observed only to `0x0202` | `SOURCE_CONFIRMED` citeturn554442view1turn945004view4 |
| Pinned 3J1 setA | `https://github.com/LineageOS/android_kernel_samsung_exynos9820/blob/f7194c1d15eded1c2a1a4dc63825b26103435cc0/drivers/media/platform/exynos/fimc-is2/sensor/module_framework/cis/fimc-is-cis-3j1-setA.h` | Mode tables initialise `0x021E` disabled in inspected entries; runtime driver can toggle it | `SOURCE_CONFIRMED` citeturn769735view3 |
| Pinned Samsung generic OIS framework | `https://github.com/LineageOS/android_kernel_samsung_exynos9820/blob/f7194c1d15eded1c2a1a4dc63825b26103435cc0/drivers/media/platform/exynos/fimc-is2/sensor/module_framework/ois/fimc-is-ois.c` | Firmware loading/version-copy framework, not actual S10 controller identity | `SOURCE_CONFIRMED` citeturn153458view0 |
| LineageOS beyond2lte device lineage | `https://github.com/LineageOS/lineage_wiki/blob/main/_data/devices/beyond2lte.yml` and public device trees | Corroborates `beyond2lte`, Exynos9820, Linux 4.14 family | `CORROBORATED_SOURCE` |
| CruelKernel / other community Exynos9820 kernels | `https://github.com/CruelKernel/samsung-exynos9820` and other public forks | Independent public lineage exists but is deliberately modified and unsuitable as pristine OSRC proof | `CORROBORATED_SOURCE`, not `EXACT_PROVENANCE` |
| Linux V4L2 buffer API | `https://www.kernel.org/doc/html/latest/userspace-api/media/v4l/buffer.html` | Capture timestamps; V4L2 buffer/DMA primitives | `SOURCE_CONFIRMED` citeturn245977search6 |
| Linux IIO triggered buffers | `https://www.kernel.org/doc/html/latest/driver-api/iio/triggered-buffers.html` | Timestamped motion-sensor sample pipeline | `SOURCE_CONFIRMED` citeturn245977search4 |
| Mesa Panfrost | `https://docs.mesa3d.org/drivers/panfrost.html` | Mali-G76 supported by modern Panfrost stack | `SOURCE_CONFIRMED` citeturn245977search2 |
| Khronos EGL/Vulkan registry | `https://registry.khronos.org/EGL/`, `VK_EXT_image_drm_format_modifier` | DMA-BUF/EGL-image and modifier-based sharing architecture | `SOURCE_CONFIRMED` citeturn245977search27turn245977search19 |

No patent was elevated to handset evidence. No inaccessible page was treated as inspected. No RUMBA, ROHM or IDG2030 register map from another phone was transferred to this target.

## Samsung OSRC provenance and release reconstruction

The exact OSRC problem remains the hardest evidentiary gap. Searches scoped to Samsung’s OSRC domain for both complete firmware identifiers returned no result. Because search indexing, historical OSRC listings and Samsung’s internal mapping from consumer build identifiers to source-release packages can all be incomplete, the negative result is **not** sufficient to conclude that Samsung never published an archive. It is sufficient to conclude that this investigation cannot honestly populate an official filename, release date, SHA-256 or archived official URL for either build. The prior local audit independently reached the same conclusion: retained DTK9/FUL1 packages were stock binary/AP packages rather than OSRC archives, and FUL1’s FUS provenance record was package-acquisition metadata rather than a source-chain proof. fileciteturn3file3

The important positive development is that the project’s pinned source commit can be inspected publicly in LineageOS. GitHub resolves `f7194c1d15eded1c2a1a4dc63825b26103435cc0` directly for the CIS files, including 2L4 and 4HA, so the previously local “Linux4 pinned reference” is not an opaque local-only identifier. It remains a **corroborated source lineage**, however, because the inspection did not establish an import manifest connecting that Git commit byte-for-byte to an official DTK9 or FUL1 Samsung archive. citeturn554442view0turn554442view1

### Provenance matrix

| Candidate | DTK9 exactness | FUL1 exactness | Evidence | Classification | Confidence / limitation |
|---|---:|---:|---|---|---|
| Samsung OSRC exact archive for `G975FXXS9DTK9` | Not recovered | N/A | Exact OSRC-domain query returned no matching indexed release | `BLOCKED_EXTERNAL_SOURCE` | High confidence that **this investigation did not recover it**; zero confidence that it never existed |
| Samsung OSRC exact archive for `G975FXXSEFUL1` | N/A | Not recovered | Same result | `BLOCKED_EXTERNAL_SOURCE` | Same limitation |
| LineageOS commit `f7194c1d…` | No exact-build linkage established | No exact-build linkage established | Public immutable tree includes relevant Samsung camera drivers and setfiles | `CORROBORATED_SOURCE` | High confidence in content; provenance only partial |
| Nuxel local/pinned Linux4 object lineage | Project says pinned to `f7194c1d…`; worktree has local modifications | Same | Prior forensic comparison and public commit availability | `CORROBORATED_SOURCE` | HEAD objects can be compared; worktree itself is not pristine OSRC fileciteturn3file4 |
| CruelKernel Exynos9820 | Modified custom kernel | Modified custom kernel | Public repository explicitly custom/modified | `UNVERIFIED` for exact Samsung provenance | Useful corroboration only, never pristine-source evidence |
| Whatawurst/Lineage device tree lineage | Android 10-era community device integration | Not exact | `beyond2lte` device tree selects `exynos9820-beyond2lte_defconfig`; historical tree advertises a 2020-12 vendor security patch date | `CORROBORATED_SOURCE` | Shows contemporary community lineage, not target OSRC import citeturn805931search1 |
| UBports community kernel lineage | Community port points to Exynos9820 kernel | Not exact | Public Ubuntu Touch device definition identifies the community kernel and beyond2lte defconfig | `CORROBORATED_SOURCE` | Native-Linux corroboration, not stock-source provenance citeturn805931search4 |

No release-specific camera delta between **original official DTK9 source** and **original official FUL1 source** can be certified because neither original source archive was recovered. Any purported DTK9↔FUL1 source diff using only the common Lineage tree would manufacture provenance. What can be said is narrower: stock binary forensics supplied with the project show release-distinct camera HAL binaries and metadata-layout differences, but those proprietary ELF differences are not an OSRC kernel-source delta. The prior audit found DTK9 and FUL1 `libexynoscamera3.so` to be structurally different AArch64 ELFs, with metadata constructors present in both but no complete per-camera CameraCharacteristics decode. fileciteturn3file5

### Exact camera source paths established at the public pinned commit

| Component | Pinned path | Status |
|---|---|---|
| S5K2L4 CIS | `drivers/media/platform/exynos/fimc-is2/sensor/module_framework/cis/fimc-is-cis-2l4.c` | inspected, `SOURCE_CONFIRMED` citeturn554442view0 |
| S5K2L4 setA | `…/cis/fimc-is-cis-2l4-setA.h` | inspected, `SOURCE_CONFIRMED` citeturn735098view1 |
| S5K3P9 CIS | `…/cis/fimc-is-cis-3p9.c` | inspected, `SOURCE_CONFIRMED` citeturn702422view0 |
| S5K3M3 CIS | `…/cis/fimc-is-cis-3m3.c` | inspected, `SOURCE_CONFIRMED` citeturn702422view1 |
| S5K3J1 CIS | `…/cis/fimc-is-cis-3j1.c` | inspected, `SOURCE_CONFIRMED` citeturn702422view2 |
| S5K3J1 setA | `…/cis/fimc-is-cis-3j1-setA.h` | inspected, `SOURCE_CONFIRMED` citeturn735098view0 |
| S5K4HA CIS | `…/cis/fimc-is-cis-4ha.c` | inspected, `SOURCE_CONFIRMED` citeturn554442view1 |
| generic OIS framework | `…/ois/fimc-is-ois.c` | inspected, `SOURCE_CONFIRMED`; controller-generic only citeturn702422view3turn153458view0 |
| rev26 merged board DTS used by Nuxel investigation | `kernel/s10plus/dts/merged/beyond2lte_eur_open_26-camera-merged.dts` | supplied/local forensic source, not independently proven pristine OSRC; reported SHA-256 `174218ab507659cf1336d24fde31b8606c30e231a07bc5f8d03a557cb398d0` fileciteturn3file4 |

The provenance implication for Onyx is strict: **source-backed implementation may use the pinned commit as a code/reference baseline, but no commit or table may be described in release notes as “the DTK9 Samsung OSRC source” or “the FUL1 Samsung OSRC source.”** That label remains blocked until an archive with official model/build identity and independent cryptographic lineage is obtained.

## OIS hardware reconstruction and native EIS

### OIS hardware on rev26

The board evidence establishes three things with useful confidence. First, main 2L4 and tele 3M3 have OIS-MCU routes while 3P9, 3J1 and 4HA do not have corresponding positive OIS-MCU routes in the controlling rev26 analysis. Second, the MCU address is `0x51` on the main path’s channel 1 and the tele path’s channel 3. Third, an OIS reset GPIO is present and the native 3M3 sequence gives a verified reset timing relationship: wait 8 ms after the sensor reset stage, deassert the OIS reset, then wait 20 ms. fileciteturn2file0

The ordinary `ois product_name=0x64` declarations must not be mistaken for positive OIS hardware: Samsung’s enum maps `0x64` to `OIS_NAME_NOTHING`. The positive entity is the separate MCU `product_name=0x01`. The same enum family maps actuator `0x12` to AK737X and `0x64` to no actuator, explaining why 2L4/3M3/3J1 have AF routes while 3P9/4HA do not. fileciteturn2file9

What the public sources **do not** establish is equally important. No inspected source names the physical MCU vendor/model for this exact rev26 declaration. A numeric Samsung product enum of `1` is an internal logical product identifier, not a silicon part number. Neither the presence of generic OIS framework code nor unrelated RUMBA-family implementations can close that identity gap. Consequently there is no verified actual-handset register map, no verified stabilization-enable command, no verified mode-select command, no verified gyro coefficient table, no verified lens-shift register, and no verified MCU firmware filename that can safely be transcribed into a Nuxel driver.

The fact that main and tele each describe address `0x51` on different I²C channel identifiers is compatible with several physical topologies: a shared controller exposed through board-routing abstractions, two identical controllers, or an MCU reachable through per-module logical routes. The shared reset and Samsung’s “OIS MCU” abstraction make a shared subsystem plausible, but public evidence inspected here is insufficient to select one of those topologies. Classification: `IMPLEMENTATION_INFERENCE`, not `SOURCE_CONFIRMED`.

### OIS firmware and framework evidence

At `f7194c1d…`, Samsung’s generic OIS framework contains:

```c
#ifdef CONFIG_OIS_DIRECT_FW_CONTROL
int fimc_is_ois_fw_open(struct fimc_is_ois *ois, char *name)
```

It constructs an override path, opens the file if present, reads it, calls `fimc_is_ois_fw_ver_copy()`, and otherwise falls through to `request_firmware()`. The request path retries an `-EAGAIN` result and then copies the resulting blob before version processing. citeturn153458view0

This proves the Samsung framework can support externally loaded OIS firmware. It does **not** prove `CONFIG_OIS_DIRECT_FW_CONTROL` is active for beyond2lte rev26, does not identify a blob used by the target handset, and does not specify the download transport after the blob is opened. The Nuxel handover therefore treats OIS firmware as a dependency to identify statically, not something to guess or load.

### OIS dependency matrix

| Item | Main 2L4 | Tele 3M3 | Evidence class | Native implication |
|---|---|---|---|---|
| OIS-MCU logical product | `0x01` | `0x01` | `SOURCE_CONFIRMED` from controlling rev26 source analysis fileciteturn3file3 | Bind an MCU subdevice only after exact driver/protocol identity is known |
| logical I²C address | `0x51`, ch1 | `0x51`, ch3 | `SOURCE_CONFIRMED` fileciteturn2file0 | Do not interpret channels as proof of separate physical chips |
| ordinary OIS product | `0x64 = NOTHING` | `0x64 = NOTHING` | `SOURCE_CONFIRMED` fileciteturn2file9 | Do not instantiate a second guessed OIS chip |
| reset dependency | shared OIS-reset route | explicit native reset sequencing observed around 3M3 | `SOURCE_CONFIRMED` fileciteturn2file0 | Preserve reset ordering; no early register traffic |
| reset timing | 8-ms pre-release stage; then 20-ms wait | same route/dependency | `SOURCE_CONFIRMED` for inspected native sequence fileciteturn2file0 | Earliest source-backed sequencing datum |
| controller silicon identity | unknown | unknown | `UNVERIFIED` | Flashbang blocker |
| MCU firmware filename/hash/format | unknown | unknown | `BLOCKED_EXTERNAL_SOURCE` / local static RE required | Never substitute a generic OIS blob |
| stabilization mode commands | unknown | unknown | `UNVERIFIED` | No V4L2 OIS mode control yet |
| gyro model/register interface | unknown | unknown | `UNVERIFIED` | Cannot implement OIS feedback loop |
| OIS EEPROM/calibration fields | layout relationship incomplete/unit values absent | same | `PHYSICAL_QUALIFICATION_REQUIRED` after read-only calibration acquisition | Never write EEPROM |
| sine test / self-test / shift calibration | generic Samsung concepts may exist, target protocol unbound | same | `UNVERIFIED` | Do not port unrelated registers |
| error recovery | reset route exists; target command/status protocol absent | same | `IMPLEMENTATION_INFERENCE` | Minimal safe fallback is OIS disabled, sensor capture retained |

### Per-sensor stabilization disposition

| Sensor | Optical stabilization | Native EIS feasibility | Disposition |
|---|---|---|---|
| **S5K2L4 rear main** | Positive OIS-MCU route, actual controller/protocol unresolved | Strong candidate: wide/full-resolution modes provide crop margin; needs gyro/frame sync and lens-state awareness | OIS `UNRESOLVED`; EIS `IMPLEMENTATION_INFERENCE` + `PHYSICAL_QUALIFICATION_REQUIRED` |
| **S5K3P9 rear ultrawide** | No positive OIS-MCU route in controlling rev26 evidence | EIS-only path is appropriate; ultrawide projection/distortion model becomes especially important | OIS unsupported by source evidence; EIS implementable architecturally |
| **S5K3M3 rear tele** | Positive OIS-MCU route; source baseline explicitly says `PD_NONE` and must not inherit PDAF assumptions | EIS can operate, but tele focal length increases warp/crop requirements and OIS/EIS interaction sensitivity | OIS `UNRESOLVED`; EIS physically demanding |
| **S5K3J1 front main** | No positive OIS route | Pure EIS/GPU stabilization possible after timestamp and calibration work | EIS architecture applicable |
| **S5K4HA front auxiliary** | No positive OIS route | EIS possible but A00 cadence is ~24 fps, not 30; B05 60-fps path remains forbidden pending module identity | EIS allowed only on authorised setA modes fileciteturn3file2 |

### Native EIS architecture

A sane Linux-native EIS path should make **timestamps** the first-class contract. V4L2 capture buffers carry timestamps, and the V4L2 API defines a source flag for the timestamp being taken at start of exposure. IIO triggered-buffer infrastructure can timestamp gyro samples using the IIO clock and push each sample plus timestamp into the buffer. If the camera and IIO drivers are configured to the same monotonic clock basis, userspace can interpolate angular motion over each frame’s exposure/readout interval rather than aligning motion samples by dequeue time. citeturn245977search1turn245977search4turn245977search10

The implementation should use each mode’s line readout time and rolling-shutter duration rather than a single rigid-frame timestamp. Samsung’s 3J1 driver itself computes `line_readOut_time` from line length and pixel clock and derives `rolling_shutter_skew = (height - 1) * line_readOut_time`; that provides a source-level example of the timing quantity required for row-dependent stabilization. citeturn123902view1

The recommended motion model is therefore:

```text
V4L2 SOE timestamp
        |
        +--> exposure interval + line-readout model
        |
IIO gyro ring ---- timestamp normalization ---- gyro bias/calibration
        |                                  |
        +-----------------> integrate R(t) +
                                           |
factory intrinsics/distortion ------------+
                                           |
optional OIS lens-state estimate ----------+
                                           v
                                 row-dependent homography /
                                 rotational warp field
                                           |
                                crop / overscan constraint
                                           |
                     DMA-BUF -> EGLImage/Panfrost shader ->
                                PipeWire/native application
```

This is a `IMPLEMENTATION_INFERENCE` grounded in Linux timestamp, IIO and graphics APIs, not a reconstruction of Samsung’s proprietary EIS algorithm. V4L2 timestamps, IIO timestamping and GPU buffer import are source-confirmed building blocks; the actual gyro-to-camera clock offset, rolling-shutter model, distortion coefficients, crop policy and shader design are Nuxel engineering work. citeturn245977search6turn245977search4turn245977search19

On Mali-G76, modern Mesa Panfrost supports the G76/Bifrost family, making GPU resampling technically credible. The target Nuxel stack must nevertheless verify the exact Mesa version, kernel DRM/Panfrost support, external-memory import path, modifiers and fence ownership available on Linux 4.14.253. Modern documentation cannot retroactively certify an old kernel/userspace combination. citeturn245977search2

The low-risk processing order is RAW/Bayer correction and demosaic as appropriate, then geometric correction and EIS warp in a representation that preserves enough border margin, then colour/tone work. For ultrawide, radial/tangential distortion correction and stabilization should ideally be combined into one resampling pass to avoid repeated interpolation. For video preview, retain a persistent pool of DMA-BUFs and avoid CPU mapping unless diagnostic access is required. EGL/Vulkan modifier specifications explicitly exist to permit shared tiled images, but target format/modifier interoperability must be tested rather than assumed. citeturn245977search19

OIS interaction should be designed as three selectable regimes: OIS off/EIS on for diagnosis; OIS on/EIS off to measure optical behaviour; and hybrid OIS+EIS only after the residual-motion model is characterised. Without OIS lens-position or controller telemetry, EIS must treat optical stabilization as an unknown disturbance and compensate only the image residual. A hybrid mode that blindly applies gyro-only correction while OIS is simultaneously moving the lens risks over-correction.

## Five-sensor HDR investigation

The critical distinction is between **sensor-native multiple exposure**, **sequential software bracketing**, **ISP/proprietary multiframe HDR**, and **GPU-native exposure fusion**. The presence of two exposure fields in Samsung’s common `ae_param`, a function name containing WDR, an AEB/factory label, or a local-tone-mapping library is not enough to conflate these mechanisms.

### S5K2L4 rear main

The pinned source contains a dedicated `sensor_2l4_cis_is_wdr_mode_on()` helper. It first calls `fimc_is_vender_wdr_mode_on(cis_data)` and only returns true if the current mode’s `sensor_2l4_support_wdr[mode]` permits it. That is direct evidence that the Samsung driver was written with per-mode WDR gating. citeturn945004view0

The same source’s status dump reads `0x0202`, `0x021E` and `0x0226`. It also contains special mode2/SSM/DRAM-test machinery and embedded-header parsing. None of those observations alone defines an HDR exposure sequence. In particular the two DRAM-test sections identified by the project remain factory test modes and must not be re-labelled as AEB/HDR operational modes. citeturn113205view0 fileciteturn3file2

**Verdict:** `SOURCE_CONFIRMED` WDR-awareness; **exact 2L4 target long/short write sequence remains `UNVERIFIED` in this external pass**. Sensor-HDR enablement is therefore not ready for Onyx. GPU sequential bracketing remains viable using ordinary exposure controls after cadence and motion qualification.

### S5K3P9 rear ultrawide

`fimc-is-cis-3p9.c` calculates `long_coarse_int` and `short_coarse_int` from the two fields supplied by `ae_param`, clamps both, then actively writes only:

```c
/* Short exposure */
ret = fimc_is_sensor_write16(client, 0x0202, short_coarse_int);
```

The following possible long-exposure path is commented out:

```c
/* Long exposure */
/* if (cis_data->companion_data.enable_wdr == true) {
    ret = fimc_is_sensor_write16(client, 0x021E, long_coarse_int);
    ...
} */
```

This is unusually strong negative evidence: the source contains the conceptual skeleton for two exposure values but disables the second write in the inspected implementation. citeturn113205view3

**Verdict:** no source-confirmed simultaneous dual-exposure readout. The safest HDR route is sequential bracketing + alignment + fusion. No `0x021E` write from that commented block is authorised for Nuxel.

### S5K3M3 rear telephoto

The pinned 3M3 driver’s exposure function declares both `long_coarse_int` and `short_coarse_int` and validates the corresponding user values. The parsed public source stopped before the complete tail of that function, so this investigation could not verify the exact active register writes and refuses to infer them from sibling drivers. citeturn191371view3turn945004view2

The controlling board investigation separately establishes `PD_NONE` for the tele configurations; the VC1 tail in this camera must not be promoted to PDAF evidence. fileciteturn2file0

**Verdict:** sensor HDR `UNVERIFIED`. Sequential GPU HDR is technically possible, but telephoto motion amplification and OIS interaction make alignment more demanding. No sibling-sensor register sequence may be transplanted.

### S5K3J1 front main

This is the strongest new HDR result.

The public pinned driver implements:

```c
static bool sensor_3j1_cis_is_wdr_mode_on(cis_shared_data *cis_data)
{
    unsigned int mode = cis_data->sens_config_index_cur;

    if (fimc_is_vender_wdr_mode_on(cis_data) &&
        (mode == SENSOR_3J1_3648X2736_30FPS
         || mode == SENSOR_3J1_2736X2736_30FPS
         || mode == SENSOR_3J1_3968X2232_30FPS
         || mode == SENSOR_3J1_3968X1880_30FPS
         || mode == SENSOR_3J1_2944X2208_30FPS
         || mode == SENSOR_3J1_3216X1808_30FPS
         || mode == SENSOR_3J1_3216X1528_30FPS
         || mode == SENSOR_3J1_2208X2208_30FPS))
        return true;

    return false;
}
```

The exposure routine then uses the WDR predicate to write an enable byte at `0x021E`, always writes the short coarse integration to `0x0202`, and in WDR mode writes long coarse integration to `0x0226`. citeturn123902view1turn113205view4

The inspected setA header contains mode-table writes that initialise `0x021E` to zero in at least the exposed entries, consistent with runtime WDR being an explicit state rather than a permanent setfile property. citeturn769735view3

The verified register sequence is therefore:

```text
if WDR predicate true:
    write8 (0x021E, 0x01)
else:
    write8 (0x021E, 0x00)

write16(0x0202, short_coarse_int)

if WDR predicate true:
    write16(0x0226, long_coarse_int)
```

This sequence is `SOURCE_CONFIRMED` **for the pinned Samsung-derived 3J1 driver**. What remains unverified is whether rev26’s front-main module configuration, its exact setA variant, its CSI/VC packing, and the Nuxel receiver/ISP path expose both exposures correctly. The common source does not by itself tell us whether the second exposure is delivered as separate VC data, embedded/packed readout, internal sensor combination, or a form consumed by Samsung’s ISP. That distinction is essential before native implementation.

**Verdict:** the S5K3J1 is the only one of the five for which this external investigation obtained a complete, active long/short runtime register control sequence. It is **not yet authorised for blind implementation**, but it graduates from “no evidence” to “source-confirmed WDR control, downstream format unresolved.”

### S5K4HA front auxiliary

The 4HA driver computes both long and short coarse integrations, then the inspected active write sequence sets fine integration at `0x0200` and writes only the short coarse value to `0x0202`. No corresponding active long-exposure write appears in the inspected section. citeturn945004view4

The controlling mode correction is important for any software-HDR workload. Rev26 selects setA; A00 3104×2326 times to 24.00 fps using `278200000/(4880*2375)`, not 30. A01 is 2744×2056@30; A02/A03 are 3104×1746 variants; A04 3104×1472@24; A05 2328×2328@24; A06 768×576@120 is special-purpose. SetB B05 1632×1224@60 remains hidden until unit-specific sensor/module identity is established from a read-only front EEPROM analysis. fileciteturn3file2

**Verdict:** no source-confirmed simultaneous 4HA sensor HDR. Sequential bracketing is feasible only on the authorised setA path. B05 must not be used as an HDR frame-rate shortcut.

### Five-sensor HDR certification matrix

| Sensor | Active long/short source evidence | Verified registers/functions | CSI/ISP dependency | Native sensor-HDR verdict | Native GPU-HDR verdict |
|---|---|---|---|---|---|
| **2L4** | WDR mode gate confirmed; exact active exposure-write tail not verified here | `sensor_2l4_cis_is_wdr_mode_on()`; diagnostics read `0x0202/0x021E/0x0226` | Exposure transport/ISP semantics unresolved | `UNVERIFIED` for implementation; source WDR awareness confirmed | `IMPLEMENTATION_INFERENCE`, physically qualify |
| **3P9** | dual values calculated; long write commented out | active `0x0202`; commented `0x021E` | No source-proved multi-exposure transport | Sensor HDR unsupported by inspected active path | Strong sequential-bracketing candidate |
| **3M3** | dual values calculated; complete write tail unavailable in parsed source | function `sensor_3m3_cis_set_exposure_time()` observed | Unknown; OIS interaction material | `UNVERIFIED` | Feasible but alignment/OIS sensitive |
| **3J1** | **active WDR dual-exposure control confirmed** | `0x021E` WDR enable, `0x0202` short, `0x0226` long | **Critical unresolved dependency:** how second exposure leaves sensor / is represented downstream | **Source-confirmed control, implementation not yet authorised** | Also feasible as fallback |
| **4HA** | dual values computed; active write only to `0x0202` | `0x0200` fine, `0x0202` short | No source-proved multi-exposure transport | No positive sensor-HDR proof | Sequential-bracketing candidate on setA only |

### GPU exposure fusion design

The independent Nuxel HDR path should not wait on proprietary ISP HDR. A robust implementation can request sequential exposure brackets through V4L2 controls, retain RAW or high-bit-depth linear frames, align them, reject locally moving pixels, merge radiance and tone-map in GPU compute/fragment stages. V4L2 provides exposure control primitives, and DMA-BUF/EGL-image infrastructure permits a zero-copy-oriented processing graph where supported. citeturn245977search6turn245977search19

For static scenes a 2-frame short/long pair is the first qualification target. For hand-held scenes, motion-aware fusion should estimate a global transform from gyro integration and refine it from image features/optical flow; pixels with inconsistent correspondence should fall back to the exposure with lower saturation/blur risk rather than ghosting. Tone mapping is a separate stage from exposure fusion and should never be cited as proof of sensor HDR.

Dynamic-range qualification must use a calibrated chart or known luminance ratios, RAW histograms and linearised response. “Looks HDR” is not a qualification criterion. Each sensor needs its own black-level, saturation level, gain/exposure response and noise model; values must not be copied across the five modules.

## Verified register, function and configuration evidence

The following matrix contains only values actually established by inspected source or the controlling supplied forensic report. No guessed OIS register is included.

| Target | Commit/source | File / function | Verified technical fact | Class | Confidence | Implementation implication |
|---|---|---|---|---|---|---|
| 3J1 | `f7194c1d…` | `fimc-is-cis-3j1.c`, `sensor_3j1_cis_is_wdr_mode_on()` | WDR limited by vendor WDR state plus explicit mode whitelist | `SOURCE_CONFIRMED` | High | Do not expose WDR outside matching modes citeturn123902view1 |
| 3J1 | `f7194c1d…` | `sensor_3j1_cis_set_exposure_time()` | `write8(0x021E,1)` in WDR; `0` otherwise | `SOURCE_CONFIRMED` | High | WDR enable bit/source register known for this driver citeturn113205view4 |
| 3J1 | same | same | `write16(0x0202, short_coarse_int)` | `SOURCE_CONFIRMED` | High | Short integration control known citeturn113205view4 |
| 3J1 | same | same | `write16(0x0226, long_coarse_int)` only when WDR predicate true | `SOURCE_CONFIRMED` | High | Long integration control known; receiver semantics still missing citeturn113205view4 |
| 3J1 setA | same | `fimc-is-cis-3j1-setA.h` | inspected mode tables initialise `0x021E=0x0000` | `SOURCE_CONFIRMED` | High for shown entries | runtime WDR enable is separate from base setfile citeturn769735view3 |
| 3P9 | `f7194c1d…` | `sensor_3p9_cis_set_exposure_time()` | `0x0202 <- short_coarse_int` active | `SOURCE_CONFIRMED` | High | ordinary exposure write |
| 3P9 | same | same | candidate `0x021E <- long_coarse_int` is commented out | `SOURCE_CONFIRMED` | High | **must not implement** as though active citeturn113205view3 |
| 4HA | `f7194c1d…` | `sensor_4ha_cis_set_exposure_time()` | writes fine integration `0x0200`; short coarse `0x0202`; no active long write in inspected sequence | `SOURCE_CONFIRMED` | High | no source authority for dual-exposure programming citeturn945004view4 |
| 2L4 | `f7194c1d…` | `sensor_2l4_cis_is_wdr_mode_on()` | checks vendor WDR state and `sensor_2l4_support_wdr[mode]` | `SOURCE_CONFIRMED` | High | WDR exists conceptually/per-mode; exact programming still required citeturn945004view0 |
| 2L4 | same | status dump | reads `0x0202`, `0x021E`, `0x0226` | `SOURCE_CONFIRMED` | High as read operations | address presence is **not** write semantics proof citeturn113205view0 |
| 2L4 | same | mode logic | ordinary full-resolution/24/30 modes have PAF-stat enable while high-speed/special paths differ | `SOURCE_CONFIRMED` in public driver | High for source; target pipeline still needs binding | preserve mode-specific PD semantics citeturn840288view0 |
| 2L4 | project comparison | ordered tables | one of eight exact native mode-table matches; four global-init matches overall | project baseline | High for supplied audit, not OSRC provenance | safe conversion requires global+mode context fileciteturn3file6 |
| 3M3 | `f7194c1d…` | `sensor_3m3_cis_set_exposure_time()` | long and short coarse variables and validation exist | `SOURCE_CONFIRMED` | Medium because parsed source cuts off write tail | Flashbang should statically inspect exact remainder before HDR claims citeturn945004view2 |
| OIS MCU | rev26 forensic source | board MCU declarations | product `0x01`, address `0x51`, main ch1 / tele ch3 | `SOURCE_CONFIRMED` | High for declaration | controller identity still unknown fileciteturn2file0 |
| OIS reset | native project source | 3M3/OIS power sequence | 8-ms wait, release OIS reset, 20-ms wait | `SOURCE_CONFIRMED` | High for inspected sequence | preserve sequencing, but no command traffic until identity known fileciteturn2file0 |
| generic OIS FW | `f7194c1d…` | `fimc_is_ois_fw_open()` | file/request_firmware loading and FW-version extraction | `SOURCE_CONFIRMED` | High for framework only | useful skeleton; **not** actual handset firmware identity citeturn153458view0 |
| 4HA A00 | controlling prior report | PLL timing | `278200000/(4880×2375)=24.00 fps` | `SOURCE_CONFIRMED` in prior static audit | High | expose as ~24 fps, not nominal 30 fileciteturn3file2 |
| 4HA B05 | controlling prior report | setB mode | 1632×1224@60 exists as setB candidate, rev26 selects setA | `PHYSICAL_QUALIFICATION_REQUIRED` | High restriction confidence | keep hidden pending read-only module identity fileciteturn3file2 |

The ordered-equivalence inventory remains unchanged by this external pass: four loaded global-init sequences had been matched, eight exact ordered mode-table matches established, 55 loaded-container rows lacked an exact native match, and seven 4HA configurations lacked any native firmware container. The external research did not redo that byte-level local-container analysis and therefore does not manufacture new hashes or equivalence labels. fileciteturn3file6

The 4HA correction also remains controlling: B05 is `INVESTIGATION_REQUIRED`, not conditionally authorised; A06 is special-purpose 768×576@120; no setA full-field/intermediate 60-fps mode has been established. fileciteturn3file2

### Negative findings and failed avenues

| Investigation | Result | Classification |
|---|---|---|
| Exact Samsung OSRC search for DTK9 | No exact indexed official result returned | `BLOCKED_EXTERNAL_SOURCE` |
| Exact Samsung OSRC search for FUL1 | No exact indexed official result returned | `BLOCKED_EXTERNAL_SOURCE` |
| Treat Lineage commit as official release archive | Rejected: no official archive/import-chain proof | `UNVERIFIED` |
| Treat CruelKernel/custom forks as pristine Samsung | Rejected: repositories are modified kernels | `UNVERIFIED` |
| Identify rev26 OIS MCU from `product_name=1` | Failed: enum is logical, not silicon identity | `UNVERIFIED` |
| Reuse RUMBA/ROHM/IDG2030 OIS register maps | Rejected: other-device/generic evidence does not establish target controller | `UNVERIFIED` |
| Prove main+tele physically share one OIS controller | Not proved; route topology is compatible but non-unique | `IMPLEMENTATION_INFERENCE` |
| Prove 3P9 sensor HDR from long/short API fields | Disproved as sufficient evidence; active long write is commented | `SOURCE_CONFIRMED` negative finding |
| Prove 4HA sensor HDR from long/short API fields | Disproved as sufficient evidence; inspected active path writes short only | `SOURCE_CONFIRMED` negative finding |
| Prove 3M3 sensor HDR | Incomplete due parsed source tail; no sibling-driver inference allowed | `UNVERIFIED` |
| Prove 2L4 complete WDR register protocol | WDR gating proved; exact active long/short sequence not obtained in this pass | `UNVERIFIED` beyond gate |
| Prove 3J1 WDR register control | **Succeeded**: enable + short + long writes found | `SOURCE_CONFIRMED` |
| Prove 3J1 HDR CSI output representation | Not found | `UNVERIFIED` |
| Prove Samsung proprietary EIS algorithm | Not attempted to reconstruct from execution; no source proof | `BLOCKED_EXTERNAL_SOURCE` / proprietary |
| Establish native EIS architecture | Achieved at design/API level; physical performance remains open | `IMPLEMENTATION_INFERENCE` + `PHYSICAL_QUALIFICATION_REQUIRED` |

## Native blueprint, work packages and implementation handover

### Onyx — M22A offline driver preparation

Immediately implementable from verified evidence is the **source-comparison and interface scaffolding**, not activation of unresolved OIS/HDR. Onyx can bind all future changes to the exact immutable source reference `f7194c1d…`, preserve existing setfile ordering, record every register-table hash, and implement metadata describing sensor mode capabilities separately from runtime enablement. For 3J1, the WDR register sequence can be represented in an offline candidate patch or driver abstraction because the public source proves it; it must remain behind a disabled capability flag until VC/receiver/ISP semantics are resolved. citeturn113205view4

For 3P9 and 4HA, Onyx should explicitly keep the HDR capability false. The commented 3P9 `0x021E` write is not implementation authority, and the 4HA common API’s `long_val` is not implementation authority. citeturn113205view3turn945004view4

For 2L4, Onyx may add an offline capability descriptor stating “public Samsung source has per-mode WDR gating,” but no register-control routine should be synthesised until Flashbang resolves the exact active source path. citeturn945004view0

For OIS, Onyx can safely model the board resource topology: MCU logical address `0x51`, reset resource, power dependencies and the verified reset delay sequence. It must not create a regmap with guessed registers, must not request an unidentified firmware blob, and must not expose `V4L2_CID_IMAGE_STABILIZATION` as operational until there is an actual controller driver with verified enable/disable and error semantics. fileciteturn2file0

The packaging boundary from the controlling project report remains appropriate. Each candidate build should bind and hash the exact:

```text
s5k-cis.ko
exynos9820-csis.ko
ak7374.ko
s10-isppre-hold.ko
Module.symvers
DTBO
kernel .config
all relevant .s5k firmware/table containers
userspace camera profile/configuration
```

A change touching DT, CSIS lanes/VC mapping, receiver clocks/crop, CMA or built-in kernel configuration belongs to a boot-image-qualified change set; a purely compatible CIS/table update may be module/table-only, but that is an ABI/build result to verify, not an assumption. fileciteturn3file6

Onyx must retain the 4HA restrictions exactly: B05 hidden; A00 tagged 24.00-fps timing; A06 special-purpose; no invented 60-fps setA mode. fileciteturn3file2

### Flashbang — targeted static reverse engineering

The highest-value OIS task is to identify the actual MCU **without executing anything**. The search should be constrained to exact target source/config/vendor-file inventories for symbols such as `OIS_MCU`, `ois_mcu`, firmware names, module IDs, factory calibration structures, sine-test routines, gyro-gain tables, shift compensation, error/status reads and firmware-version fields. The generic `fimc_is_ois_fw_open()` provides known call-chain vocabulary—particularly `fimc_is_ois_fw_ver_copy()`—that can seed the static search. citeturn153458view0

The required OIS output is a provenance-bound structure:

```text
physical controller identity
    -> exact board/module binding
    -> firmware filename + hash + version layout
    -> transport/address
    -> reset/power prerequisites
    -> verified ID/version reads
    -> verified firmware update/load sequence
    -> gyro calibration source
    -> stabilization enable/disable/mode commands
    -> lens/shift/status telemetry
    -> self-test / sine-check sequence
    -> failure and reset recovery
```

No stage should be filled by analogy to another Galaxy model.

For HDR, Flashbang’s first target should be the exact remainder/call graph of 2L4 and 3M3 exposure programming at `f7194c1d…`, plus any target-specific setfile structures that bind WDR to actual modes. For 3J1 the control registers are already known; the next question is **transport semantics**: identify mode-table differences, CSI VC descriptors and receiver/ISP configuration when WDR is enabled. The decisive missing fact is whether long and short frames appear as multiple VCs, a multiplexed line/frame format, embedded metadata plus one image, or sensor-internal processing.

For the existing proprietary HAL static-analysis gap, Flashbang may continue read-only ELF analysis of exact DTK9/FUL1 binaries, especially constructor data reachable from `constructStaticInfo`, but the result must remain separate from kernel-source provenance. The prior audit already established that the constructors and high-speed/static-info routines exist while physical/logical ID mapping and exact CameraCharacteristics were not decoded. fileciteturn3file5

### Solarflare — native GPU EIS and HDR

Solarflare can progress without waiting for OIS protocol closure by implementing an **OIS-off** native EIS prototype. The capture contract should contain frame sequence number, V4L2 timestamp source, exposure start/time, frame duration, line-readout time, rolling-shutter skew, crop rectangle and sensor orientation. The motion side should contain timestamped gyro vectors, calibrated bias, mounting transform and uncertainty.

The initial stabilizer should be rotational only. For every output frame, integrate gyro samples over the exposure/readout period, calculate a row-dependent rotation, transform through camera intrinsics, and resample once. Optical flow can later refine low-frequency error and compensate timestamp/calibration residual. This architecture is independent of Samsung Android userspace and rests on standard V4L2/IIO/DRM/EGL primitives. citeturn245977search1turn245977search4turn245977search19

A minimal GPU pipeline is:

```text
V4L2 RAW/YUV DMA-BUF
   -> acquire fence
   -> EGLImage / supported GPU import
   -> lens correction + rolling-shutter EIS warp
   -> optional HDR alignment/fusion
   -> tone mapping / colour transform
   -> PipeWire/native-app DMA-BUF
   -> release fence
```

The target must probe actual supported FourCCs and modifiers. “DMA-BUF supported” does not mean every camera allocation can be imported directly by Panfrost. Modifier incompatibility must fall back cleanly to a compatible intermediate surface rather than silently corrupting frames. Modern Panfrost documents Mali-G76 support, but Nuxel’s old kernel makes this a target-specific integration gate. citeturn245977search2turn245977search19

Solarflare’s HDR sequence should begin with two ordinary sequential captures at fixed analogue gain where practical: one exposure protecting highlights, one exposing shadows. A three-frame bracket can follow after latency/motion qualification. Do not jump directly to 3J1 WDR until Onyx/Flashbang has resolved receiver representation; the same fusion engine can then consume either sequential frames or source-confirmed simultaneous exposures.

### Engineering status by work item

| Work item | Immediate verified implementation | Assumption-dependent | Local RE required | Physical qualification | External blocker |
|---|---|---|---|---|---|
| 3J1 WDR control abstraction | Yes, offline/disabled candidate | No | CSI/VC/ISP semantics | Yes | exact proprietary behaviour not needed for first native proof |
| 2L4 WDR enable | No | No | **Yes** | Yes | exact OSRC release provenance still blocked |
| 3P9 sensor HDR | No | No | Only if new exact source emerges | N/A until source proof | active source path currently negative |
| 3M3 sensor HDR | No | No | **Yes** | Yes | complete target function semantics unresolved |
| 4HA sensor HDR | No | No | Only if exact target evidence emerges | Yes | current source does not prove it |
| 4HA B05 | No | No | module/setA↔setB comparison | **Yes**, after read-only identity | module identity |
| OIS reset/resource plumbing | Yes, offline representation | Shared-controller topology only if clearly labelled inference | controller protocol | **Yes** | controller identity/firmware |
| OIS operational control | No | No | **Yes, major** | **Yes** | identity/protocol |
| EIS OIS-off | **Yes, design implementation** | timestamp correlation/calibration | No proprietary RE required | **Yes** | none |
| Hybrid OIS+EIS | No | Yes | OIS state/telemetry desirable | **Yes** | OIS protocol |
| sequential GPU HDR | **Yes, design implementation** | sensor response/noise model | No proprietary RE required | **Yes** | none |
| PipeWire/native exposure API | Yes | exact control ranges | no | Yes | none |
| Exact DTK9/FUL1 source diff | No | No | no local substitute sufficient | No | **official source archives unavailable** |

## External dependencies, physical qualification and final disposition

### Remaining external and local blockers

The **exact OSRC archive gate** requires evidence that was not found: an official or independently archived Samsung release listing tying SM-G975F and the relevant source package to DTK9 and FUL1; the actual archive filename; publication/release identifier; cryptographic checksum; and a demonstrable import relationship to a public mirror. Until then the public pinned commit is a source lineage, not `EXACT_PROVENANCE`.

The **OIS gate** requires actual controller identification and exact target protocol evidence. Minimum closure evidence is controller ID/version, verified read-only identity transaction, verified firmware identity/version format, power/reset sequence, mode/enable/disable commands, gyro calibration dependency, error/status semantics and calibration-storage mapping. No physical test should begin with guessed commands.

The **3J1 WDR gate** requires the missing downstream representation: receiver VC/data-type layout, ISP expectations, and whether two exposures are externally observable. The source register writes alone do not answer that.

The **2L4 and 3M3 HDR gates** require exact active exposure-control path inspection before any register writes are authorised.

The **4HA B05 gate** requires a read-only, checksum-validated unit EEPROM identification of the front auxiliary module/sensor variant followed by setA/setB global, PLL, MIPI, receiver, crop and power comparison. No EEPROM write is required or permitted. fileciteturn3file2

### Physical qualification programme

No source result in this report constitutes physical camera certification. Every newly enabled mode or control needs bounded hardware qualification after offline work is complete. Required measurements are native sensor cadence; frame-sequence continuity; CSI ECC/CRC/error counters; receiver overflow; exposure and gain bounds; actual frame interval versus PLL prediction; Bayer phase and crop; RAW black/saturation levels; buffer starvation; thermal stability; power transitions; suspend/resume; repeated stream-on/off; privacy/lifecycle behaviour; and deterministic rollback.

EIS qualification additionally requires camera↔gyro clock-offset measurement, timestamp jitter, gyro noise/bias drift, rolling-shutter correction residual, stabilised FOV/crop, geometric distortion, dropped-frame behaviour and GPU/DRAM bandwidth. Test OIS-off first; then OIS-only; only then hybrid.

HDR qualification needs a calibrated dynamic-range target, radiometrically linear RAW measurements, highlight clipping threshold, shadow SNR, motion/ghosting cases, flicker lighting and thermal sustained capture. 3J1 sensor-WDR must prove both exposure signals reach native userspace correctly before fusion quality is judged.

OIS qualification—after protocol closure—requires ID/version reads before writes, safe disable state, reset recovery, controlled lens response, stillness drift, sine/self-test only if exact commands are sourced, main/tele independent validation, temperature behaviour and proof that a controller failure leaves ordinary capture recoverable.

### Certification matrix

| Pillar / gate | Final status | Decisive finding |
|---|---|---|
| **Pillar I — exact DTK9/FUL1 Samsung OSRC provenance** | **`BLOCKED_EXTERNAL_SOURCE`** | No exact official archives, filenames, hashes or release listings recovered; pinned public source is strong lineage but not exact-release proof |
| **Pillar II-A — actual OIS hardware/controller** | **`UNRESOLVED`** | rev26 MCU routes/address/reset are source-backed; physical MCU identity, firmware and command protocol remain unknown |
| **Pillar II-B — native EIS design** | **`RESOLVED_WITH_DOCUMENTED_LIMITATIONS`** | complete Linux-native architecture established from V4L2/IIO/DMA-BUF/Panfrost primitives; calibration/performance remain physical |
| **Pillar II overall — stabilization** | **`RESOLVED_WITH_DOCUMENTED_LIMITATIONS`** for architecture, with OIS functional sub-gate unresolved | EIS can progress independently; OIS operational enablement cannot |
| **Pillar III — five-sensor HDR** | **`RESOLVED_WITH_DOCUMENTED_LIMITATIONS`** | 3J1 has source-confirmed WDR long/short controls; 3P9/4HA lack positive active dual-write proof; 2L4/3M3 need further exact-path closure |
| 2L4 HDR | `UNVERIFIED` for enablement | WDR predicate exists but exact active exposure protocol incomplete |
| 3P9 HDR | `SOURCE_CONFIRMED` negative for inspected active path | short write active; long WDR write commented |
| 3M3 HDR | `UNVERIFIED` | dual-value calculation known; complete write semantics unresolved |
| 3J1 HDR | `SOURCE_CONFIRMED` control path / `UNVERIFIED` downstream transport | `0x021E`, `0x0202`, `0x0226` active sequence established |
| 4HA HDR | `SOURCE_CONFIRMED` negative/incomplete active path | short write observed; no active long write in inspected sequence |
| 4HA B05 60 fps | `PHYSICAL_QUALIFICATION_REQUIRED` and identity-blocked | rev26 setA; setB mode may not belong to actual module |
| OIS physical certification | `PHYSICAL_QUALIFICATION_REQUIRED` | no hardware access or controller operation performed |
| EIS physical certification | `PHYSICAL_QUALIFICATION_REQUIRED` | clock sync, crop, image quality and performance unmeasured |
| HDR physical certification | `PHYSICAL_QUALIFICATION_REQUIRED` | dynamic range and motion behaviour unmeasured |
| Ordered-register baseline | `RESOLVED_WITH_DOCUMENTED_LIMITATIONS` | prior forensic result remains 4 loaded globals, 8 exact mode matches, 55 gaps, 7 4HA absent containers fileciteturn3file6 |
| Overall external-research execution | **`EXTERNAL_RESEARCH_COMPLETE_WITH_DOCUMENTED_LIMITATIONS`** | all three pillars pursued; external and physical blockers explicitly retained |
| Hardware/Q++ certification | **NOT CERTIFIED** | source research cannot substitute for physical qualification |

### Implementation handover disposition

**Onyx M22A:** proceed with source-pinned offline work, mode/capability metadata, packaging binding, 3J1 WDR candidate abstraction behind a disabled gate, OIS resource/reset representation, and preservation of every 4HA restriction. Do not invent OIS commands, do not enable 2L4/3M3 HDR without exact protocol closure, do not activate the commented 3P9 long-exposure code, and do not transplant setB B05.

**Flashbang:** highest priority is exact OIS MCU/firmware/protocol identification, followed by 3J1 CSI/VC WDR transport, exact 2L4 active WDR exposure sequence and the complete 3M3 exposure function. Secondary work is exact DTK9/FUL1 source provenance if an archived Samsung release can be found, plus bounded static HAL metadata analysis where it answers a specific unresolved advertisement question. No proprietary execution is needed or authorised.

**Solarflare:** native EIS and sequential HDR can proceed independently. Build on timestamped V4L2 + IIO data, line/rolling-shutter timing, camera calibration, DMA-BUF/EGL/Panfrost and PipeWire. Start with OIS disabled and ordinary source-authorised modes. Treat modern Mesa G76 support as architectural evidence, not proof of Nuxel 4.14 interoperability. Add hybrid OIS only after real controller state can be observed. Add 3J1 native WDR only after its dual-exposure transport is proved.

### Completeness audit

| Required audit question | Result |
|---|---|
| Are all three investigation pillars represented? | **YES** — OSRC provenance; OIS/EIS; five-sensor HDR |
| Are all five camera sensors covered independently? | **YES** — 2L4, 3P9, 3M3, 3J1, 4HA each have individual stabilization/HDR disposition |
| Are discovered technical findings in the report body? | **YES** — including 3J1 WDR registers, 3P9 commented long path, 4HA short-only observed path, 2L4 WDR predicate, OIS route/reset, EIS architecture and mode restrictions |
| Are supporting evidence and original-source URLs included? | **YES** — pinned GitHub URLs, Linux/Mesa/Khronos URLs and inline citations |
| Are uncertainties, negative findings and blockers documented? | **YES** — exact OSRC, OIS identity/protocol, 2L4/3M3 HDR tails, 3J1 CSI semantics, 4HA B05 and all physical gates remain explicit |
| Is implementation handover complete? | **YES** — Onyx, Flashbang and Solarflare scopes distinguish immediately implementable, inference-dependent, RE-dependent, physical and external blockers |
| Can the investigation be consumed without a separate generated document? | **YES** — this inline report is the sole deliverable; no substantive finding has been delegated to a generated attachment |

**Final disposition:** `PRIOR_REPORT_RECONCILIATION=COMPLETE`; `PILLAR_I=BLOCKED_EXTERNAL_SOURCE`; `PILLAR_II=RESOLVED_WITH_DOCUMENTED_LIMITATIONS` with the OIS functional controller sub-gate `UNRESOLVED`; `PILLAR_III=RESOLVED_WITH_DOCUMENTED_LIMITATIONS`; `EXECUTION=EXTERNAL_RESEARCH_COMPLETE_WITH_DOCUMENTED_LIMITATIONS`; `PHYSICAL_CERTIFICATION=NOT_PERFORMED`; `Q++=NOT_CERTIFIED`.

The major new external-source result is the S5K3J1 WDR path: at the exact pinned public commit, Samsung’s driver source actively controls WDR with `0x021E`, short exposure with `0x0202`, and long exposure with `0x0226`. The major negative result is equally useful: 3P9’s analogous long-exposure write is commented out, and 4HA’s inspected active path writes only the ordinary short coarse integration. The major unresolved hardware result remains the OIS MCU: its rev26 routing, address and reset are known, while its physical identity and register/firmware protocol are still not publicly proven. No evidence found in this investigation justifies crossing those boundaries.



# Public-Source Technical Research Report: Native Linux Camera Support for Samsung Exynos 9820 (Galaxy S10+ / beyond2lte)

**Prepared for:** Nuxel project — native Linux camera driver development
**Scope:** Read-only public-source investigation. No hardware access, flashing, or execution performed or recommended.
**Date:** 2026-12-26

---

## 1. Executive findings

The single most important finding of this investigation is a **provenance gap**, not a camera-architecture gap: the project's own repository (`github.com/illdynamics/nuxel`), its three pinned reference commits, and the specific `LineageOS/android_kernel_samsung_exynos9820` mirror named in the source documents **could not be located or verified anywhere in the public record** across roughly 70 search and fetch operations by four independent research passes. This does not prove they don't exist — they may be private, unindexed, very recently created, or named slightly differently — but it means **none of the "previous engineering findings" in the supplied reference document could be independently corroborated against a real, inspectable source tree** in this session. Every specific claim carried over from that document (123 setfile identifiers, 71 operational configurations, "eight native mode tables have exact ordered register matches," etc.) remains **UNVERIFIED** by this pass, not because it's implausible, but because the underlying repository was not reachable.

Separately from that provenance problem, several technical sub-questions do have real public answers:

- **OIS**: Samsung's own public CamCyclopedia article confirms the general architecture class (gyro → MCU → driver IC → VCM), but no register-level, I2C-address, or firmware detail for this device's actual OIS controller is publicly available. The AK7375 actuator has a real mainline Linux driver, but it is autofocus-only (no OIS) and was written for Intel IPU3 hardware, not Samsung/Exynos — there is no confirmed link between that driver and this phone.
- **EIS**: A fully native, non-Samsung EIS architecture (IIO gyro + V4L2 timestamps + Panfrost/Mesa GPU warp + EGL/DMA-BUF zero-copy) is well-supported by public documentation as individually-composable building blocks. No single existing open-source project combines them end-to-end for this purpose; Gyroflow is the closest architectural precedent (as a reference for the math, not as reusable driver code).
- **HDR**: No public evidence — datasheet, Samsung marketing, or kernel source — attributes native sensor-level HDR/WDR/staggered-exposure capability to any of the five sensors in this phone. Samsung's own "staggered-HDR" marketing push begins with the ISOCELL GN2 (2021), two sensor generations later. The only realistic native path is software/GPU exposure-fusion HDR (architecture (c) below), which is sensor-agnostic and requires no proprietary firmware.
- **PDAF**: Could not be confirmed per-sensor with a citable source in this pass; Samsung's relevant Dual Pixel press release exists but its body text wasn't accessible to confirm which exact sensor model it names.
- **Kernel/camera driver paths**: None of the specific file paths named in the brief (`fimc-is-cis-2l4`, `fimc-is-device-ois-mcu`, `exynos9820-beyond2lte`, etc.) were located in any publicly reachable repository during this pass.

None of this means the underlying engineering is wrong — it means this research pass, working from public search tools alone, hit a hard wall around **private/unindexed source material** that the original "previous engineering findings" document appears to have had access to (direct GitHub code search, or the Nuxel repo itself, or Samsung's interactive OSRC search) that these tools could not reach the same way.

---

## 2. Sources actually inspected

Verified/fetched (content actually retrieved, not just a search snippet):

- `opensource.samsung.com/index.jsp` — confirmed the OSRC site exists and has a release-search mechanism; could not run the interactive search itself.
- `codebrowser.dev/linux/linux/drivers/media/i2c/ak7375.c.html` and a kernel mirror (`tangled.org/tjh.dev/kernel`) — confirmed the mainline AK7375 driver's actual register-level behavior.
- `lore.kernel.org` — the AK7375 devicetree vendor-prefix patch thread (Intel submission), and Michael Riesch's unmerged RFC "media: v4l2-ctrls: add controls for complex lens controller devices."
- `docs.mesa3d.org/drivers/panfrost.html` — Mali-G76/Panfrost API support matrix.
- `docs.kernel.org` (FIMC admin guide; dma-buf exchange docs).
- Samsung's public CamCyclopedia OIS article (`r2.community.samsung.com`).
- Samsung ISOCELL 3P9 and GN2 "staggered-HDR" press releases (`news.samsung.com`).
- `dev.to` Gyroflow EIS pipeline writeup; FOSDEM 2026 libcamera software-ISP slides; `gitlab.freedesktop.org/camera/libcamera-softisp`.
- ecosyste.ms metadata pages for two unofficial exynos9820 kernel mirrors (`gorhanhee/android_kernel_samsung_exynos9820`, `CruelKernel/samsung-exynos9820`).

Searched but **not resolved to a confirmed, inspectable source** (listed explicitly so these gaps aren't silently dropped):

- `github.com/illdynamics/nuxel` and all three pinned commit hashes.
- `github.com/LineageOS/android_kernel_samsung_exynos9820` under that exact path.
- Any Wayback Machine snapshot of opensource.samsung.com for G975F/beyond2lte builds.
- Any file matching `fimc-is-cis-2l4`, `fimc-is-cis-3p9`, `fimc-is-cis-3m3`, `fimc-is-cis-3j1`, `fimc-is-cis-4ha`, `fimc-is-device-module`, `fimc-is-device-ois`, `fimc-is-device-ois-mcu`, `fimc-is-actuator-ak737`, or `exynos9820-beyond2lte` device tree.
- A public Samsung datasheet for any of the five sensors (S5K2L4, S5K3P9, S5K3M3, S5K3J1, S5K4HA).
- Confirmation of PDAF support tied to a specific sensor model by exact citation.

---

## 3. Samsung source provenance investigation

**Target releases:** G975FXXS9DTK9, G975FXXSEFUL1 (SM-G975F firmware generations)

| Item | Status | Evidence classification |
|---|---|---|
| Official OSRC release identifiers for either build | Not found | **UNVERIFIED** |
| Publication dates, archive filenames, checksums | Not found | **UNVERIFIED** |
| Wayback Machine snapshots of these specific release pages | Not found via available query methods | **BLOCKED_EXTERNAL_SOURCE** |
| `opensource.samsung.com` site existence and search function | Confirmed reachable; interactive keyword search could not be executed by the fetch tool | **SOURCE_CONFIRMED** (site exists) / **BLOCKED_EXTERNAL_SOURCE** (search itself) |
| `github.com/LineageOS/android_kernel_samsung_exynos9820` | Not found under this exact path; one unverified aggregator-site title referenced it but could not be independently confirmed | **UNVERIFIED** |
| Unofficial public exynos9820 kernel mirrors | Two found and metadata-inspected: `CruelKernel/samsung-exynos9820` (unified S10/Note10 tree, 107★/290 forks) and `gorhanhee/android_kernel_samsung_exynos9820` (22★/9 forks, KernelSU-patched). Neither's metadata mentioned Samsung OSRC provenance or camera/fimc-is paths. | **CORROBORATED_SOURCE** (mirrors exist) / **UNVERIFIED** (provenance, camera content) |
| Camera driver file paths (`fimc-is-cis-*`, `fimc-is-device-*`, `fimc-is-actuator-ak737`, `exynos9820-beyond2lte` DTS) | None located in any reachable repository | **UNVERIFIED** |
| `github.com/illdynamics/nuxel` | Not found under any search strategy tried | **UNVERIFIED** |
| Three pinned commit hashes (`f7194c1d...`, `7be9007784...`, `3dce74b1...`) | None resolve to any indexed commit, repo, or reference | **UNVERIFIED** |
| DTK9 vs FUL1 camera driver diff | Not assessable — neither archive nor driver files located | **BLOCKED_EXTERNAL_SOURCE** |

**Note on methodology limits:** this investigation used web search and page-fetch tools, not GitHub's code-search API or an interactive OSRC keyword search. Both of those would be materially better suited to resolving the above gaps than general web search was. This is flagged as a concrete next step (Section 9) rather than treated as proof of non-existence.

---

## 4. OIS controller and hardware investigation

### 4.1 Mainline AK7375 driver (`drivers/media/i2c/ak7375.c`)

**SOURCE_CONFIRMED.** A real, mainline-adjacent V4L2 subdevice driver exists for the AK7375 voice-coil-motor lens actuator:

- Exposes `V4L2_CID_FOCUS_ABSOLUTE`, 0–4095 (12-bit).
- Writes the focus position as two bytes to register `0x00` (auto-increment into `0x01`).
- Register `0x02` is power control: `0x00` = active, `0x40` = standby.
- Devicetree compatible string: `"asahi-kasei,ak7375"`. No `ak7371` binding exists anywhere in the mainline tree.
- Origin: submitted by an Intel engineer for **IPU3-based** (Intel) camera hardware — not Samsung/Exynos. It has since propagated into many generic kernel mirrors (Android, ChromeOS/BMC trees) simply because it's a widely-reused upstream driver, not because it was adopted for this device specifically.

**Critical caveat, directly per your research boundary:** this driver is **autofocus only**. It contains no gyroscope input, no tilt/shift register, no OIS-enable bit, and no stabilization logic of any kind. **There is no public evidence that the S10+'s actual OIS actuator uses this exact chip, this exact register map, or is even an AKM part** rather than, e.g., an ON Semiconductor LC898124/LC898122-family combined AF+OIS driver IC (a different vendor's part that also turned up in search as a generic alternative, with no device-specific confirmation either). **Do not assume AK7375 register compatibility with this device's OIS controller — this would be exactly the kind of unsupported cross-device protocol assumption your brief prohibits.**

### 4.2 Samsung fimc-is / camerafw OIS MCU source

**UNVERIFIED / not publicly documented.** No `fimc-is-device-ois.c`, `fimc-is-device-ois-mcu.c`, I2C address list, or firmware-version-check logic for the Exynos9820/S10+ camera subsystem was located in any publicly reachable mirror. Samsung's Exynos9820-generation camera HAL/firmware stack appears to exist publicly, where it exists at all, only as closed or minimally-stripped GPL kernel dumps that do not expose this level of detail to general web search. This is a genuine gap, not a negative finding about the silicon.

### 4.3 General OIS architecture (conceptual, not register-level)

**SOURCE_CONFIRMED** at a conceptual level only. Samsung's own public CamCyclopedia article describes the general architecture: a MEMS gyro sensor collects shake samples and sends them to the AP or an OIS MCU, which sends a target signal to the OIS driver chip that moves the lens or prism. It further explains that Galaxy devices use a Voice Coil Motor actuator driven by Lorentz force, with the driver running at 30 kHz, and a "ball guide" constrains lens motion to X/Y/Z axes limiting tilt to under 0.2 degrees, with wide cameras using lens-shift OIS and folded zoom cameras using prism-tilt OIS. This confirms the architecture *class* — it is marketing-level documentation and gives no I2C addresses, register values, or firmware specifics usable in a driver.

### 4.4 Upstream V4L2 OIS control convention

**SOURCE_CONFIRMED (absence).** No merged upstream convention exists for OIS lens control. The closest related work is an unmerged RFC v2 from April 2023 proposing V4L2 controls for complex multi-lens-group actuators (focus/zoom position, speed, calibration) — it explicitly does **not** add OIS controls, and remains under review with open design questions. **Conclusion: Nuxel's OIS driver, whatever it controls, would need a custom/vendor-private V4L2 control range — there is nothing to subclass from mainline.**

### 4.5 Per-sensor OIS capability matrix

| Sensor | Role | OIS present (per project brief) | Independently re-verified against a primary Samsung spec sheet in this pass |
|---|---|---|---|
| S5K2L4 | Rear main | Yes | Not re-confirmed (no datasheet located) |
| S5K3M3 | Rear telephoto | Yes | Not re-confirmed |
| S5K3P9 | Rear ultrawide | No | Not re-confirmed |
| S5K3J1 | Front main | No | Not re-confirmed |
| S5K4HA | Front auxiliary | No | Not re-confirmed |

### 4.6 Firmware/calibration dependency matrix

Not establishable from public sources in this pass — no OIS MCU firmware version-check logic or calibration-blob format was located. **BLOCKED_EXTERNAL_SOURCE.**

### 4.7 Safe fallback and rollback considerations

Since no register-level OIS protocol for this device is publicly confirmed, the only safe engineering posture is: **treat OIS as a stretch goal gated entirely on acquiring the actual proprietary driver source** (e.g., via a legitimately obtained GPL kernel dump, if one exists, rather than assumption-based register writes). No speculative writes should be attempted against unconfirmed register addresses, consistent with your stated boundaries.

---

## 5. Native EIS architecture

This is the strongest, best-supported section of the investigation — because it deliberately does not depend on Samsung's proprietary camera stack at all.

**Pipeline (all pieces individually source-confirmed as public, composable building blocks):**

1. **Gyroscope sampling** — Linux IIO subsystem, with per-sample hardware or software timestamping (precedent: `inv_icm42600` driver's timestamping work on the kernel mailing list). Generic, vendor-agnostic; works regardless of which specific IMU part the S10+ uses (not confirmed in this pass).
2. **Frame timestamp correlation** — standard V4L2 buffer timestamps on the capture side.
3. **Orientation integration** — per Gyroflow's documented pipeline: gyro samples (200Hz–8kHz) and frames (30/60fps) run at different rates so timestamps must align precisely, and a 10ms offset can reverse the correction direction. Integrating angular velocity gives per-frame orientation as a quaternion/rotation matrix; integration drift can be corrected via optical flow; a smoothing filter trades hand-shake suppression against panning lag, after which each frame is rotated/warped by the delta between smoothed and raw orientation, cropping the result.
4. **GPU-assisted warp** — the Mali-G76 (Bifrost-generation) under mainline Panfrost/Mesa supports **OpenGL ES 3.1, OpenGL 3.1, Vulkan 1.3, and OpenCL 3.0** (via Rusticl, gated behind a build flag). GLES 3.1 inherently includes compute shaders, so a compute-shader warp kernel is architecturally viable; the Mesa docs page doesn't name "compute shaders" explicitly but the API level implies it.
5. **Zero-copy camera→GPU path** — `EGL_EXT_image_dma_buf_import` (standard Khronos extension) lets a V4L2-exported dma-buf frame be imported directly as an `EGLImage` for GPU texture sampling, avoiding a CPU copy; this rides on the kernel's standard cross-subsystem dma-buf sharing model.

**Existing precedent:** the **libcamera software-ISP** project (`gitlab.freedesktop.org/camera/libcamera-softisp`, discussed at FOSDEM 2026) is the most relevant active upstream effort for building a from-scratch raw-camera Linux pipeline without a vendor ISP — good architectural precedent for Nuxel's broader camera stack, not EIS-specific. **Gyroflow** is the strongest precedent specifically for the stabilization math, but it is a post-processing tool; its orientation-integration/smoothing/warp logic would need adaptation into a real-time V4L2/EGL pipeline. **No existing postmarketOS/PINE64 project doing real-time gyro-based EIS was found** — this is a gap in available prior art, meaning Nuxel's EIS implementation would likely be genuinely novel rather than a port of something that already exists.

**Distinguishing Samsung's original implementation from this proposal:** everything in this section is an **independently designed native Linux alternative**, not a reverse-engineering of Samsung's actual EIS code (which was not located publicly, per Section 4.2's camerafw gap).

---

## 6. Five-sensor HDR investigation

### 6.1 Per-sensor evidence table

| Sensor | Public HDR evidence (Y/N) | Detail |
|---|---|---|
| S5K2L4 (rear main) | **N** | No datasheet or kernel reference to WDR/HDR register writes found; only generic Samsung marketing on dual-pixel AF |
| S5K3P9 (rear ultrawide) | **N** | Samsung's own product description covers only resolution, size, and EIS — no WDR/HDR mentioned |
| S5K3M3 (rear telephoto) | **N** | No datasheet found; only third-party spec aggregators (resolution/pixel size, no HDR claims) |
| S5K3J1 (front main) | **N** | No datasheet found; only generic spec-catalog listings |
| S5K4HA (front auxiliary) | **N** | No datasheet found |

**No kernel source** (searched for `cis_set_wdr`, `cis_set_hdr`, `cis_set_exposure_time` combined with each sensor name, across LineageOS/unofficial exynos9820 mirrors) attributing HDR-related register writes to any of these five specific sensors was located. Only generic Exynos `fimc-is`/`fimc-isp`/`mipi-csis` framework files turned up — framework code, not sensor-specific driver code for these part numbers.

**Important context:** Samsung's own "staggered-HDR" marketing — Samsung's new 50-Megapixel Camera Sensor Supports Staggered HDR, described as using what Samsung bills as staggered-HDR, which uses rolling shutters to capture different exposures — begins with the **ISOCELL GN2** (announced Feb 2021), roughly two sensor generations after the S10+'s 2018–2019-era parts. This is a meaningful negative signal: Samsung did not market staggered/native HDR capability for this sensor generation at all.

**Caveat on absence-of-evidence:** Samsung's camera HAL firmware blobs are closed and were not searchable in this pass; absence of a public datasheet or driver reference is evidence of absence *in the public record*, not proof the silicon itself has zero multi-exposure readout capability. This should be treated as **UNVERIFIED**, not as a confirmed negative.

**Explicit anti-pattern flagged per your brief:** no AEB-labeled factory test tables, DRAM test sections, or super-slow-motion burst modes were treated as HDR evidence in this assessment — consistent with your instruction not to conflate those with proven HDR support.

### 6.2 Three HDR architectures

1. **Native sensor HDR** (on-chip multi-exposure/staggered/DOL readout) — requires the capability to be designed into the sensor silicon itself. Documented for Samsung's GN2-and-later generation; **no such documentation exists for this phone's sensor generation**. Should be assumed **absent** absent further evidence.
2. **ISP-based HDR** — requires Samsung's proprietary Exynos ISP firmware blob to fuse exposures or tone-map in dedicated hardware. Without that firmware and its calibration data (neither of which is public), this path is **not practically reproducible** in a from-scratch native Linux stack.
3. **Software/GPU exposure-fusion HDR** — capture a standard V4L2 exposure-bracketed sequence (no special sensor mode required), then align and blend with Mertens-style exposure fusion. This is a well-established, fully open technique (implemented in mainline OpenCV's own HDR tutorial, and in multiple standalone open-source `exposure_fusion` implementations) that requires no vendor firmware at all.

### 6.3 Recommendation

**Architecture (c) — software exposure bracketing plus GPU-side exposure fusion — is the only path realistically achievable without proprietary Samsung microcode.** It should be labeled explicitly as "computational HDR via bracketing" in any user-facing documentation or code comments, not "sensor HDR" or "ISP HDR," since — consistent with your instruction — **it does not increase per-pixel captured dynamic range, only perceived dynamic range via multi-frame fusion and tone mapping.**

---

## 7. Verified interface, function and source-reference matrices

| Component | Source | Verified detail | Classification |
|---|---|---|---|
| AK7375 focus control | `drivers/media/i2c/ak7375.c` (mainline, via codebrowser.dev / tangled.org mirror) | `V4L2_CID_FOCUS_ABSOLUTE` 0–4095; register `0x00`/`0x01` = position; register `0x02`: `0x00`=active, `0x40`=standby | **SOURCE_CONFIRMED** (driver exists) / **IMPLEMENTATION_INFERENCE** (applicability to this device, unconfirmed) |
| AK7375 devicetree binding | lore.kernel.org patch thread | compatible = `"asahi-kasei,ak7375"`; only `reg` (I2C address) property documented, no detailed register map in binding doc | **SOURCE_CONFIRMED** |
| OIS V4L2 control convention | lore.kernel.org RFC thread (Riesch, Apr 2023) | Unmerged; focus/zoom controls only, no OIS controls proposed | **SOURCE_CONFIRMED** (absence of standard) |
| Mali-G76/Panfrost API support | docs.mesa3d.org | OpenGL ES 3.1, OpenGL 3.1, Vulkan 1.3, OpenCL 3.0 (via Rusticl, build-flag gated) | **SOURCE_CONFIRMED** |
| EGL dma-buf import | Khronos EGL_EXT_image_dma_buf_import registry text | Standard extension for zero-copy dma-buf→EGLImage import | **SOURCE_CONFIRMED** |
| Samsung OIS architecture (conceptual) | Samsung CamCyclopedia (r2.community.samsung.com) | Gyro→MCU→driver IC→VCM; 30kHz driver rate; <0.2° tilt limit via ball guide; lens-shift (wide) vs prism-tilt (folded zoom) | **SOURCE_CONFIRMED** (conceptual only) |
| Staggered-HDR (Samsung) | news.samsung.com (GN2 announcement) | Rolling-shutter-based multi-exposure capture, GN2-and-later only | **SOURCE_CONFIRMED** (for GN2, not this device) |
| Unofficial exynos9820 kernel mirrors | ecosyste.ms metadata for CruelKernel and gorhanhee forks | Exist, active, but no confirmed OSRC provenance or camera-path content | **CORROBORATED_SOURCE** (existence only) |

---

## 8. Native implementation recommendations

**Kernel and sensor driver development:**
- Treat every sensor-mode table, register match, and setfile-count figure in the existing reference document as **UNVERIFIED** until the actual Nuxel repository or an equivalent source tree can be directly code-searched (not just web-searched) — this is the single highest-priority reconciliation item (Section 9).
- Do not adopt the AK7375 register map for an OIS driver on this device; it is AF-only and from unrelated (Intel) hardware. If an OIS driver is built, it must be derived from the actual on-device controller's behavior, not borrowed from this part.
- EIS should be built as a from-scratch native implementation using IIO + V4L2 + Panfrost/Mesa + EGL/DMA-BUF, since no existing project provides this end-to-end already.
- HDR should target software/GPU exposure-fusion exclusively; do not pursue native-sensor or ISP-firmware HDR paths absent new evidence.

**Additional source and static analysis:**
- The Samsung camerafw/fimc-is OIS MCU and sensor HDR register tables remain unresolved — closing this gap requires either a legitimately obtained GPL source dump specific to this device, or direct inspection of whatever private source tree the original reference document was built from.
- PDAF per-sensor attribution needs a direct fetch of Samsung's Dual Pixel press release body (not just its title) to resolve.

**GPU and application integration:**
- The Panfrost/Mesa capability set (GLES 3.1 compute, Vulkan 1.3, OpenCL 3.0 via Rusticl) is sufficient for both EIS warp and HDR exposure-fusion compute workloads — no GPU-side capability gap was identified.
- DMA-BUF/EGL zero-copy integration is standard and requires no new kernel work beyond what any V4L2-capable camera stack already needs.

---

## 9. Remaining external dependencies

- **Direct access to `github.com/illdynamics/nuxel`** (or confirmation of its correct name/location) — this single item would resolve the majority of open questions in this report, since it's the presumed source of the original reference document's detailed findings.
- **GitHub code search** (rather than general web search) across exynos9820 kernel mirrors, to actually locate `fimc-is-cis-*` and related files if they exist in a mirror this pass didn't inspect deeply enough.
- **Interactive opensource.samsung.com keyword search** for the DTK9/FUL1 build strings — not executable by the fetch tooling used here.
- **Samsung's Dual Pixel press release full text** to settle PDAF-per-sensor attribution.
- **Any legitimately obtained GPL source dump** specific to this device's camerafw/fimc-is stack, to resolve OIS MCU and sensor HDR register-level questions that appear to not be public in any other form.

---

## 10. Physical qualification requirements

Per your research boundaries, none of the following were performed or recommended as part of this pass, but are flagged as necessary before any native implementation could be considered validated:

- Confirmation of the actual OIS controller IC installed in retail units of this device (cannot be determined from public documentation alone).
- Streaming validation of any mode claimed "board-matched" in the original reference document, since static source equivalence does not establish successful physical streaming.
- S5K4HA-B05 1632×1224@60FPS exact module-revision compatibility — **no public evidence was found either way in this pass**; its restricted status per the original document should be retained unchanged.
- Any OIS/EIS/HDR feature validated only against the architectures proposed above would need on-device verification before being considered functional, not just "implementable."

---

## 11. Engineering handover

### Kernel and sensor driver development
- Do not proceed with OIS register writes against the AK7375 map — not source-confirmed for this hardware.
- Build EIS natively using IIO + V4L2 + Panfrost + EGL/DMA-BUF; no existing driver to adapt.
- Treat all specific sensor-mode/register claims from the prior reference document as needing re-verification against an actual inspectable source tree.

### Additional source and static analysis
- Highest-priority open item: resolve the Nuxel repository / pinned-commit provenance gap.
- Second priority: locate (via code search, not web search) any `fimc-is-*` camera files in unofficial exynos9820 mirrors.
- Third priority: fetch Samsung's Dual Pixel press release in full for PDAF attribution.

### GPU and application integration
- Proceed with Panfrost/Mesa-based compute for both EIS warp and HDR fusion — capability is confirmed sufficient.
- Build the EGL/DMA-BUF zero-copy path as a standard component; no device-specific blocker identified.

---

## 12. Final research disposition

| Research area | Disposition |
|---|---|
| A — Samsung kernel source provenance | **Blocked by unavailable external evidence** (DTK9/FUL1 archives, Nuxel repo, and LineageOS mirror all unreachable by public search in this pass) |
| B.1 — OIS | **Resolved with documented limitations** (architecture class confirmed conceptually; register-level detail unverified; AK7375 explicitly disqualified as a compatible reference) |
| B.2 — EIS | **Resolved** (full architecture is source-backed as composable public building blocks; implementation itself would be novel) |
| C — HDR (5 sensors) | **Resolved with documented limitations** (no native/ISP HDR evidence for any sensor; software/GPU fusion identified as the only viable native path) |
| Autofocus/PDAF | **Unresolved** (per-sensor PDAF attribution not citable in this pass) |
| Nuxel repo / reference-doc reconciliation | **Blocked by unavailable external evidence** |

**Overall:** this investigation is complete as a public-source research pass, but it surfaces a dependency the original brief did not anticipate: **the project's own prior work product (the Nuxel repo and its reference document's underlying source tree) is not independently reachable through the tools available here.** Closing that gap — by providing direct repository access, exporting the relevant source files, or running an interactive OSRC/GitHub code search — would very likely resolve most of what's marked UNVERIFIED or BLOCKED_EXTERNAL_SOURCE above, since those items plausibly exist, just not somewhere general web search could find them.





I can help with public-source research into native Linux camera support for the Galaxy S10+/Exynos 9820, within the read-only, no-hardware-access scope you've described. This is legitimate hobbyist/mainline-Linux driver work (same territory as postmarketOS, LineageOS kernel work, Panfrost, etc.), and I'll stick to publicly documented material.

A couple of practical notes before I dive in:

- **Scale**: this is a genuinely large multi-part investigation (kernel provenance, OIS/EIS, HDR across 5 sensors, autofocus/PDAF, plus reconciliation with your existing doc). I'll run this as an extensive research pass with many searches/fetches across kernel source trees, Samsung's OSRC, public mirrors, and kernel mailing lists.
- **Output**: per your delivery requirement, I will NOT create a separate file — I'll give you the complete report as one markdown codeblock directly in my reply, self-contained and ready to paste into a local `.md` file.
- **Honesty about limits**: some of what your doc wants (exact register-level sensor firmware behavior, OIS controller protocols, proprietary setfile contents) may simply not be publicly documented anywhere — Samsung's camera HAL/firmware for this generation is largely closed, and I'll say so explicitly rather than inferring values, consistent with your evidence-classification system.

Let me start the investigation.

I'll dispatch parallel research agents for the independent areas, then reconcile and compile.

All four research threads are back. The headline finding is significant: the Nuxel repository, the three pinned commit hashes, and the LineageOS exynos9820 kernel mirror named in your source documents could not be verified as existing anywhere in the public record across ~70 search/fetch calls. I'll compile the full report now, being explicit about that.

Here's the complete report as one markdown codeblock, ready to paste into a local file.

```markdown
# Public-Source Technical Research Report: Native Linux Camera Support for Samsung Exynos 9820 (Galaxy S10+ / beyond2lte)

**Prepared for:** Nuxel project — native Linux camera driver development
**Scope:** Read-only public-source investigation. No hardware access, flashing, or execution performed or recommended.
**Date:** 2026-12-26

---

## 1. Executive findings

The single most important finding of this investigation is a **provenance gap**, not a camera-architecture gap: the project's own repository (`github.com/illdynamics/nuxel`), its three pinned reference commits, and the specific `LineageOS/android_kernel_samsung_exynos9820` mirror named in the source documents **could not be located or verified anywhere in the public record** across roughly 70 search and fetch operations by four independent research passes. This does not prove they don't exist — they may be private, unindexed, very recently created, or named slightly differently — but it means **none of the "previous engineering findings" in the supplied reference document could be independently corroborated against a real, inspectable source tree** in this session. Every specific claim carried over from that document (123 setfile identifiers, 71 operational configurations, "eight native mode tables have exact ordered register matches," etc.) remains **UNVERIFIED** by this pass, not because it's implausible, but because the underlying repository was not reachable.

Separately from that provenance problem, several technical sub-questions do have real public answers:

- **OIS**: Samsung's own public CamCyclopedia article confirms the general architecture class (gyro → MCU → driver IC → VCM), but no register-level, I2C-address, or firmware detail for this device's actual OIS controller is publicly available. The AK7375 actuator has a real mainline Linux driver, but it is autofocus-only (no OIS) and was written for Intel IPU3 hardware, not Samsung/Exynos — there is no confirmed link between that driver and this phone.
- **EIS**: A fully native, non-Samsung EIS architecture (IIO gyro + V4L2 timestamps + Panfrost/Mesa GPU warp + EGL/DMA-BUF zero-copy) is well-supported by public documentation as individually-composable building blocks. No single existing open-source project combines them end-to-end for this purpose; Gyroflow is the closest architectural precedent (as a reference for the math, not as reusable driver code).
- **HDR**: No public evidence — datasheet, Samsung marketing, or kernel source — attributes native sensor-level HDR/WDR/staggered-exposure capability to any of the five sensors in this phone. Samsung's own "staggered-HDR" marketing push begins with the ISOCELL GN2 (2021), two sensor generations later. The only realistic native path is software/GPU exposure-fusion HDR (architecture (c) below), which is sensor-agnostic and requires no proprietary firmware.
- **PDAF**: Could not be confirmed per-sensor with a citable source in this pass; Samsung's relevant Dual Pixel press release exists but its body text wasn't accessible to confirm which exact sensor model it names.
- **Kernel/camera driver paths**: None of the specific file paths named in the brief (`fimc-is-cis-2l4`, `fimc-is-device-ois-mcu`, `exynos9820-beyond2lte`, etc.) were located in any publicly reachable repository during this pass.

None of this means the underlying engineering is wrong — it means this research pass, working from public search tools alone, hit a hard wall around **private/unindexed source material** that the original "previous engineering findings" document appears to have had access to (direct GitHub code search, or the Nuxel repo itself, or Samsung's interactive OSRC search) that these tools could not reach the same way.

---

## 2. Sources actually inspected

Verified/fetched (content actually retrieved, not just a search snippet):

- `opensource.samsung.com/index.jsp` — confirmed the OSRC site exists and has a release-search mechanism; could not run the interactive search itself.
- `codebrowser.dev/linux/linux/drivers/media/i2c/ak7375.c.html` and a kernel mirror (`tangled.org/tjh.dev/kernel`) — confirmed the mainline AK7375 driver's actual register-level behavior.
- `lore.kernel.org` — the AK7375 devicetree vendor-prefix patch thread (Intel submission), and Michael Riesch's unmerged RFC "media: v4l2-ctrls: add controls for complex lens controller devices."
- `docs.mesa3d.org/drivers/panfrost.html` — Mali-G76/Panfrost API support matrix.
- `docs.kernel.org` (FIMC admin guide; dma-buf exchange docs).
- Samsung's public CamCyclopedia OIS article (`r2.community.samsung.com`).
- Samsung ISOCELL 3P9 and GN2 "staggered-HDR" press releases (`news.samsung.com`).
- `dev.to` Gyroflow EIS pipeline writeup; FOSDEM 2026 libcamera software-ISP slides; `gitlab.freedesktop.org/camera/libcamera-softisp`.
- ecosyste.ms metadata pages for two unofficial exynos9820 kernel mirrors (`gorhanhee/android_kernel_samsung_exynos9820`, `CruelKernel/samsung-exynos9820`).

Searched but **not resolved to a confirmed, inspectable source** (listed explicitly so these gaps aren't silently dropped):

- `github.com/illdynamics/nuxel` and all three pinned commit hashes.
- `github.com/LineageOS/android_kernel_samsung_exynos9820` under that exact path.
- Any Wayback Machine snapshot of opensource.samsung.com for G975F/beyond2lte builds.
- Any file matching `fimc-is-cis-2l4`, `fimc-is-cis-3p9`, `fimc-is-cis-3m3`, `fimc-is-cis-3j1`, `fimc-is-cis-4ha`, `fimc-is-device-module`, `fimc-is-device-ois`, `fimc-is-device-ois-mcu`, `fimc-is-actuator-ak737`, or `exynos9820-beyond2lte` device tree.
- A public Samsung datasheet for any of the five sensors (S5K2L4, S5K3P9, S5K3M3, S5K3J1, S5K4HA).
- Confirmation of PDAF support tied to a specific sensor model by exact citation.

---

## 3. Samsung source provenance investigation

**Target releases:** G975FXXS9DTK9, G975FXXSEFUL1 (SM-G975F firmware generations)

| Item | Status | Evidence classification |
|---|---|---|
| Official OSRC release identifiers for either build | Not found | **UNVERIFIED** |
| Publication dates, archive filenames, checksums | Not found | **UNVERIFIED** |
| Wayback Machine snapshots of these specific release pages | Not found via available query methods | **BLOCKED_EXTERNAL_SOURCE** |
| `opensource.samsung.com` site existence and search function | Confirmed reachable; interactive keyword search could not be executed by the fetch tool | **SOURCE_CONFIRMED** (site exists) / **BLOCKED_EXTERNAL_SOURCE** (search itself) |
| `github.com/LineageOS/android_kernel_samsung_exynos9820` | Not found under this exact path; one unverified aggregator-site title referenced it but could not be independently confirmed | **UNVERIFIED** |
| Unofficial public exynos9820 kernel mirrors | Two found and metadata-inspected: `CruelKernel/samsung-exynos9820` (unified S10/Note10 tree, 107★/290 forks) and `gorhanhee/android_kernel_samsung_exynos9820` (22★/9 forks, KernelSU-patched). Neither's metadata mentioned Samsung OSRC provenance or camera/fimc-is paths. | **CORROBORATED_SOURCE** (mirrors exist) / **UNVERIFIED** (provenance, camera content) |
| Camera driver file paths (`fimc-is-cis-*`, `fimc-is-device-*`, `fimc-is-actuator-ak737`, `exynos9820-beyond2lte` DTS) | None located in any reachable repository | **UNVERIFIED** |
| `github.com/illdynamics/nuxel` | Not found under any search strategy tried | **UNVERIFIED** |
| Three pinned commit hashes (`f7194c1d...`, `7be9007784...`, `3dce74b1...`) | None resolve to any indexed commit, repo, or reference | **UNVERIFIED** |
| DTK9 vs FUL1 camera driver diff | Not assessable — neither archive nor driver files located | **BLOCKED_EXTERNAL_SOURCE** |

**Note on methodology limits:** this investigation used web search and page-fetch tools, not GitHub's code-search API or an interactive OSRC keyword search. Both of those would be materially better suited to resolving the above gaps than general web search was. This is flagged as a concrete next step (Section 9) rather than treated as proof of non-existence.

---

## 4. OIS controller and hardware investigation

### 4.1 Mainline AK7375 driver (`drivers/media/i2c/ak7375.c`)

**SOURCE_CONFIRMED.** A real, mainline-adjacent V4L2 subdevice driver exists for the AK7375 voice-coil-motor lens actuator:

- Exposes `V4L2_CID_FOCUS_ABSOLUTE`, 0–4095 (12-bit).
- Writes the focus position as two bytes to register `0x00` (auto-increment into `0x01`).
- Register `0x02` is power control: `0x00` = active, `0x40` = standby.
- Devicetree compatible string: `"asahi-kasei,ak7375"`. No `ak7371` binding exists anywhere in the mainline tree.
- Origin: submitted by an Intel engineer for **IPU3-based** (Intel) camera hardware — not Samsung/Exynos. It has since propagated into many generic kernel mirrors (Android, ChromeOS/BMC trees) simply because it's a widely-reused upstream driver, not because it was adopted for this device specifically.

**Critical caveat, directly per your research boundary:** this driver is **autofocus only**. It contains no gyroscope input, no tilt/shift register, no OIS-enable bit, and no stabilization logic of any kind. **There is no public evidence that the S10+'s actual OIS actuator uses this exact chip, this exact register map, or is even an AKM part** rather than, e.g., an ON Semiconductor LC898124/LC898122-family combined AF+OIS driver IC (a different vendor's part that also turned up in search as a generic alternative, with no device-specific confirmation either). **Do not assume AK7375 register compatibility with this device's OIS controller — this would be exactly the kind of unsupported cross-device protocol assumption your brief prohibits.**

### 4.2 Samsung fimc-is / camerafw OIS MCU source

**UNVERIFIED / not publicly documented.** No `fimc-is-device-ois.c`, `fimc-is-device-ois-mcu.c`, I2C address list, or firmware-version-check logic for the Exynos9820/S10+ camera subsystem was located in any publicly reachable mirror. Samsung's Exynos9820-generation camera HAL/firmware stack appears to exist publicly, where it exists at all, only as closed or minimally-stripped GPL kernel dumps that do not expose this level of detail to general web search. This is a genuine gap, not a negative finding about the silicon.

### 4.3 General OIS architecture (conceptual, not register-level)

**SOURCE_CONFIRMED** at a conceptual level only. Samsung's own public CamCyclopedia article describes the general architecture: a MEMS gyro sensor collects shake samples and sends them to the AP or an OIS MCU, which sends a target signal to the OIS driver chip that moves the lens or prism. It further explains that Galaxy devices use a Voice Coil Motor actuator driven by Lorentz force, with the driver running at 30 kHz, and a "ball guide" constrains lens motion to X/Y/Z axes limiting tilt to under 0.2 degrees, with wide cameras using lens-shift OIS and folded zoom cameras using prism-tilt OIS. This confirms the architecture *class* — it is marketing-level documentation and gives no I2C addresses, register values, or firmware specifics usable in a driver.

### 4.4 Upstream V4L2 OIS control convention

**SOURCE_CONFIRMED (absence).** No merged upstream convention exists for OIS lens control. The closest related work is an unmerged RFC v2 from April 2023 proposing V4L2 controls for complex multi-lens-group actuators (focus/zoom position, speed, calibration) — it explicitly does **not** add OIS controls, and remains under review with open design questions. **Conclusion: Nuxel's OIS driver, whatever it controls, would need a custom/vendor-private V4L2 control range — there is nothing to subclass from mainline.**

### 4.5 Per-sensor OIS capability matrix

| Sensor | Role | OIS present (per project brief) | Independently re-verified against a primary Samsung spec sheet in this pass |
|---|---|---|---|
| S5K2L4 | Rear main | Yes | Not re-confirmed (no datasheet located) |
| S5K3M3 | Rear telephoto | Yes | Not re-confirmed |
| S5K3P9 | Rear ultrawide | No | Not re-confirmed |
| S5K3J1 | Front main | No | Not re-confirmed |
| S5K4HA | Front auxiliary | No | Not re-confirmed |

### 4.6 Firmware/calibration dependency matrix

Not establishable from public sources in this pass — no OIS MCU firmware version-check logic or calibration-blob format was located. **BLOCKED_EXTERNAL_SOURCE.**

### 4.7 Safe fallback and rollback considerations

Since no register-level OIS protocol for this device is publicly confirmed, the only safe engineering posture is: **treat OIS as a stretch goal gated entirely on acquiring the actual proprietary driver source** (e.g., via a legitimately obtained GPL kernel dump, if one exists, rather than assumption-based register writes). No speculative writes should be attempted against unconfirmed register addresses, consistent with your stated boundaries.

---

## 5. Native EIS architecture

This is the strongest, best-supported section of the investigation — because it deliberately does not depend on Samsung's proprietary camera stack at all.

**Pipeline (all pieces individually source-confirmed as public, composable building blocks):**

1. **Gyroscope sampling** — Linux IIO subsystem, with per-sample hardware or software timestamping (precedent: `inv_icm42600` driver's timestamping work on the kernel mailing list). Generic, vendor-agnostic; works regardless of which specific IMU part the S10+ uses (not confirmed in this pass).
2. **Frame timestamp correlation** — standard V4L2 buffer timestamps on the capture side.
3. **Orientation integration** — per Gyroflow's documented pipeline: gyro samples (200Hz–8kHz) and frames (30/60fps) run at different rates so timestamps must align precisely, and a 10ms offset can reverse the correction direction. Integrating angular velocity gives per-frame orientation as a quaternion/rotation matrix; integration drift can be corrected via optical flow; a smoothing filter trades hand-shake suppression against panning lag, after which each frame is rotated/warped by the delta between smoothed and raw orientation, cropping the result.
4. **GPU-assisted warp** — the Mali-G76 (Bifrost-generation) under mainline Panfrost/Mesa supports **OpenGL ES 3.1, OpenGL 3.1, Vulkan 1.3, and OpenCL 3.0** (via Rusticl, gated behind a build flag). GLES 3.1 inherently includes compute shaders, so a compute-shader warp kernel is architecturally viable; the Mesa docs page doesn't name "compute shaders" explicitly but the API level implies it.
5. **Zero-copy camera→GPU path** — `EGL_EXT_image_dma_buf_import` (standard Khronos extension) lets a V4L2-exported dma-buf frame be imported directly as an `EGLImage` for GPU texture sampling, avoiding a CPU copy; this rides on the kernel's standard cross-subsystem dma-buf sharing model.

**Existing precedent:** the **libcamera software-ISP** project (`gitlab.freedesktop.org/camera/libcamera-softisp`, discussed at FOSDEM 2026) is the most relevant active upstream effort for building a from-scratch raw-camera Linux pipeline without a vendor ISP — good architectural precedent for Nuxel's broader camera stack, not EIS-specific. **Gyroflow** is the strongest precedent specifically for the stabilization math, but it is a post-processing tool; its orientation-integration/smoothing/warp logic would need adaptation into a real-time V4L2/EGL pipeline. **No existing postmarketOS/PINE64 project doing real-time gyro-based EIS was found** — this is a gap in available prior art, meaning Nuxel's EIS implementation would likely be genuinely novel rather than a port of something that already exists.

**Distinguishing Samsung's original implementation from this proposal:** everything in this section is an **independently designed native Linux alternative**, not a reverse-engineering of Samsung's actual EIS code (which was not located publicly, per Section 4.2's camerafw gap).

---

## 6. Five-sensor HDR investigation

### 6.1 Per-sensor evidence table

| Sensor | Public HDR evidence (Y/N) | Detail |
|---|---|---|
| S5K2L4 (rear main) | **N** | No datasheet or kernel reference to WDR/HDR register writes found; only generic Samsung marketing on dual-pixel AF |
| S5K3P9 (rear ultrawide) | **N** | Samsung's own product description covers only resolution, size, and EIS — no WDR/HDR mentioned |
| S5K3M3 (rear telephoto) | **N** | No datasheet found; only third-party spec aggregators (resolution/pixel size, no HDR claims) |
| S5K3J1 (front main) | **N** | No datasheet found; only generic spec-catalog listings |
| S5K4HA (front auxiliary) | **N** | No datasheet found |

**No kernel source** (searched for `cis_set_wdr`, `cis_set_hdr`, `cis_set_exposure_time` combined with each sensor name, across LineageOS/unofficial exynos9820 mirrors) attributing HDR-related register writes to any of these five specific sensors was located. Only generic Exynos `fimc-is`/`fimc-isp`/`mipi-csis` framework files turned up — framework code, not sensor-specific driver code for these part numbers.

**Important context:** Samsung's own "staggered-HDR" marketing — Samsung's new 50-Megapixel Camera Sensor Supports Staggered HDR, described as using what Samsung bills as staggered-HDR, which uses rolling shutters to capture different exposures — begins with the **ISOCELL GN2** (announced Feb 2021), roughly two sensor generations after the S10+'s 2018–2019-era parts. This is a meaningful negative signal: Samsung did not market staggered/native HDR capability for this sensor generation at all.

**Caveat on absence-of-evidence:** Samsung's camera HAL firmware blobs are closed and were not searchable in this pass; absence of a public datasheet or driver reference is evidence of absence *in the public record*, not proof the silicon itself has zero multi-exposure readout capability. This should be treated as **UNVERIFIED**, not as a confirmed negative.

**Explicit anti-pattern flagged per your brief:** no AEB-labeled factory test tables, DRAM test sections, or super-slow-motion burst modes were treated as HDR evidence in this assessment — consistent with your instruction not to conflate those with proven HDR support.

### 6.2 Three HDR architectures

1. **Native sensor HDR** (on-chip multi-exposure/staggered/DOL readout) — requires the capability to be designed into the sensor silicon itself. Documented for Samsung's GN2-and-later generation; **no such documentation exists for this phone's sensor generation**. Should be assumed **absent** absent further evidence.
2. **ISP-based HDR** — requires Samsung's proprietary Exynos ISP firmware blob to fuse exposures or tone-map in dedicated hardware. Without that firmware and its calibration data (neither of which is public), this path is **not practically reproducible** in a from-scratch native Linux stack.
3. **Software/GPU exposure-fusion HDR** — capture a standard V4L2 exposure-bracketed sequence (no special sensor mode required), then align and blend with Mertens-style exposure fusion. This is a well-established, fully open technique (implemented in mainline OpenCV's own HDR tutorial, and in multiple standalone open-source `exposure_fusion` implementations) that requires no vendor firmware at all.

### 6.3 Recommendation

**Architecture (c) — software exposure bracketing plus GPU-side exposure fusion — is the only path realistically achievable without proprietary Samsung microcode.** It should be labeled explicitly as "computational HDR via bracketing" in any user-facing documentation or code comments, not "sensor HDR" or "ISP HDR," since — consistent with your instruction — **it does not increase per-pixel captured dynamic range, only perceived dynamic range via multi-frame fusion and tone mapping.**

---

## 7. Verified interface, function and source-reference matrices

| Component | Source | Verified detail | Classification |
|---|---|---|---|
| AK7375 focus control | `drivers/media/i2c/ak7375.c` (mainline, via codebrowser.dev / tangled.org mirror) | `V4L2_CID_FOCUS_ABSOLUTE` 0–4095; register `0x00`/`0x01` = position; register `0x02`: `0x00`=active, `0x40`=standby | **SOURCE_CONFIRMED** (driver exists) / **IMPLEMENTATION_INFERENCE** (applicability to this device, unconfirmed) |
| AK7375 devicetree binding | lore.kernel.org patch thread | compatible = `"asahi-kasei,ak7375"`; only `reg` (I2C address) property documented, no detailed register map in binding doc | **SOURCE_CONFIRMED** |
| OIS V4L2 control convention | lore.kernel.org RFC thread (Riesch, Apr 2023) | Unmerged; focus/zoom controls only, no OIS controls proposed | **SOURCE_CONFIRMED** (absence of standard) |
| Mali-G76/Panfrost API support | docs.mesa3d.org | OpenGL ES 3.1, OpenGL 3.1, Vulkan 1.3, OpenCL 3.0 (via Rusticl, build-flag gated) | **SOURCE_CONFIRMED** |
| EGL dma-buf import | Khronos EGL_EXT_image_dma_buf_import registry text | Standard extension for zero-copy dma-buf→EGLImage import | **SOURCE_CONFIRMED** |
| Samsung OIS architecture (conceptual) | Samsung CamCyclopedia (r2.community.samsung.com) | Gyro→MCU→driver IC→VCM; 30kHz driver rate; <0.2° tilt limit via ball guide; lens-shift (wide) vs prism-tilt (folded zoom) | **SOURCE_CONFIRMED** (conceptual only) |
| Staggered-HDR (Samsung) | news.samsung.com (GN2 announcement) | Rolling-shutter-based multi-exposure capture, GN2-and-later only | **SOURCE_CONFIRMED** (for GN2, not this device) |
| Unofficial exynos9820 kernel mirrors | ecosyste.ms metadata for CruelKernel and gorhanhee forks | Exist, active, but no confirmed OSRC provenance or camera-path content | **CORROBORATED_SOURCE** (existence only) |

---

## 8. Native implementation recommendations

**Kernel and sensor driver development:**
- Treat every sensor-mode table, register match, and setfile-count figure in the existing reference document as **UNVERIFIED** until the actual Nuxel repository or an equivalent source tree can be directly code-searched (not just web-searched) — this is the single highest-priority reconciliation item (Section 9).
- Do not adopt the AK7375 register map for an OIS driver on this device; it is AF-only and from unrelated (Intel) hardware. If an OIS driver is built, it must be derived from the actual on-device controller's behavior, not borrowed from this part.
- EIS should be built as a from-scratch native implementation using IIO + V4L2 + Panfrost/Mesa + EGL/DMA-BUF, since no existing project provides this end-to-end already.
- HDR should target software/GPU exposure-fusion exclusively; do not pursue native-sensor or ISP-firmware HDR paths absent new evidence.

**Additional source and static analysis:**
- The Samsung camerafw/fimc-is OIS MCU and sensor HDR register tables remain unresolved — closing this gap requires either a legitimately obtained GPL source dump specific to this device, or direct inspection of whatever private source tree the original reference document was built from.
- PDAF per-sensor attribution needs a direct fetch of Samsung's Dual Pixel press release body (not just its title) to resolve.

**GPU and application integration:**
- The Panfrost/Mesa capability set (GLES 3.1 compute, Vulkan 1.3, OpenCL 3.0 via Rusticl) is sufficient for both EIS warp and HDR exposure-fusion compute workloads — no GPU-side capability gap was identified.
- DMA-BUF/EGL zero-copy integration is standard and requires no new kernel work beyond what any V4L2-capable camera stack already needs.

---

## 9. Remaining external dependencies

- **Direct access to `github.com/illdynamics/nuxel`** (or confirmation of its correct name/location) — this single item would resolve the majority of open questions in this report, since it's the presumed source of the original reference document's detailed findings.
- **GitHub code search** (rather than general web search) across exynos9820 kernel mirrors, to actually locate `fimc-is-cis-*` and related files if they exist in a mirror this pass didn't inspect deeply enough.
- **Interactive opensource.samsung.com keyword search** for the DTK9/FUL1 build strings — not executable by the fetch tooling used here.
- **Samsung's Dual Pixel press release full text** to settle PDAF-per-sensor attribution.
- **Any legitimately obtained GPL source dump** specific to this device's camerafw/fimc-is stack, to resolve OIS MCU and sensor HDR register-level questions that appear to not be public in any other form.

---

## 10. Physical qualification requirements

Per your research boundaries, none of the following were performed or recommended as part of this pass, but are flagged as necessary before any native implementation could be considered validated:

- Confirmation of the actual OIS controller IC installed in retail units of this device (cannot be determined from public documentation alone).
- Streaming validation of any mode claimed "board-matched" in the original reference document, since static source equivalence does not establish successful physical streaming.
- S5K4HA-B05 1632×1224@60FPS exact module-revision compatibility — **no public evidence was found either way in this pass**; its restricted status per the original document should be retained unchanged.
- Any OIS/EIS/HDR feature validated only against the architectures proposed above would need on-device verification before being considered functional, not just "implementable."

---

## 11. Engineering handover

### Kernel and sensor driver development
- Do not proceed with OIS register writes against the AK7375 map — not source-confirmed for this hardware.
- Build EIS natively using IIO + V4L2 + Panfrost + EGL/DMA-BUF; no existing driver to adapt.
- Treat all specific sensor-mode/register claims from the prior reference document as needing re-verification against an actual inspectable source tree.

### Additional source and static analysis
- Highest-priority open item: resolve the Nuxel repository / pinned-commit provenance gap.
- Second priority: locate (via code search, not web search) any `fimc-is-*` camera files in unofficial exynos9820 mirrors.
- Third priority: fetch Samsung's Dual Pixel press release in full for PDAF attribution.

### GPU and application integration
- Proceed with Panfrost/Mesa-based compute for both EIS warp and HDR fusion — capability is confirmed sufficient.
- Build the EGL/DMA-BUF zero-copy path as a standard component; no device-specific blocker identified.

---

## 12. Final research disposition

| Research area | Disposition |
|---|---|
| A — Samsung kernel source provenance | **Blocked by unavailable external evidence** (DTK9/FUL1 archives, Nuxel repo, and LineageOS mirror all unreachable by public search in this pass) |
| B.1 — OIS | **Resolved with documented limitations** (architecture class confirmed conceptually; register-level detail unverified; AK7375 explicitly disqualified as a compatible reference) |
| B.2 — EIS | **Resolved** (full architecture is source-backed as composable public building blocks; implementation itself would be novel) |
| C — HDR (5 sensors) | **Resolved with documented limitations** (no native/ISP HDR evidence for any sensor; software/GPU fusion identified as the only viable native path) |
| Autofocus/PDAF | **Unresolved** (per-sensor PDAF attribution not citable in this pass) |
| Nuxel repo / reference-doc reconciliation | **Blocked by unavailable external evidence** |

**Overall:** this investigation is complete as a public-source research pass, but it surfaces a dependency the original brief did not anticipate: **the project's own prior work product (the Nuxel repo and its reference document's underlying source tree) is not independently reachable through the tools available here.** Closing that gap — by providing direct repository access, exporting the relevant source files, or running an interactive OSRC/GitHub code search — would very likely resolve most of what's marked UNVERIFIED or BLOCKED_EXTERNAL_SOURCE above, since those items plausibly exist, just not somewhere general web search could find them.
```

**Bottom line on what changed vs. your reference document:** nothing in it was contradicted — but almost nothing in it could be independently re-verified either, because the Nuxel repo, its three pinned commits, and the specific LineageOS mirror it cites don't resolve publicly. The genuinely new, source-backed material here is the EIS architecture (Section 5) and the HDR architecture recommendation (Section 6), both of which stand on their own regardless of that gap. Worth checking: is `illdynamics/nuxel` perhaps private, or under a different handle/org than what's in the doc?

# PART VII — Consolidation integrity

- Original local report: 222,218 bytes; SHA-256 `8254496415a00ae59432452f92b473ce9a0b9d7c7f5049d1ce437369feab375d`.
- External dump: 225,742 bytes; SHA-256 `5df5a84d5ead596e98ff1032e7f95a03b13bcc43165e8fc9cfb29f220176d0f9`.
- Both inputs preserved verbatim; reconciliation is editorial and does not constitute new source or hardware verification.
- Final controlling certification: §57 remains NOT_CERTIFIED.


---

<a id="supplementary-reports"></a>

# Supplementary R2 dispositions

These short reports are not byte-identical to any complete text in the earlier archive. They are retained for their release-date, vendor-manifest and related-device MCU evidence, and for traceability. Earlier general HDR negatives are superseded by the R2/R3 S5K3J1 findings. Historical sandbox links are provenance only; the supplied report bodies are embedded below.

## Supplement A — External source findings

# OPERATION OSRC TRIDENT R2 — External Source Findings

## Executive findings

The completed investigation reconciles the uploaded assignment with the controlling camera-mode reference, including its later corrections for S5K3M3 `PD_NONE`, S5K4HA-A00’s ~24 FPS source timing, the restricted S5K4HA-B05 setB mode, and the corrected rev26 OIS-MCU routing. fileciteturn3file8 fileciteturn3file3

Samsung’s own firmware histories independently confirm G975FXXS9DTK9 as an Android 10 / December 2020 security-level release and G975FXXSEFUL1 as an Android 11 / December 2021 security-level release; regional CSC publication dates differ because rollout was staged. citeturn912711search1turn128114search4turn128114search0 No retrievable Samsung OSRC archive, official source-release identifier, exact source ZIP filename or official source-archive checksum was established for either requested build. Accordingly, Pillar I is **`BLOCKED_EXTERNAL_SOURCE`**, and neither the pinned Nuxel tree nor a community Exynos9820 repository is promoted to `EXACT_PROVENANCE`. Public LineageOS material establishes strong Samsung-derived Exynos9820/beyond2lte lineage only. citeturn170098search0turn170098search2

For stabilization, device service documentation directly identifies OIS on the rear wide/main and tele cameras and shows an MCU communicating with the AP over I²C and with OIS/AF actuators through an OIS-I²C path. citeturn924178view0turn962715search7 The rev26 source audit further establishes OIS-MCU product `0x01`, address `0x51`, main/tele routing on channels 1 and 3 and the shared reset dependency; the ultrawide and both front sensors have no board OIS route. fileciteturn3file3 A public beyond2lte vendor manifest also exposes `fimc_is_fw_mcu.bin` and wide/tele calibration artifacts, confirming a shipped camera-MCU firmware dependency without revealing the controller silicon or safe command protocol. citeturn962715search1 Pillar II is therefore **`RESOLVED_WITH_DOCUMENTED_LIMITATIONS`**: topology and dependencies are verified, while exact MCU identity, target register protocol and firmware format remain externally blocked.

For HDR, no inspected public source established an exact S10+ staggered/DOL/multi-exposure sensor mode, target-specific short/long exposure register protocol, exposure ratio or multi-exposure CSI-VC transport for S5K2L4, S5K3P9, S5K3M3, S5K3J1 or S5K4HA. The 2L4 AEB/DRAM factory sections remain special test configurations rather than evidence for ordinary native sensor HDR. fileciteturn3file2turn3file8 Samsung’s Exynos 9820 documentation confirms a capable multi-sensor ISP platform but does not prove these handset-specific HDR mechanisms. citeturn510741search0 Pillar III is **`RESOLVED_WITH_DOCUMENTED_LIMITATIONS`**: native sensor HDR remains `UNVERIFIED`, while independent sequential-exposure GPU HDR is implementable from the existing native exposure controls and requires physical dynamic-range qualification.

Overall execution is **`EXTERNAL_RESEARCH_COMPLETE_WITH_DOCUMENTED_LIMITATIONS`**.

## Native implementation boundary

A native EIS implementation can be built without Android camera services using timestamped Linux IIO gyro samples, V4L2 frame timestamps and sequence metadata, camera/IMU clock calibration, rolling-shutter-aware orientation interpolation, adaptive cropping and GPU warping. Linux explicitly provides timestamped IIO buffering, V4L2 timestamp semantics, DMA-BUF exchange between media and graphics subsystems and V4L2 DMA-BUF import. citeturn180779search7turn180779search4turn180779search5turn180779search0turn180779search8 EGL/Linux graphics infrastructure provides the corresponding DMA-BUF image-import path; buffer formats and modifiers must be negotiated rather than assumed. citeturn180779search1turn180779search27

The verified five-eye stabilization boundary is: S5K2L4 rear main, OIS yes; S5K3P9 ultrawide, no board OIS; S5K3M3 tele, OIS yes; S5K3J1 front main, no OIS; S5K4HA front auxiliary, no OIS. EIS is independently viable for all five after per-camera timing, intrinsics and distortion calibration, although telephoto is most sensitive to synchronization error and ultrawide needs the strongest distortion-aware warp. fileciteturn3file3

For native HDR, the safe architecture is qualified SDR capture followed by explicit multi-frame exposure bracketing, preservation of exposure/gain/timestamp metadata, RAW-linear processing, gyro-assisted and image-based alignment, saturation-aware radiance fusion, deghosting and tone mapping. No tone-mapping-only path should be labelled captured HDR, and no sensor-native HDR mode should be exposed until exact setfile/register/CSI evidence exists.

The implementation handover preserves the existing source restrictions: S5K3M3 remains `PD_NONE`; S5K4HA setB 1632×1224@60 remains disabled pending exact module compatibility; S5K4HA-A00 must follow its source-derived ~24 FPS timing rather than its nominal board declaration; no guessed OIS writes, firmware uploads, EEPROM modifications or cross-device RUMBA protocol assumptions are authorised. fileciteturn3file3turn3file8

## Engineering disposition

For **Onyx M22A**, immediately implement only source-backed mode restrictions, board control topology, read-only dependency detection and fail-closed packaging. The OIS MCU may be modelled as present for rear main/tele at the verified board address, but userspace/kernel controls must remain unsupported until their target commands are established. Firmware and calibration files should be hashed and treated as immutable inputs.

For **Flashbang**, the highest-value local static work is a DTK9-versus-FUL1 comparison of `fimc_is_fw_mcu.bin`, reconstruction of its container/version/checksum structure, and call-graph tracing from exact beyond2lte OIS symbols through Kconfig, Makefile, loader and command paths. HDR reverse engineering should search for genuine dual-exposure evidence—independent integration values, WDR/HDR mode gates, VC changes or long/short metadata—not labels such as AEB or DRAMTEST.

For **Solarflare**, the actionable native path is gyro/video clock calibration, rolling-shutter-aware GPU EIS over DMA-BUF and sequential-exposure GPU HDR. Instrument GPU time, memory bandwidth, queue depth, latency, dropped frames and thermal state. Physical qualification must separately measure OIS effectiveness, EIS residual motion/crop, frame timing, HDR clipping/noise gain and motion ghosting; source code alone cannot certify any of those outcomes.

## Final disposition

The exact Samsung DTK9/FUL1 OSRC lineage remains externally blocked; rear-main/tele OIS hardware and board routing are verified but its MCU protocol is not; native EIS has a complete Linux-native architectural path but needs device calibration; and native GPU exposure-fusion HDR is implementable while target-specific sensor-native HDR remains unverified. No manufactured certification, speculative register writes, firmware deployment, EEPROM writes, Android-runtime dependency, MFC work or physical-functionality claim is included.

The complete append-ready research document is available here:

[**camageddon-osrc-trident-findings.md**](sandbox:/mnt/data/camageddon-osrc-trident-findings.md)

## Supplement B — CSI WoNQ R2 deliverable / final status

# OPERATION OSRC TRIDENT R2 — CSI WoNQ Division

## Deliverable

The comprehensive append-ready Markdown investigation is complete:

[**camageddon-osrc-trident-findings.md**](sandbox:/mnt/data/camageddon-osrc-trident-findings.md)

The report reconciles the supplementary `camageddon-modes(1).md` in full, including the controlling 123-ID inventory, 4HA-A00 ~24 fps timing correction, 4HA-B05 restriction, rear OIS-MCU routing/reset findings and continued physical-unqualified status. fileciteturn2file0

## Research disposition

**Pillar I — Samsung OSRC provenance: `BLOCKED_EXTERNAL_SOURCE`.** Samsung's own update service independently verifies `G975FXXS9DTK9` as Android 10 with a 24 December 2020 release date and December 2020 security level, and `G975FXXSEFUL1` as Android 11 with a 22 December 2021 release date and December 2021 security level. citeturn895764view0turn895764view1 The supplied kernel pin is a real Linux4 Exynos9820 commit, but the commit itself is an Android Binder change rather than an identifiable Samsung OSRC import point; no exact Samsung OSRC archive ID, original source-archive URL, filename, checksum or defensible DTK9↔FUL1 camera-source diff was recovered. citeturn746448view2

**Pillar II — OIS/EIS: `RESOLVED_WITH_DOCUMENTED_LIMITATIONS`.** The target rev26 evidence establishes rear-main/rear-tele OIS-MCU routing, address/reset dependencies and safe sequencing boundaries, but not a source-backed target controller command protocol. A Samsung SM-G973F/DS service manual identifies an `STM32G071E8Y6` MCU attached to OIS/AF and OIS I²C on the closely related S10, but because that source is for SM-G973F/DS rather than SM-G975F, the report deliberately classifies that controller identity only as an **IMPLEMENTATION_INFERENCE**, never as permission to reuse its registers or firmware. citeturn895764view2 The native EIS blueprint instead uses V4L2 timing, native gyro/IIO integration, explicit clock synchronisation, rolling-shutter correction, DMA-BUF and GPU warping; Linux documents the V4L2 capture timestamp semantics, while PipeWire documents DMA-BUF graphics import and the need for correct modifier/synchronisation handling. citeturn746448view8turn746448view9 Samsung identifies the Exynos 9820 GPU as Mali-G76 MP12, supporting the Panfrost/EGL design target while leaving actual Nuxel format/modifier support for qualification. citeturn895764view3

**Pillar III — HDR: `RESOLVED_WITH_DOCUMENTED_LIMITATIONS`.** The strongest new finding is a genuine target-lineage S5K3J1 WDR path at the exact pinned kernel source: `sensor_3j1_cis_is_wdr_mode_on()` whitelists eight 30-fps modes, the driver controls WDR with `0x021E`, writes short coarse exposure at `0x0202`, and writes the WDR long coarse exposure at `0x0226`. citeturn412943view0turn412943view1 S5K2L4 separately contains a per-mode `sensor_2l4_support_wdr[]` table marking its eligible modes, while S5K3P9's prospective long-WDR write is commented out and S5K4HA's inspected active exposure path writes only its ordinary fine/short exposure controls. citeturn412943view3turn412943view4turn412943view5 These findings supersede the earlier overly broad “no native CIS HDR path” conclusion for 3J1 and refine it for 2L4, without claiming CSI/ISP transport, physical HDR operation or captured dynamic-range qualification.

## Final status

`PRIOR_REPORT_RECONCILIATION=COMPLETE`  
`PILLAR_I=BLOCKED_EXTERNAL_SOURCE`  
`PILLAR_II=RESOLVED_WITH_DOCUMENTED_LIMITATIONS`  
`PILLAR_III=RESOLVED_WITH_DOCUMENTED_LIMITATIONS`  
`EXECUTION=EXTERNAL_RESEARCH_COMPLETE_WITH_DOCUMENTED_LIMITATIONS`  
`SHERLONQ_CERTIFICATION=NOT_CERTIFIED`

The report contains the inspected-source ledger and failed-access record; provenance hierarchy; target-safe OIS register/command table containing no speculative writes; five-sensor OIS/EIS and HDR matrices; verified HDR register/function references; native V4L2/IIO/Panfrost/EGL/DMA-BUF/PipeWire architecture; Onyx M22A, Flashbang and Solarflare work packages; external blockers; rollback rules; and physical OIS/EIS/HDR qualification methodology.

---

<a id="consolidation-audit"></a>

# Consolidation audit — input coverage

Editorial consolidation performed 2026-12-26. No external retrieval, code change, device access, source verification or hardware qualification was performed in this consolidation. The original master was split only at the start of §61 so that R3 appears before the historical archive; concatenating the two preserved master segments reproduces the original master exactly. Identical attachments and already-embedded complete reports are not appended again. Historical intra-report repetition is retained rather than risking loss of unique register, timing or citation details.

| Uploaded filename | Bytes | SHA-256 | Placement / coverage |
|---|---:|---|---|
| `camageddon-modes(10).md` | 69,400 | `c91f3469e73194fe69580345de96fe3661f241e3b222a0205d753345a3707ca7` | Complete prefix already in base |
| `camageddon-modes(6).md` | 451,769 | `9d2a1cdf7996564eef6f7707db5df7c74e1262556da3b68c7f5bbea4af699f51` | Byte-identical to (7) |
| `camageddon-modes(7).md` | 451,769 | `9d2a1cdf7996564eef6f7707db5df7c74e1262556da3b68c7f5bbea4af699f51` | Complete base, split at §61 |
| `camageddon-modes(8).md` | 222,218 | `8254496415a00ae59432452f92b473ce9a0b9d7c7f5049d1ce437369feab375d` | Complete prefix already in base |
| `camageddon-modes(9).md` | 222,218 | `8254496415a00ae59432452f92b473ce9a0b9d7c7f5049d1ce437369feab375d` | Byte-identical to (8); already in base |
| `deep-research-report (16).md` | 4,181 | `02357c265cedd61acf0b46b12c8f875931a9531c65818b465e514e7ba591594a` | Supplement B, full text |
| `deep-research-report osrc trident lolz(1).md` | 63,816 | `0909b8d2dfce22ce7423c917e147b14df82ddf5ce23372d4992cc55a1bfcdba2` | Identical duplicate; embedded R2 archive |
| `deep-research-report osrc trident lolz.md` | 63,816 | `0909b8d2dfce22ce7423c917e147b14df82ddf5ce23372d4992cc55a1bfcdba2` | Complete embedded R2 archive |
| `deep-research-report-findings-tingaling(1).md` | 51,413 | `34e11b7ae94b6efc3943f0e78ac5f23e3eec732f22769fcce7916445e25dd1ba` | Identical to (2); complete R3 extension |
| `deep-research-report-findings-tingaling(2).md` | 51,413 | `34e11b7ae94b6efc3943f0e78ac5f23e3eec732f22769fcce7916445e25dd1ba` | Complete R3 extension |
| `deep-research-report.md` | 7,389 | `94c1944836a06076067a0029c3718e58a12d554ecbfc987b78b1e4a379b0e4be` | Supplement A, full text |
| `deepseek_markdown_20261226_6921ef(1).md` | 14,850 | `b23cf0c05ce9c8655e7da192c180027ca6bc8246d5f2155c33abc2fe8b0dc5ec` | Identical duplicate; embedded R2 archive |
| `deepseek_markdown_20261226_6921ef.md` | 14,850 | `b23cf0c05ce9c8655e7da192c180027ca6bc8246d5f2155c33abc2fe8b0dc5ec` | Complete embedded R2 archive |
| `gemini-code-1798284047560(1).md` | 15,812 | `79d36a1fbe9e1c81571c040e56cd71812d96ed62dcb039579ca8cbb86f954a8d` | Identical duplicate; embedded R2 archive |
| `gemini-code-1798284047560.md` | 15,812 | `79d36a1fbe9e1c81571c040e56cd71812d96ed62dcb039579ca8cbb86f954a8d` | Complete embedded R2 archive |
| `osrc-dumphole(1).md` | 225,742 | `5df5a84d5ead596e98ff1032e7f95a03b13bcc43165e8fc9cfb29f220176d0f9` | Complete embedded R2 archive |


**Coverage check:** all 16 uploaded attachments represented; 10 distinct byte sequences; six exact duplicate attachments; no unique source text omitted. The original master and all newly appended report bodies are byte-preserved, with new editorial sections outside them. Original document checksum assertions refer to their historical inputs, not this new consolidated file. 

**Final controlling status:** `MODE_AUTHORITY=SECTION_39`; `ORDERED_EQUIVALENCE=SECTION_55`; `DEPLOYMENT_GATE=SECTION_56`; `R3_RESEARCH=RESOLVED_WITH_DOCUMENTED_LIMITATIONS`; `PHYSICAL_QUALIFICATION=REQUIRED`; `Q++=NOT_CERTIFIED`.


---

# Consolidation audit extension — report (17)

| Input | Bytes | SHA-256 | Placement |
|---|---:|---|---|
| deep-research-report (17).md | 36,583 | `b9230f3a8eff0adc289871036216e7a272938c28b798519c21b8aa71fea4aa91` | Final OSRC TRIDENT investigation (full text) |
| Previous consolidated master | 528,557 | `d7d1ee4ab834ba3c0f9db140097298a733b8d871a26d80241fb64ae5f7fc6b05` | Preserved in original order with editorial insertions and an audit extension |

Coverage: 17 supplied attachments in total, 11 distinct byte sequences assuming the previous 16-attachment manifest; no report text omitted. The earlier 16-input audit remains historical and unchanged. This extension has no new physical certification. All prior §§39/55/56/57 and R3 AF/PDAF/recording scope rules remain controlling.

