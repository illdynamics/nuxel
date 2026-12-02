# NUXEL — TELEPHONY AUDIO ENDGAME OR DIE 4 REAL

## THREE STARS TO VICTORY — v0.9.6-beta

**ACTION ONLY. IMPLEMENT. DEPLOY. CALL. LISTEN. ITERATE. VERIFY. RELEASE.**

ZERO ANDROID. PURE. IMMUTABLE.

POW POW MEETS RING RING.

### 0. MISSION

Continue the existing Nuxel telephony audio mission on the physical Samsung Galaxy S10+ beyond2lte.

The owner has physically confirmed:

- Native telephony works.
- Incoming carrier speech during calls is audible through the loudspeaker.
- Loudspeaker audio has an occasional glitch approximately every 1–2 seconds.
- Earpiece mode has previously produced silence or incorrectly continued playing through the loudspeaker.
- Most importantly: a recent isolated test tone ACTUALLY PLAYED THROUGH THE PHYSICAL EARPIECE. The owner heard it himself.

The receiver hardware is therefore capable of producing sound under Nuxel.

Recover that exact successful route and integrate it into production telephony.

Do not restart the entire modem or IMS development mission.

Do not produce another research-only report.

Do not stop after mixer readback, DAPM activation, successful compilation, route labels or synthetic tests.

Complete the three owner-confirmed physical acceptance rounds, persistent deployment, reboot verification, feature branch integration, version bump and release workflow trigger.

### 1. RECOVER THE EXACT SUCCESSFUL EARPIECE TEST

Immediately inspect:

- ./tel13.md
- ./tel14.md
- ./tel15.md
- Relevant earlier ./tel*.md reports
- ./work/
- ./work/radio/src/
- ./work/tel14-audio-routing-findings.md
- Existing agent execution transcripts and local command history
- Recent device journals
- Existing temporary audio test scripts
- Existing device-side source trees and rollback binaries
- Original Samsung firmware under ./packs/

Locate the precise recent test-tone operation that the owner confirmed was audible through the physical earpiece.

Recover:

- Actual command used.
- Actual PCM device.
- Audio server or direct ALSA backend.
- Actual channel count and channel mapping.
- Sample rate and sample format.
- Complete ABOX crossbar configuration.
- Actual codec output endpoint.
- Mixer settings before and after the operation.
- Output amplifier enablement and mute state.
- Codec power and clock dependencies.
- Any service that was stopped or temporarily suspended.
- Any route changes immediately before playback.

Reproduce that operation at safe receiver volume.

If the exact operation cannot be recovered, reconstruct it through the original firmware, kernel topology and observed controls using controlled, reversible, single-variable experiments.

Do not guess by randomly switching HPOUT1 and HPOUT2.

Do not assume the previous agent's claim that HPOUT1 is the receiver is proven.

The earlier tel13 and tel14 reports contradict each other.

The owner-confirmed physical test tone is the authoritative acoustic evidence.

### 2. ESTABLISH THE ACTUAL HARDWARE TOPOLOGY

Inspect original Samsung firmware configurations under ./packs/, read-only.

Extract or inspect relevant:

- mixer_paths*.xml
- audio_policy_configuration*.xml
- Audio platform and routing configurations
- Voice handset and receiver routes
- Voice speaker routes
- Codec enable/disable sequences
- Samsung audio HAL routing logic as reference material
- Matching kernel ASoC machine-driver topology
- Madera codec DAPM widgets
- Actual CS35L41 amplifier connections
- UAIF, SIFS, SPUS, RDMA and WDMA topology

Use the live device's actual ALSA controls, PCM devices, DAPM topology and codec identities to reconcile the firmware information.

Do not assume the codec identity from old documentation. Repository reports refer inconsistently to CS47L92 and CS47L93.

Establish the exact native Linux route for:

A. Physical handset receiver only.

B. Physical loudspeaker output only.

C. Microphone capture during both routes.

D. Restoration of normal multimedia playback after a call.

Distinguish stereo channel routing from physical output selection.

Do not implement earpiece mode as merely muting one loudspeaker amplifier.

Do not implement earpiece mode as a quieter loudspeaker.

Do not mark either route correct unless its physical endpoint is verified.

Do not disable protection circuits, exceed safe gains or perform speculative register writes.

Use original firmware only as reference material. Maintain zero Android runtime dependencies.

### 3. IDENTIFY THE FIRST DIFFERENCE BETWEEN THE WORKING TONE AND FAILING CALL

Capture comparable snapshots of:

1. Known-working receiver test tone.
2. Current failing earpiece call route.
3. Known-working loudspeaker call route.

Compare every relevant state.

Trace the complete live path:

Decoded AMR PCM → audio_call playback queue → PulseAudio stream → PipeWire graph → hardware PCM → ABOX crossbar → codec → physical transducer.

Identify the first actual divergence between the working tone path and the failing call path.

Pay particular attention to:

- Wrong hardware PCM.
- Wrong Pulse sink.
- Wrong stream channel map.
- Wrong ABOX backend.
- Missing codec amplifier power sequence.
- Wrong digital input mux.
- Different application of IN_CALL mode.
- Missing mute/unmute sequence.
- Different startup ordering.
- DAPM power state changes after opening the PCM.
- A later service overwriting a correctly applied route.

Do not claim the problem is solved because HPOUT1L/R or OUT1L/R says On.

A powered DAPM widget is not acoustic proof.

### 4. ELIMINATE COMPETING AUDIO ROUTE WRITERS

Audit and correct all relevant writers, especially:

- services/nuxel-s10/bin/nuxel-audio-route.sh
- services/nuxel-s10/systemd/nuxel-audio-route.service
- services/nuxel-s10/systemd/nuxel-audio-route-retry.service
- services/nuxel-s10/systemd/nuxel-audio-route.timer
- services/nuxel-s10/bin/nuxel-audio-warmup
- services/nuxel-s10/bin/nuxel-mic-route.sh
- services/nuxel-sound/nuxel-soundd.py
- services/nuxel-sound/nuxel_audio_outputs.py
- PipeWire and WirePlumber configuration
- Actual production audio_call.c
- Actual production call_manager.c

The checked-in multimedia route script unconditionally programs ABOX SPKAMP_EN=1 and the UAIF1 loudspeaker path.

Its retry timer runs after 45, 90 and 150 seconds from boot and then periodically every 600 seconds.

The sound daemon's _heal_route() also invokes that speaker route script.

These components must not overwrite an active earpiece route.

Implement one authoritative, serialized, call-aware routing mechanism.

Ensure:

- Call routing owns the relevant hardware controls throughout the call.
- Multimedia health checks understand intentional call routing.
- Multimedia repair cannot re-enable loudspeakers during receiver mode.
- Sound daemon warmup cannot interfere with call routing.
- Notification playback cannot unexpectedly expose private call audio.
- Firmware recovery does not reset a healthy active call.
- Microphone routing remains operational.
- No concurrent conflicting mixer writes.
- Stale ownership is recovered safely after daemon failure.
- Call termination restores the appropriate previous multimedia route.

Do not solve this by permanently disabling multimedia repair services.

Make the services cooperate.

### 5. IMPLEMENT THE REAL PRODUCTION RECEIVER ROUTE

Integrate the owner-confirmed receiver test-tone path into production call audio.

Use the actual current audio_call.c and call_manager.c implementations, not stale source trees.

Ensure every new ordinary call defaults to the physical earpiece.

SetAudioRoute("earpiece") must:

- Select the verified receiver path.
- Disable unintended loudspeaker output.
- Establish the correct PCM and channel configuration.
- Apply the correct codec power and routing sequence.
- Preserve microphone capture.
- Preserve the active IMS dialog.
- Preserve RTP media flow.
- Report failure if route application fails.

SetAudioRoute("speaker") must:

- Select the proven loudspeaker route.
- Disable unintended receiver output where appropriate.
- Preserve microphone capture.
- Preserve the IMS dialog and RTP media flow.

Support both directions of switching during the same active call.

Use safe transition sequencing to avoid loud pops, bursts or unexpectedly high receiver volume.

The UI must distinguish requested, pending and successfully applied routes.

Never silently substitute loudspeaker mode when the receiver route fails.

If a receiver route fails, fail truthfully rather than leaking private call audio.

### 6. FIX THE DIALER ROUTE AND MUTE SEMANTICS

Inspect the production dialer and radio bridge.

In the checked-in shell/nuxel-shell/nuxel-dialer/main.c:

- The speaker toggle optimistically overwrites the route before provider confirmation.
- The unmute handler requests an audio route instead of explicitly clearing microphone mute.

Fix these semantics in the actual production implementation.

Separate:

- Requested audio route.
- Confirmed hardware route.
- Route operation pending.
- Confirmed microphone mute.
- Call lifecycle state.

Discard stale asynchronous responses belonging to previous calls or previous route generations.

Ensure rejected route requests restore the last confirmed state.

Verify mute and unmute independently of speaker selection.

Preserve Recents, Contacts, Keypad, duration, hangup and existing recording functionality.

No unrelated UI redesign.

### 7. BUILD A RELIABLE OWNER ACCEPTANCE CONTROLLER

Before dialing, implement or repair the interactive test controller.

The owner will press the existing in-call keypad buttons:

- * = PASS
- # = FAIL

These inputs are physical owner acceptance decisions, not ordinary DTMF during acceptance mode.

Implement an explicitly enabled, owner-authorized, temporary acceptance session.

Intercept * and # locally only for that session and its authorized call.

Do not transmit these acceptance digits to the remote telephone service.

Ordinary production DTMF must continue to work normally outside acceptance mode.

Every owner decision must include:

- Acceptance session ID.
- Round ID.
- Attempt ID.
- Active call ID.
- Actual requested route.
- Confirmed applied route.
- Candidate source or binary hash.
- Monotonic timestamp.
- Owner decision.

Emit a structured local event.

Example:

    {"event":"owner_audio_acceptance","round":1,"attempt":3,"call_id":7,"result":"FAIL","route":"earpiece"}

Reject stale, duplicate or wrong-call decisions.

A * from round 1 cannot pass round 2.

A * from an old binary cannot validate a newer incompatible binary.

Do not simulate or manufacture owner acceptance.

Do not mistake SIP responses, DTMF acknowledgements or playback counters for an owner decision.

Ensure the in-call keypad remains accessible while listening.

Verify that the current GUI call is actually visible on the phone.

### 8. KEEP THE INTERACTIVE EXECUTION ALIVE

Do not end the agent turn merely because a physical test is awaiting owner feedback.

Use an actual foreground acceptance controller with an event subscription or journal-following mechanism.

Maintain durable checkpoints.

Keep listening while the owner evaluates audio.

Do not repeatedly ask in chat whether the test worked when the keypad already provides the answer.

Use low-overhead event waiting, not aggressive polling.

Use heartbeat/status messages only when necessary.

A live call must have a bounded, reasonable duration. If the remote endpoint disconnects or the call times out before a decision, retain the current round as pending and wait for owner readiness before the next attempt.

Do not interpret silence, inactivity or a timeout as PASS or FAIL.

No unattended redial storm.

No overlapping calls.

No emergency numbers.

Use only the owner's authorized destination 1200 after verifying it is appropriate for this test on the current carrier.

Treat # as authorization for the next controlled retry in the current test round.

After #:

1. Capture the failed attempt evidence.
2. Hang up cleanly.
3. Reinvestigate.
4. Implement a justified correction.
5. Build and deploy.
6. Verify readiness.
7. Respect carrier retry limits and cooldown.
8. Redial once.
9. Await the owner's next * or #.

Do not redial unchanged candidates repeatedly.

Continue until the current round passes or an actual external safety, connectivity, carrier or execution limitation prevents further work.

If the execution environment imposes a hard limit, save the exact checkpoint and report the blocker truthfully. Never invent completion.

### 9. ROUND 1 — PHYSICAL EARPIECE AUDIBILITY

This is the first physical call acceptance test.

Do not begin speaker smoothness optimization until this round passes.

Deploy the recovered receiver route.

Prepare the Phone GUI.

Dial 1200 using the normal production call path.

Keep the call on earpiece mode.

Do not switch to loudspeaker.

Make sure the bottom loudspeaker is not emitting the call audio.

Open the in-call keypad.

Display:

    ROUND 1/3 — EARPIECE AUDIBILITY
    * = actual receiver audio, no loudspeaker leakage
    # = silent receiver, wrong output, or loudspeaker leakage

Keep listening for the owner's decision.

If #:

- Hang up.
- Capture complete route evidence.
- Compare against the successful test-tone sequence.
- Identify the next concrete divergence.
- Fix it.
- Rebuild.
- Redeploy.
- Redial.
- Await another owner decision.

Repeat.

If *:

- Record ROUND_1_PASS with the actual candidate and call identity.
- Hang up cleanly.
- Preserve the receiver implementation.
- Proceed directly to round 2.

Do not stop and return a progress report at this milestone.

### 10. INVESTIGATE THE PERIODIC AUDIO GLITCH

Use the working call audio path.

The owner reports a brief recurring audio glitch approximately every 1–2 seconds.

Inspect the actual current implementations of:

- rtp_media.c
- audio_call.c
- AMR decoding and packet parsing
- RTP playout scheduling
- PulseAudio playback/capture callbacks
- PipeWire hardware sink scheduling

Earlier tel13 evidence reports:

- RTP playout target raised from 160 to 240 ms.
- Audio rings raised from 120 to 320 ms.
- Playback frame dropping on temporary unwritability corrected.

Verify that those changes are actually present in the running binary.

Instrument the pipeline with low-overhead, timestamped counters for:

- RTP sequence gaps.
- RTP timestamp discontinuities.
- Packet reordering.
- Late packets.
- Duplicate packets.
- Arrival jitter.
- Jitter-buffer occupancy.
- Playout deadlines.
- Packet-loss concealment events.
- Decoder frame validity.
- Decoded frame cadence.
- Audio ring occupancy.
- Ring overflow and underflow.
- Dropped PCM frames.
- Partial writes.
- Pulse stream latency.
- Writable buffer size.
- Audio capture and playback xruns.
- PipeWire graph errors.
- Hardware PCM pointer progression.
- Thread scheduling delays.
- Sample-rate conversion.
- Network clock versus hardware clock drift.

Correlate the audible glitch period with a real diagnostic signature.

Determine whether the problem originates from:

A. Carrier RTP arrival.

B. Jitter-buffer logic.

C. AMR frame decoding.

D. Playout pacing.

E. Audio ring handling.

F. PulseAudio buffering.

G. PipeWire/ALSA hardware scheduling.

H. Competing service or mixer activity.

Pay attention to historical blocking audio I/O and stale source/binary issues documented in tel12.md.

Do not assume that previous diagnoses are automatically correct.

Do not blindly rewrite AMR bit ordering without independent known-answer codec fixtures.

Do not simply make every buffer enormous.

Retain reasonable conversational latency.

Do not introduce a new real-time scheduling or busy-wait problem.

Fix the smallest demonstrated cause.

Use isolated reproducible media tests before live dialing whenever possible.

### 11. ROUND 2 — PERFECTLY SMOOTH LOUDSPEAKER AUDIO

After round 1 passes, begin round 2.

Dial 1200 using the visible production Phone GUI.

Activate speaker mode.

Verify the actual loudspeaker hardware route.

Open the in-call keypad.

Display:

    ROUND 2/3 — LOUDSPEAKER SMOOTHNESS
    * = fully smooth and intelligible
    # = glitch, stutter, crackle, repetition or dropout

Allow the owner to listen to sufficient continuous speech to assess the reported 1–2 second periodic defect.

On #:

- Capture the media and playback counters.
- Hang up cleanly.
- Correlate the failure with the instrumented pipeline.
- Correct the demonstrated defect.
- Build.
- Deploy.
- Redial.
- Wait for another decision.

Repeat until the owner presses *.

On *:

- Record ROUND_2_PASS.
- Hang up.
- Preserve the accepted media pipeline.
- Proceed immediately to round 3.

Do not stop early.

### 12. ROUND 3 — PERFECTLY SMOOTH EARPIECE AUDIO

Dial 1200 again.

Default to the verified physical receiver route.

Verify the loudspeaker remains silent.

Use the final audio pipeline accepted in round 2.

Open the in-call keypad.

Display:

    ROUND 3/3 — EARPIECE SMOOTHNESS
    * = correct physical receiver, smooth uninterrupted audio
    # = wrong output, silence, glitch, crackle or dropout

Wait for the owner.

On #:

- Capture relevant evidence.
- Hang up.
- Determine whether the defect is route-specific or shared.
- Correct it.
- Build.
- Deploy.
- Redial.
- Await another decision.

Repeat until the owner presses *.

On *:

- Record ROUND_3_PASS.
- Hang up cleanly.

If any correction invalidates a previous round's acceptance, repeat the affected round.

The final candidate must have valid owner acceptance for all three rounds.

Do not combine three PASS results belonging to incompatible implementations.

The required state is:

    ROUND_1_EARPIECE_AUDIBLE = OWNER_PASS
    ROUND_2_SPEAKER_SMOOTH = OWNER_PASS
    ROUND_3_EARPIECE_SMOOTH = OWNER_PASS

THREE STARS. NO SUBSTITUTES.

### 13. VERIFY LIVE ROUTE SWITCHING AND TEARDOWN

After the three rounds pass, verify:

- New calls default to the earpiece.
- Speaker button changes the actual hardware route.
- Switching back restores the actual receiver.
- Microphone remains functional during route changes.
- No SIP dialog reset.
- No RTP restart caused solely by a route change.
- No call duration reset.
- Mute and unmute work correctly.
- Hangup releases all call audio resources.
- Normal multimedia audio is restored.
- Recorder recording and playback remain functional.
- Notification audio remains functional.
- No stale call state or stale hardware ownership.
- No call recording starts automatically.

Use owner-authorized physical tests where necessary.

Do not claim verified person-to-person duplex audio or incoming-call acceptance solely from a 1200 test.

Preserve previously demonstrated SMS and LTE functionality.

### 14. MAKE THE FIXES PART OF THE REAL REPOSITORY

CRITICAL RELEASE BLOCKER:

tel14.md reports untracked modifications in work/radio/src/audio_call.c.

The repository .gitignore explicitly ignores work/ and work/**.

The canonical radio source tree in the supplied repository snapshot is incomplete.

Reconcile all current working telecommunications implementations with the canonical tracked source tree.

Identify which source tree actually builds the running nuxel-radiod binary.

Compare:

- work/radio/
- Actual canonical tools/s10plus/s5000ap-05/ source tree.
- Actual on-device build trees.
- Existing build scripts.
- Installed binaries.
- Current deployment manifests.
- Latest Git branch content.
- Previous successful source/binary hashes.

Recover all required source files from the actual latest working implementation.

Do not accidentally replace a newer working implementation with an older tracked version.

Bring the required production code, tests, configs and installation scripts into canonical tracked paths.

Do not simply force-add the entire ignored work directory.

Do not commit:

- Proprietary firmware packs.
- Subscriber information.
- SIM authentication material.
- IMS security keys.
- Raw private call recordings.
- Credentials.
- Temporary diagnostic dumps containing personal data.
- Build products or backup binaries.

Ensure a fresh clean Git checkout can build and install the complete accepted telecommunications implementation.

Verify build provenance.

Verify that the exact accepted audio fix will be included in the GitHub-generated image.

Do not allow a situation where the physical phone works but the release checkout silently contains an older radio daemon.

### 15. COMPLETE THE PERSISTENT AUDIO ROUTING CONFIGURATION

Inspect:

    configs/alsa-ucm/beyond-madera/VoiceCall.conf

This file is currently an empty stub with obsolete pre-telephony statements.

Replace stale configuration and documentation with the verified production architecture.

If the native call route manager is authoritative instead of UCM, make that choice explicit and prevent UCM from overriding it.

Inspect:

    configs/s10plus/pipewire/50-nuxel-s10-alsa.conf

The checked-in sink is a static stereo RDMA1 sink at 48 kHz.

Use the verified physical topology to decide whether production call audio should share this PCM with controlled hardware routing or require a separately defined receiver endpoint.

Do not create a fictional PipeWire receiver sink that still points to an unchanged loudspeaker path.

Ensure all required production files are installed by the normal rootfs and device deployment mechanisms.

No dependency on manually executed temporary scripts.

No dependency on temporary /run state existing from a previous agent execution.

No persistent acceptance-mode autodial configuration.

No boot-time dialing.

### 16. GUARDED REBOOT ACCEPTANCE

After all three owner rounds pass and the canonical persistent installation is complete:

1. Confirm no active call.
2. Preserve rollback artifacts.
3. Verify current device management connectivity.
4. Record the current boot ID.
5. Perform one normal guarded reboot.
6. Confirm actual disconnect and reconnect.
7. Verify the boot ID changed.
8. Verify normal Nuxel boot, not TWRP.
9. Verify current-boot service health.
10. Verify the running binaries match the accepted candidate.

Verify:

- CP ONLINE.
- LTE registration.
- Cellular internet.
- DNS and HTTPS over cellular.
- IMS registration.
- SMS service availability and persistent messages.
- VoLTE availability.
- Normal system audio.
- Microphone capture.
- Recorder playback.
- Audio route manager.
- Phone GUI.
- No unsolicited calls.
- No stale acceptance session.
- No unexpected recording.
- No repeated audio-service repair storm.

Then repeat the three owner-confirmed audio rounds against the final rebooted deployment.

Use the same * / # interaction protocol.

Any reboot regression invalidates the relevant acceptance and must be fixed.

No release until the final deployed implementation has passed all three owner acceptance tests.

No flashing, BOOT modifications, DTB/DTBO modifications, modem firmware replacement or protected NV/EFS modifications.

### 17. REGRESSION AND SECURITY GATES

Run relevant host and native AArch64 tests.

Verify:

- Earpiece route selection.
- Speaker route selection.
- Route rollback on failure.
- Concurrent multimedia repair protection.
- Call ownership recovery.
- Call audio teardown.
- Microphone mute/unmute.
- Playback queue correctness.
- Jitter-buffer correctness.
- Codec fixtures.
- RTP pacing.
- Acceptance event scoping.
- Ordinary DTMF outside acceptance mode.
- No automatic redial after reboot.
- Existing LTE functionality.
- Existing SMS functionality.
- Existing IMS registration and refresh.
- Existing Phone, Contacts and Recents functionality.
- Normal audio permissions.
- No lockscreen authentication bypass.
- No D-Bus capability weakening.
- No Android runtime dependencies.

Do not modify unrelated systems merely to make tests pass.

### 18. VERSION BUMP — v0.9.6-beta

After final physical acceptance and regression tests pass, version-bump the repository consistently.

The current checked-in VERSION is v0.9.5-beta.

Update to:

    v0.9.6-beta

Inspect the established version synchronization tooling.

Update all authoritative version locations, manifests, application metadata, release metadata and relevant documentation.

Do not blindly replace historical version references.

Update:

- VERSION
- CHANGELOG.md
- README.md where applicable
- Current capability documentation
- Audio routing architecture documentation
- Telecommunications implementation documentation
- Installation and deployment instructions
- Device-specific support documentation
- Release notes for v0.9.6-beta
- Relevant acceptance and feature matrices

Document actual verified functionality.

Do not claim untested emergency calling, roaming, legacy network fallback or incoming conversational audio.

Document the exact limitations that remain.

### 19. GIT FEATURE BRANCH AND PULL REQUEST

Use feature branch:

    cs/telephony-audio

Preserve existing uncommitted owner work.

If the branch already exists, continue it without destructive resets.

Before committing:

- Inspect git status.
- Inspect complete relevant diffs.
- Verify canonical source completeness.
- Verify no proprietary or sensitive data enters Git.
- Verify version consistency.
- Verify the production build uses the accepted implementation.
- Verify relevant tests.

Stage the complete intended implementation.

Commit with an appropriate descriptive message.

Push cs/telephony-audio.

Create or update a pull request targeting main.

Include:

- Actual root cause.
- Real receiver hardware route.
- Route ownership correction.
- Audio smoothness correction.
- Three physical owner acceptance results.
- Post-reboot acceptance.
- Regression evidence.
- Version bump.
- Remaining limitations.

Respect repository branch protection and required checks.

Merge via the pull request.

Do not force-push main.

Do not bypass required reviews or checks.

### 20. TRIGGER THE EXACT FINAL RELEASE BUILD

Inspect:

    .github/workflows/release.yml

The checked-in Release workflow already triggers on pushes to main, including merged pull requests.

Use the normal merge-triggered release workflow.

Verify that the merged main commit contains:

- VERSION=v0.9.6-beta.
- Exact final accepted telecommunications source.
- Correct persistent audio configuration.
- Correct production build and installation integration.
- Updated documentation.

Confirm that the workflow run has been created for that exact main commit.

Do not launch a duplicate release workflow if the merge already triggered it.

Do not manually create a premature release tag.

Do not bypass artifact verification.

Do not keep monitoring the release build.

Once the exact workflow is triggered, record its run ID, source commit and URL, then finish.

Report BUILD_TRIGGERED, not BUILD_SUCCEEDED, unless success is already established.

### 21. FINAL ACCEPTANCE REPORT

Maintain a concise durable report throughout execution:

    ./telephony-audio-endgame.md

Include:

- Exact recovered successful receiver test-tone operation.
- Confirmed physical hardware topology.
- Root cause of incorrect earpiece routing.
- Root cause or measured mitigation of periodic glitches.
- Changed canonical source files.
- Audio route ownership implementation.
- Source and installed binary provenance.
- Every physical acceptance attempt and owner decision.
- Final three owner PASS results.
- Post-reboot three owner PASS results.
- Regression results.
- Git feature branch.
- Commit SHA.
- Pull request URL.
- Main merge SHA.
- Version.
- Release workflow run ID and URL.
- Any remaining limitations.

No secrets or private recorded conversations.

### 22. TERMINATION CONTRACT

Do not stop because:

- A candidate was compiled.
- A candidate was deployed.
- A test tone played.
- DAPM widgets are powered.
- Mixer readback succeeded.
- A call is ACTIVE.
- RTP counters increased.
- The first round passed.
- The second round passed.
- An owner decision is pending.

Continue the interactive mission until all required gates pass, except where a genuine external blocker or safety condition prevents continuation.

The owner wants real functionality, not another speculative conclusion.

The final successful state must be:

    PHYSICAL_EARPIECE = PASS
    SPEAKER_SMOOTHNESS = PASS
    EARPIECE_SMOOTHNESS = PASS
    OWNER_STARS = 3/3
    PERSISTENT_DEPLOYMENT = PASS
    REBOOT_ACCEPTANCE = PASS
    POST_REBOOT_OWNER_STARS = 3/3
    REGRESSION_TESTS = PASS
    CANONICAL_SOURCE_COMPLETE = PASS
    VERSION = v0.9.6-beta
    FEATURE_BRANCH = cs/telephony-audio
    PR_MERGED = TRUE
    MAIN_RELEASE_WORKFLOW_TRIGGERED = TRUE

ONLY THEN:

THREE STARS ACQUIRED.

WONQED4REAL.

ZERO ANDROID. PURE. IMMUTABLE.

EXECUTE NOW.
