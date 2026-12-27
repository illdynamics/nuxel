# SOLARFLARE — MISSION 21 R4 REVISED: LIVE DEPLOYMENT FINISHER

## R4 — controlling camera-only scope (owner-approved)

This scope supersedes conflicting historical mission requirements, gate labels, plans and forensic handovers. MFC hardware encoding, hardware video decoding, codec firmware/driver bring-up and hardware codec throughput are deferred to separate future projects; do not investigate, implement, probe, load, enable or qualify them here. They are NOT CAMAGEDDON blockers or mandatory gates. Preserve historical evidence and existing safe disabled state; do not delete unrelated code or artifacts. Record transferred gates as DEFERRED_OUTSIDE_CAMAGEDDON, never PASS. No dependency on future codec missions. Camera sensor/receiver, controls, GPU ISP, DMA-BUF, zero-copy transport, software recording and software playback remain mandatory within their applicable mission scope. Measure actual copies at every boundary; do not promise zero-copy through software codecs or unsupported app APIs. Qualify actual supported recording profiles, keep existing qualified baseline and A/V, duration, privacy, lifecycle and regression thresholds; higher codec-limited profiles remain hidden with measured reasons, not falsely passed. Sensor FPS is independent of encoded FPS. No new flash or reboot authorization. All other acceptance and safety gates remain intact. Use latest completed PRE24C appended authorization matrix (not stale bundled snapshot); individually supported independent work may proceed, unresolved camera evidence blocks affected modes only. Report camera-only PASS separately from deferred codec capability.

## OPERATION GPUBAMAGEDDON: THE FINAL 5%
### ACTION ONLY — HYPERFOCUS — FINAL CONQUEST

You are Solarflare HIGH.

You are continuing the existing successful Mission 21 implementation of the Nuxel native Linux camera architecture.

Target: Samsung Galaxy S10+ SM-G975F beyond2lte, Exynos 9820, revision 26.

Mission 21 is approximately 95% implemented; physical qualification remains incomplete.

The fundamental GPU acceleration and sensor-side DMA-BUF implementation already works.

Your assignment is to eliminate the remaining acceleration defects, complete application integration, qualify the remaining lifecycle gates and finish Mission 21.

DO NOT RESTART MISSION 21.

DO NOT REIMPLEMENT WORKING COMPONENTS.

DO NOT REPEAT THE HARDWARE DISCOVERY PHASE.

DO NOT REDESIGN THE ENTIRE CAMERA ARCHITECTURE.

FIX. BUILD. DEPLOY. TEST. MEASURE. REPEAT. FINISH.

## 00 — ENVIRONMENT AND EXECUTION AUTHORIZATION

Integration worktree:

`~/x/nuxel-cam-final`

Integration branch:

`cs/pwn-cam-final`

Integration PR:

`https://github.com/illdynamics/nuxel/pull/126`

Physical handset:

`ssh nuxel-s10`

Last recorded kernel:

`4.14.253-g73727632c863-dirty #18`

Previous successful M21 implementation commit:

`e27a3150`

Subsequent M16 integration commits include:

- `112180f4`
- `27a83011`

Fetch and reconcile against the latest integration branch.

Verify actual current HEAD and device state rather than assuming these historical commits remain the latest.

Preserve all newer work.

A separate Solarflare session is executing PRE24C offline; Onyx is executing M22A offline. Neither is authorized to operate the physical camera during this mission.

Do not interfere with his investigation.

Do not implement new sensor modes.

Do not modify the SherloNQ authoritative sensor-mode inventory.

Offline implementation, compilation and testing are authorized immediately.

The owner issuing this revised mission explicitly grants Solarflare exclusive Mission 21 handset assignment and standing authorization for routine live deployment and physical qualification on the owner's Nuxel S10+.

This is the authorization. Do not ask for a second owner confirmation, an additional ownership message, a deployment approval or a routine test approval. Verify the target identity and actual camera lease/process state autonomously. If no competing physical camera owner exists, acquire the existing exclusive lease and immediately proceed. Offline M22A and PRE24C agents are not competing handset owners. Do not mistake their existence for a live conflict. If an actual competing owner exists, preserve its work, use the existing coordination mechanism and continue independent work; never forcibly steal a live lease.

Authorized now: SSH, SCP, native builds, checksummed staging, rollback backups, atomic installation of qualified camera userspace artifacts, camera-specific service configuration and restarts, normal portal lifecycle, existing authorized test-client capture and recording, bounded diagnostics, and repeated corrective deployment. Preserve permission enforcement; owner engineering authorization is not a blanket grant to unrelated applications or a reason to bypass runtime security. Use existing authorized test identities and normal consent mechanisms. If an actual interactive consent or physical scene adjustment cannot be completed unattended, record only that specific gate and continue every other gate. No waiting for routine owner authorization.

No new authorization for reboot, boot partition writes, TWRP, unsafe kernel/module experiments or security-policy weakening. Prefer userspace-only recovery. Do not modify unrelated services or interrupt other agents.

Do not request confirmation for every routine engineering action.

Do not access physical camera hardware concurrently with another agent.

No speculative kernel flashes.

No unnecessary reboots.

No boot-critical changes without explicit owner approval.

## 00A — IMMEDIATE LIVE DEPLOYMENT CHECKPOINT (CONTROLLING)

Latest run ended MISSION_21_BLOCKED because the candidate was not deployed, not because the candidate failed a physical test. Remote commit reported: `2449fbea3c811328d9f8fb70c992bb631b9443b8`. Preserve the RAW DMA-BUF ownership/teardown corrections and all newer work. Candidate build SHA-256 `031947ef7b3650809996726f42ff9484216b5ab18e44a3a7dbf4be802c`; previously installed ISP SHA-256 `1ccacdef33a0f0ff172d71fbca8d8ad32628abcc4fe469a01611b327a4c180cc`. Provider tests 10 passed / 4 skipped. These are historical observations, not current live state or proof of the new candidate's correctness.

1. Fetch and inspect HEAD, preserve dirty/untracked files, reconcile without destructive reset. Inspect latest gate review and exact source changes. Do not restart discovery.
2. SSH to nuxel-s10; verify device identity, kernel, boot ID, disk, current artifact hashes, camera lease and consumers. Acquire existing exclusive camera ownership. No second owner confirmation is required for an idle target.
3. Locate or rebuild the candidate from verified source, check architecture/dependencies, run relevant tests, verify hashes. Audit fence completion, exact mmap lengths, partial export fallback and fresh generation handling. Fix any concrete defects before deployment.
4. Save exact installed artifacts/configuration and a tested rollback procedure; stage and atomically install the candidate through the normal camera installation path. Restart only necessary camera services. Verify running executable and installed hashes, provider/portal availability and actual fresh frame delivery. If a candidate fails, collect bounded evidence, restore known-good state and correct/redeploy. Do not stop at build or push.
5. Prioritize rear_wide sustained 60 FPS delivery, idle STREAMOFF and fresh generation reacquisition; prove that exported fds/EGLImages are not reused across REQBUFS generations. Trace the first failing boundary. Then execute every remaining gate in sections 03–18, including real applications, five sensors, software recording, privacy and endurance. Reuse historical evidence only with justified parity.
6. No early stop after a successful deploy, one frame, a service-active status, or a single blocked app. Three distinct safe attempts on a blocker trigger independent work, not mission termination. Never repeat known crashing experiments. Before final exit audit all 18 gates, perform a second pass on actionable failures, verify installed/source parity, commit/push and leave the handset healthy and idle. If a genuine external blocker or runtime limit remains, record exact resumable commands, artifacts, outstanding gates and rollback state; never fabricate PASS.

Expected TWRP/reboots: zero. No codec work, no FIMG2D, no new sensor modes. PRE24C certification is not a prerequisite for testing already qualified existing modes.

## 01 — COMPLETED WORK: PRESERVE, DO NOT REPEAT

The following functionality was already implemented and demonstrated during your previous Mission 21 runs:

- Mali-G76 MC12 Panfrost GPU ISP.
- GLES shader-based Bayer demosaicing.
- GPU black-level and white-level correction.
- GPU white balance and gamma processing.
- GPU crop, rotation and scaling.
- GPU NV12 conversion.
- Linear udmabuf render targets.
- EGL DMA-BUF import.
- Native V4L2 `VIDIOC_EXPBUF`.
- Direct sensor RAW DMA-BUF import as `DRM_FORMAT_GR88`.
- Elimination of the two previous RAW CPU copies.
- Elimination of per-frame RAW GL texture upload.
- PipeWire `SPA_DATA_DmaBuf` transport.
- Explicit MemFd compatibility fallback.
- EGL fence synchronization.
- Double-buffered RAW textures.
- Cached shader uniforms.
- Asynchronous integrity-marker hashing.
- Corrected GPU NV12 luma/chroma layout.
- Corrected GPU shader geometry.
- EGL context-thread ownership correction.
- Mesa heap-corruption correction.
- Consumer-gated GPU stream activation.
- PipeWire paused-buffer starvation correction.
- Gap-counter underflow correction.
- Capability-aware accelerated default.
- Deterministic DMA-BUF → GPU → CPU fallback.
- Full-rate processing by default when GPU acceleration is available.
- Five-sensor accelerated smoke testing.
- Twenty direct start/stop cycles.
- Ten forced-consumer termination/reconnect cycles.

Previously demonstrated performance:

Rear main:

- CPU pipeline: 29–30 FPS at approximately 101% of one CPU core.
- Accelerated pipeline: 30 FPS at approximately 10.3% of one CPU core.
- Approximately 89.8% CPU utilization reduction.

Rear ultrawide:

- Previous processed FPS: 28.6.
- Accelerated direct processed FPS: 59.8–60.8.
- Accelerated CPU utilization: approximately 15.9%.
- Zero observed source sequence gaps in the successful direct test.
- Provider-driven processing: approximately 56–57 FPS.

RAW processing:

- `copy_raw=0`
- `upload=0.000ms`

Previous CPU/GPU same-frame luma mean absolute difference:

3.3–4.5.

Previous deployed ISP SHA-256:

`c4e026529963b3568b7c4fdb2fb70cb9076e0fe59eb4d56902483a406db422b1`

Previous deployed provider SHA-256:

`3f1ed6c6a5887d5a4c8d516142142ed91afdd448046e50d71cd7fefa8b6bef0b`

Previous rollback:

`/root/nuxel-camera-rollback/mission21-finisher-20261226/`

These are historical reference results.

Verify relevant source and artifact parity.

Reuse existing valid evidence.

Repeat completed tests only where required by changed components, integration drift or a demonstrated regression.

Do not waste this mission rediscovering that MMAP-backed V4L2 buffers support `VIDIOC_EXPBUF`.

That question is solved.

## 02 — STRICT REMAINING MISSION SCOPE

Complete ONLY the remaining Mission 21 acceleration work:

1. Rear ultrawide 60 FPS application/portal starvation.
2. Accelerated GTK graphical preview.
3. Accelerated PWA graphical preview.
4. Independent Snapshot DMA-BUF negotiation and compatibility.
5. Five-sensor accelerated pipeline qualification.
6. GPU/DMA-BUF application lifecycle.
7. Accelerated recording lifecycle.
8. GPU-safe physical lens switching.
9. Idle STREAMOFF and complete resource release.
10. Sustained acceleration performance.
11. Acceleration-related privacy and system regressions.
12. Durable packaging and final acceptance evidence.

Do not expand into unrelated CAMAGEDDON missions.

## 03 — PWN THE REAR ULTRAWIDE 60 FPS STARVATION

This is the highest-priority remaining defect.

Mission 16 reported post-boot rear-ultrawide 60 FPS portal starvation.

Reported observations included:

- `mux_state=null`
- CIS_CLK3 / DFTMUX3 involvement.
- Portal consumer starvation.
- A temporary 30 FPS workaround.

The exact root cause is not yet established.

Do not assume it is necessarily a GPU bug, sensor bug or clock bug.

Trace the complete failing lifecycle:

Physical sensor → CSIS → V4L2 → exported DMA-BUF → EGL → GPU ISP → PipeWire → portal consumer.

Determine the first boundary at which valid frame progression stops.

Inspect only relevant evidence:

- Active physical sensor identity.
- Runtime lease ownership.
- Sensor clock and mux state.
- STREAMON/STREAMOFF.
- QBUF/DQBUF balance.
- Outstanding exported DMA-BUF references.
- EGL fence ownership.
- GPU completion.
- PipeWire buffer negotiation.
- PipeWire consumer activation.
- Provider state transitions.
- Consumer reconnect behavior.
- Runtime power management.

Implement a permanent root-cause correction.

Preserve the existing qualified native rear-ultrawide mode:

`2304×1728 @ 60 FPS`

Do not replace 60 FPS operation with permanent 30 FPS decimation.

Do not duplicate frames.

Do not advertise nominal caps as actual FPS.

Do not hide starvation through unlimited retries, arbitrary sleeps or unconditional service restarts.

Target genuine sustained full-rate operation wherever the consumer supports it.

If a particular application intentionally requests 30 FPS, distinguish negotiated consumer cadence from actual sensor and ISP cadence.

## 04 — FINISH APPLICATION-LEVEL ACCELERATION

The native sensor-to-PipeWire zero-copy path already exists.

The remaining question is how much of that acceleration survives through each real graphical application.

Complete and qualify:

### A — Nuxel Camera GTK

Trace the actual preview path.

Identify unnecessary:

- CPU frame copies.
- Pixel-format conversions.
- GPU readbacks.
- JPEG conversions.
- Base64 transfers.
- Redundant texture uploads.

Implement a safe, accelerated graphical preview wherever supported by the installed GTK/GStreamer stack.

Preserve working photo capture and recording.

### B — Nuxel Camera PWA

Trace the actual WebKitGTK preview path.

Determine whether the installed runtime can safely consume accelerated camera buffers through supported native media interfaces.

Eliminate avoidable CPU conversion and transport overhead.

Do not invent unsupported browser DMA-BUF APIs.

Do not bypass trusted bridge authorization or application identity.

If an unavoidable compatibility copy remains, measure and document it.

Preserve a functional fallback.

### C — Independent GNOME Snapshot Flatpak

Verify actual standard portal and PipeWire negotiation.

Preserve the independent, unmodified application.

Do not require a Nuxel-specific Snapshot fork.

Determine actual negotiated buffer type.

Verify genuine graphical preview, photo capture and recording.

Use the existing trusted system-level physical camera selector where Snapshot lacks a native lens selector.

Do not pretend Snapshot exposes controls it does not possess.

### D — Other standard PipeWire consumers

Preserve ordinary native Linux camera interoperability.

Verify both DMA-BUF-capable and MemFd-only consumers.

Do not regress standard portal access.

### Mandatory evidence

For every application, record:

- Sensor mode.
- Native source FPS.
- ISP processed FPS.
- PipeWire delivered FPS.
- Actual visible preview FPS where measurable.
- Negotiated buffer type.
- Remaining CPU copies.
- Remaining GPU render passes.
- Actual fallback behavior.
- Photo capture result.
- Recording result.
- Shutdown result.

A `pipewiresrc ! fakesink` test is not graphical application acceptance.

A negotiated DMA-BUF format alone is not proof of end-to-end zero-copy.

## 05 — COMPLETE THE BUFFER OWNERSHIP CONTRACT

Audit and correct remaining lifecycle defects in the existing implementation.

Do not replace the established GPU architecture.

Verify correct ownership and release of:

- V4L2 capture buffers.
- Exported RAW DMA-BUF descriptors.
- EGLImages.
- RAW textures.
- GPU render targets.
- NV12 output DMA-BUF descriptors.
- EGL fences.
- PipeWire buffers.
- Asynchronous integrity-marker references.
- Application consumer references.

Verify correct synchronization before buffer reuse.

Prevent the sensor from overwriting a buffer still required by GPU processing or integrity verification.

Prevent GPU output reuse while a consumer still legitimately owns the buffer.

Verify every error path releases resources safely.

Preserve EGL operations on the correct context-owning thread.

Prevent recurrence of the previously corrected Mesa heap corruption.

Verify no deadlocks, use-after-free, stale references, descriptor leaks or buffer starvation.

Implement automated regression coverage for corrected ownership defects.

## 06 — IDLE STREAMOFF: FINISH IT PROPERLY

Previous qualification left the camera provider active with zero linked consumers.

The existing drop-in:

`99-m14-idleoff.conf`

historically disabled idle STREAMOFF.

Do not assume zero PipeWire consumers proves the physical camera is inactive.

Inspect the actual current configuration.

Restore safe automatic idle shutdown if still disabled.

The provider may remain available for portal discovery.

The physical sensor must not continue unnecessary capture merely to keep the camera node discoverable.

Verify:

- Last consumer disconnect.
- GPU work completion.
- Buffer release.
- Physical STREAMOFF.
- Appropriate runtime power management.
- Correct privacy indicator.
- Clean reacquisition by the next authorized consumer.

Ensure idle shutdown does not reintroduce the 60 FPS reconnect bug.

Test at least ten idle shutdown/reacquisition cycles.

Do not permanently disable idle shutdown to make another acceptance test pass.

## 07 — FIVE-SENSOR ACCELERATED QUALIFICATION

Qualify the existing working native modes.

Do not introduce new sensor modes.

Cover:

- `rear_main` — S5K2L4.
- `rear_wide` — S5K3P9.
- `rear_tele` — S5K3M3.
- `front_main` — S5K3J1.
- `front_aux` — S5K4HA.

Target existing native cadence:

- Rear main: approximately 30 FPS.
- Rear ultrawide: approximately 60 FPS.
- Rear telephoto: approximately 30 FPS.
- Front main: approximately 30 FPS.
- Front auxiliary: approximately 24 FPS.

Verify actual active configurations before testing.

For each sensor:

- Verify physical identity.
- Verify genuine changing frames.
- Verify direct RAW DMA-BUF import.
- Verify GPU ISP output.
- Verify PipeWire delivery.
- Verify correct NV12 plane layout.
- Verify expected frame progression.
- Verify CPU fallback.
- Verify clean shutdown.
- Verify clean restart.

Run a minimum 60-second accelerated stream per sensor.

Compare GPU and CPU output using equivalent input frames and calibration settings.

Correct acceleration-induced:

- Image corruption.
- Incorrect Bayer interpretation.
- Incorrect luma/chroma conversion.
- Incorrect stride handling.
- Incorrect scaling.
- Incorrect orientation.
- Incorrect crop behavior.

Do not perform final optical color calibration.

That remains Mission 12.

Mission 16 also reported a post-boot front auxiliary stream failure and rear telephoto stall.

Determine whether these are reproducible acceleration-related defects.

Fix shared acceleration defects within M21.

If a defect is conclusively independent of acceleration and requires sensor-driver or mode work, preserve the evidence and assign it to M22/M23.

Do not hide unresolved hardware failures.

## 08 — COMPLETE THE 60 FPS LIFECYCLE MATRIX

Reuse the previously passed direct lifecycle evidence where artifact parity and unchanged behavior justify it.

Complete the missing application-level acceptance.

For the existing rear-ultrawide 60 FPS mode:

- Twenty consecutive start/stop cycles.
- Ten immediate restart cycles.
- Ten application close/reopen cycles.
- Ten recording start/stop cycles.
- Ten forced consumer termination/reconnect cycles.
- Representative transitions between existing 30 FPS and 60 FPS sensor configurations.
- Representative physical lens transitions.
- Sixty seconds of sustained genuine full-rate processing.
- One 600-second sustained accelerated load run.

Do not implement undocumented native 30/60 FPS mode switching within a sensor merely to satisfy this test.

Use existing supported configurations.

For recording cycles, distinguish:

- Actual sensor cadence.
- Actual processed cadence.
- Actual encoded cadence.

Hardware video encoding is not required for this M21 finisher.

Preserve the existing software encoder.

Verify:

- Valid video finalization.
- Real microphone audio where recording is enabled.
- No orphan encoders.
- No stale camera ownership.
- No stale microphone ownership.
- No stuck GPU buffers.
- No descriptor leaks.
- No heap corruption.
- No kernel faults.
- No unexpected reboots.

If a previously passed direct test is affected by your modifications, rerun it.

## 09 — GPU-SAFE PHYSICAL LENS SWITCHING

Verify that GPU acceleration survives switching between all five physical cameras.

Execute the complete twenty-edge directed lens-switching matrix.

Verify:

- Old stream stops safely.
- Outstanding GPU work completes.
- Old sensor buffers are released.
- Old DMA-BUF imports are destroyed.
- New physical sensor is correctly selected.
- New dimensions and strides are negotiated.
- Correct new buffers are allocated.
- Correct new frames reach the application.
- Failed transitions restore a safe previous state.

Do not reuse incompatible textures or buffers across sensors.

Do not present stale frames from the previous camera as current live output.

Do not require a handset reboot for ordinary lens switching.

Preserve Mission 11's existing hardware ownership and switching contracts.

## 10 — PERFORMANCE ACCEPTANCE

Preserve the established acceleration breakthrough.

Reference targets:

Rear main:

- Approximately 30 genuine processed FPS.
- Approximately 10.3% of one CPU core in the previously measured direct accelerated configuration.

Rear ultrawide:

- Approximately 60 genuine processed FPS in the direct accelerated configuration.
- Approximately 15.9% of one CPU core in the previously measured configuration.

Do not interpret these historical measurements as guaranteed identical values under every system workload.

Use comparable modes, output dimensions and system conditions.

Measure:

- RAW source FPS.
- Unique processed FPS.
- Delivered PipeWire FPS.
- Visible application FPS where measurable.
- CPU utilization.
- GPU utilization where measurable.
- RAW CPU copy count.
- GL upload time.
- Frame latency.
- P95 frame latency.
- Buffer starvation.
- Sequence gaps.
- Memory usage.
- Temperature.
- Start/stop latency.
- Lens-switch latency.

Preserve:

`copy_raw=0`

and:

`upload=0.000ms`

on the direct RAW DMA-BUF path.

Document actual application-side copies separately.

During the 600-second sustained run, verify stable memory, buffer ownership and thermal behavior.

Do not disable unrelated system services to improve benchmarks.

Do not artificially reduce image quality or resolution to improve results.

## 11 — PRIVACY AND SYSTEM REGRESSION

Verify that accelerated camera operation preserves:

- Authorized portal access.
- Camera permission denial.
- Microphone permission denial.
- Live permission revocation.
- Global camera disable.
- Application identity isolation.
- Exclusive physical camera ownership.
- Consumer crash recovery.
- Idle STREAMOFF.

Verify that revocation stops future frame delivery and releases provider-owned resources.

Do not claim that previously delivered frames or descriptors can magically be recalled from an application.

Document actual enforcement boundaries.

Preserve existing permission architecture.

No Android HAL.

No Android userspace.

No Bionic.

No libhybris.

No permission bypasses.

No global camera access shortcuts.

Verify continued health of:

- Phoc compositor.
- Touchscreen.
- SSH.
- Networking.
- Audio.
- Bluetooth.
- Telephony.
- GNSS services.

Do not interrupt unrelated hardware investigations.

## 12 — EXPLICIT SCOPE TRANSFERS

The following work is deliberately assigned to later CAMAGEDDON missions.

### M22 — Maximum hardware capabilities

- New high-resolution and high-FPS sensor configurations.
- Maximum native sensor and qualified software recording capabilities.
- Hardware AF/OIS/EIS/HDR capabilities.

Do not repeat the previous unverified MFC firmware probe.

Do not install arbitrary firmware symlinks.

Do not probe unsafe firmware candidates.

### Optional FIMG2D acceleration

FIMG2D previously caused a kernel panic in `ion_iovmm_map`.

Leave it disabled.

Panfrost already provides the established acceleration path.

Do not repeat the crashing experiment.

FIMG2D is not a mandatory dependency for this revised M21 scope.

### SHERLO NQ PRE-24 / M23 / M24

- Native sensor-mode discovery.
- New sensor-mode implementation.
- Front auxiliary ultrawide feature expansion.
- Camera profiles.
- Independent preview/photo/video mode selection.
- Three independent user mirroring controls.

### M12

- Final daylight optical calibration.
- Final color and brightness tuning.
- Final camera-specific optical corrections.

### M14/M15/M16 finishers

- General application UX defects unrelated to acceleration.
- Gallery embedded video playback.
- Remaining application-specific microphone defects.
- Non-acceleration launcher defects.

### M17–20

- Full physical media acceptance.
- Precise physical A/V synchronization.
- Final production reboot persistence.
- Exhaustive system endurance.
- Final release packaging and PR acceptance.

Camera transfers remain mandatory; codec transfers are outside R4 CAMAGEDDON.

They assign responsibility to the appropriate subsequent missions.

Acceleration-related defects must still be fixed now.

## 13 — DURABLE IMPLEMENTATION

Every successful fix must exist in the repository.

Integrate required:

- Source code.
- Build configuration.
- Package manifests.
- Installation scripts.
- Runtime configuration.
- Service configuration.
- Automated regression tests.

Do not leave essential functionality dependent on:

- Temporary scripts.
- Untracked binaries.
- Manual environment variables.
- Undocumented service overrides.
- Unrecorded device modifications.

Verify source-to-build parity.

Verify build-to-device parity.

Record SHA-256 hashes.

Preserve exact rollback artifacts.

Maintain capability-aware acceleration:

DMA-BUF → GPU → CPU.

Fallback must be explicit, safe and observable.

Do not silently advertise an accelerated path when the CPU fallback is active.

## 14 — ACTION-ONLY EXECUTION CONTRACT

Do not produce another lengthy plan.

Do not repeat completed discovery work.

Do not stop after identifying a potential root cause.

Implement the correction.

Build it.

Test it.

Deploy it live under the standing authorization above after objective build, target, lease and rollback checks.

Measure the result.

If it fails, collect evidence and correct it.

After three genuinely distinct unsuccessful evidence-backed approaches to one blocker:

- Document the exact unresolved blocker.
- Preserve relevant evidence.
- Continue all independent actionable work.

Do not stop the entire mission because one application cannot negotiate DMA-BUF.

Do not invent unsupported capabilities to force a PASS.

Do not repeatedly retry a known crashing operation.

Do not ask the owner to make ordinary engineering decisions.

Escalate only genuine safety, actual conflicting ownership, external dependency or out-of-scope authorization blockers; routine deployment authorization is already granted.

Before terminating, perform a complete second-pass review of every remaining acceptance gate.

## 15 — ABSOLUTE MACBOOK GRENADE BAN

NO MACBOOK BEEPS.

NO ALARMS.

NO SYNTHETIC AUDIO STIMULI.

NO TEST TONES.

NO SCREEN FLASHES.

NO FULLSCREEN STIMULUS SCRIPTS.

NO VOLUME CHANGES.

NO INTERRUPTION OF THE OWNER'S MUSIC.

Use ordinary physical scenes and naturally occurring audio.

Precise correlated physical A/V synchronization belongs to Mission 17.

## 16 — FINAL DOCUMENTATION AND GIT

Update:

- `pwn-cam-final-current-state.md`
- `pwn-cam-final-implementation-plan.md`
- `pwn-cam-final-run-ledger.md`
- `docs/camera/mission21-accelerated-pipeline-acceptance.md`
- `docs/camera/mission21-buffer-copy-ledger.md`
- `docs/camera/mission21-60fps-lifecycle-investigation.md`

Add:

- `docs/camera/mission21-final-application-acceleration.md`
- `docs/camera/mission21-final-lifecycle-acceptance.md`

Document only meaningful new evidence and corrections.

Record explicitly transferred scope.

Preserve historical successful evidence.

Commit all verified implementation work.

Push to:

`cs/pwn-cam-final`

If using an isolated worktree, reconcile safely with the integration branch before authorized integration.

Preserve other agents' changes.

Do not force-push.

Do not merge PR #126.

Verify the actual remote commit.

## 17 — FINAL ACCEPTANCE GATES

GATE 01 — Existing GPU acceleration preserved.

GATE 02 — Native sensor DMA-BUF export preserved.

GATE 03 — Direct RAW CPU-copy elimination preserved.

GATE 04 — Rear ultrawide 60 FPS starvation resolved.

GATE 05 — GTK acceleration and compatibility qualified.

GATE 06 — PWA acceleration and compatibility qualified.

GATE 07 — Independent Snapshot negotiation qualified.

GATE 08 — Five-sensor accelerated operation qualified.

GATE 09 — Application lifecycle qualified.

GATE 10 — Accelerated recording lifecycle qualified.

GATE 11 — GPU-safe lens switching qualified.

GATE 12 — Idle STREAMOFF and reacquisition qualified.

GATE 13 — Sustained acceleration performance qualified.

GATE 14 — Privacy and resource ownership qualified.

GATE 15 — CPU/MemFd fallback qualified.

GATE 16 — Durable implementation and source parity verified.

GATE 17 — Relevant regression tests passed.

GATE 18 — Remaining original scope explicitly tracked in subsequent missions.

Report each gate as PASS, FAIL, BLOCKED or PENDING.

A safe application compatibility fallback may satisfy the revised application gate only when its necessity, performance and correctness are demonstrated.

It does not establish universal zero-copy.

Do not claim full acceleration for an application using a compatibility copy.

## 18 — FINAL REPORT AND STOP BOUNDARY

Report:

- Revised Mission 21 completion percentage.
- Original Mission 21 acceptance status.
- GPU acceleration verdict.
- Native RAW DMA-BUF verdict.
- Actual copy count per application.
- GTK acceleration verdict.
- PWA acceleration verdict.
- Snapshot acceleration verdict.
- Rear ultrawide 60 FPS starvation verdict.
- Actual FPS for all five sensors.
- CPU utilization measurements.
- Application lifecycle results.
- Recording lifecycle results.
- Twenty-edge lens-switching results.
- Idle STREAMOFF results.
- 600-second sustained load results.
- Privacy regression results.
- Automated test results.
- Remaining blockers.
- Explicitly transferred scope.
- Exact commit identities.
- Installed artifact hashes.
- Remote integration status.
- Reboot count.
- TWRP flash count.
- New BAMs earned.
- Final BAM-O-METER.

Expected intentional reboots: ZERO.

Expected TWRP flashes: ZERO.

Use:

`MISSION_21_REVISED_SCOPE_PASS`

only if every mandatory revised M21 gate passes.

Retain:

`MISSION_21_IMPLEMENTATION_COMPLETE_PENDING_FINAL_QUALIFICATION`

for the historical broader contract; deferred codec work is not required for R4 PASS.

Use:

`MISSION_21_BLOCKED`

if mandatory revised acceleration defects remain unresolved.

Report:

`MISSION_22_READY=YES/NO`

Base this verdict on whether the acceleration foundation is sufficiently stable for subsequent maximum-hardware-capability implementation.

Do not start Mission 22.

Restore a healthy handset.

Restore the ordinary camera configuration.

Release camera and microphone resources.

Verify physical camera inactivity when idle.

Explicitly release handset ownership.

STOP AT THE MISSION 21 BOUNDARY.

---

THE GPU ISP WORKS.

THE SENSOR DMA-BUF EXPORT WORKS.

THE RAW ZERO-COPY PATH WORKS.

THE 90% CPU REDUCTION HAS BEEN DEMONSTRATED.

THE DIRECT 60 FPS PIPELINE HAS BEEN DEMONSTRATED.

DO NOT RECONQUER CONQUERED TERRITORY.

DESTROY THE REMAINING APPLICATION STARVATION.

FINISH THE BUFFER LIFECYCLE.

FINISH GRAPHICAL ACCELERATION.

FINISH IDLE SHUTDOWN.

QUALIFY ALL FIVE EYES.

NO NEW SENSOR MODES.

NO UNSAFE MFC EXPERIMENTS.

NO FIMG2D PANICS.

NO FAKE ZERO-COPY.

NO MACBOOK GRENADES.

NO PREMATURE TERMINATION.

SOLARFLARE.

THE FINAL FIVE PERCENT.

GPUBAMAGEDDON FINAL.

ACTION. HYPERFOCUS. EXECUTION.

BEGIN IMMEDIATELY.

## Controlling PRE24B handover — 2026-12-26
PRE24B BLOCKED / NOT CERTIFIED. Bundled camageddon-modes.md is evidence, not blanket implementation authorization. Sections 19–35 and subsequent corrections supersede earlier conflicting cells. Preserve existing working modes. New mode work must have exact source/board evidence and explicit per-mode authorization; no setB deployment, DRAM factory or special SSM promotion without separate evidence and approval. Independent work continues; unresolved authorization gates block only affected work. No physical PASS inferred. Read pre24c-sherlonq-triangular-laserfocus.md and the latest certified supplement before new-mode deployment.
Latest Flashbang run: MISSION_21_BLOCKED, MISSION_22_READY=NO, one new BAM, zero reboot/flash. Preserve pushed cadence/idle STREAMOFF/fallback changes; sustained PipeWire delivery still timed out. Restore portal/implementation availability using normal service lifecycle; verify real GTK/PWA/Snapshot and all original revised gates. No restart from scratch. Solarflare HIGH may take over only after exclusive ownership handover.


## Final controlling authorization reminder
The current owner instruction grants routine live deployment and qualification now. Historical conditional ownership wording is superseded by section 00 and 00A. Verify actual exclusive access autonomously; do not request duplicate authorization. Do not finish with a source-only candidate when safe live deployment is available. All 18 acceptance gates remain mandatory.

A failed test or newly discovered engineering defect is NOT a mission termination condition.

Resume from your current checkpoint. Do not restart completed work.

Actively investigate the remaining defect, establish its root cause, implement the correction, rebuild, deploy where authorized, and retest. If an approach fails, pursue a materially different evidence-backed approach.

Continue all independent actionable work even when one acceptance gate is blocked.

Do not substitute documentation, recommendations, proposed next steps or a BLOCKED report for executable engineering work.

Do not request routine authorization for actions already authorized by the mission.

Preserve all safety boundaries, rollback mechanisms, existing functionality and R4 scope restrictions.

Only terminate when all mandatory acceptance gates pass, or when all remaining safe and actionable engineering paths have genuinely been exhausted and the evidence demonstrates an unavoidable external dependency.

Execute now. Do not merely explain what you intend to do.

DO NOT STOP EARLY
ACTION ONLY
WHEN NEW ISSUES FOUND, INVESTIGATE, FIX and CONTINUE WHERE YOU LEFT OFF, AGAIN AND AGAIN UNTIL WE HAVE THIS MISSION 21 FULLY DONE.
NO HALF-ASSING
NO DOCUMENT AND BAIL OUT
ACTION -> ISSUE -> FIX -> ACTION AGAIN and REPEAT UNTIL WE REACH THE FINAL TARGET -> 100% MISSION 21 FINISHED/PASS/DONE.
