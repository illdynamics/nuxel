# ONYX MISSION 15 — FINAL VIDEO AND MICROPHONE BAMAGEDDON

ACTION ONLY. IMPLEMENT. BUILD. DEPLOY. TEST. FIX. COMMIT. PUSH.

Worktree: ~/x/nuxel-cam-final
Branch: cs/pwn-cam-final
PR: #126
Device: beyond2lte SM-G975F rev26
SSH: nuxel-s10

## 00 — PREREQUISITES

Verify Mission 14 functional acceptance and Mission 13 PASS.

Mission 12 daylight optical qualification is temporarily deferred.

Proceed if Mission 14 is functionally qualified and only explicitly documented Mission 12 optical dependencies remain.

Do not proceed over unresolved functional camera, Gallery or permission defects that would invalidate recording.

It is NIGHTTIME. Do not perform daylight calibration.

Preserve all latest Mission 12–14 and existing Mission 16 improvements.

## 01 — REUSE EXISTING MULTIMEDIA INFRASTRUCTURE

Read the latest ledger, current-state and Mission 15 source.

Inspect existing GTK Camera, Camera Web, shared native ISP, PipeWire, camera portal, microphone portal, GStreamer and media storage infrastructure.

Review the successful independent GNOME Snapshot recording evidence.

Reuse proven native camera and microphone paths.

Do not replace working infrastructure unnecessarily.

Do not repeat Mission 13 or Mission 14 engineering.

## 02 — IMPLEMENT REAL VIDEO RECORDING

Finish native audiovisual recording in both GTK Camera and Camera Web.

Use the existing native multimedia architecture and supported codecs.

Implement or complete:

- Photo/video mode selection.
- Real physical camera video input.
- Real physical microphone input.
- Recording start and stop.
- Recording duration indicator.
- Recording state and privacy indication.
- Supported resolution and frame rate.
- Stable encoding and muxing.
- Correct orientation and aspect ratio.
- Audio/video clock handling.
- Monotonic timestamps.
- Correct recording finalization.
- Atomic publication of completed files.
- Correct media metadata.
- Video thumbnails.
- Error handling and recovery.

Do not use synthetic audio, silent substitute tracks, fake frames or screen recordings as camera evidence.

If a selected codec or encoder is unavailable, choose a supported native alternative and document the decision.

## 03 — PHYSICAL RECORDING ACCEPTANCE

Complete genuine physical video recordings using all five camera roles in both frontends.

Produce:

- Five GTK recordings of at least 15 seconds each.
- Five Camera Web recordings of at least 15 seconds each.
- One 60-second recording per frontend.
- One 300-second sustained recording.

Reuse valid existing Mission 15 evidence if available.

Record a consented scene containing genuine movement and audible sound.

Use an actual correlated visible and audible event to measure audiovisual synchronization.

Verify using ffprobe, FFmpeg and appropriate audio analysis:

- Real video stream.
- Real microphone audio stream.
- Correct duration.
- Valid container.
- Complete independent decoding.
- Non-frozen video.
- Non-silent microphone.
- Monotonic timestamps.
- No unexpected recording truncation.
- Correct orientation.
- Audio/video synchronization.

Target measured A/V offset no greater than 100 ms and drift no greater than 50 ms over 60 seconds.

Do not infer synchronization merely from matching stream durations.

Request one concise physical owner action if genuinely needed for correlated audiovisual evidence.

## 04 — GALLERY VIDEO INTEGRATION

Ensure completed recordings appear automatically in Gallery.

Verify:

- Video discovery.
- Correct thumbnails.
- Correct duration and metadata.
- Actual graphical video playback.
- Audible recorded microphone sound.
- Seeking where supported.
- Persistence after application restart.
- Correct authenticated media access.

Do not regress existing photo viewing or storage integration.

Incomplete recordings must not appear as valid completed media.

## 05 — PERMISSIONS AND RECOVERY

Verify camera and microphone permission enforcement independently.

Test:

- Both permissions granted.
- Camera denied.
- Microphone denied.
- Permission restoration.
- Live revocation during recording.
- Recording cancellation.
- Application termination during recording.
- Encoder or pipeline failure recovery.
- Reopening after recording.
- Camera and microphone release.
- Correct privacy indicator cleanup.

No recording without required permissions.

Preserve valid user media and avoid destructive cleanup.

Verify no leaked camera leases, orphaned encoders or microphone streams.

## 06 — FINAL REGRESSION AND DEPLOYMENT

Build and deploy affected artifacts persistently.

Verify source-to-device hashes and running processes.

Run relevant Mission 13 permission and Mission 14 photo/Gallery regressions.

Measure recording CPU usage, memory, thermals, dropped frames and timestamp stability.

Do not start GPU acceleration or Mission 21 optimization work.

Normal builds, targeted deployment and camera service restarts are authorized within the exclusive camera testing window.

No unnecessary reboot or TWRP flash.

Native Linux only. No Android HAL, Bionic, libhybris or permission bypasses.

After three distinct failed approaches to one blocker, document and escalate it while completing independent remaining work.

## 07 — FINALIZE

Update Mission 15 acceptance documentation, current-state, implementation-plan and run-ledger.

Record all test files, durations, codec details, sync measurements, hashes, artifact parity and remaining limitations.

Provide SCP commands for representative completed recordings.

Keep private media outside Git.

Commit and push verified changes normally.

Keep PR #126 open and unmerged.

Declare MISSION_15_PASS only when applicable mandatory recording, playback, synchronization and permission gates are evidenced.

Record any inherited Mission 12 optical dependency separately.

Report BAM-O-METER, commit SHA, test matrix and reboot/flash count.

STOP AT MISSION 15 BOUNDARY.

REAL VIDEO. REAL AUDIO. REAL SYNC. VIDEOBAM.
