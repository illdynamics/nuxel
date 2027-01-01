# SHERLOCK PRE-24 — OPERATION FIVE EYES INTELLIGENCE
## DEFINITIVE SAMSUNG CAMERA HARDWARE CAPABILITY INVESTIGATION
### STRICT OFFLINE RESEARCH AND DOCUMENTATION MISSION

PRIMARY OBJECTIVE:

Perform an exhaustive, source-backed investigation of the original Samsung firmware, kernel sources, sensor drivers, sensor setfiles, calibration data and camera configuration material available under:

`~/x/nuxel/packs`

Determine every discoverable native hardware sensor mode and camera capability for all five physical cameras of the Samsung Galaxy S10+ SM-G975F beyond2lte rev26.

Produce one definitive, comprehensive, human-readable engineering reference document:

`~/x/nuxel/camageddon-modes.md`

This document will become the authoritative source-backed hardware capability reference for:

- Mission 22 — Maximum native hardware capabilities.
- Mission 23 — Front auxiliary ultrawide repurposing.
- Mission 24 — Camera Freedom, selectable modes and UX perfection.
- Mission 12 — Final optical calibration.
- Subsequent physical acceptance and production qualification.

Do not merely repeat existing Nuxel capability matrices.

Independently verify them against original Samsung source material.

FIND EVERYTHING.

VERIFY EVERYTHING.

DOCUMENT EVERYTHING.

NO GUESSWORK.

## 00 — Execution boundaries

This is an entirely offline investigation.

Primary reference directory:

`~/x/nuxel/packs`

Existing Nuxel repository:

`~/x/nuxel`

Additional read-only implementation references, where available:

- `~/x/nuxel-cam-final`
- `~/x/nuxel-cam-m22`
- `~/x/nuxel-cam-m23`
- `~/x/nuxel-cam-m24`

Final deliverable:

`~/x/nuxel/camageddon-modes.md`

Do not require physical handset access.

Do not:

- SSH into the handset.
- Acquire camera or microphone hardware.
- Deploy artifacts.
- Restart services.
- Reboot or flash anything.
- Modify kernel drivers.
- Modify existing firmware.
- Modify another agent's worktree.
- Change Git branches.
- Commit or push without separate authorization.

Use temporary investigation directories for extracted material and analysis scripts.

Preserve original Samsung archives and firmware files unchanged.

The only required persistent repository deliverable is `camageddon-modes.md`.

## 01 — Identify and inventory all available Samsung reference material

Recursively inspect `~/x/nuxel/packs`.

Locate relevant:

- Samsung stock firmware archives.
- Samsung Open Source Release Center kernel source packages.
- Exynos 9820 kernel trees.
- Camera sensor drivers.
- Sensor setA and setB tables.
- Sensor register configuration files.
- Sensor firmware blobs.
- Camera HAL configuration.
- Camera capability XML and JSON.
- Device tree files.
- Camera EEPROM and calibration references.
- Camera module configuration.
- Camera receiver configuration.
- MIPI CSI configuration.
- Exynos FIMC-IS camera infrastructure.
- Exynos MFC encoder configuration.
- Camera-related vendor libraries.
- Firmware extraction notes.
- Existing reverse-engineering evidence.

Inspect nested archives where relevant.

Do not overlook compressed or previously extracted material.

Identify exact firmware versions, kernel source versions, device variants and source provenance.

Distinguish SM-G975F beyond2lte material from other Galaxy S10 variants and unrelated Samsung devices.

Do not assume that a sensor mode found in another Samsung device is automatically supported by our exact board.

Record the source hierarchy and provenance in the final document.

## 02 — Investigate all five physical cameras

Cover each sensor independently.

### CAMERA 01 — Rear main

- Sensor: Samsung S5K2L4.
- Nuxel role: `rear_main`.

### CAMERA 02 — Rear ultrawide

- Sensor: Samsung S5K3P9.
- Nuxel role: `rear_wide`.

### CAMERA 03 — Rear telephoto

- Sensor: Samsung S5K3M3.
- Nuxel role: `rear_tele`.

### CAMERA 04 — Front main

- Sensor: Samsung S5K3J1.
- Nuxel role: `front_main`.

### CAMERA 05 — Front auxiliary

- Sensor: Samsung S5K4HA.
- Nuxel role: `front_aux`.
- Intended Nuxel role: front ultrawide selfie camera.

Verify the actual sensor and module identity against available board-specific sources.

Identify any alternative module variants without confusing them with the installed hardware.

## 03 — Exhaustive native sensor-mode discovery

For each sensor, locate every discoverable native mode.

Inspect:

- Sensor mode enumeration constants.
- Sensor configuration arrays.
- Sensor setfile arrays.
- PLL information structures.
- Frame timing tables.
- Sensor initialization sequences.
- Sensor-specific driver mode-selection logic.
- Sensor module configuration.
- V4L2 frame-size and frame-interval declarations.
- Board-specific mode restrictions.
- Receiver configuration tables.
- Firmware mode identifiers.

Include all discoverable:

- Full-resolution modes.
- Binned modes.
- Cropped modes.
- Intermediate-resolution modes.
- 4:3 modes.
- 16:9 modes.
- Other aspect ratios.
- 15 FPS modes.
- 24 FPS modes.
- 30 FPS modes.
- 48 FPS modes.
- 60 FPS modes.
- 90 FPS modes.
- 120 FPS modes.
- 240 FPS modes.
- Higher-speed modes where present.
- HDR-specific modes.
- Burst-specific modes.
- Low-power modes.
- Special-purpose modes.
- PDAF-related configurations.
- Sensor-specific operating modes.

These FPS values are investigation targets, not assumptions of support.

Do not stop after finding the highest-resolution and highest-FPS modes.

Intermediate modes are a primary objective.

Enumerate every relevant source-defined combination, even if the original Samsung camera application did not expose it directly.

Deduplicate equivalent configurations while preserving source references and meaningful hardware differences.

## 04 — Extract exact technical parameters

For every discovered mode, determine as much of the following as the available evidence permits:

- Physical sensor identifier.
- Native mode name.
- Mode index.
- Setfile variant.
- Native output width.
- Native output height.
- Aspect ratio.
- Nominal frame rate.
- Calculated frame rate.
- Pixel clock.
- External reference clock.
- PLL configuration.
- Frame length in lines.
- Line length in pixel clocks.
- MIPI lane count.
- MIPI lane rate.
- RAW format.
- RAW bit depth.
- Bayer order.
- Sensor crop rectangle.
- Binning configuration.
- Subsampling configuration.
- Virtual channel configuration.
- PDAF availability.
- Exposure constraints.
- Analog gain constraints.
- Digital gain constraints.
- Continuous or burst-only operation.
- HDR configuration.
- Receiver requirements.
- Relevant hardware dependencies.
- Board-specific restrictions.

Where timing information permits, independently calculate frame rate using the applicable sensor timing model.

Account for sensor-specific timing multipliers and clock conventions.

Do not assume every sensor uses identical timing calculations.

Cross-check calculated FPS against declared FPS.

Document discrepancies rather than silently correcting them.

Calculate approximate:

- Megapixels per frame.
- Megapixels per second.
- RAW payload bandwidth.
- Packed and unpacked frame sizes.
- Minimum theoretical receiver bandwidth.
- Relative processing workload.

Clearly distinguish theoretical payload bandwidth from actual MIPI wire bandwidth, including protocol overhead and timing constraints.

## 05 — Rear main S5K2L4 priority investigation

Investigate all available rear-main modes.

Specifically verify:

- Existing Nuxel 2016×1512 approximately 30 FPS mode.
- Full-resolution 4032×3024 modes.
- Mission 22 candidate 4032×2268 at 60 FPS.
- Native intermediate 60 FPS modes.
- Native modes suitable for 1080p60 output.
- Native modes suitable for 4K60 output.
- High-speed 120 FPS modes.
- High-speed 240 FPS modes.
- Super-slow-motion or burst-specific configurations.
- HDR configurations.
- PDAF configurations.
- Autofocus-related dependencies.
- OIS-related dependencies.

Determine whether a lower-resolution native 60 FPS mode could provide a more efficient everyday preview and recording path than processing the full 4032×2268 sensor stream.

Do not confuse 4032×2268 RAW capture capability with proven 3840×2160 video encoding capability.

Document sensor, receiver, processing and encoder limits separately.

## 06 — Rear ultrawide S5K3P9 priority investigation

Investigate every available ultrawide mode.

Specifically verify:

- Existing Nuxel 2304×1728 at 60 FPS.
- Mission 22 candidate 4608×3456 at 30 FPS.
- Intermediate 30 FPS modes.
- Intermediate 60 FPS modes.
- Higher-speed modes.
- Native widescreen modes.
- Full-resolution photography modes.
- Crop and binning configurations.
- Field-of-view implications.

The owner prefers 2304×1728 at 60 FPS as the everyday ultrawide performance mode.

Determine whether other source-supported combinations offer a useful balance between:

- Resolution.
- Frame rate.
- Field of view.
- Processing cost.
- Power consumption.
- Recording suitability.

Preserve the distinction between performance modes and maximum-quality modes.

Do not recommend replacing the existing 60 FPS mode with a slower full-resolution mode.

## 07 — Rear telephoto S5K3M3 priority investigation

Investigate every available telephoto mode.

Specifically verify:

- Existing Nuxel 2016×1512 approximately 30 FPS mode.
- Mission 22 candidate 4032×3024 at 30 FPS.
- Intermediate-resolution modes.
- Native 60 FPS modes.
- Higher-speed modes.
- Full-resolution still modes.
- Native widescreen modes.
- Autofocus.
- PDAF.
- OIS.
- Exposure and gain constraints.
- Crop-related field-of-view changes.

Determine the highest source-supported continuous frame rate at useful photographic and recording resolutions.

Do not assume telephoto capabilities match the rear-main sensor.

## 08 — Front main S5K3J1 priority investigation

Investigate every available front-main mode.

Specifically verify:

- Existing Nuxel 1824×1368 approximately 30 FPS mode.
- Mission 22 candidate 3648×2736 at 30 FPS.
- Intermediate-resolution modes.
- Native 60 FPS modes.
- Higher-speed modes.
- Full-resolution selfie photography.
- Native widescreen recording modes.
- HDR modes.
- Autofocus-related capabilities.
- PDAF-related capabilities.
- Crop and binning configurations.

Determine the best source-supported candidates for:

- Everyday selfie preview.
- Maximum-resolution photography.
- Smooth 60 FPS selfie recording.
- Video calling.
- High-speed recording.

Clearly distinguish hardware capability from currently implemented Nuxel functionality.

## 09 — Front auxiliary S5K4HA: maximum-priority intermediate-mode investigation

This is one of the most important objectives of SHERLOCK PRE-24.

The front auxiliary camera must not be restricted to only:

- 3104×2326 at approximately 24 FPS.
- 768×576 at 120 FPS.

The owner explicitly wants useful intermediate native modes, especially genuine 60 FPS configurations.

Perform an exhaustive investigation of all S5K4HA source material.

Search specifically for:

- Native full-resolution 24 FPS modes.
- Native full-resolution 30 FPS modes.
- Intermediate 30 FPS modes.
- Intermediate 60 FPS modes.
- 1920×1080 at 60 FPS.
- 1280×720 at 60 FPS.
- Native binned modes suitable for 1080p60.
- Native binned modes suitable for 720p60.
- Intermediate 4:3 modes.
- Intermediate 16:9 modes.
- Additional native resolutions between 768×576 and 3104×2326.
- Higher-resolution 120 FPS modes.
- Additional high-speed modes.
- Low-power modes.

These are search targets, not confirmed capabilities.

Investigate the actual setfile contents rather than relying exclusively on filenames.

Where relevant, decode source-backed sensor register values to determine:

- Actual output dimensions.
- Crop start and end coordinates.
- Binning factors.
- Subsampling.
- Frame length.
- Line length.
- PLL configuration.
- Actual calculated FPS.
- MIPI output configuration.

Use reliable sensor-specific register documentation or source-defined semantics.

Do not invent undocumented register meanings.

Determine whether an intermediate 60 FPS mode preserves the useful front auxiliary ultrawide field of view.

Distinguish:

- Full-field sensor binning.
- Central sensor cropping.
- Digital output scaling.
- Genuine native sensor readout modes.

A heavily cropped 60 FPS mode may be less useful for Mission 23 than a slightly lower-resolution mode preserving the full optical field of view.

If exact 1080p60 is unavailable, identify the closest source-supported native equivalent.

If exact 720p60 is unavailable, identify the closest source-supported native equivalent.

If no intermediate 60 FPS mode can be established, document precisely what was searched and what evidence remains missing.

Do not conclude that a mode is physically impossible merely because its setfile has not been located.

Do not construct speculative overclocked register configurations.

## 10 — Hardware controls and additional camera capabilities

For each physical camera, investigate source-backed support for:

- Automatic exposure.
- Manual exposure.
- Analog gain.
- Digital gain.
- Automatic white balance dependencies.
- Manual white balance dependencies.
- Autofocus.
- Manual focus.
- PDAF.
- Focus position control.
- Optical image stabilization.
- Electronic image stabilization.
- Flash.
- Torch.
- HDR.
- Multi-exposure capture.
- Burst photography.
- High-speed capture.
- RAW photography.
- Sensor test patterns.
- Hardware horizontal flip.
- Hardware vertical flip.
- Orientation configuration.
- Embedded metadata.
- Lens shading calibration.
- Defect pixel correction.
- Sensor temperature reporting.
- Other discoverable hardware controls.

Identify whether each feature belongs to:

- The physical image sensor.
- A separate lens actuator.
- A separate stabilization controller.
- The flash controller.
- The Exynos ISP.
- Samsung proprietary userspace.
- A native software implementation.

Do not classify a proprietary software feature as an inherent sensor capability.

Record dependencies and known implementation gaps.

## 11 — Samsung application exposure versus native hardware capability

Investigate which discovered modes were:

- Exposed by the original Samsung camera application.
- Advertised through Android camera characteristics.
- Used internally by Samsung camera services.
- Available in sensor setfiles but not exposed through the original application.
- Restricted to specific device variants.
- Restricted to particular camera module revisions.
- Restricted to special capture pipelines.

Where available, inspect relevant firmware configuration and camera metadata.

Clearly distinguish:

1. Native sensor capability.
2. Board-supported sensor configuration.
3. Samsung application exposure.
4. Existing Nuxel implementation.
5. Existing Nuxel physical qualification.

These are separate evidence levels.

The fact that Samsung did not expose a particular mode in its camera application does not automatically make it unsafe.

The fact that a mode exists in a sensor setfile does not automatically make it safe or functional on our exact handset.

## 12 — Exynos 9820 receiver, ISP and encoder limitations

Investigate the relevant hardware pipeline constraints.

Cover:

- CSIS receiver capabilities.
- Supported MIPI lane configurations.
- RAW10 and other supported RAW formats.
- Maximum supported receiver dimensions.
- DMA constraints.
- Buffer allocation requirements.
- CMA requirements.
- Shared camera hardware dependencies.
- Exynos ISP processing limits.
- Mali-G76 GPU processing considerations.
- Exynos MFC H.264 capabilities.
- Exynos MFC H.265 capabilities.
- Maximum source-backed encoding resolutions.
- Maximum source-backed encoding frame rates.
- High-speed recording dependencies.

Distinguish:

- Native sensor resolution and FPS.
- Receiver throughput.
- Processed image resolution and FPS.
- Displayed preview resolution and FPS.
- Encoded video resolution and FPS.

Do not claim 4K60 recording merely because a sensor can produce a 4K-class 60 FPS RAW stream.

Document the qualified firmware dependency for hardware encoding.

Do not load firmware or perform hardware experiments.

## 13 — Compare against existing Nuxel implementation

Read existing Nuxel camera sources and mission evidence without modifying them.

Inspect relevant:

- Sensor drivers.
- Native firmware containers.
- Camera runtime.
- Sensor mode configuration.
- Receiver configuration.
- Native ISP.
- GPU shader pipeline.
- DMA-BUF implementation.
- Camera provider.
- Mission 22 capability matrices.
- Mission 23 evidence, if available.
- Existing physical acceptance documents.

For every discovered stock mode, classify current Nuxel status:

- Physically verified.
- Implemented and deployed but not fully qualified.
- Implemented offline.
- Source-supported but not implemented.
- Implementation status unknown.
- Blocked by receiver or processing dependencies.
- Blocked by missing firmware.
- Not applicable to this board.
- Insufficient evidence.

Verify current branch and commit references before describing implementation status.

Do not treat an old acceptance document as proof that the current deployed artifacts remain regression-free.

Do not access the handset to establish live status.

Report source and historical physical evidence only.

## 14 — Evidence classification and confidence

Every discovered mode must receive an explicit evidence classification.

Use:

### BOARD_CONFIRMED

Exact sensor mode is supported by matching board-specific source configuration.

### SENSOR_SOURCE_CONFIRMED

Exact mode exists in relevant sensor source, but board-specific compatibility requires further verification.

### FIRMWARE_ADVERTISED

Mode is advertised in matching Samsung firmware or camera metadata, but the complete native configuration has not been located.

### NUXEL_PHYSICALLY_VERIFIED

Existing Nuxel physical evidence demonstrates the mode. Cite exact evidence and artifact context.

### NUXEL_OFFLINE_IMPLEMENTED

Native implementation exists but physical qualification remains pending.

### CANDIDATE_REQUIRES_INVESTIGATION

Partial evidence exists but is insufficient for a supported-mode claim.

### NOT_APPLICABLE

Evidence establishes that the mode belongs to another device, module variant or incompatible configuration.

### UNKNOWN

Available material is insufficient to determine support.

Use multiple classifications where applicable to distinguish hardware evidence from Nuxel implementation status.

Never classify a mode as physically verified solely because it appears in Samsung source.

Never classify an unimplemented mode as unsupported solely because Nuxel does not currently expose it.

## 15 — Safety assessment

For every candidate mode, document:

- Whether exact source-backed timing exists.
- Whether board-specific compatibility is established.
- Whether required clock settings are known.
- Whether required MIPI settings are known.
- Whether receiver configuration is known.
- Whether electrical and timing limits are preserved.
- Whether native implementation is already available.
- Whether a kernel change may be required.
- Whether userspace-only implementation may be sufficient.
- Whether physical qualification is required.

Classify deployment implications:

- Existing mode, no kernel change expected.
- Userspace configuration change.
- Sensor firmware table extension.
- Kernel module update.
- Kernel image update potentially required.
- Additional investigation required.

Do not equate every kernel module update with a mandatory TWRP flash.

Determine whether a compatible module-only deployment might be possible.

Do not perform deployment.

Absolutely forbidden:

- Sensor overclocking.
- Voltage increases.
- Speculative PLL settings.
- Speculative MIPI settings.
- Disabling thermal protection.
- Fabricated register tables.
- Unsupported electrical configurations.
- Speculative firmware loading.
- Speculative flashing.

The objective is to unlock intended native hardware capabilities safely.

## 16 — Recommended profiles for Mission 24

Based exclusively on established source evidence, recommend candidate profiles for each physical camera.

Include:

### Balanced

Best practical combination of resolution, FPS, field of view and processing efficiency.

### Performance

Highest useful source-supported continuous frame rate.

### Maximum Quality

Highest useful native still-image resolution.

### High-resolution Video

Highest plausible source-supported recording configuration, with pipeline dependencies clearly identified.

### Slow Motion

Source-supported high-speed capture modes.

### Low Power

Efficient native modes suitable for reduced processing workload.

### Pro / Custom

All qualified or potentially qualifiable native mode combinations.

Preserve existing working modes.

Do not recommend exposing unqualified candidates in production applications.

Specifically recommend:

- Rear ultrawide 2304×1728 at 60 FPS as a performance candidate.
- Front auxiliary intermediate 60 FPS modes where established.
- Full-resolution still capture as an optional quality profile.
- Efficient intermediate modes for everyday use.

Clearly label recommendations as proposed profiles, not physical acceptance results.

## 17 — Consolidated kernel preparation recommendations

Identify every additional sensor mode that may require native driver or kernel changes.

Produce a consolidated implementation checklist for M22, M23 and M24.

For each required change, identify:

- Sensor.
- Mode.
- Source reference.
- Relevant driver.
- Relevant firmware table.
- Receiver dependencies.
- Existing implementation gap.
- Expected deployment method.
- Physical qualification requirements.

Group changes that could reasonably be consolidated into a single compatible kernel candidate.

Highlight opportunities to avoid repeated TWRP flashes.

Do not build, deploy or flash a kernel during this investigation.

Do not modify implementation files.

The purpose is to give the implementation agents a complete roadmap before the next kernel candidate is prepared.

## 18 — Required document structure

Create:

`~/x/nuxel/camageddon-modes.md`

Use the following structure.

# NUXEL CAMAGEDDON — DEFINITIVE CAMERA MODE REFERENCE

## Executive Summary

Summarize:

- Number of physical sensors investigated.
- Number of unique native modes discovered.
- Number of board-confirmed modes.
- Number of sensor-source-confirmed modes.
- Number of existing Nuxel modes.
- Number of newly discovered implementation candidates.
- Number of intermediate 60 FPS modes.
- Number of high-speed modes.
- Most important new discoveries.
- Remaining evidence gaps.

## 1. Device and Source Provenance

Document exact target hardware, firmware versions, kernel source versions, archive locations and source confidence.

## 2. Five-Eye Master Capability Matrix

Create a concise overview of all five physical cameras.

Include:

- Maximum discovered native resolution.
- Maximum discovered continuous FPS.
- Highest discovered resolution at 60 FPS.
- Highest discovered resolution at 120 FPS.
- Existing Nuxel modes.
- New candidates.
- Hardware controls.
- Evidence confidence.

## 3. Rear Main — S5K2L4

Complete native mode table, technical timing details, source references, current Nuxel status and recommendations.

## 4. Rear Ultrawide — S5K3P9

Complete native mode table, technical timing details, source references, current Nuxel status and recommendations.

## 5. Rear Telephoto — S5K3M3

Complete native mode table, technical timing details, source references, current Nuxel status and recommendations.

## 6. Front Main — S5K3J1

Complete native mode table, technical timing details, source references, current Nuxel status and recommendations.

## 7. Front Auxiliary — S5K4HA

Complete native mode table, technical timing details, source references, current Nuxel status and recommendations.

Include a dedicated subsection:

### Intermediate 60 FPS and Ultrawide Field-of-View Investigation

## 8. Hardware Controls and Special Capabilities

Compare autofocus, OIS, HDR, flash, RAW, mirroring and other source-backed features across all five sensors.

## 9. Receiver, Processing and Encoding Constraints

Separate sensor capability from actual end-to-end video capability.

## 10. Samsung Application Modes Versus Native Hardware Modes

Document meaningful differences.

## 11. Existing Nuxel Implementation Versus Discoverable Hardware

Identify missing modes, incomplete implementations and existing qualification evidence.

## 12. Recommended Mission 24 Camera Profiles

Provide per-sensor recommendations for Balanced, Performance, Maximum Quality, High-resolution Video, Slow Motion, Low Power and Pro modes.

## 13. Consolidated Kernel and Firmware Implementation Checklist

Identify changes required for M22, M23 and M24.

## 14. Safety and Physical Qualification Requirements

Identify dependencies, risks, deployment implications and required tests.

## 15. Unresolved Questions and Missing Evidence

Explicitly list anything that cannot be established.

## 16. Source Reference Index

Provide exact source references for every significant claim.

## 17. Final SHERLOCK Verdict

Summarize discoveries, implementation opportunities and recommended next actions.

## 19 — Mandatory per-sensor table format

Each sensor must have a comprehensive mode table containing at minimum:

| Mode ID | Native Resolution | MP | Nominal FPS | Calculated FPS | Aspect Ratio | Binning/Crop | Continuous/Burst | RAW Format | MIPI Configuration | Nuxel Status | Evidence Classification | Source Reference |

Where a value is unavailable, use UNKNOWN or NOT ESTABLISHED.

Do not fabricate missing values.

If the table becomes excessively wide, separate detailed timing parameters into a second linked table using stable mode identifiers.

Every discovered mode must be represented.

Sort modes logically by resolution and FPS.

Preserve distinct configurations that share the same nominal resolution and frame rate but differ in crop, HDR, timing, binning or hardware requirements.

## 20 — Source traceability requirements

Every significant capability claim must be traceable to original evidence.

Record:

- Archive filename.
- Extracted source path.
- Source filename.
- Function or array name.
- Relevant line range where available.
- Source revision or firmware version.
- Setfile variant.
- Relevant mode identifier.

Where practical, record SHA-256 hashes for important source files and extracted reference material.

For binary firmware evidence, document:

- Binary filename.
- Firmware version.
- Relevant offset or symbol.
- Extraction or interpretation method.
- Confidence limitations.

Do not present arbitrary binary byte sequences as verified sensor configuration.

Prefer matching original source over inferred binary behavior.

## 21 — Cross-check and completeness audit

Before finalizing the document:

- Verify all five physical cameras are covered.
- Verify every discovered mode enumeration has been accounted for.
- Verify setfile arrays against corresponding timing structures.
- Verify declared dimensions against source-backed register values where possible.
- Verify nominal FPS against calculated timing where possible.
- Verify board-specific restrictions.
- Verify alternative setfile variants.
- Verify duplicate mode handling.
- Verify existing Nuxel mode classifications.
- Verify intermediate 60 FPS investigations.
- Verify front auxiliary field-of-view analysis.
- Verify source references.
- Verify safety classifications.
- Verify no unsupported capability is presented as established.

If a discrepancy remains, record it explicitly.

Do not stop after finding one useful new mode.

Complete the entire five-sensor investigation.

## 22 — Final deliverable and reporting

Write the completed document to:

`~/x/nuxel/camageddon-modes.md`

Verify that the file exists, is readable and contains all required sections.

Report:

- Exact document path.
- Document size.
- Number of source files investigated.
- Number of unique native modes discovered per sensor.
- Total number of unique native modes discovered.
- Number of newly discovered modes absent from Nuxel.
- Number of board-confirmed modes.
- Number of intermediate 60 FPS candidates.
- Front auxiliary 60 FPS investigation verdict.
- Highest source-backed continuous FPS per sensor.
- Highest source-backed resolution per sensor.
- Most promising everyday performance modes.
- Most promising maximum-quality modes.
- Most promising high-speed modes.
- Remaining evidence gaps.
- Consolidated kernel implementation recommendations.
- Potential additional TWRP requirements.
- SHERLOCK investigation completion percentage.
- Number of genuine new discovery BAMs.
- SHERLOCK BAM-O-METER.

Use one final status:

`SHERLOCK_PRE24_COMPLETE`

All five sensors have been exhaustively investigated within the available source material, the document is complete and all evidence gaps are explicitly recorded.

`SHERLOCK_PRE24_COMPLETE_WITH_SOURCE_GAPS`

The investigation is complete, but missing source material prevents establishing some capabilities.

`SHERLOCK_PRE24_BLOCKED`

Required source material or access is unavailable and the investigation cannot be completed.

Do not declare any camera mode physically qualified as a result of this offline investigation.

Do not automatically start Mission 24.

---

BEGIN INVESTIGATION IMMEDIATELY.

NO HANDSET ACCESS.
NO FLASHING.
NO DEPLOYMENT.
NO DRIVER MODIFICATIONS.
NO SPECULATIVE MODES.
NO FAKE FPS.
NO FAKE HARDWARE CAPABILITIES.
NO MISSED INTERMEDIATE MODES.
NO UNVERIFIED ASSUMPTIONS.

FIVE PHYSICAL CAMERAS.
EVERY DISCOVERABLE NATIVE MODE.
EVERY USEFUL INTERMEDIATE RESOLUTION.
EVERY SOURCE-SUPPORTED FRAME RATE.
MAXIMUM HARDWARE INTELLIGENCE.

SHERLOCK PRE-24.

OPERATION FIVE EYES INTELLIGENCE.

CAMAGEDDON INTELLIGENCE BAMAGEDDON.
