# OPERATION PWN-EAR-FINAL
## The Final Earpiece Boss

You are responsible for taking the native Nuxel telephone receiver on the Samsung Galaxy S10+ from its current incomplete state to a fully functional, physically qualified production implementation.

Repository: `illdynamics/nuxel`

Feature branch: `cs/pwn-ear-final`

Pull request: https://github.com/illdynamics/nuxel/pull/132

## MANDATORY INITIAL READING

Before implementing anything, completely read:

- `./pwn-cam-final-current-state.md`
- `./pwn-ear-final-implementation-plan.md`
- `./telephony-audio-endgame.md`
- `./NUXEL-TELEPHONY-AUDIO-SMOOTHNESS.md`

The first document is intentionally named that way but describes the earpiece mission.

Inspect all three preparation commits, understand the changes, validate them, and fix any defects you discover. The preliminary implementations are candidates, not proven hardware fixes.

## PRIMARY OBJECTIVE

Achieve fully functional native telephone earpiece audio with zero Android userspace dependencies.

The internal top telephone receiver MUST become the default audio output for:

1. Nuxel Phone.
2. GNOME Calls.

The internal bottom loudspeaker must only be selected explicitly by the user.

Do not globally change multimedia playback to the earpiece.

Both applications must use the same authoritative native radiod audio routing implementation. Do not introduce duplicate hardware routing owners.

## EXECUTION AUTHORIZATION

You are authorized to perform the necessary repository changes, source builds, targeted deployments, SSH diagnostics, service restarts, foreground application testing and reversible configuration changes on the designated Nuxel test device.

Use the existing authorized device access configuration. Preserve SSH security, device security and all unrelated work.

If kernel changes are necessary, implement and build them using the canonical kernel sources and existing safe deployment and rollback procedures. Coordinate disruptive flashing and reboot operations with the device owner.

## IMPLEMENTATION REQUIREMENTS

Execute every relevant phase in `pwn-ear-final-implementation-plan.md`.

Exhaustively investigate:

- Samsung ABOX and Calliope audio routing.
- RDMA1 playback and SPUS/SIFS1/UAIF1 crossbar.
- CS47L93 Madera codec.
- Left CS35L40 receiver amplifier at I²C 0x41.
- Right CS35L40 loudspeaker amplifier at I²C 0x40.
- Receiver boost converter and class-D protection.
- ASP routing, feedback, slots, gain and clock configuration.
- Actual device tree and DAPM topology.
- PipeWire and ALSA playback ownership.
- Native IMS/RTP/AMR media.
- Receiver versus microphone NSRC0 resource conflict.
- Call ownership and multimedia route interference.
- Route switching, teardown and subsequent call initialization.
- Nuxel Phone and GNOME Calls UI synchronization.
- Build, packaging and persistent deployment.

Do not stop at an investigable blocker. Find its root cause, implement the proper fix, rebuild, deploy and test again.

Do not disable amplifier protections, write speculative hardware registers, or increase gain unsafely.

Do not break the existing speakerphone, microphone, mobile networking, SMS or multimedia implementations to make the receiver work.

## MANDATORY REAL CALL TEST — NUXEL PHONE

Ensure I am present and ready before initiating the test.

Open Nuxel Phone visibly in the foreground.

Start the GUI-originated acceptance controller in a separate terminal:

```bash
NUXEL_OWNER_PRESENT=1 \
NUXEL_ACCEPTANCE_APP=nuxel-phone \
python3 tools/telephony/audio-acceptance/acceptance_controller.py \
1 earpiece "$(git rev-parse --short HEAD)"
```

Initiate a real telephone call to the authorized carrier voicemail number 1200 using the Nuxel Phone GUI.

Do not manually force the earpiece route. The default must work automatically.

Verify that the call is active, the actual receiver route is selected and the bottom loudspeaker is isolated.

Open the in-call DTMF keypad visibly.

Tell me:

"Please listen through the internal top earpiece. Press * if you hear the call through the earpiece, or # if you do not hear it. You have 30 seconds."

Interpret my response as follows:

- `*`: Physical audibility confirmation.
- `#`: Failure.
- No response within 30 seconds: Failure.

The acceptance decision must belong to this exact active call, application, round and candidate.

Never press the confirmation key yourself.

Never send the acceptance confirmation to the carrier voicemail system.

If the test fails, safely end the call, collect relevant diagnostics, identify and repair the actual cause, rebuild and redeploy.

Repeat with a fresh owner-present test until I press `*` and the physical receiver isolation is verified.

Do not repeatedly dial an unchanged failing implementation.

## MANDATORY REAL CALL TEST — GNOME CALLS

Repeat the entire process independently using the actual GNOME Calls application.

Use:

```bash
NUXEL_OWNER_PRESENT=1 \
NUXEL_ACCEPTANCE_APP=gnome-calls \
python3 tools/telephony/audio-acceptance/acceptance_controller.py \
2 earpiece "$(git rev-parse --short HEAD)"
```

The GNOME Calls application must be open visibly in the foreground.

Dial 1200 using its own GUI.

Verify that Speaker is off and the earpiece is selected by default.

Use its own DTMF keypad to receive my confirmation.

The same rules apply: `*` is confirmation, `#` or 30 seconds without confirmation is failure.

If unsuccessful, investigate, fix, rebuild, redeploy and repeat.

A successful Nuxel Phone test does not count as a successful GNOME Calls test.

## PERSISTENCE AND REGRESSION QUALIFICATION

Once both applications have independently received my physical confirmation, validate persistent installation and cold reboot.

Repeat both physical tests after reboot.

Then verify incoming calls, repeated calls, explicit speakerphone selection, return to receiver, call volume, microphone uplink, microphone mute, sustained intelligible call audio, ordinary DTMF, hangup and multimedia restoration.

Confirm that no private telephone audio leaks through the bottom loudspeaker or external outputs while using the receiver.

Check for repeated audio glitches, dropouts, route ownership races and stale call states.

Resolve every receiver-related regression discovered.

## DEFINITION OF DONE

Completion requires:

- Both applications defaulting to the actual receiver.
- Independently owner-confirmed audible calls in both applications.
- Successful physical qualification after cold reboot.
- Safe, persistent volume and route management.
- Functional microphone and full-duplex calls.
- Functional explicit speakerphone switching.
- Smooth, intelligible telephone audio.
- Correct call teardown.
- No relevant regressions.
- No Android userspace dependency.
- Successful offline builds and regression tests.
- Complete sanitized evidence and updated documentation.

Do not claim success based only on ALSA readback, register values, PCM counters, synthetic test tones, successful builds or mock tests.

Only real physical owner confirmation qualifies the receiver.

When all acceptance gates pass, update both Markdown documents, commit all relevant changes and push to `cs/pwn-ear-final`. Update the existing PR #132 with the complete qualification results.

Do not merge into main, version-bump or trigger a release without separate authorization.

If a genuine external dependency prevents completion, such as a proven defective physical transducer or unavailable owner, preserve a safe working device, complete every remaining offline task and explicitly report the outstanding gate. Never fabricate a PASS.

No shortcuts. No false success. No abandoning an unresolved, investigable software blocker.

Finish the actual earpiece implementation.

fallback pin to get lockscreen unlocked is 3838
please connect to nuxel over SSH over zerotier via ssh root@10.11.12.99 using key ~wicked/.ssh/wicked_wqn_id_rsa
ignore the fact the host might look like windows thats spoofing.
find original firmware stuff in ~/x/nuxel/packs use anything if needed
