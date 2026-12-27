# OPERATION MEMFD EXTERMINATOR
## MISSION 21 R6 — FINAL BOSS FIGHT
### DEEPSEEK V4 PRO THINKING — MAXIMUM REASONING — STRICT ACTION ONLY

## 00 — Mission objective

Continue the existing Mission 21 implementation and physical qualification from the latest R5 checkpoint.

**Current estimated engineering maturity: 98%.**

**Target: 100% of the revised camera-only Mission 21 scope, with all 18 mandatory acceptance gates satisfied.**

The native GPU-accelerated camera pipeline is already operational. The principal remaining blocker is the PipeWire MemFd compatibility path, which negotiates successfully but fails to deliver frames reliably to applicable application consumers.

Your objective is to identify the exact root cause, implement a durable production correction, qualify the actual applications, close every remaining acceptance gate, and commit and push the completed implementation.

Do not restart Mission 21 from scratch.

Do not replace working architecture unnecessarily.

INVESTIGATE → REPRODUCE → FIX → BUILD → DEPLOY → TEST → MEASURE → REPEAT → FINISH.

## 01 — Execution environment

- Worktree: `~/x/nuxel-cam-final`
- Branch: `cs/pwn-cam-final`
- Integration PR: #126
- Latest reported checkpoint: `5c16327f`
- Handset: `ssh nuxel-s10`
- Device: Samsung Galaxy S10+ SM-G975F
- Codename: beyond2lte
- Board revision: 26
- Expected kernel: `4.14.253-g73727632c863-dirty #18`
- Agent: DeepSeek V4 Pro Thinking

Verify actual local and remote HEAD, working-tree state, installed artifacts, handset identity, boot ID and exclusive camera ownership before making changes.

Read in full:

- `m21-r4-revised-live-finisher.md`
- `m21-r5-final-conquest.md`
- `m21-r5-final-conquest-run.log`
- `pwn-cam-final-current-state.md`
- `pwn-cam-final-implementation-plan.md`
- `pwn-cam-final-run-ledger.md`
- `docs/camera/mission21-final-lifecycle-acceptance.md`
- `docs/camera/mission21-accelerated-pipeline-acceptance.md`
- `docs/camera/mission21-buffer-copy-ledger.md`
- Relevant existing Mission 21 evidence and regression tests.

R4 camera-only scope and its original acceptance thresholds remain controlling.

Preserve concurrent work. Do not modify M22A, M23, M24 or PRE24C worktrees.

## 02 — Preserve the GPUBAMAGEDDON breakthrough

R5 reportedly established:

- Native sensor RAW DMA-BUF export.
- Direct EGL import.
- Mali-G76 Panfrost shader ISP.
- GPU-produced NV12 DMA-BUF output.
- Zero RAW CPU copies.
- Zero publication copies on the accelerated DMA-BUF path.
- Zero CPU-to-GPU upload time.
- Sustained rear ultrawide 60 FPS.
- Approximately 36,000 frames over 600 seconds.
- Zero sequence gaps and GPU drops during that run.
- Five-sensor accelerated capture qualification.
- 20/20 directed lens transitions.
- Generic start/stop and reconnect lifecycle qualification.
- 10/10 idle reacquisition cycles.
- Healthy handset and suspended CSIS receivers at final idle.

Verify these results against the actual evidence and artifact revisions.

Treat them as protected regression baselines.

Do not trade away native DMA-BUF performance to make MemFd work.

Do not globally disable GPU acceleration.

Do not introduce unnecessary copies into the working DMA-BUF path.

Do not silently reduce resolution or frame rate.

## 03 — MEMFD ROOT CAUSE EXTERMINATION

The compatibility path reportedly negotiates MemFd successfully but subsequently stalls or fails to deliver buffers.

The previous artifact reportedly reproduces the defect, suggesting this is not exclusively an R5 regression.

Treat the suspected interaction between GStreamer consumer allocation and `PW_STREAM_FLAG_ALLOC_BUFFERS` as a hypothesis, not an established root cause.

Inspect the actual implementation and installed PipeWire/GStreamer versions.

Trace the complete negotiation and ownership sequence:

- `SPA_PARAM_EnumFormat`
- `SPA_PARAM_Format`
- `SPA_PARAM_Buffers`
- `SPA_PARAM_Meta`
- `SPA_DATA_DmaBuf`
- `SPA_DATA_MemFd`
- Supported data-type masks
- `PW_STREAM_FLAG_ALLOC_BUFFERS`
- `PW_STREAM_FLAG_MAP_BUFFERS`
- `PW_STREAM_FLAG_TRIGGER`
- `param_changed`
- `add_buffer`
- `remove_buffer`
- `process`
- `pw_stream_dequeue_buffer`
- `pw_stream_queue_buffer`
- `pw_stream_trigger_process`
- Buffer recycling and ownership transitions
- Stream activation and deactivation
- Consumer allocation queries
- Producer and consumer scheduling
- Link creation, destruction and renegotiation
- GPU fence completion and CPU visibility

Determine precisely:

1. Which side allocates each buffer.
2. Which side owns each file descriptor.
3. Which side maps each plane.
4. Whether negotiated buffer parameters match actual allocated storage.
5. Whether the producer receives valid reusable buffers.
6. Whether the producer publishes valid populated buffers.
7. Whether the consumer receives and returns them.
8. The first incorrect state transition responsible for the stall.

Capture bounded diagnostics sufficient to prove the causal mechanism.

Do not merely add retries, sleeps or timeouts around the symptom.

## 04 — Minimal reproducer matrix

Build a deterministic, bounded reproduction matrix using existing authorized camera modes.

Include:

A. Native DMA-BUF-compatible consumer.

B. MemFd-compatible consumer.

C. GStreamer PipeWire source with fakesink.

D. GStreamer PipeWire source with video conversion.

E. GStreamer graphical video sink.

F. Actual GTK camera preview.

G. Actual PWA camera preview.

H. Independent GNOME Snapshot through the normal camera portal.

For each applicable path, record:

- Negotiated format.
- Actual SPA data type.
- Buffer count.
- Plane count.
- Offset and stride.
- Mapping length.
- Allocator ownership.
- Producer queue/dequeue counts.
- Consumer received-buffer count.
- Delivered FPS.
- Sequence and timestamp gaps.
- Unique frame evidence.
- GPU and CPU copy counts.
- Link and node state.
- Exact failure point, if any.

Distinguish successful format negotiation from successful frame delivery.

Distinguish synthetic diagnostic consumers from real application acceptance.

## 05 — Implement the durable MemFd correction

Once the first incorrect ownership or scheduling transition is established, implement the smallest architecture-consistent production fix.

Evaluate applicable corrections involving:

- Allocator negotiation.
- Correct producer-allocated versus consumer-allocated behavior.
- Separate DMA-BUF and MemFd allocation handling.
- Correct SPA buffer initialization.
- Valid descriptor and mapping ownership.
- Correct NV12 plane offsets and strides.
- Chunk size and metadata.
- GPU completion synchronization.
- Correct CPU-visible readback where genuinely required.
- Buffer return and recycling.
- Activation ordering.
- Consumer renegotiation.
- Link teardown.
- Stale buffer generation invalidation.
- Partial allocation failure unwind.

Use the actual PipeWire and GStreamer API contracts.

Do not assume a particular stream flag is inherently incorrect without demonstrating the causal failure.

If the compatibility path genuinely requires a CPU copy, implement the minimum necessary bounded copy and measure it explicitly.

**Zero-copy remains mandatory for the already-qualified accelerated DMA-BUF path. Universal zero-copy through incompatible application APIs is not required or to be falsely claimed.**

Preserve the explicit fallback hierarchy:

1. Native RAW DMA-BUF GPU ISP with DMA-BUF publication.
2. GPU acceleration with compatible publication where supported.
3. Existing qualified CPU compatibility fallback.

Never report a fallback as accelerated zero-copy.

## 06 — Ownership, synchronization and lifecycle

Audit and correct all affected ownership boundaries:

- DMA-BUF descriptor lifetime.
- MemFd descriptor lifetime.
- mmap/munmap symmetry.
- EGL image lifetime.
- GPU fence retirement.
- Buffer generation identity.
- QBUF/DQBUF balance.
- PipeWire queue/dequeue balance.
- Consumer disconnection.
- Stale link destruction.
- Stream renegotiation.
- Partial initialization failures.
- Forced consumer termination.
- Active capture recycle.
- Idle STREAMOFF.
- Reacquisition after idle.

Never reuse stale RAW exports after a new REQBUFS generation.

Verify that an actual recoverable active capture interruption resumes unique frames without violating node/link ownership.

If a controlled test seam is needed, make it non-destructive and explicitly distinguish controlled recovery evidence from naturally occurring physical stalls.

No permanent streaming to conceal lifecycle defects.

No infinite retries.

No orphaned GPU work, descriptors, encoders or camera leases.

## 07 — Build, deploy and test immediately

Routine authorized userspace camera deployment is permitted.

For each candidate:

1. Build the production artifacts.
2. Run targeted offline tests.
3. Record source and artifact SHA-256 hashes.
4. Back up the currently installed known-good artifacts.
5. Stage and verify the candidate.
6. Deploy through the existing authorized mechanism.
7. Restart only necessary camera-related userspace components.
8. Run the minimal reproducer matrix.
9. Measure the result.
10. Fix remaining defects or restore the known-good state.

Do not stop after successful compilation.

Do not stop after successful negotiation.

Do not stop after one successful frame.

Do not stop after one successful fakesink test.

Prove sustained real application frame delivery.

## 08 — GTK, PWA and Snapshot final conquest

Physically qualify:

- Nuxel Camera GTK.
- Nuxel Camera Web/PWA.
- Independent, unmodified GNOME Snapshot Flatpak.

Use normal application identities, normal permissions and the actual XDG Camera Portal.

For each application, verify applicable:

- Application launch.
- Camera permission acquisition.
- Visible moving preview.
- Correct selected sensor.
- Correct negotiated geometry.
- Actual preview cadence.
- Unique changing frames.
- Photo capture.
- Valid decoded photo.
- Camera close and reopen.
- Lens switching.
- Permission revocation.
- Camera indicator behavior.
- Resource release.

Use existing calibration and orientation behavior.

Do not confuse correct transport with final optical calibration.

Do not count fakesink, screenshots of a static preview, successful application launch or format negotiation alone as graphical acceptance.

Measure unavoidable application copies separately.

If a genuine owner action is necessary, provide the exact action and continue independent work while awaiting it.

## 09 — Software recording and playback

Complete all remaining camera-only software recording acceptance gates.

Use existing supported recording profiles and software encoders.

Verify:

- Real camera frames.
- Real microphone audio where required.
- Correct negotiated recording resolution.
- Actual encoded FPS.
- Valid timestamps.
- Audio/video synchronization.
- Correct muxing.
- Clean EOS.
- Atomic final publication.
- Gallery discovery.
- Successful decoding and playback.
- Duration thresholds.
- Repeated recording start/stop.
- No orphan encoders.
- No stale camera ownership.
- Correct permission revocation.

Complete the required ten recording start/stop cycles.

Keep sensor FPS, GPU ISP FPS, preview FPS and encoded FPS separate.

Do not manufacture FPS through duplicate frames.

Unsupported higher software recording profiles must remain hidden with measured reasons.

MFC hardware encoding, hardware video decoding and hardware codec firmware work remain `DEFERRED_OUTSIDE_CAMAGEDDON`.

They are not Mission 21 blockers.

## 10 — Regression protection: preserve 60 FPS

After correcting MemFd, requalify the accelerated DMA-BUF path.

At minimum, rerun affected:

- Rear ultrawide full-rate capture.
- 60-second sustained test.
- 600-second sustained test.
- Idle reacquisition.
- Immediate restart.
- Forced consumer termination and reconnect.
- Application close/reopen.
- Recording lifecycle.
- Five-sensor accelerated capture.
- Directed lens transitions.
- DMA-BUF/MemFd renegotiation.
- GPU and CPU fallback.

Reuse existing R5 physical evidence only where explicit source/artifact parity and unchanged behavior justify it under R4.

Apply every original mandatory threshold.

Record:

- Source and delivered FPS.
- Sequence gaps.
- Unique frames.
- CPU utilization.
- GPU utilization where measurable.
- Temperature.
- Memory usage.
- File descriptor counts.
- Buffer starvation.
- RAW copy counts.
- Publication copy counts.
- Upload time.
- Latency and P95 where required.

Investigate the previously observed modest RSS and descriptor increases.

Distinguish bounded allocator growth from persistent resource leakage using repeated cycles and final idle measurements.

Do not claim zero leakage solely because a single endurance run completed.

## 11 — Privacy and ownership final gates

Requalify the actual accelerated and compatibility paths against existing security requirements.

Verify:

- Camera permission denial.
- Application identity isolation.
- Exclusive camera ownership.
- Concurrent consumer behavior.
- Live permission revocation.
- Correct privacy indicator.
- No unauthorized frame delivery.
- No stale camera frames after revocation.
- No sensor activity without authorized demand.
- All applicable CSIS receivers suspended at idle.
- Microphone permissions and revocation.
- No regression to unrelated portal functionality.

Never bypass normal portal permissions.

Never fabricate application identities.

Never weaken permission enforcement to obtain a successful preview.

## 12 — Offline regression cleanup

Investigate the two reported native test failures involving a missing `os` import.

Determine whether they are pre-existing test defects or implementation regressions.

Correct genuine defects without weakening assertions or deleting coverage.

Run:

- Camera provider tests.
- Native camera offline gate tests.
- Mission 21 lifecycle tests.
- New MemFd regression tests.
- Buffer ownership tests.
- Application integration tests.
- Packaging and installation checks.
- `git diff --check`.

Add deterministic regression coverage for the proven MemFd root cause.

Record exact passed, failed and skipped counts.

No unexplained failures may be silently classified as PASS.

## 13 — Final acceptance audit: all 18 gates

Individually reconcile the original R4 gates:

01. GPU acceleration.
02. Sensor DMA-BUF export.
03. RAW copy elimination.
04. Rear ultrawide starvation elimination.
05. GTK application acceptance.
06. PWA application acceptance.
07. Independent Snapshot acceptance.
08. Five-sensor physical qualification.
09. Application lifecycle.
10. Software recording.
11. Directed lens switching.
12. Idle and reacquisition.
13. Endurance and performance.
14. Privacy and ownership.
15. Compatibility fallback.
16. Durable installation and source parity.
17. Regression qualification.
18. Explicit scope tracking.

For every gate record:

- PASS, FAIL, BLOCKED or PENDING.
- Exact evidence path.
- Relevant artifact SHA-256.
- Test command.
- Measured result.
- Acceptance threshold.
- Remaining defect, if applicable.

A partially passed gate is not PASS.

A generic consumer test is not a real application test.

A historical result is not automatically valid for a changed artifact.

Do not issue the final Mission 21 PASS until every mandatory revised gate is satisfied.

## 14 — Absolute safety boundaries

AUTHORIZED:

- Source inspection.
- Production implementation.
- Offline builds and tests.
- Routine authorized userspace camera deployment.
- Bounded physical camera tests.
- Necessary camera userspace service restarts.
- Normal Git commits and pushes.

FORBIDDEN:

- Reboots.
- TWRP flashes.
- Boot partition writes.
- Experimental kernel module loading.
- FIMG2D experiments.
- Hardware codec investigation or bring-up.
- New sensor modes.
- Unsupported clock or voltage changes.
- Android HAL, Bionic or libhybris dependencies.
- Security bypasses.
- Interference with other agents.
- Destructive Git operations.
- Force-push.
- Merging PR #126.
- MacBook beeps.
- Alarms.
- Test tones.
- Synthetic audio stimuli.
- Automatic volume changes.
- Interrupting the owner's music.
- Unrequested desktop interactions.

No duplicate routine approval requests for already-authorized work.

If a genuinely necessary action exceeds authorization, document it and continue all independent tasks.

## 15 — Anti-premature-completion contract

Do not terminate the mission after:

- Finding a suspected root cause.
- Fixing one stream flag.
- Producing a successful build.
- Delivering one MemFd frame.
- Passing one GStreamer test.
- Passing one graphical application.
- Passing another 600-second DMA-BUF test.
- Writing an acceptance report.

The objective is complete revised Mission 21 acceptance.

If an approach fails, inspect the evidence and try a materially different safe correction.

After three distinct safe failed approaches to a specific blocker, continue independent gates rather than repeatedly executing the same failing experiment.

Preserve all successful improvements.

Stop only at complete acceptance, a genuine external dependency or an actual runtime limit.

## 16 — Durable handover

Update:

- `docs/camera/mission21-final-lifecycle-acceptance.md`
- `docs/camera/mission21-accelerated-pipeline-acceptance.md`
- `docs/camera/mission21-buffer-copy-ledger.md`
- `pwn-cam-final-current-state.md`
- `pwn-cam-final-implementation-plan.md`
- `pwn-cam-final-run-ledger.md`

Create a dedicated MemFd root-cause and acceptance report:

`docs/camera/mission21-memfd-extermination-acceptance.md`

Preserve historical evidence.

Commit meaningful implementation changes incrementally.

Push normally to `cs/pwn-cam-final`.

Verify remote commit parity.

Leave the handset healthy, idle and safe:

- No stray test consumers.
- No orphan encoders.
- No unauthorized camera leases.
- No active capture without demand.
- Correct privacy indicator.
- Suspended CSIS receivers.
- Normal system services operational.
- Verified rollback artifacts.

## 17 — Mandatory final report

Report:

- Exact proven MemFd root cause.
- Exact production correction.
- Before/after behavior.
- Mission 21 engineering completion percentage.
- Mandatory gates passed out of 18.
- Remaining failed or blocked gates.
- GTK acceptance.
- PWA acceptance.
- Snapshot acceptance.
- Software recording acceptance.
- Five-sensor regression status.
- DMA-BUF zero-copy preservation.
- MemFd actual copy count.
- Sustained FPS.
- CPU/GPU utilization.
- Memory and descriptor stability.
- Offline tests passed/failed/skipped.
- Exact final commit SHA.
- Installed artifact hashes.
- Remote push verification.
- Handset final health.
- Reboots: 0.
- TWRP flashes: 0.
- Genuine new BAM count.
- BAM-O-METER.
- M22B readiness.

Emit:

`MEMFD_COMPATIBILITY_PASS=YES/NO`

`MISSION_21_MANDATORY_GATES_PASSED=N/18`

Only when all mandatory revised gates pass:

`MISSION_21_REVISED_SCOPE_PASS`

`MISSION_21_COMPLETION=100%`

Otherwise emit the appropriate R4 incomplete verdict and provide exact resumable blockers and commands.

Do not begin Mission 22B automatically.

---

BEGIN EXECUTION IMMEDIATELY.

NO REDISCOVERY.

NO GPU PERFORMANCE REGRESSIONS.

NO FAKE ACCEPTANCE.

NO MACBOOK GRENADES.

EXTERMINATE THE MEMFD BLOCKER.

FINISH THE APPLICATIONS.

CLOSE ALL 18 GATES.

COMMIT. PUSH. QUALIFY. CONQUER.

**DEEPSEEK PRO — UNLEASH THE FINAL BAMAGEDDON.**
