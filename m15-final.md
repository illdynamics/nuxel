# FLASHBANG MISSION 15 — THE FINAL VIDEOBAM FINISHER

**ACTION ONLY. REMAINING WORK ONLY. IMPLEMENT. FIX. TEST. COMMIT. PUSH.**

Worktree: `~/x/nuxel-cam-final`
Branch: `cs/pwn-cam-final`
PR: #126
Device: beyond2lte SM-G975F rev26
SSH: `nuxel-s10`

## 00 — UPDATED OWNER CONDITIONS

The owner has physically turned the handset around.

- All three rear cameras should now face the owner and his surroundings.
- The owner will be moving naturally in front of the cameras.
- Music is playing in the room, providing genuine physical microphone input.
- Existing front-camera recordings already provide audiovisual evidence.
- Do not require the owner to continuously interact with the handset.

**ABSOLUTE MACBOOK FLASHBANG GRENADE BAN:**

- Do NOT generate audible test tones, beeps, alarms or synthetic audio on the MacBook.
- Do NOT change MacBook volume.
- Do NOT generate screen flashes, fullscreen patterns or audiovisual synchronization stimuli.
- Do NOT interrupt the owner's music.
- Do NOT use the MacBook as an audiovisual stimulus generator.
- Do NOT spend additional time developing stimulus-generation scripts.

Precise physical A/V synchronization qualification is explicitly deferred to Mission 17.

## 01 — RECOVER EXISTING VIDEOBAMS

Read the latest Mission 15 acceptance documentation, current-state, implementation-plan and run-ledger.

Reconcile the latest Git state, deployed artifacts and existing physical recordings.

Previous work established:

- Native GTK video and microphone recording.
- Native Camera Web video and microphone recording.
- Five-camera recording matrix in both frontends.
- Genuine H264 video and AAC microphone audio.
- Valid MP4 containers.
- Successful independent decoding.
- Non-frozen video.
- Monotonic packet timestamps.
- Successful extended Camera Web recordings.

Preserve all valid existing evidence.

Do not restart Mission 15 from scratch.

Do not repeat already verified tests without a specific regression-related reason.

Coordinate with Onyx working on Mission 16 in his separate worktree. Flashbang retains exclusive handset camera ownership until this mission ends.

## 02 — REAR CAMERA MOVING-SCENE VIDEOBAMS

Capture fresh representative recordings from:

- Rear main — S5K2L4.
- Rear ultrawide — S5K3P9.
- Rear telephoto — S5K3M3.

Target approximately 15–20 seconds per camera using an actual supported graphical camera frontend.

The owner should now be visible moving naturally within the rear-camera scene.

Use genuine room microphone input, including the music already playing.

Verify:

- Real changing physical image content.
- Actual camera-role identity.
- Non-frozen video.
- Genuine non-silent microphone audio.
- Valid independently decodable MP4.
- Correct recording duration.
- Monotonic timestamps.
- Successful media publication.

Inspect representative decoded frames and quantify meaningful frame-content changes.

Do not mistake sensor noise alone for physical movement.

Do not perform facial identification.

If the owner is temporarily outside the field of view, make one bounded retry. Do not enter an endless physical testing loop.

Do not repeat the existing front-camera matrix unnecessarily.

## 03 — DESTROY THE GTK LONG-RECORDING BLOCKER

This is the highest-priority remaining functional defect.

Investigate the previously observed GTK crash or failure when stopping and saving longer recordings.

Trace the actual failure across:

- GStreamer EOS handling.
- Encoder and muxer finalization.
- GTK recording lifecycle.
- D-Bus message size and timeout limitations.
- Media transfer and publication.
- Temporary-file ownership.
- Resource cleanup.
- Memory usage.

Do not assume D-Bus is responsible without evidence.

If large recordings are being transferred through an unsuitable IPC mechanism, implement a bounded, authenticated, secure file-based or streaming publication mechanism compatible with the existing architecture.

Avoid unnecessary full-file copies and unbounded memory allocations.

Preserve atomic publication and application identity enforcement.

Verify the correction using one representative GTK recording of at least 60 seconds, followed by successful stop, save, independent decode and Gallery discovery.

This targeted regression test is required because the defect is duration-related.

The exhaustive endurance matrix remains deferred.

## 04 — FINISH GALLERY VIDEO INTEGRATION

Ensure recordings from both native camera frontends appear automatically in Nuxel Gallery.

Verify:

- Video thumbnails.
- Correct duration and media metadata.
- Actual graphical video playback.
- Audible recorded microphone audio.
- Seeking.
- Pause and resume.
- Playback completion.
- Reopening Gallery.
- Persistent media availability.
- Authenticated media access.

Do not weaken security to make media playback work.

Coordinate shared media-store interfaces with Mission 16. Do not overwrite Onyx's independent media integration work.

## 05 — FINISH RECORDING PRIVACY AND RECOVERY

Verify functional behavior using short targeted recordings:

- Camera and microphone permissions granted.
- Camera permission denied.
- Microphone permission denied.
- Permission restoration.
- Live permission revocation during recording.
- Recording cancellation.
- Application termination during recording.
- Recording failure recovery.
- Subsequent successful recording.

Ensure:

- Correct privacy indicator state.
- No unauthorized recording.
- No orphaned encoders.
- No leaked microphone streams.
- No leaked camera leases.
- No corrupted published recordings.
- No deletion of existing valid user media.
- Correct camera release and reacquisition.

Fix all discovered functional defects.

Do not defer privacy, security or resource-management defects.

## 06 — OWNER-AUTHORIZED QUALIFICATION DEFERRAL

The owner explicitly authorizes deferring the following until Mission 17:

- Precise physical A/V offset measurement.
- A/V drift qualification over 60 seconds.
- Full repeated ten-combination recording matrix.
- Exhaustive extended recording acceptance.
- 300-second sustained recording qualification.
- Final comprehensive performance qualification.
- Final optical quality acceptance inherited from Mission 12.

Record these gates as `DEFERRED_OWNER_AUTHORIZED`.

Do not infer precise synchronization from matching stream durations.

Do not claim deferred tests passed.

Final qualification will occur against the completed GPU-accelerated, maximum-capability and optically calibrated camera stack.

## 07 — FINAL REGRESSION AND PERSISTENT IMPLEMENTATION

Build and deploy affected artifacts.

Verify source-to-device hashes and running processes.

Run relevant targeted offline and physical regression tests.

Preserve:

- All five physical cameras.
- Existing Mission 12 optical improvements.
- Mission 13 portal and permission infrastructure.
- Mission 14 photography and Gallery functionality.
- Existing Mission 16 compatibility.
- Networking, GNSS, telephony and audio services.

Native Linux only.

No Android HAL, Bionic, libhybris, fabricated evidence or permission bypasses.

No unnecessary reboot or TWRP flash.

Boot-critical changes require exact artifact qualification, verified rollback and explicit owner approval.

After three distinct evidence-backed failed approaches to a blocker, document and escalate it while completing independent remaining work.

## 08 — FINALIZE AND RELEASE HANDSET

Update:

- Mission 15 acceptance documentation.
- Current-state.
- Implementation-plan.
- Run-ledger.
- Deferred qualification register.

Commit and push verified changes to `cs/pwn-cam-final`.

Keep PR #126 open and unmerged.

Provide SCP commands for the three new rear-camera recordings and representative successful GTK long recording.

Report:

- Functional implementation percentage.
- New physical evidence.
- Fixed blockers.
- Remaining functional blockers.
- Deferred qualification gates.
- Test results.
- Commit SHA.
- Deployed artifact hashes.
- Reboot and flash counts.
- BAM-O-METER.

Close test applications normally, release all camera and microphone leases, restore a healthy idle camera state and release exclusive handset ownership for Onyx.

If all functional blockers are resolved, declare:

`MISSION_15_IMPLEMENTATION_COMPLETE_PENDING_FINAL_QUALIFICATION`

Do not declare unconditional MISSION_15_PASS while mandatory qualification remains deferred.

STOP AT MISSION 15 BOUNDARY.

**REAL VIDEO. REAL AUDIO. REAL MOVEMENT.**

**ZERO MACBOOK GRENADES.**

**MAXIMUM VIDEOBAM.**
