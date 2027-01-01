# CSI WoNQ DIVISION — ROUND TWO

## SHERLONQ WOLMES PRE24B

### OPERATION: THE MISSING FIVE — THE FINAL FORENSIC CONQUEST

CLASSIFICATION: Q++ UNCONDITIONAL CERTIFICATION ATTEMPT

AGENT: SOLARFLARE HIGH

STRICT OFFLINE — ACTION ONLY — HYPERFOCUS — AESSWYPE-PROOF

ONE AUTHORITATIVE DOCUMENT. ZERO FRAGMENTATION. ZERO GUESSWORK.

---

## 00 — MISSION OBJECTIVE

The previous SHERLONQ PRE24 Five Eyes Intelligence investigation established:

- Five physical camera sensors investigated.
- 123 setfile pointer entries inventoried.
- 73 setA pointer entries.
- 71 operational setA configurations.
- 70 board-matched operating configurations.
- 55 operational setA configurations absent from the previously inspected M22 native arrays.
- 50 alternative setB entries.
- Q++ CONDITIONAL certification.

Previous estimated investigation completion: 95%.

Your objective is to complete the remaining forensic investigation, resolve every independently resolvable source gap, and earn unconditional SherloNQ Wolmes Q++ certification wherever the evidence permits.

The first investigation discovered the hardware modes.

ROUND TWO must establish their exact provenance, hardware dependencies, implementation equivalence, compatibility and implementation requirements.

Do not restart the original investigation.

Do not repeat completed work unnecessarily.

Execute the remaining investigations immediately.

---

## 01 — SINGLE AUTHORITATIVE DOCUMENT CONTRACT

The existing authoritative investigation is:

`./camageddon-modes.md`

This is the ONLY persistent investigation deliverable.

ALL new findings, source references, extracted metadata, hardware-control intelligence, register comparisons, implementation mappings, provenance corrections, qualification requirements and final certification results MUST be appended to this document.

DO NOT create separate forensic Markdown documents.

DO NOT create competing mode inventories.

DO NOT split the investigation across multiple deliverables.

DO NOT overwrite or truncate the original investigation.

DO NOT silently rewrite historical findings.

Before beginning:

1. Record the original document SHA-256.
2. Record its original line count and byte size.
3. Identify the final existing numbered section.
4. Preserve the complete original document.
5. Establish the append-only boundary.

Append a new major division:

# PART II — CSI WoNQ DIVISION ROUND TWO: PRE24B FORENSIC SUPPLEMENT

Continue section numbering from the original document.

The original investigation currently ends at Section 18. Therefore, the expected new sections begin at Section 19.

If the actual document has additional sections, continue from its actual final section instead.

Where new evidence corrects an original finding:

- Preserve the original finding.
- Reference its original section and mode ID.
- Explain the correction.
- Cite the stronger evidence.
- Record the corrected classification.
- Explicitly state which previous conclusion is superseded.

The final consolidated authorization matrix appended during PRE24B shall be the controlling reference for subsequent implementation missions.

Historical sections remain valuable evidence, but newer explicitly superseding classifications take precedence.

At completion, verify that the original document remains an exact byte-for-byte prefix of the updated document.

No separate persistent backup or duplicate document is required.

---

## 02 — EXECUTION ENVIRONMENT

Investigation worktree:

`~/x/nuxel-cam-sherlonq`

Primary source and firmware evidence:

`~/x/nuxel/packs`

Authoritative deliverable:

`~/x/nuxel-cam-sherlonq/camageddon-modes.md`

Read-only implementation references:

- `~/x/nuxel`
- `~/x/nuxel-cam-final`
- `~/x/nuxel-cam-m22`
- `~/x/nuxel-cam-m23`
- `~/x/nuxel-cam-m24`

Inspect these worktrees where available.

Record exact Git revisions and relevant file hashes.

Onyx and Flashbang may actively modify their respective worktrees.

Use stable read-only snapshots or pinned Git revisions for comparisons.

Do not assume another agent's working tree remains unchanged throughout this investigation.

---

## 03 — ABSOLUTE OFFLINE EXECUTION BOUNDARY

This investigation is strictly offline with respect to the handset.

ABSOLUTELY FORBIDDEN:

- SSH into the handset.
- ADB connections.
- Live handset filesystem access.
- Camera or microphone acquisition.
- Live EEPROM access.
- Firmware loading.
- Runtime deployment.
- Service restarts.
- Kernel module loading.
- Reboots.
- TWRP flashes.
- Kernel or driver implementation changes.
- Modifications to other agents' worktrees.
- Destructive operations against original archives.
- Resetting or cleaning existing source checkouts.
- Speculative register configurations.
- Fabricated evidence.

Permitted:

- Read-only local source investigation.
- Read-only Git history and object inspection.
- Temporary selective firmware extraction.
- Offline binary static analysis.
- Deterministic analysis scripts.
- Source comparison.
- Timing calculations.
- Retrieval of legitimate publicly available reference sources when necessary.
- Appending findings to `camageddon-modes.md`.

Check available disk space before extracting large archives.

Prefer selective extraction over full archive duplication.

Do not execute proprietary Android binaries.

Temporary investigation files must remain outside tracked production source and must not become additional persistent deliverables.

No routine owner approval is required for permitted investigation operations.

If one evidence path is unavailable, immediately investigate alternative paths and continue independent work.

---

## 04 — SECTION 19: STOCK SAMSUNG VENDOR FORENSICS

Resolve the first remaining gap: original stock vendor images were inventoried but not fully investigated.

Investigate the actual available Samsung SM-G975F firmware packages.

Prioritize:

- Android 10 DTK9 firmware.
- Android 11 FUL1 firmware.
- Other exact-target firmware archives available in `packs`.

Inspect relevant available:

- Vendor filesystem images.
- Camera HAL binaries.
- Camera provider binaries.
- Camera configuration XML.
- Camera configuration JSON.
- Camera characteristics metadata.
- Sensor and module configuration.
- ISP tuning files.
- Camera firmware.
- EEPROM configuration.
- Media codec configuration.
- Media recording profiles.
- High-speed recording profiles.
- Vendor camera libraries.
- Relevant binary strings.
- Static symbols and references.

Use offline extraction, parsing and static analysis.

Do not stop after listing archive contents.

For each physical camera, establish wherever evidence permits:

- Advertised still resolutions.
- Advertised preview resolutions.
- Advertised video resolutions.
- Frame-rate ranges.
- High-speed video modes.
- RAW capabilities.
- Supported stream combinations.
- Autofocus capabilities.
- OIS capabilities.
- EIS capabilities.
- HDR capabilities.
- Burst capabilities.
- Flash and torch capabilities.
- Logical versus physical camera mapping.
- Samsung-specific camera operating modes.

Explicitly distinguish:

1. Native sensor readout.
2. Board-supported sensor configuration.
3. Vendor HAL advertisement.
4. Samsung application exposure.
5. ISP-processed output.
6. Hardware-encoded output.
7. Native Nuxel implementation.
8. Physically qualified Nuxel functionality.

An Android-advertised resolution does not automatically establish native sensor readout.

Append all findings under:

## 19. PRE24B — Stock Samsung Vendor Forensics

Include per-camera tables, exact source references, firmware versions, internal archive paths, binary offsets where applicable, confidence classifications and unresolved evidence gaps.

---

## 05 — SECTION 20: AUTOFOCUS, PDAF AND HARDWARE CONTROLS

Investigate all five physical cameras:

- Rear main S5K2L4.
- Rear ultrawide S5K3P9.
- Rear telephoto S5K3M3.
- Front main S5K3J1.
- Front auxiliary S5K4HA.

Resolve the previously incomplete hardware-control intelligence.

### Autofocus and PDAF

Establish:

- Actual actuator models.
- Product enumeration definitions.
- Board routing.
- Controller addresses.
- Driver availability.
- Power dependencies.
- Initialization dependencies.
- Focus position ranges.
- Focus calibration dependencies.
- PDAF modes.
- PDAF virtual-channel routing.
- Continuous autofocus support.
- Single autofocus support.
- Manual focus support.
- Fixed-focus limitations.

Resolve the previously unidentified `product_name` enumeration values.

Determine whether values such as `0x64` represent actual hardware, a sentinel value, a placeholder or an unsupported configuration.

Do not infer actuator presence merely from a device-tree subnode.

### Remaining sensor controls

Investigate:

- Exposure ranges.
- Analog gain.
- Digital gain.
- Frame-duration controls.
- Hardware flips.
- Bayer order changes.
- Test-pattern support.
- Temperature monitoring.
- Flash controllers.
- Torch controllers.
- Burst behavior.
- Special high-speed behavior.

For every control, establish:

- Physical hardware evidence.
- Original source evidence.
- Existing Nuxel implementation.
- Missing native implementation.
- Dependencies.
- Safe qualification procedure.
- Confidence.

Append all findings under:

## 20. PRE24B — Autofocus, PDAF and Native Hardware Controls

Include a complete five-camera hardware-control matrix.

---

## 06 — SECTION 21: OIS, EIS AND HDR FORENSICS

### Optical image stabilization

Investigate:

- Actual OIS controller identity.
- Board-mounted hardware evidence.
- OIS MCU dependencies.
- OIS firmware dependencies.
- Power and reset sequencing.
- Initialization requirements.
- Gyroscope dependencies.
- Factory calibration requirements.
- Supported stabilization modes.
- Existing Linux driver availability.
- Native Nuxel implementation gaps.

Distinguish actual OIS hardware from placeholder declarations.

### Electronic image stabilization

Investigate:

- Available motion sensor data.
- Timestamp synchronization.
- ISP processing dependencies.
- GPU processing dependencies.
- Crop and overscan requirements.
- Frame timing requirements.
- Native implementation feasibility.

Do not classify EIS as a sensor register capability unless evidence explicitly supports that conclusion.

### HDR

Distinguish:

- Native sensor HDR.
- Multi-exposure sensor readout.
- Staggered exposure modes.
- ISP HDR processing.
- Multi-frame software HDR.
- Vendor-specific HDR processing.

Identify exact source-backed configurations.

Determine dependencies and native implementation feasibility.

Distinguish confirmed capabilities from proprietary behavior that cannot yet be reconstructed.

Append all findings under:

## 21. PRE24B — OIS, EIS and HDR Hardware Intelligence

Provide a per-camera capability and implementation matrix.

---

## 07 — SECTION 22: EEPROM AND FACTORY OPTICAL CALIBRATION

Investigate:

- EEPROM models.
- EEPROM addresses.
- Calibration memory layouts.
- Module identification.
- Sensor revision identification.
- Calibration versions.
- White-balance calibration.
- Lens shading.
- Defective pixel correction.
- Autofocus calibration.
- OIS calibration.
- Lens distortion.
- Optical center.
- Field of view.
- Orientation.
- Physical mounting information.
- Calibration integrity checks.

Identify exact source files, binary layouts and relevant offsets where established.

Determine which information is required by:

- M12 final optical calibration.
- M22 maximum hardware capabilities.
- M23 front auxiliary ultrawide selfie.
- M24 Camera Freedom.

Determine whether factory calibration can improve the existing native image-processing pipeline.

Distinguish generic sensor calibration from unit-specific factory calibration.

Do not treat reference firmware data as the actual handset's unit-specific calibration.

Do not access live EEPROM.

Do not write or modify calibration storage.

Prepare exact non-destructive physical retrieval and validation procedures for later missions wherever necessary.

Append all findings under:

## 22. PRE24B — EEPROM, Module Identity and Factory Optical Calibration

---

## 08 — SECTION 23: EXYNOS MFC HARDWARE ENCODER FORENSICS

This is a critical dependency for M22.

Investigate the Exynos9820 MFC hardware encoder independently from sensor readout capabilities.

Establish:

- Exact MFC hardware generation.
- Exact IP version.
- Expected firmware filename.
- Firmware size.
- Firmware SHA-256.
- Firmware provenance.
- Firmware availability.
- Firmware format.
- Target kernel compatibility.
- MFC IP compatibility.
- Firmware loading requirements.
- Initialization requirements.
- Reserved-memory dependencies.
- IOMMU dependencies.
- DMA requirements.
- Clock and power dependencies.
- V4L2 memory-to-memory interfaces.
- H.264 encoding capabilities.
- H.265/HEVC encoding capabilities.
- Supported profiles and levels.
- Supported input formats.
- DMA-BUF import capabilities.
- Maximum encoding dimensions.
- Maximum supported frame rates.
- Throughput limits.
- Buffer and alignment requirements.
- Thermal limitations.

Previous investigation identified a manifest entry for:

`mfc_fw.bin`

Previously recorded candidate:

- Size: 685832 bytes.
- Expected IP: `0x1300`.
- SHA-256: `f3802d34524f5919c16505c03b4cbfe184963f98787feed6232b643bda68b55f`.

Verify these historical findings against the actual source and available artifacts.

Do not blindly trust the manifest.

Investigate the exact previously recorded firmware source and pinned revision.

Inspect previous MFC failure evidence where available:

- Missing `mfc_fw.bin`.
- Unverified `mfc_fw_flash.bin` candidate.
- Handset instability associated with the previous probe.

Determine what is established about the failure and what remains unknown.

Do not load firmware.

Do not recommend repeating an unsafe or unverified probe.

Explicitly distinguish:

- 4K60 sensor readout.
- 4K60 processed output.
- 4K60 preview.
- 4K60 hardware encoding.
- 4K60 sustained application recording.

Produce an actionable M22 native encoder implementation and safe qualification blueprint.

Append all findings under:

## 23. PRE24B — Exynos9820 MFC Hardware Encoder Intelligence

Include an evidence-backed codec capability matrix and exact unresolved dependencies.

---

## 09 — SECTION 24: EXACT REGISTER-LEVEL EQUIVALENCE AUDIT

Resolve the previous investigation's resolution/FPS-based implementation comparison limitation.

For every operational board-matched configuration, compare the original source configuration against the inspected Nuxel implementation.

Where evidence exists, compare:

- Complete register-write sequences.
- Register addresses.
- Register values.
- Register widths.
- Write ordering.
- Delays.
- Global initialization.
- PLL configuration.
- External clock.
- Pixel clock.
- Frame length.
- Line length.
- MIPI lane count.
- MIPI data rate.
- Output dimensions.
- Crop boundaries.
- Binning.
- Subsampling.
- Virtual channels.
- PDAF routing.
- Exposure constraints.
- Stream initialization.
- Firmware dependencies.

Use deterministic parsing and comparison scripts wherever practical.

Record raw source hashes and normalized register-sequence hashes.

Preserve order-sensitive register writes.

Do not normalize away repeated writes, delays or meaningful sequencing differences.

Compare effective configurations, including relevant global initialization and mode-specific overrides.

Identical dimensions and FPS are NOT proof of register equivalence.

Classify every applicable mode:

- EXACT_REGISTER_EQUIVALENT
- FUNCTIONALLY_EQUIVALENT_WITH_DOCUMENTED_DIFFERENCES
- PARTIALLY_IMPLEMENTED
- TABLE_PRESENT_STREAM_DISABLED
- IMPLEMENTATION_MISSING
- CONFIGURATION_CONFLICT
- INSUFFICIENT_EVIDENCE
- NOT_APPLICABLE_TO_TARGET_BOARD

Where differences exist:

- Identify the exact differences.
- Explain their likely implications.
- Identify the missing implementation.
- Assign an evidence confidence.
- Identify necessary physical qualification.

Recalculate the genuinely missing mode count.

Do not preserve the previous count of 55 if stronger evidence changes it.

Record the exact inspected Nuxel revision.

If M22A has implemented additional modes during this investigation, distinguish historical comparison results from the newer inspected snapshot.

Append all findings under:

## 24. PRE24B — Exact Register Equivalence and Native Implementation Audit

Include a complete per-mode comparison table.

---

## 10 — SECTION 25: PER-MODE IMPLEMENTATION BLUEPRINT

Produce a complete implementation mapping for every applicable missing or incomplete mode.

For every mode, include:

- Stable mode ID.
- Physical sensor.
- Native dimensions.
- Nominal FPS.
- Calculated FPS.
- Original register-table identity.
- Original source provenance.
- Board compatibility.
- Existing Nuxel implementation.
- Exact missing functionality.
- Required source files.
- Required firmware tables.
- Required sensor driver changes.
- Required receiver changes.
- Required userspace changes.
- Required GPU changes.
- Required encoder integration.
- Required calibration.
- Shared dependencies.
- Risk classification.
- Deployment classification.
- Physical qualification requirements.
- Responsible mission.

Deployment classifications:

- EXISTING_IMPLEMENTATION
- USERSPACE_ONLY
- FIRMWARE_TABLE_UPDATE
- RELOADABLE_KERNEL_MODULE
- KERNEL_IMAGE_UPDATE
- BOOT_CRITICAL_CHANGE
- INVESTIGATION_REQUIRED

Do not assume that a kernel module change requires TWRP.

Do not assume an existing firmware table is safe to enable merely because it exists.

Identify shared implementation changes that enable multiple modes.

Identify common dependencies across sensors.

Identify modes requiring no kernel changes.

Identify modes requiring coordinated receiver or clock changes.

Produce a dependency-ordered implementation sequence for:

- M22A offline implementation.
- M22B physical qualification.
- M23 front auxiliary ultrawide selfie.
- M24 Camera Freedom.

Distinguish the implementation responsibilities of each mission.

Do not perform implementation.

Append all findings under:

## 25. PRE24B — Complete Per-Mode Native Implementation Blueprint

---

## 11 — SECTION 26: ORIGINAL SOURCE PROVENANCE

Resolve the previous investigation's dependence on a patched local kernel checkout.

Investigate:

- Available Samsung original source archives.
- Pinned Linux4 source revisions.
- Existing Git objects.
- Historical source revisions.
- Original sensor headers.
- Original module drivers.
- Original CIS drivers.
- Original device-tree configurations.
- Nuxel patch series.
- Local source modifications.
- Firmware extraction provenance.

Where available, compare pristine source against the patched working tree.

For every relevant source file, establish:

- Original source identity.
- Original revision.
- Original SHA-256.
- Inspected revision.
- Inspected SHA-256.
- Relevant differences.
- Origin of modifications.
- Whether modifications affect mode authorization.
- Whether modifications affect timing.
- Whether modifications affect hardware compatibility.

Distinguish:

- Pristine Samsung source.
- Linux4 source.
- Nuxel modifications.
- Unknown provenance.

Do not modify, reset or clean the existing kernel checkout.

Use read-only Git inspection, temporary extraction and deterministic comparisons.

If pristine Samsung source cannot be recovered, exhaust reasonable available alternative evidence paths.

Document the exact limitation.

Do not describe pinned Linux4 evidence as pristine Samsung evidence without proof.

Append all findings under:

## 26. PRE24B — Original Source Provenance and Patch Lineage

---

## 12 — SECTION 27: THE FIFTH EYE — SETB60 FINAL INVESTIGATION

Revisit the S5K4HA alternative setB configuration:

`1632×1224 @60 FPS`

The previous investigation established that this configuration exists in alternative sensor source and appears to use full-field 2×2 binning.

The target board selects setA.

Determine whether the actual SM-G975F rev26 front auxiliary module can be established as compatible with setB60.

Investigate:

- Module revision.
- Sensor revision.
- EEPROM identification.
- Setfile selection logic.
- Vendor firmware references.
- Register-map compatibility.
- Clock compatibility.
- MIPI configuration.
- Power sequencing.
- Board receiver configuration.
- Global initialization differences.
- Full-field binning behavior.
- Crop differences.
- Exposure and gain constraints.
- Native timing differences.

Do not transplant setB into setA.

Do not authorize setB merely because both configurations use the S5K4HA sensor name.

If compatibility cannot be established offline:

- Identify exactly what evidence is missing.
- Prepare the precise non-destructive physical identification procedure.
- Keep the mode conditionally blocked.
- Continue independent work.

Also establish the best source-backed setA alternatives for:

- Maximum-resolution still capture.
- Smooth ultrawide selfie preview.
- Widescreen recording.
- Reduced processing overhead.
- High-speed recording.
- Maximum preserved optical field.

Revisit the existing 3104×2326 nominal 24/30 FPS discrepancy.

Do not fabricate an intermediate 60 FPS mode.

Append all findings under:

## 27. PRE24B — Fifth-Eye SetB60 Compatibility and Ultrawide Alternatives

---

## 13 — SECTION 28: CONSOLIDATED KERNEL AND DEPLOYMENT BLUEPRINT

Using the completed register-equivalence and implementation investigations, prepare the consolidated implementation dependency graph.

Determine:

- Which existing modes require no changes.
- Which modes require userspace changes only.
- Which modes require firmware table updates.
- Which modes require reloadable kernel modules.
- Which modes require receiver or device-tree changes.
- Which modes genuinely require a boot-image replacement.
- Which changes can be consolidated.
- Which changes must remain isolated.
- Which changes depend on M21 GPU acceleration.
- Which changes depend on MFC hardware encoding.
- Which changes depend on M12 calibration.
- Which changes require M23 module compatibility verification.
- Which changes belong exclusively to M24 UX.

Identify exact source files and shared implementation dependencies.

Include recommended implementation ordering.

Include artifact compatibility requirements.

Include qualification prerequisites.

The objective is to minimize duplicate implementation and unnecessary TWRP flashes.

Do not promise a single flash unless the evidence establishes that one consolidated candidate is feasible.

Do not build, deploy or flash anything.

Append all findings under:

## 28. PRE24B — Consolidated Kernel, Firmware and Deployment Blueprint

---

## 14 — SECTION 29: CORRECTIONS AND SUPERSEDING FINDINGS

Create a dedicated correction ledger for the original PRE24 investigation.

For every corrected or expanded finding, include:

- Original section.
- Original mode ID where applicable.
- Original conclusion.
- New evidence.
- Corrected conclusion.
- Reason for correction.
- Impact on implementation.
- Impact on physical qualification.
- Whether the previous conclusion is superseded.

Include corrections to:

- Mode counts.
- Timing calculations.
- Board compatibility.
- Register equivalence.
- Hardware controls.
- Encoder capabilities.
- Source provenance.
- Front auxiliary compatibility.
- Implementation requirements.

Do not silently edit the original investigation.

Append all findings under:

## 29. PRE24B — Corrections, Additions and Superseding Findings

---

## 15 — SECTION 30: FINAL AUTHORITATIVE MODE AUTHORIZATION MATRIX

This is the most important implementation-facing section.

Produce ONE consolidated, definitive mode authorization matrix covering all five physical cameras and every relevant discovered configuration.

Preserve stable mode IDs from the original investigation.

For each configuration, include:

- Mode ID.
- Sensor.
- Native dimensions.
- Nominal FPS.
- Calculated FPS.
- Setfile.
- Board compatibility.
- Source provenance.
- Register equivalence.
- Implementation status.
- Required deployment category.
- Qualification status.
- Responsible mission.
- Authorization.
- Exact evidence reference.

Authorization classifications:

- SOURCE_AUTHORIZED_FOR_IMPLEMENTATION
- EXISTING_MODE_PRESERVE
- CONDITIONAL_MODULE_COMPATIBILITY
- SPECIAL_PURPOSE_MODE
- INVESTIGATION_REQUIRED
- NOT_APPLICABLE

Keep physical qualification status separate from source authorization.

Source authorization permits implementation work.

It does NOT permit automatic deployment or production exposure.

Alternative setB configurations, DRAM test configurations and special-purpose burst configurations must not enter ordinary application mode selection without the necessary compatibility and qualification evidence.

Existing established Nuxel functionality must be preserved.

Reconcile every original mode ID.

Do not omit blocked or alternative modes merely to simplify the matrix.

Explicitly state:

THIS SECTION SUPERSEDES EARLIER MODE AUTHORIZATION CLASSIFICATIONS WHERE THEY CONFLICT.

This final matrix is the controlling implementation reference for:

- M22A.
- M22B.
- M23.
- M24.

Append all findings under:

## 30. PRE24B — FINAL AUTHORITATIVE CAMAGEDDON MODE AUTHORIZATION MATRIX

---

## 16 — SECTION 31: IMPLEMENTATION HANDOVER

Prepare concise, actionable handover instructions for each remaining mission.

### M22A — Offline implementation

Identify exact remaining:

- Sensor modes.
- Driver dependencies.
- Receiver dependencies.
- Kernel ABI requirements.
- MFC implementation requirements.
- Hardware controls.
- Firmware requirements.
- Offline tests.

### M22B — Physical qualification

Identify exact:

- Deployment prerequisites.
- Module compatibility checks.
- Physical qualification procedures.
- Encoder qualification requirements.
- Hardware-control qualification requirements.
- Safety boundaries.
- Rollback requirements.

### M23 — Front auxiliary ultrawide

Identify:

- Authorized setA modes.
- Best intermediate preview configurations.
- Full-resolution still configurations.
- Optical FOV dependencies.
- SetB60 compatibility verdict.
- Required non-destructive identification procedures.
- Remaining native implementation.

### M24 — Camera Freedom

Identify:

- Authoritative mode allowlist.
- Stable mode IDs.
- Valid profiles.
- Mode-specific controls.
- Preview/photo/video combinations.
- Special-mode restrictions.
- Mirroring and Bayer dependencies.
- Production exposure requirements.

### M12 — Optical calibration

Identify:

- Factory calibration evidence.
- EEPROM dependencies.
- White-balance dependencies.
- Lens shading dependencies.
- Orientation and optical geometry findings.
- Remaining physical calibration requirements.

Do not duplicate complete mission prompts.

Provide exact forensic intelligence that those missions need to execute efficiently.

Append all findings under:

## 31. PRE24B — CAMAGEDDON Mission Implementation Handover

---

## 17 — SECTION 32: INDEPENDENT SECOND-PASS FORENSIC AUDIT

After completing the investigations, perform a separate completeness review.

Verify:

- All five physical cameras covered.
- All original mode IDs accounted for.
- All applicable vendor evidence inspected.
- All hardware controls classified.
- AF/PDAF evidence established wherever possible.
- OIS/EIS evidence established wherever possible.
- HDR evidence established wherever possible.
- EEPROM dependencies established wherever possible.
- MFC firmware and encoder evidence reviewed.
- Exact register comparisons completed wherever evidence exists.
- Every missing or incomplete mode mapped to implementation requirements.
- Original source provenance established wherever possible.
- All counts reconcile.
- All calculations reconcile.
- All source references are traceable.
- No unsupported configuration authorized.
- No physical qualification fabricated.
- No other agent's work modified.
- Original document preserved exactly.
- All new findings contained within the single authoritative document.

Actively attempt to disprove first-pass conclusions.

Recheck contradictory evidence.

Do not merely repeat previous conclusions.

Correct every identified error through appended superseding findings before issuing the final verdict.

Append all findings under:

## 32. PRE24B — Independent Forensic Completeness Audit

---

## 18 — SECTION 33: FINAL SOURCE GAPS AND PHYSICAL DEPENDENCIES

Document every genuinely unresolved question.

For each unresolved question, include:

- Exact missing evidence.
- Why it matters.
- Evidence paths already investigated.
- Why those paths were insufficient.
- Whether another offline path remains available.
- Whether physical hardware is required.
- Exact proposed resolution procedure.
- Responsible future mission.
- Whether the gap blocks implementation.
- Whether the gap blocks deployment.
- Whether the gap blocks production exposure.

Do not describe an uninvestigated source as unavailable.

Do not classify a capability as unsupported merely because evidence is missing.

Do not invent certainty to obtain Q++ certification.

Append all findings under:

## 33. PRE24B — Remaining Source Gaps and Physical Qualification Dependencies

---

## 19 — ANTI-AESSWYPE EXECUTION CONTRACT

This is an action mission.

DO NOT produce another plan instead of executing the investigation.

DO NOT ask for routine owner confirmation.

DO NOT stop after finding one promising vendor configuration.

DO NOT stop after identifying one actuator.

DO NOT stop after finding an MFC firmware filename.

DO NOT stop after generating preliminary register comparisons.

DO NOT stop after discovering another source gap.

DO NOT stop after appending the first new section.

DO NOT stop because another agent is implementing M22.

DO NOT wait for physical handset access.

DO NOT wait for M21 completion.

DO NOT wait for M22A completion.

DO NOT unnecessarily repeat the original PRE24 investigation.

When an evidence path fails:

1. Record the failure.
2. Investigate alternative available evidence.
3. Resolve the question where possible.
4. Classify genuinely inaccessible evidence.
5. Continue independent investigations immediately.

After exhausting reasonable offline evidence paths, document the limitation and continue.

Do not repeatedly attempt unavailable, destructive or prohibited operations.

If execution limits require a continuation, preserve completed findings in the authoritative document and record the exact next unfinished investigation.

Do not claim completion while independently achievable mandatory work remains.

Maintain an internal checklist.

Execute every remaining investigation.

Complete the second-pass audit.

Only then issue final certification.

---

## 20 — SECTION 34: Q++ FINAL ACCEPTANCE GATES

Evaluate every gate separately:

01. Stock vendor evidence completeness.

02. Five-camera hardware-control intelligence.

03. AF/PDAF actuator and calibration intelligence.

04. OIS/EIS intelligence.

05. HDR and special-mode intelligence.

06. EEPROM and module identity intelligence.

07. MFC firmware provenance and encoder capabilities.

08. Exact register-equivalence comparison.

09. Complete per-mode implementation mapping.

10. Original source provenance.

11. Front auxiliary setB60 compatibility disposition.

12. Consolidated kernel and deployment blueprint.

13. Authoritative mode authorization integrity.

14. Independent second-pass audit.

15. Offline isolation.

16. Original document preservation.

17. Single-document deliverable integrity.

18. Implementation handover completeness.

Permitted results:

- PASS
- PASS_WITH_DOCUMENTED_SOURCE_GAPS
- BLOCKED
- FAIL

Unconditional Q++ requires all mandatory gates to pass without unresolved material forensic source gaps.

A genuine offline evidence limitation may justify conditional certification.

Future physical qualification alone does not invalidate a completed offline investigation, provided the physical dependency is correctly classified and no unsupported implementation or deployment authorization is granted.

Unfinished offline work must not be disguised as a physical dependency.

Append all findings under:

## 34. PRE24B — Final Q++ Certification Acceptance Gates

---

## 21 — SECTION 35: FINAL SHERLONQ WOLMES CERTIFICATION

Append the final certification and investigation summary under:

## 35. PRE24B — CSI WoNQ Division Final Certification

Include:

- Previous investigation completion.
- Current investigation completion.
- All newly established hardware capabilities.
- Corrected previous findings.
- Newly discovered source configurations.
- Updated exact mode counts per sensor.
- Updated board-matched configuration count.
- Updated alternative setfile count.
- Exact register-equivalent configurations.
- Functionally equivalent configurations.
- Partially implemented configurations.
- Missing configurations.
- Authorized configurations.
- Blocked configurations.
- MFC firmware and encoder verdict.
- AF/PDAF verdict.
- OIS verdict.
- EIS verdict.
- HDR verdict.
- EEPROM verdict.
- Front auxiliary setB60 verdict.
- Required kernel changes.
- Required userspace changes.
- Consolidated deployment recommendation.
- All eighteen acceptance gates.
- Remaining source gaps.
- Remaining physical qualification requirements.
- Genuine new discovery BAM count.
- BAM-O-METER.
- Handset access count.
- Reboot count.
- TWRP flash count.
- Implementation modification count.

Final status must be one of:

`SHERLONQ_PRE24B_COMPLETE`

`SHERLONQ_PRE24B_COMPLETE_WITH_SOURCE_GAPS`

`SHERLONQ_PRE24B_BLOCKED`

Certification grade:

- Q++ UNCONDITIONAL
- Q++ CONDITIONAL
- NOT CERTIFIED

Report:

`SHERLONQ_WOLMES_APPROVED=YES/NO`

`WONQADEMY_APPROVED=YES/NO`

`M22_IMPLEMENTATION_BLUEPRINT_READY=YES/NO`

`M23_IMPLEMENTATION_BLUEPRINT_READY=YES/NO`

`M24_AUTHORITATIVE_MODE_REFERENCE_READY=YES/NO`

`M12_CALIBRATION_INTELLIGENCE_READY=YES/NO`

`ORIGINAL_DOCUMENT_PRESERVED=YES/NO`

`SINGLE_AUTHORITATIVE_DOCUMENT=YES/NO`

Certification is an internal fictional project assessment, not an external hardware certification.

---

## 22 — FINAL DOCUMENT INTEGRITY VERIFICATION

After appending all sections:

- Verify the original document remains an exact byte-for-byte prefix.
- Verify all appended sections are present.
- Verify section numbering.
- Verify all tables are internally consistent.
- Verify stable mode IDs.
- Verify all source references.
- Verify all superseding classifications.
- Verify the final authoritative matrix.
- Verify the final mission handover.
- Verify that no separate persistent forensic documents were created.
- Verify no production implementation files were modified.
- Verify no other agent's worktree was modified.

Calculate:

- Original document SHA-256.
- Final document SHA-256.
- Original line count.
- Final line count.
- Appended line count.
- Original byte size.
- Final byte size.
- Appended byte count.

Report the final whole-file SHA-256 in the terminal report after the final document write.

Do not insert the final whole-file hash into the document itself, as doing so would change that hash.

The ONLY persistent investigation deliverable must remain:

`~/x/nuxel-cam-sherlonq/camageddon-modes.md`

Do not automatically merge or push implementation branches.

Do not begin implementation.

Do not begin M22, M23 or M24.

Stop only after completing all independently achievable offline investigation work and final document verification.

---

# CSI WoNQ DIVISION — ROUND TWO FINAL DIRECTIVE

THE FIRST INVESTIGATION FOUND THE MODES.

THE SECOND INVESTIGATION MUST ESTABLISH EXACTLY HOW TO IMPLEMENT THEM.

ONE DOCUMENT.

FIVE PHYSICAL EYES.

ZERO UNEXAMINED AVAILABLE EVIDENCE.

ZERO FAKE BAMs.

ZERO SPECULATIVE MODES.

ZERO MACBOOK GRENADES.

ZERO AESSWYPE NONSENSE.

NO PREMATURE TERMINATION.

Q++ CERTIFICATION OR DEATH BY FORENSIC RE-AUDIT.

SHERLONQ WOLMES IS WATCHING.

THE GAME IS STILL AFOOT.

SOLARFLARE — EXECUTE ROUND TWO NOW.
