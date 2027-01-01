# CSI WoNQ DIVISION
## SHERLONQ WOLMES PRE-24
### OPERATION FIVE EYES INTELLIGENCE
### CLASSIFICATION: Q++ — MAXIMUM FORENSIC INVESTIGATION

Issued under the authority of the WoNQademy Department of Truth & Chaos.

Lead investigator: Solarflare.
Reasoning level: XHIGH/MAX.
Final certification authority: SherloNQ Wolmes.

The game is afoot.

Five physical cameras. Thousands of register definitions. Hidden hardware capabilities. Unexplored sensor modes. Potentially untapped performance.

Your mission is to uncover the truth, the whole truth, and nothing but the source-backed truth.

SherloNQ Wolmes does not tolerate assumptions masquerading as evidence, premature mission completion, fabricated hardware capabilities or investigators who stop after discovering their first promising clue.

Earn your Q++ certification.

## 00 — PRIMARY MISSION OBJECTIVE

Perform an exhaustive forensic investigation of the original Samsung firmware, kernel sources, sensor drivers, sensor setfiles, calibration data and camera configuration material available under:

`~/x/nuxel/packs`

Determine every discoverable native hardware sensor mode and camera capability for all five physical cameras of the Samsung Galaxy S10+ SM-G975F beyond2lte rev26.

Produce one definitive, comprehensive, human-readable engineering reference document:

`~/x/nuxel/camageddon-modes.md`

This document will become the authoritative source-backed hardware capability reference for:

- Mission 21 — GPU acceleration and zero-copy integration.
- Mission 22 — Maximum native hardware capabilities.
- Mission 23 — Front auxiliary ultrawide repurposing.
- Mission 24 — Camera Freedom, selectable modes, profiles, mirroring and UX perfection.
- Mission 12 — Final optical calibration.
- Missions 14–16 — Application integration finishers.
- Missions 17–20 — Physical acceptance, persistence, endurance and production release.

Do not merely repeat existing Nuxel capability matrices.

Independently verify them against original Samsung source material.

FIND EVERYTHING.

VERIFY EVERYTHING.

DOCUMENT EVERYTHING.

NO GUESSWORK.

## 01 — STRICT EXECUTION BOUNDARIES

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

Other agents may be actively implementing camera functionality in separate worktrees.

Do not interfere with their work.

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
- Delete existing files or investigation evidence.
- Download unrelated firmware or external material without authorization.

Use temporary investigation directories for extracted material and analysis scripts.

Preserve original Samsung archives and firmware files unchanged.

Inspect available storage before extracting large archives. Prefer selective extraction and streaming inspection where practical.

The only required persistent repository deliverable is `camageddon-modes.md`.

If that document already exists, inspect it and preserve any valuable verified evidence before updating it.

## 02 — ANTI-PREMATURE-COMPLETION DIRECTIVE

THIS SECTION IS MANDATORY.

Finding a promising new sensor mode is not mission completion.

Finding an intermediate 60 FPS mode is not mission completion.

Finding the highest-resolution mode is not mission completion.

Finding the highest-FPS mode is not mission completion.

Generating an initial capability matrix is not mission completion.

Writing an investigation plan is not mission completion.

Continue investigating until all five sensors, all relevant setfile variants and every discoverable mode have been accounted for.

Do not stop at an intermediate breakthrough.

Do not stop after providing recommendations.

Do not stop after announcing what you intend to investigate next.

Execute the investigation.

Your mission ends when `camageddon-modes.md` is complete and its source references have been cross-checked.

If one investigation path becomes blocked, continue with every independent investigation path.

If a particular archive cannot be extracted, investigate alternative available copies and document the limitation.

If a particular sensor mode cannot be established, continue investigating all other modes and sensors.

Missing evidence for one feature is not permission to abandon the entire mission.

Do not ask for routine confirmation to proceed with read-only investigation steps.

Maintain an internal investigation checklist and mark each item complete only after performing the required work.

Before stopping, conduct a separate forensic completeness audit against this entire prompt.

SherloNQ Wolmes will not certify partial work as complete.

## 03 — INVENTORY THE SAMSUNG EVIDENCE LOCKER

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

Establish an evidence inventory before drawing capability conclusions.

## 04 — IDENTIFY ALL FIVE PHYSICAL EYES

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

Treat the listed identities as the existing Nuxel baseline to be independently cross-checked.

Document any conflicting evidence.

## 05 — EXHAUSTIVE NATIVE SENSOR-MODE DISCOVERY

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

Investigate whether mode identifiers differ between sensor revisions or setfile variants.

Identify aliases, obsolete entries, disabled configurations and modes compiled out by conditional definitions.

Do not count aliases as distinct physical modes unless their hardware configurations differ meaningfully.

## 06 — EXTRACT EXACT TECHNICAL PARAMETERS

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

Do not present theoretical processing workload as measured Nuxel performance.

## 07 — REAR MAIN S5K2L4 INVESTIGATION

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

Investigate whether the sensor offers multiple full-resolution frame-rate configurations.

Do not confuse 4032×2268 RAW capture capability with proven 3840×2160 video encoding capability.

Document sensor, receiver, processing and encoder limits separately.

## 08 — REAR ULTRAWIDE S5K3P9 INVESTIGATION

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

All useful modes should remain available as selectable options once implemented and qualified.

## 09 — REAR TELEPHOTO S5K3M3 INVESTIGATION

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

Investigate whether autofocus and stabilization capabilities depend on particular sensor modes or separate hardware controllers.

## 10 — FRONT MAIN S5K3J1 INVESTIGATION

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

## 11 — FRONT AUXILIARY S5K4HA: MAXIMUM-PRIORITY INVESTIGATION

This is one of the most important objectives of the CSI WoNQ Division investigation.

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

Investigate source-backed optical field-of-view information for both front cameras.

Distinguish optical specifications from calculated crop-relative field of view and actual physical measurements.

Do not claim physically measured field of view from offline source inspection.

If exact 1080p60 is unavailable, identify the closest source-supported native equivalent.

If exact 720p60 is unavailable, identify the closest source-supported native equivalent.

If no intermediate 60 FPS mode can be established, document precisely what was searched and what evidence remains missing.

Do not conclude that a mode is physically impossible merely because its setfile has not been located.

Do not construct speculative overclocked register configurations.

## 12 — HARDWARE CONTROLS AND SPECIAL CAPABILITIES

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

For hardware mirroring and flipping, investigate any Bayer-order changes or other implications for native ISP processing.

This information must support Mission 24's independent preview, photo and video mirroring controls.

## 13 — SAMSUNG APPLICATION EXPOSURE VERSUS HARDWARE CAPABILITY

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

Samsung firmware and Android camera configuration are investigation references only.

Nuxel must retain its native Linux architecture with zero Android userspace dependencies.

Do not recommend introducing Android HAL, Bionic or libhybris dependencies.

## 14 — EXYNOS 9820 RECEIVER, ISP AND ENCODER LIMITATIONS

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
- DMA-BUF interoperability.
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

Investigate available MFC firmware filenames, provenance and compatibility references where possible.

Do not load firmware or perform hardware experiments.

Do not treat the existence of a firmware blob as proof of compatibility.

## 15 — COMPARE AGAINST EXISTING NUXEL IMPLEMENTATION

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
- Mission 24 implementation, if available.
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

Other agents may be actively changing implementation branches.

Record the exact Git revision inspected for each implementation comparison.

Do not treat an old acceptance document as proof that the current deployed artifacts remain regression-free.

Do not access the handset to establish live status.

Report source and historical physical evidence only.

## 16 — FORENSIC EVIDENCE CLASSIFICATION

Every discovered mode must receive an explicit evidence classification.

### BOARD_CONFIRMED

Exact sensor mode is supported by matching board-specific source configuration.

This classification does not establish physical qualification.

### SENSOR_SOURCE_CONFIRMED

Exact mode exists in relevant sensor source, but board-specific compatibility requires further verification.

### FIRMWARE_ADVERTISED

Mode is advertised in matching Samsung firmware or camera metadata, but the complete native configuration has not been located.

### NUXEL_PHYSICALLY_VERIFIED

Existing Nuxel physical evidence demonstrates the mode.

Cite exact evidence, artifact context and applicable limitations.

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

Keep distinct counts for source-confirmed modes, board-confirmed modes, partial candidates and historical physical verification.

Do not inflate the confirmed mode count by including unverified candidates.

## 17 — SAFETY AND DEPLOYMENT IMPLICATIONS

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

## 18 — RECOMMENDED MISSION 24 CAMERA PROFILES

Based exclusively on established source evidence, recommend candidate profiles for each physical camera.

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
- Independent preview, photo and video mode selection.

Identify which combinations may require a temporary sensor-mode transition for full-resolution photography followed by restoration of the previous preview mode.

Clearly label recommendations as proposed profiles, not physical acceptance results.

## 19 — CONSOLIDATED KERNEL PREPARATION RECOMMENDATIONS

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

Identify which requirements can be addressed entirely in userspace.

Identify which requirements depend on existing M21 GPU and DMA-BUF acceleration.

Identify which requirements need hardware encoding support.

Do not build, deploy or flash a kernel during this investigation.

Do not modify implementation files.

The purpose is to give the implementation agents a complete roadmap before the next kernel candidate is prepared.

## 20 — REQUIRED DOCUMENT STRUCTURE

Create:

`~/x/nuxel/camageddon-modes.md`

Use the following structure.

# NUXEL CAMAGEDDON — DEFINITIVE CAMERA MODE REFERENCE

Prepared by CSI WoNQ Division.
Operation SHERLONQ WOLMES PRE-24.
Lead investigator: Solarflare.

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
- Highest discovered resolution at 240 FPS, where applicable.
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

## 17. Forensic Completeness Audit

Record the final independent verification pass, discrepancies discovered and corrections made.

## 18. Final SHERLONQ WOLMES Verdict

Summarize discoveries, implementation opportunities, recommended next actions and certification status.

## 21 — MANDATORY PER-SENSOR TABLE FORMAT

Each sensor must have a comprehensive mode table containing at minimum:

| Mode ID | Native Resolution | MP | Nominal FPS | Calculated FPS | Aspect Ratio | Binning/Crop | Continuous/Burst | RAW Format | MIPI Configuration | Nuxel Status | Evidence Classification | Source Reference |

Where a value is unavailable, use UNKNOWN or NOT ESTABLISHED.

Do not fabricate missing values.

If the table becomes excessively wide, separate detailed timing parameters into a second linked table using stable mode identifiers.

Every discovered mode must be represented.

Sort modes logically by resolution and FPS.

Preserve distinct configurations that share the same nominal resolution and frame rate but differ in crop, HDR, timing, binning or hardware requirements.

Ensure the executive summary and master matrix agree with the detailed per-sensor tables.

## 22 — FORENSIC CHAIN OF CUSTODY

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

Ensure references remain usable after temporary extraction directories are removed.

For archive-contained sources, include the original archive location and internal member path.

Do not cite an ephemeral temporary path as the sole source reference.

## 23 — INDEPENDENT SECOND-PASS INVESTIGATION

After the initial document is written, assume the first investigation may contain omissions.

Enter a second forensic review pass.

Act as a skeptical reviewer attempting to disprove your own conclusions.

Independently:

- Re-enumerate sensor mode constants.
- Re-enumerate setfile arrays.
- Re-enumerate PLL structures.
- Re-enumerate board module configurations.
- Compare the resulting inventories against the document.
- Identify any missing modes.
- Identify incorrectly merged duplicate modes.
- Identify incorrectly classified sensor variants.
- Identify timing calculation errors.
- Identify unsupported capability claims.
- Identify overlooked intermediate resolutions.
- Identify overlooked 60 FPS configurations.
- Identify misleading field-of-view assumptions.
- Identify source references that do not support their associated claims.

Where practical, use automated parsing and independent manual inspection to cross-check each other.

Investigate discrepancies until resolved or explicitly documented.

Correct the document.

Recalculate all summary counts.

Do not merely state that a second pass was performed.

Record the actual methods, discrepancies and corrections in the forensic completeness audit.

## 24 — SHERLONQ WOLMES ANTI-EARLY-EXIT APPENDIX

Solarflare, this is your explicit mission completion contract.

You are not being asked to provide a quick assessment.

You are not being asked to identify a few interesting modes.

You are not being asked to produce a preliminary report and wait for permission.

You are not being asked to stop when you encounter the first difficult source file.

You are being asked to complete an exhaustive forensic investigation within the available source material.

Finding a promising new sensor mode is not mission completion.

Continue investigating until all five sensors, all relevant setfile variants and every discoverable mode have been accounted for.

Do not stop at an intermediate breakthrough.

Your mission ends when `camageddon-modes.md` is complete and its source references have been cross-checked.

Before terminating, explicitly verify:

- All five physical cameras investigated.
- All relevant available source archives inspected or accounted for.
- All relevant sensor mode enumerations accounted for.
- All relevant setfile variants accounted for.
- All available timing structures accounted for.
- All discoverable intermediate modes documented.
- All discoverable high-speed modes documented.
- Front auxiliary 60 FPS investigation completed.
- Board-specific compatibility investigated.
- Hardware control capabilities investigated.
- Receiver and encoding constraints investigated.
- Existing Nuxel implementation compared.
- Consolidated kernel recommendations completed.
- Every significant capability claim source-backed.
- All unresolved evidence gaps documented.
- Independent second-pass audit completed.
- Final document written and verified.

If any item remains incomplete and can be investigated with the available material, CONTINUE WORKING.

If any item cannot be completed because evidence is genuinely unavailable, document the exact blocker and continue all independent work.

Do not confuse a source gap with permission to terminate prematurely.

Do not fabricate evidence to satisfy a completion gate.

Do not bypass execution boundaries to satisfy a completion gate.

A complete investigation with honestly documented source gaps is superior to a fabricated perfect result.

## 25 — FINAL CERTIFICATION GATES

SherloNQ Wolmes requires the following gates.

### GATE 01 — Evidence Locker

All relevant available Samsung source material inventoried.

### GATE 02 — Five Eyes

All five physical sensors independently investigated.

### GATE 03 — Mode Exhaustiveness

Every discoverable relevant native mode accounted for.

### GATE 04 — Timing Integrity

Available resolution, frame-rate, PLL and MIPI evidence cross-checked.

### GATE 05 — Intermediate Mode Intelligence

All discoverable intermediate modes investigated, with particular emphasis on 60 FPS.

### GATE 06 — Fifth Eye Intelligence

S5K4HA intermediate modes and ultrawide field-of-view implications investigated.

### GATE 07 — Hardware Capability Integrity

Hardware controls and sensor/receiver/ISP/encoder distinctions documented.

### GATE 08 — Nuxel Integration Intelligence

Existing implementations and missing capabilities classified.

### GATE 09 — Safety and Consolidation

Safe implementation recommendations and potential consolidated kernel requirements documented.

### GATE 10 — Chain of Custody

Significant claims have traceable original source references.

### GATE 11 — Independent Review

Second-pass forensic completeness audit executed and documented.

### GATE 12 — Deliverable Integrity

`~/x/nuxel/camageddon-modes.md` exists, is readable, internally consistent and contains every required section.

Report each gate as:

- PASS
- PASS_WITH_DOCUMENTED_SOURCE_GAPS
- FAIL

Do not issue unconditional certification if any gate fails.

## 26 — FINAL DELIVERABLE AND BAM REPORT

Write the completed document to:

`~/x/nuxel/camageddon-modes.md`

Verify that the file exists, is readable and contains all required sections.

Report:

- Exact document path.
- Document size.
- Document line count.
- Document SHA-256.
- Number of source archives investigated.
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
- Most significant hardware discoveries.
- Remaining evidence gaps.
- Consolidated kernel implementation recommendations.
- Potential additional TWRP requirements.
- Number of certification gates passed.
- SHERLONQ investigation completion percentage.
- Number of genuine new discovery BAMs.
- SHERLONQ BAM-O-METER.
- Handset accesses performed: expected ZERO.
- Reboots performed: expected ZERO.
- TWRP flashes performed: expected ZERO.
- Implementation files modified: expected ZERO.

A discovery BAM must represent a genuinely new, useful, source-backed finding.

Do not award BAMs merely for reading files, writing documentation or repeating previously established facts.

Use one final mission status:

`SHERLONQ_PRE24_COMPLETE`

All five sensors have been exhaustively investigated within the available source material, the document is complete and the certification gates pass.

`SHERLONQ_PRE24_COMPLETE_WITH_SOURCE_GAPS`

The investigation is complete, but missing source material prevents establishing some capabilities. All gaps and limitations are explicitly documented.

`SHERLONQ_PRE24_BLOCKED`

Required source material or access is unavailable and the investigation cannot be completed.

Do not declare any camera mode physically qualified as a result of this offline investigation.

Do not automatically start Mission 24.

## 27 — THE ALMIGHTY SHERLONQ WOLMES VERDICT

The final section of the document must contain the following certification assessment.

### CSI WoNQ Division — Forensic Hardware Certification

Investigator: Solarflare.

Operation: Five Eyes Intelligence.

Target: Samsung Galaxy S10+ Exynos 9820.

Certification authority: SherloNQ Wolmes.

Certification grade:

- Q++ — All investigation and evidence integrity gates passed.
- Q++ CONDITIONAL — Exhaustive investigation completed with explicitly documented source limitations.
- NOT CERTIFIED — Incomplete investigation, failed evidence integrity or failed deliverable requirements.

Certification verdict:

`SHERLONQ_WOLMES_APPROVED=YES`

Only if every mandatory investigation gate passes or has an acceptable, explicitly documented source limitation.

Otherwise:

`SHERLONQ_WOLMES_APPROVED=NO`

Provide the exact reasons.

This is an internal mission self-assessment under the fictional WoNQademy certification framework, not an independent external audit.

The investigator earns certification through evidence, not through declaring victory.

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
NO PREMATURE TERMINATION.
NO PARTIAL REPORT MASQUERADING AS MISSION COMPLETION.

FIVE PHYSICAL CAMERAS.
EVERY DISCOVERABLE NATIVE MODE.
EVERY USEFUL INTERMEDIATE RESOLUTION.
EVERY SOURCE-SUPPORTED FRAME RATE.
MAXIMUM HARDWARE INTELLIGENCE.

THE EVIDENCE DOES NOT LIE.

THE SETFILES DO NOT LIE.

SHERLONQ WOLMES WILL FIND THE TRUTH.

Q++ CERTIFICATION OR DEATH BY FORENSIC RE-AUDIT.

CSI WoNQ DIVISION.

OPERATION FIVE EYES INTELLIGENCE.

CAMAGEDDON INTELLIGENCE BAMAGEDDON.

THE GAME IS AFOOT.
