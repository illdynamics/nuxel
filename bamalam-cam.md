# OPERATION HYPERFOCUS — PIPEWIRE EXTERMINATOR
## ONE BLOCKER. ONE OBJECTIVE. NO SIDE QUESTS.

EXECUTOR: ASTRA
MODE: AUTONOMOUS IMPLEMENTATION
PRIORITY: ABSOLUTE
TARGET: PIPEWIRE_WEDGE_PERMANENTLY_FIXED
EXECUTION: ACTION ONLY

## 01 — YOUR ONLY JOB

Permanently fix the intermittent PipeWire camera consumer delivery wedge on the live Nuxel Samsung Galaxy S10+.

Nothing else.

This mission deliberately supersedes the broader Mission 12 completion checklist for this execution.

Do not work on optical calibration, colour correction, photographs, camera application integration, GNSS, fingerprint recognition, unrelated hardware or future camera missions.

Your entire engineering effort must concentrate on eliminating the PipeWire delivery defect.

A diagnostic report is not completion.

A proposed patch is not completion.

A compiled patch is not completion.

A failed experiment is not completion.

A successful ten-second test is not completion.

A documentation commit is not completion.

A continuation prompt is not completion.

**Only a permanent, deployed, repeatedly verified correction constitutes success.**

Begin executing tools immediately.

## 02 — AUTHORIZATION

The owner authorizes all necessary engineering actions within the scope of this blocker:

- Source inspection and modification.
- Upstream source retrieval.
- Dependency upgrades and backports.
- PipeWire daemon, client library and SPA modifications.
- WirePlumber integration and configuration changes.
- GStreamer integration modifications.
- Native camera publisher redesign.
- Native C implementation.
- Compilation and deployment.
- Isolated multimedia environments.
- Controlled production multimedia replacement.
- Camera and multimedia service restarts.
- Instrumentation, tracing and debugging.
- Performance optimization.
- Automated regression testing.
- Persistent packaging changes.
- Git commits and pushes.

You may replace the existing camera publication architecture entirely if necessary.

You are not required to preserve an implementation that is fundamentally defective.

Do not request additional permission for these authorized actions.

Use verified backups and rollback procedures before replacing production components.

Avoid rebooting the handset. A necessary controlled reboot is authorized after coordinating shared-device activity. Boot-critical partition writes require a qualified artifact and explicit artifact-specific authorization.

Preserve security, privacy, thermal protections and unrelated hardware functionality.

Native Linux exclusively. No Android HAL, Bionic, libhybris or Android userspace dependencies.

## 03 — IGNORE UNRELATED AGENT ACTIVITY

The owner explicitly confirms that Onyx is concurrently working on GPS/GNSS.

This is expected.

The presence of Onyx, its SSH sessions, build processes, GNSS services or ongoing experiments is not a reason to suspend this mission.

Continue your camera engineering independently.

Use separate worktrees, build directories, temporary directories, runtime sockets and test artifacts.

Do not terminate Onyx processes.

Do not modify its GNSS implementation.

Do not disable its services to manufacture successful camera benchmarks.

Do not overwrite its kernel artifacts or shared configuration.

If an operation genuinely requires exclusive access to a shared resource, coordinate only that operation and continue independent engineering meanwhile.

Do not turn ordinary concurrent agent activity into an artificial blocker.

## 04 — ENVIRONMENT

Project: Nuxel

Worktree:
`~/x/nuxel-cam-final`

Branch:
`cs/pwn-cam-final`

PR:
#126 — keep open and unmerged.

Latest reported HEAD:
`27e8c9e3605e4f76ce80a0acf92cab891bc96d0d`

Device:
Samsung Galaxy S10+ SM-G975F beyond2lte rev26.

SSH:
`nuxel-s10`

Latest reported kernel:
`4.14.253-g73727632c863-dirty #17`

Latest reported boot:
`25f346df-7bc4-4b4a-b511-b4f7c117e7c7`

Read the newest entries in:

- `pwn-cam-final-current-state.md`
- `pwn-cam-final-run-ledger.md`
- `docs/camera/mission12-front-main-wedge-investigation.md`

Recover the latest actual repository and handset state.

Do not assume historical state remains current.

Do not reread entire historical logs unnecessarily.

## 05 — THE EXACT BLOCKER

Physical camera capture works.

Native ISP processing works.

The physical capture pipeline can sustain approximately 30 FPS with zero source sequence gaps while the PipeWire consumer permanently stalls.

Observed symptoms:

- All eight buffers can remain busy.
- `pw_stream_dequeue_buffer()` returns NULL with EBUSY.
- GStreamer waits indefinitely for reusable buffers.
- Physical capture continues.
- Consumer delivery stops.
- The first incorrect ownership transition remains unidentified.

Latest measurements:

| Configuration | Delivered frames | Stall |
|---|---:|---:|
| Stock PipeWire | 1752/1800 | No permanent stall in this particular run; 68 source gaps |
| Async-ring client patch | 365 | 12.13 seconds |
| Async-ring matched daemon/client patch | 358 | 11.90 seconds |

The matched patched experiment processed 1831 physical frames with zero source gaps.

The async-ring patch is not a qualified correction.

Stop repeating this experiment without materially new evidence.

The task is to correct the actual delivery architecture.

## 06 — FIRST ACTION: COMPLETE THE MATCHED PIPEWIRE 1.6.12 EXPERIMENT

A complete newer PipeWire stack has already been compiled.

Recover:

`/root/pw1612/`

`/root/pw1612/inst/`

`/root/pw1612/run2`

The earlier isolated test did not establish a functional camera graph because session management and linking were incomplete.

The latest investigation confirmed that `pw-link` DOES exist in the recovered installation.

Consequently, the newer stack has not yet been conclusively tested against the real camera delivery failure.

Complete that experiment now.

1. Verify installed daemon, client libraries, modules, SPA plugins and tools.
2. Verify actual runtime library mappings.
3. Establish a functional compatible session manager or explicitly construct the graph.
4. Verify provider and consumer node registration.
5. Verify port negotiation.
6. Verify graph links.
7. Verify graph activation and driver scheduling.
8. Verify actual producer and consumer callbacks.
9. Connect the real physical camera publisher.
10. Execute the real 60-second reproducer.
11. Repeat the test independently.

If isolated graph construction is unnecessarily obstructive, conduct a controlled matched-stack production experiment with verified rollback.

Do not spend the entire execution debugging an irrelevant isolated configuration.

The objective is testing and fixing real camera delivery, not achieving an aesthetically perfect test environment.

If 1.6.12 resolves the problem, immediately qualify and integrate it.

If it does not, proceed immediately to the next route.

## 07 — STOP ASSUMING THE BUG IS UPSTREAM

Independently establish which component introduces the first incorrect state transition.

Potential responsible components:

- Nuxel ISP publisher.
- GStreamer appsrc.
- GStreamer buffer pool.
- PipeWire GStreamer sink.
- PipeWire GStreamer source.
- PipeWire stream implementation.
- Exported client-node implementation.
- Async buffer IO.
- Graph scheduling.
- Session-manager policy.
- Consumer ownership and release.

Previous agents have spent enormous effort investigating PipeWire internals.

Their conclusions are hypotheses until demonstrated.

Do not inherit an unproven diagnosis.

Construct a controlled producer/consumer comparison matrix:

| Producer | Consumer |
|---|---|
| Existing GStreamer publisher | Existing GStreamer consumer |
| Existing GStreamer publisher | Minimal native PipeWire consumer |
| Minimal native PipeWire publisher | Existing GStreamer consumer |
| Minimal native PipeWire publisher | Minimal native PipeWire consumer |

Run the matrix against the relevant matched PipeWire versions.

Use synthetic frames only for isolated diagnostic comparisons.

Repeat the discriminating configurations with genuine physical camera input.

Determine whether the defect follows the producer, consumer, graph configuration, daemon version or ownership model.

Do not perform another blind backport before establishing which component is actually defective.

## 08 — TRACE THE FIRST INCORRECT OWNERSHIP TRANSITION

If the problem persists, instrument the actual executing path.

Recover and reuse existing instrumentation.

Inspect:

- `module-client-node/client-node.c`
- `impl_mix_process()`
- `impl_mix_port_reuse_buffer()`
- `impl_mix_port_set_io()`
- `impl_node_process_input()`
- `impl_node_process_output()`
- `SPA_IO_Buffers`
- `SPA_IO_AsyncBuffers`
- Two-cycle asynchronous IO slots.
- Stream dequeue and queue operations.
- Busy metadata acquisition and release.
- Driver activation and graph cycle scheduling.

Previous reliable-tee modifications did not execute on the relevant exported client-node path.

Do not instrument dead or bypassed code and mistake that for evidence.

Correlate:

- Physical frame sequence.
- Producer buffer ID.
- Consumer buffer ID.
- Graph cycle.
- IO slot.
- Ownership state.
- Busy count before and after each operation.
- Queue and dequeue results.
- Release and recycle events.
- Scheduling and activation state.

Identify the first transition where actual ownership diverges from expected ownership.

Use bounded tracing or an in-memory event ring to avoid excessive logging overhead.

Implement the correction.

Compile it.

Deploy it.

Test it.

Continue.

## 09 — NATIVE PUBLISHER REPLACEMENT IS FULLY AUTHORIZED

If the existing GStreamer publication architecture is responsible, stop trying to preserve it.

Recover:

`/root/cam-m12-final/onyx-wedge/nuxel-isp.pwstream.c`

The previous native publisher experiment avoided a permanent wedge but delivered only approximately 18–21 FPS with substantial EBUSY frame loss.

That implementation is not qualified.

Use it as a starting point, not a finished solution.

Implement a correct native PipeWire publication architecture using the supported API and verified ownership semantics.

Investigate and correct:

- Stream direction and flags.
- Driver versus follower scheduling.
- Triggered versus graph-driven processing.
- Real-time versus non-real-time callbacks.
- Thread-loop synchronization.
- Format negotiation.
- Buffer allocation and import.
- Buffer availability notification.
- Buffer ownership.
- Producer pacing.
- Consumer backpressure.
- Frame lifetime.
- Timestamp propagation.
- Disconnect and reconnect.
- Stream destruction.

Separate physical acquisition and ISP processing from multimedia delivery where appropriate.

Use bounded staging buffers with explicit ownership.

Never block the PipeWire real-time callback on physical capture, demosaic, disk IO, logging or expensive computation.

Do not blindly submit frames faster than the graph can consume them.

Do not hold buffers after their legitimate ownership period.

Use the simplest reliable architecture that satisfies standard PipeWire camera interoperability.

A full replacement of the existing publisher is acceptable.

## 10 — RECOVER EXISTING ENGINEERING WORK

Reuse valid existing artifacts:

`/root/pw-fix/`

`/root/pw-fix/src/`

`/root/pw-fix/build/`

`/root/pw-fix/inst/`

`/root/pw-fix/qualsensor-rel.py`

`/root/pw1612/`

`/root/cam-m12-final/`

`/root/cam-m12-onyx/rollback/`

Repository harness:

`tools/camera/mission12/qualsensor-rel.py`

Previous experimental patch:

`tools/camera/mission12/async-ring.experimental.patch`

Existing measured evidence:

`evidence/mission12-astra-ring/`

Verify source correspondence and artifact hashes.

Preserve the newly corrected qualification worker cleanup.

Do not introduce orphaned ISP processes again.

Do not unnecessarily rebuild working dependencies.

## 11 — ABSOLUTELY NO FAKE FIXES

The following do not constitute acceptable corrections:

- Ignoring legitimate busy-buffer checks.
- Forcibly resetting reference counts.
- Reusing consumer-owned memory.
- Concealing data races.
- Duplicating frames.
- Fabricating timestamps to hide missing frames.
- Periodically restarting stalled streams.
- Silently dropping large numbers of frames.
- Unbounded buffering.
- Reducing the required resolution or frame rate to hide the defect.
- Disabling GNSS or other unrelated functionality to pass.
- Reporting ISP production FPS as actual consumer delivery FPS.
- Using synthetic images as physical camera evidence.

Preserve the previous OOM correction.

The historical 5.7 GB ISP memory growth must not return.

## 12 — THE EXECUTION LOOP

Your mandatory execution loop is:

REPRODUCE
ISOLATE
IDENTIFY
IMPLEMENT
COMPILE
DEPLOY
MEASURE
CORRECT
RETEST
CONTINUE

When an experiment fails, identify what the failure disproves and immediately execute a materially different evidence-backed experiment.

When a hypothesis fails, replace the hypothesis.

When an architecture fails, correct or replace the architecture.

When a dependency obstructs progress, resolve the dependency or select another valid engineering route.

When a candidate succeeds briefly, extend the test.

When a candidate fails endurance, investigate and correct the remaining failure.

Do not terminate because one engineering route failed.

Do not terminate because several engineering routes failed.

Do not impose an arbitrary experiment count.

Do not spend thousands of tokens narrating future actions instead of executing them.

Do not return control to the owner merely to receive another prompt telling you to continue.

You already have authorization to continue.

## 13 — BREAKTHROUGH QUALIFICATION

Once a candidate correction works, qualify the actual physical camera delivery path.

### Front-main

Three independent 60-second runs.

Target:

- 1920 × 1080 NV12.
- Approximately 30 FPS.
- Approximately 1800 genuine delivered buffers per run.

### Rear-main

Three independent 60-second runs.

Same requirements.

### Switching

Test:

- Rear telephoto → front-main.
- Front-main → rear-main.
- Consumer disconnect/reconnect.
- Repeated stream creation/destruction.

### Required measurements

Record:

- Physical source frames.
- Physical sequence gaps.
- ISP processed frames.
- Actual consumer delivered frames.
- Delivered FPS over the entire test duration.
- Frame timestamp continuity.
- Duplicate timestamps.
- Unexpected frame loss.
- Busy-buffer counts.
- Memory usage.
- Process cleanup.
- Kernel faults.
- Thermal behaviour.

Do not calculate delivery FPS only over the period preceding a stall.

Require no permanent wedge, no unexplained frame loss and no growing ownership leak.

One successful run is not sufficient.

## 14 — FINAL ENDURANCE GATE

After passing repeated short qualification, run:

600 seconds of genuine physical primary-camera delivery.

1920 × 1080 NV12.

Approximately 30 FPS.

Approximately 18,000 genuine consumer buffers.

Require:

- No permanent EBUSY wedge.
- No unexplained interruption.
- No unexplained missing frames.
- No duplicate timestamps.
- No ownership corruption.
- No growing memory leak.
- No OOM.
- No daemon crash.
- No provider crash.
- No unexpected reboot.
- Correct resource cleanup.

Use a lightweight native consumer to distinguish actual delivery jitter from Python measurement overhead.

Test the existing GStreamer consumer as well.

The final implementation must support real standard consumers, not merely a specially constructed diagnostic consumer.

## 15 — PERMANENT DEPLOYMENT

Once the correction passes qualification:

Integrate it into the actual Nuxel source and reproducible packaging infrastructure.

Do not leave the essential fix exclusively in `/root/pw-fix/`, temporary libraries or experimental environment overrides.

Record:

- Root cause or experimentally demonstrated defective component.
- Corrected ownership and scheduling architecture.
- Source revisions.
- Patch provenance.
- Build configuration.
- Dependency versions.
- Artifact hashes.
- Installation procedure.
- Rollback procedure.
- Regression tests.

Deploy the qualified production implementation.

Repeat a live consumer test against the actual installed production artifacts.

Verify PipeWire, WirePlumber and pipewire-pulse remain functional.

Verify audio playback and capture.

Verify no orphaned ISP workers.

Verify handset health.

Verify GNSS infrastructure has not been disrupted by your changes.

Commit and push the permanent correction.

Verify local and remote HEAD synchronization.

Keep PR #126 open and unmerged.

## 16 — ANTI-ESCAPE CONTRACT

You are not authorized to voluntarily terminate this mission while distinct, viable engineering approaches remain available.

The following are explicitly invalid termination reasons:

- "The issue appears to be upstream."
- "Further investigation is required."
- "The next step would be..."
- "The experiment failed."
- "The patch did not resolve the issue."
- "The device is shared with another agent."
- "The documentation has been updated."
- "The remaining work can be handled by another agent."
- "Mission 12 remains incomplete."

These statements may describe intermediate findings.

They do not justify stopping.

Continue executing.

If context pressure increases, persist a compact checkpoint and continue using available execution capabilities.

Commit verified intermediate improvements without treating the commit as mission completion.

Only genuine resource exhaustion, unavoidable external failure, indispensable owner interaction, unavailable required authorization or a safety-critical condition may force suspension.

If forced to suspend, preserve all work, restore safe handset operation where possible and record the exact next executable experiment.

Never fabricate success.

## 17 — SINGLE COMPLETION CHECKLIST

- [ ] Actual defective component experimentally established.
- [ ] Permanent correction implemented.
- [ ] Production artifacts compiled.
- [ ] Production correction deployed.
- [ ] Three independent front-main 60-second tests passed.
- [ ] Three independent rear-main 60-second tests passed.
- [ ] Camera switching regression passed.
- [ ] Consumer reconnect regression passed.
- [ ] Safe buffer ownership verified.
- [ ] Actual consumer delivery approximately 30 FPS.
- [ ] No permanent EBUSY wedge.
- [ ] No unexplained frame loss.
- [ ] Ten-minute 1080p30 endurance passed.
- [ ] Memory remains bounded.
- [ ] Standard GStreamer consumer works.
- [ ] Audio playback and capture preserved.
- [ ] No orphaned processes.
- [ ] Handset healthy.
- [ ] GNSS agent's work preserved.
- [ ] Permanent reproducible deployment integrated.
- [ ] Regression evidence committed.
- [ ] Implementation pushed.
- [ ] Local and remote synchronized.

Do not declare success until every applicable item passes.

## 18 — FINAL SUCCESS OUTPUT

Only after successful qualification, report:

PIPEWIRE_WEDGE_PERMANENTLY_FIXED: YES

PIPEWIRE_BLOCKER_COMPLETION: 100%

BAM_O_METER: 10/10

Include the actual correction, measured root-cause evidence, six independent endurance results, ten-minute result, memory measurements, deployed hashes and final Git commit.

Explicitly distinguish PipeWire blocker completion from full Mission 12 completion.

Do not start Mission 13.

Do not perform optical calibration in this execution.

Do not hand the unresolved PipeWire defect to Onyx.

Your one job is to eliminate this blocker.

ONE BLOCKER.

ONE OBJECTIVE.

NO SIDE QUESTS.

NO HALF IMPLEMENTATIONS.

NO PREMATURE HANDOVER.

EXECUTE UNTIL THE PIPEWIRE WEDGE IS GONE.

COLLECT THE BAMALAM.

BEGIN NOW.
