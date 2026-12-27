# NUXEL MOBILE STAGE 06/07 — OPERATION CRYSTAL CLEAR

## FINAL NATIVE VOLTE AUDIO IMPLEMENTATION, LIVE QUALIFICATION AND RELEASE

This is an autonomous engineering execution and finalization mission. Continue from the existing implementation. Do not start over.

Repository: https://github.com/illdynamics/nuxel

Feature branch: `cs/mobile-stage06-speaker-endgame`

Local worktree: `~/x/nuxel-mobile`

Target device: Samsung Galaxy S10+ Exynos, beyond2lte, running native Nuxel Linux.

Target release: `v0.9.46-beta`

## 1. PRIMARY OBJECTIVE

Deliver fully functional, crystal-clear, persistent, native bidirectional VoLTE speakerphone calls through both Nuxel Phone and Calls, with zero Android userspace dependencies.

Eliminate:

- Robotic, distorted or unintelligible microphone audio.
- Recurring downlink interruptions and glitches.
- Periodic audio starvation.
- Incorrect AMR encoding, packetization or decoding.
- RTP timing and jitter-buffer defects.
- Audio processing discontinuities.
- Audio regressions after reboot.
- Incorrect speaker and mute behavior.
- Unnecessary dependencies between the two phone applications.

Both applications must independently initiate, receive, manage and terminate calls through the shared native telephony backend. Neither application may require the other application to be running.

Do not declare success based solely on source modifications, host compilation or synthetic tests.

Success requires production compilation, live deployment, physical call qualification and reboot persistence.

## 2. EXISTING IMPLEMENTATION — PRESERVE IT

The previous implementation has already addressed:

- RFC 4867 octet-aligned AMR packetization.
- Correct CMR upper-nibble encoding.
- Correct ToC reserved bits.
- Correct compound AMR payload layout.
- Compound AMR frame retention and playback.
- Nonblocking microphone capture.
- Monotonic condition-variable timing.
- Microphone queue overrun accounting.
- Replacement of the defective 24-tap FIR with a 65-tap symmetric FIR.
- RTP timestamp progression across skipped capture intervals.
- RTP marker semantics.
- RTCP LSR/DLSR and sender octet accounting.
- Jitter-buffer target capping.
- Initial jitter-buffer prime reduction from 1600 ms to 60 ms.
- Independent RFC 4867 golden packet fixtures.

Five host voice test suites reportedly pass, including eleven VoLTE call lifecycle scenarios.

Read the existing engineering report:

`tools/s10plus/s5000ap-05/docs/VOICE_MEDIA_REPAIR_STAGE06.md`

Also inspect `glitch.md` and the complete current worktree diff.

The previous work remains uncommitted. Other agents have made concurrent changes in the dialer, radio client, radiod and associated files.

Preserve all valid concurrent work.

Do not reset, discard, overwrite, force-push or blindly replace existing changes. Reconcile overlapping implementations carefully. Establish a recoverable checkpoint before making further changes.

## 3. FINISH THE REMAINING SOURCE-LEVEL DEFECTS

### ACTION-01 — Truly continuous streaming resampling

Complete the microphone decimation and speaker reconstruction implementation.

The current 65-tap FIR implementation reportedly zero-pads lookahead samples at every frame boundary. This is not acceptable as a final streaming implementation without evidence that it is artifact-free.

Implement proper continuous streaming resampling with:

- Persistent filter history.
- Correct sample phase across successive frames.
- Proper group-delay handling.
- Continuous cross-frame processing.
- No artificial zero-padding at every 20 ms boundary.
- Correct initialization and end-of-stream behavior.
- Bounded buffering.
- No unnecessary allocations inside real-time callbacks.

Verify:

- 48 kHz to 8 kHz AMR-NB.
- 48 kHz to 16 kHz AMR-WB.
- 8 kHz to 48 kHz reconstruction.
- 16 kHz to 48 kHz reconstruction.
- Exactly correct long-term sample counts.
- No accumulating sample drift.
- No periodic frame-boundary artifacts.
- No clipping or overflow.
- Appropriate passband and stopband characteristics.

Create reproducible regression tests comparing continuous processing against chunked processing.

Use an established native resampler if it is demonstrably more reliable and compatible with the existing architecture. Do not introduce unnecessary heavyweight dependencies.

### ACTION-02 — Complete RTP and jitter-buffer correctness

Finish the jitter-buffer implementation beyond the current packet-sequence-based compound-frame handling.

Distinguish:

- RTP packets.
- AMR speech frames.
- RTP sampling timestamps.
- Playable buffered audio duration.
- Packet loss.
- Missing speech duration.
- DTX and silence periods.

Drive media playout using RTP timestamps and the negotiated codec clock.

Do not assume that one RTP packet always represents exactly 20 ms of speech.

Implement and verify:

- Multiple AMR frames per packet.
- Variable packet aggregation.
- Packet reordering.
- Duplicate packets.
- Packet loss and PLC.
- SID and NO_DATA handling.
- DTX transitions.
- RTP sequence-number wraparound.
- RTP timestamp wraparound.
- Talkspurt transitions.
- Bounded adaptive jitter buffering.
- Clock drift between producer and consumer.
- Correct handling of late packets.
- Recovery after temporary network starvation.

Calculate jitter-buffer occupancy using playable audio duration rather than packet count alone.

Ensure the maximum target is compatible with actual buffer capacity.

Do not use excessive buffering to conceal timing or scheduling defects.

The current 60 ms initial target must be qualified against real carrier traffic. Adapt it based on measured jitter and underruns rather than treating it as an unquestionable constant.

### ACTION-03 — Complete real-time media scheduling

Verify that microphone capture, RTP transmission, RTP reception, speaker playout and signalling cannot block one another for unacceptable durations.

Removing the explicit 160 ms microphone wait is necessary but may not be sufficient.

Inspect:

- Shared event-loop scheduling.
- SIP and modem-control callbacks.
- Periodic diagnostic and status operations.
- Socket receive budgets.
- RTCP processing.
- Audio callback locks.
- Queue contention.
- Playback writes.
- Logging and recording operations.
- Timer rearming and deadline drift.

Use monotonic absolute media deadlines where appropriate.

Prevent unbounded catch-up bursts.

Use bounded producer-consumer queues and separate execution contexts where measurements or code inspection demonstrate that separation is necessary.

Ensure that missed microphone capture deadlines cannot interrupt downlink playout.

Ensure that slow signalling or modem queries cannot stall the media path.

Do not introduce unnecessary threads or race conditions merely to satisfy an architectural preference.

### ACTION-04 — Verify actual production AMR interoperability

Host AMR stub tests are not sufficient.

Build and test against the actual production OpenCORE AMR libraries and negotiated SDP configuration.

Verify:

- AMR-NB and AMR-WB where supported.
- Octet-aligned negotiation.
- Correct payload type.
- Correct codec clock.
- Correct CMR and ToC.
- Correct frame types and speech lengths.
- Correct quality-bit handling.
- Correct compound-frame handling.
- SID, speech-lost and NO_DATA semantics.
- RTP timestamps and marker bits.

Do not assume octet-aligned mode if the actual negotiated SDP specifies another supported format.

Use independent golden packet fixtures and an independent decoder or protocol validator.

Validate real encoded speech through the complete production encode, packetize, parse and decode chain.

### ACTION-05 — Qualify microphone hardware and speakerphone processing

Inspect the actual microphone capture configuration on the S10+.

Verify:

- Actual negotiated ALSA sample rate.
- Actual channel count.
- Sample format.
- Period and buffer sizes.
- Hardware capture route.
- Microphone gain.
- DC offset.
- Clipping.
- Noise floor.
- Stereo channel correlation.
- Possible phase cancellation during downmixing.
- Capture overruns.
- Playback underruns.

Do not blindly average stereo channels if the channels represent different microphones or have destructive phase relationships.

Select or combine channels based on measured evidence.

Verify that speakerphone audio does not create unacceptable echo, feedback or microphone degradation.

If acoustic echo cancellation is required to meet the physical full-duplex acceptance criteria, implement or integrate an appropriate native Linux solution with correct playback reference timing.

Do not add speculative AEC processing that worsens speech quality. Measure before and after.

### ACTION-06 — Finish RTCP and media observability

Verify the previous RTCP corrections and complete any remaining material defects.

Inspect:

- Extended highest sequence number.
- Packet and octet accounting.
- Sender and receiver reports.
- LSR and DLSR.
- Local and remote RTP/RTCP ports.
- Report interval scheduling.
- Packet loss and jitter reporting.

Add lightweight, bounded diagnostic instrumentation using a common monotonic clock.

Capture sufficient evidence to identify where any remaining interruption originates:

- Network/modem delivery.
- Socket receive processing.
- RTP parsing.
- AMR frame availability.
- Jitter-buffer state.
- Decoder.
- Speaker PCM queue.
- Audio server.
- ALSA or hardware playback.

Include counters for media deadline misses, queue occupancy, playable audio duration, packet loss, PLC, underruns, overruns and PCM discontinuities.

Do not log sensitive call content by default.

Do not commit private recordings, telephone numbers, subscriber identifiers, raw modem credentials or private packet captures.

## 4. MANDATORY OFFLINE REGRESSION TESTING

Extend the existing test suites.

Explicitly test compound AMR playout end to end. Do not accept correctness by construction.

Create deterministic tests covering:

- Single-frame and compound-frame AMR payloads.
- Mixed aggregation patterns.
- Malformed payloads.
- Reordering and duplicates.
- Packet loss and recovery.
- DTX and silence transitions.
- RTP sequence and timestamp wraparound.
- Sustained 20 ms media timing.
- Temporary microphone starvation.
- Temporary network starvation.
- Clock drift.
- Queue saturation.
- Continuous resampler processing.
- Repeated call initialization and termination.

Run a sustained simulated media endurance test.

Fix the existing non-Pulse host audio-test compilation failure where practical without compromising the production path. If it cannot reasonably be resolved, provide an equivalent production-configured test on the device and explicitly document the limitation.

Run all relevant existing IMS, VoLTE, RTP, RTCP, DTMF, audio and call lifecycle regression suites.

Use strict compiler warnings and appropriate sanitizer checks where supported.

Do not suppress failures or weaken tests to obtain a passing result.

## 5. BUILD AND DEPLOY TO THE LIVE DEVICE

The device has an available native build toolkit.

Use the existing repository build and deployment infrastructure, including `build-radiod.sh` and relevant scripts under `./scripts`.

Before deployment:

- Verify device connectivity.
- Record current boot ID and running kernel.
- Record current installed version.
- Record current running binary hashes.
- Capture baseline telephony and audio diagnostics.
- Preserve working binaries and configurations for rollback.
- Verify that no other agent is actively deploying conflicting components.

Build every changed production component on the device.

Use the real production AMR, ALSA and audio-server configuration.

Do not deploy AMR stub binaries.

Deploy all required libraries, daemons, applications, service definitions and configuration changes.

Verify the deployed binary hashes against the newly built artifacts.

Activate the new implementation without rebooting first, using the safest supported service lifecycle procedure.

Do not repeatedly restart radiod or reset the modem without understanding the existing modem lifecycle constraints.

If safe activation genuinely requires a reboot, document why and perform a controlled reboot instead.

Do not modify EFS, modem NV, bootloader, radio firmware or unrelated kernel components as speculative troubleshooting.

## 6. FIRST LIVE QUALIFICATION — BEFORE REBOOT

Verify:

- Modem online.
- SIM recognized.
- Network registered.
- IMS registered.
- VoLTE operational.
- Correct audio routes.
- Correct telephony D-Bus interfaces.
- Both phone applications operational independently.

Perform the following physical tests with the owner.

Pause only when physical interaction or listening is required. Clearly state the exact action the owner must perform, then continue when the owner confirms the result.

### TEST-A — Raw microphone qualification

Record a short owner-authorized microphone sample through the actual telephony capture path.

Compare raw hardware capture, processed PCM and independently decoded AMR speech.

Confirm that the microphone is intelligible and free from robotic distortion.

### TEST-B — Calls application voicemail recording

Use the Calls application to call the owner's own telephone number, `0648444066`.

The owner will speak a clear test message into voicemail and terminate the call.

Verify outgoing RTP, microphone capture, speaker audio and call termination.

### TEST-C — Calls application voicemail retrieval

Use Calls to dial `1233`.

The owner will listen to the voicemail prompts and the recorded test message, then terminate the call.

Acceptance:

- No recurring downlink interruptions.
- No robotic microphone recording.
- Clearly intelligible recorded speech.
- Correct speaker playback.
- Correct call termination.

### TEST-D — Nuxel Phone voicemail recording

Repeat TEST-B using Nuxel Phone independently of Calls.

Ensure Calls does not need to be running.

### TEST-E — Nuxel Phone voicemail retrieval

Repeat TEST-C using Nuxel Phone.

Both applications must produce equivalent functional audio quality through the shared native backend.

### TEST-F — Continuous downlink

Perform at least five minutes of continuous or appropriately controlled remote speech.

Verify that the previously observed periodic interruptions are absent.

Correlate any audible interruption with the media diagnostic timeline.

### TEST-G — Full-duplex speakerphone

Perform a live bidirectional call with a consenting remote participant.

Verify both parties can speak and hear simultaneously without unacceptable distortion, echo, feedback, starvation or interruptions.

### TEST-H — Application controls

Verify:

- Speaker button.
- Mute button.
- Unmute.
- DTMF.
- Incoming call.
- Answer.
- Reject.
- Hangup.
- Repeated call establishment.
- Correct call-state synchronization.
- Independent application operation.

Mute must actually suppress transmitted microphone audio, not merely change the UI state.

The speaker control must correctly represent and control the supported audio route.

## 7. REPAIR UNTIL ALL PHYSICAL TESTS PASS

If any test fails:

1. Capture the relevant diagnostic evidence.
2. Identify the actual failing subsystem.
3. Implement the underlying repair.
4. Build the changed production components.
5. Deploy them to the live device.
6. Repeat the failed test.
7. Run relevant regression tests.

Do not repeatedly adjust buffer sizes, gain values or timing constants without evidence.

Do not conceal failures with silence insertion, excessive latency or disabled functionality.

Do not declare the microphone fixed unless the owner confirms intelligible recorded speech.

Do not declare downlink fixed unless the owner confirms uninterrupted playback and the diagnostics support the result.

Continue until the acceptance criteria pass or a genuine external blocker requires owner intervention.

## 8. REBOOT PERSISTENCE — THREE CONTROLLED REBOOTS

Only begin reboot qualification after the first live qualification passes.

Perform three controlled reboots.

After each reboot:

- Verify the correct installed binary versions and hashes.
- Verify native telephony services initialize automatically.
- Verify modem, SIM, network and IMS readiness.
- Verify the correct audio configuration.
- Verify both phone applications.
- Perform an owner-assisted voicemail or bidirectional call qualification.
- Confirm that no previous microphone or downlink defect has returned.
- Confirm no manual repair or service restart is necessary.

Record each reboot's boot ID, service readiness, telephony readiness and call qualification result.

Do not regress the existing Nuxel boot-time optimizations.

The implementation must survive normal reboot without requiring development commands, temporary environment variables or manual audio initialization.

## 9. FINAL DOCUMENTATION AND RELEASE

Only after all mandatory acceptance tests pass:

- Update the engineering report.
- Update the relevant architecture documentation.
- Update telephony implementation documentation.
- Update troubleshooting documentation.
- Update the changelog.
- Update test evidence and qualification results.
- Document actual supported functionality and genuine remaining limitations.
- Version-bump the repository consistently to `v0.9.46-beta`.

Inspect the current main branch and release history before applying the version bump.

If a newer release already exists, do not downgrade it or overwrite an existing tag. Report the version conflict and obtain the appropriate release version.

Preserve all unrelated valid work.

Review the complete diff.

Commit and push the completed implementation to:

`cs/mobile-stage06-speaker-endgame`

Create or update the corresponding pull request.

Resolve integration conflicts safely and ensure required checks pass.

Merge the completed pull request into main when authorized and qualified.

Trigger the repository's existing GitHub release workflow using the appropriate version tag on the merged main commit.

Do not overwrite existing release tags.

Do not continuously monitor the release workflow after triggering it.

## 10. EXECUTION RULES

This is an action mission, not another research-only or audit-only mission.

You are authorized to perform the necessary repository changes, production builds, safe deployments, controlled reboots, diagnostics, regression testing, documentation updates and qualified release operations.

Use the available time, reasoning and token budget necessary to finish correctly.

Do not stop after implementing source code.

Do not stop after host tests.

Do not stop after the first successful call.

Do not substitute Android userspace, vendor RIL dependencies or unrelated workaround architectures for the native implementation.

Preserve existing working functionality.

Do not fabricate test results, deployment success, physical listening results or reboot qualification.

If device access or owner interaction is required, request that specific intervention and resume the mission when available.

## DEFINITION OF DONE

- Production build successful.
- Complete implementation deployed to the S10+.
- Actual AMR interoperability verified.
- Continuous streaming resampling verified.
- RTP and jitter-buffer correctness verified.
- Clean microphone audio.
- Uninterrupted downlink audio.
- Successful full-duplex speakerphone calls.
- Calls application independently operational.
- Nuxel Phone independently operational.
- Both voicemail recording and retrieval tests passed.
- Speaker, mute and DTMF controls verified.
- Three consecutive reboot qualifications passed.
- Regression tests passed.
- No Android userspace dependencies.
- Documentation completed.
- Correct release version applied.
- Feature branch committed and pushed.
- Qualified PR merged into main.
- Release workflow triggered.

Final mission status must be one of:

**SUCCESS — CRYSTAL CLEAR NATIVE VOLTE QUALIFIED**

or

**BLOCKED — specific unresolved blocker with reproducible evidence**

Begin execution immediately from the current worktree.
