# Mission 21 R8 live checkpoint — 2026-12-27 10:25 CET

## Identity and continuity

- Worktree `cs/pwn-cam-final` started at `7c8d3012`, five commits ahead of `origin/cs/pwn-cam-final`; fetch showed no remote divergence. Owner files and existing uncommitted evidence were preserved.
- Target model `Samsung BEYOND2LTE EUR OPEN 26`, kernel `4.14.253-g73727632c863-dirty #18`, new boot `8959c560-ed78-444c-b049-83018e41d111` (previous `b7027f27-55d0-4acd-9b78-6b4d45e81b0e`). One reboot observed, none intentional in R8, no flash. The previous journal ends at 03:50:48 with normal camera-independent activity and a watchdog shutdown message; it does not prove a shutdown cause. Owner reports 0% battery. At reconnect the battery was 8%, charging; 10% at this checkpoint.
- The interrupted `/tmp/m21-r7-endurance-memfd.log` was absent after reboot. Its exit status, count and cadence cannot be recovered; 600-second MemFd qualification remains pending.
- Installed and running ISP SHA-256 `1068098acb20fc528fa99b6b35d53ad826907ae3ded75180b927c9a903b5d07a`. GTK Python installed SHA-256 `21fe2f273df89aa86ffa68cb9b64bb373c558c02ae490821965d3fd184c970d6`. Source parity is recorded in the R7 checkpoint. Rollback directory `/root/nuxel-camera-rollback/mission21-r7-zwei-20261226/` remains intact.
- Initial provider inactive because the boot transaction reported a runtime → multi-user → provider ordering cycle. Runtime, audio, bridge, permission daemon, Wayland, PipeWire and WirePlumber were healthy. Starting only `nuxel-camera-provider` restored the node. Its ISP immediately reported Panfrost GPU, RAW DMA-BUF export (12 buffers), then idle STREAMOFF. All four CSIS receivers were suspended after idle. The tracked runtime service had `After=multi-user.target`; removing it from the base unit and atomically installing that unit removed `multi-user.target` from its effective `After=` list. No reboot was used to claim boot-cycle qualification.

## R8 changes and tests

- PWA photo capture fix: the preview session, stream, role, runtime generation and local request generation are now captured inside `capturePhoto()`. Previously three variables were declared inside `stopMjpegPreview()` and were undefined in the photo operation, causing a post-encode ReferenceError. The photo path rechecks snapshots after JPEG encoding and after bridge save before publishing a UI success. `node --check` passed. Installed PWA `camera.js` SHA-256 `1b4f18d6cd81dd7238540e8be618566e190d349229ac7f60cf95501a903c9bde`, with prior file backed up as `camera.js.pre-r8`. Physical PWA photo still needs verification.
- Endurance consumer extended from a hard maximum of 3,600 frames to 40,000; cadence samples use bounded dynamic allocation. Rebuilt on target with GStreamer allocator library. Target test binary SHA-256 `26fb5661b9a46f133d6957d53cc882e116ef0add20a4c3fee7f56fb2e71771d6`.
- Ten consecutive authorized MemFd one-buffer clients all returned EOS, genuine `memory=fd`, 1/1 delivery, no empty buffers. See `tenopen.log`.
- Same-node sequential matrix on node 61: NV12/MemFd 1,1,60,60 and DMA-BUF 1,1,60,60 all exited zero with exact requested counts, EOS and negotiated memory type. MemFd 60-frame rates 29.523 and 30.020 FPS; DMA-BUF 60-frame rates 59.057 and 56.274 FPS. See `short-matrix.log`. This is a short transport check, not endurance or sustained-performance acceptance.
- Offline camera suites: native 2 tests (1 skipped), provider 14 (4 skipped), offline gates 52, runtime 18; all non-skipped tests passed. Skips are native GStreamer GI unavailable on Mac (four provider cases) and one native environment-dependent case. Physical runtime gates remain separate.

## Open work and safety

Battery at 10% charging: defer prolonged physical stress until sufficient reserve. Next: restore full harness matrix, then 600-second MemFd and 36,000-frame DMA-BUF endurance, graphical PWA/Snapshot/GTK visual checks, lifecycle, recordings, five-eye switching, privacy and resource checks. No full gate or mission PASS is claimed by these short checks.

Final state at checkpoint: provider active, camera consumers absent, CSIS suspended, audio/session services active, no failed units. Verify again at end.

## 10:33 CET follow-up

- PR #126 was checked through GitHub: open, unmerged, head `29bdc1ee6268bdc0e608046a99634b5b94262ef2`.
- Additional offline tests passed: camera media 5, handoff 3, first-light 10, DTBO pack 10, module CRC script exited zero; bridge camera test reported zero failures. These are additional independent checks, not replacements for live acceptance.
- A bounded standalone WebKitGTK PWA photo harness loaded the page, but the page displayed permission denied and saved no image (gallery count stayed 19). The owner's existing `org.nuxel.CameraPWA` store grant is present and `permd check` allows `camera:capture`; direct app-bound launcher token RPC returned `state=granted`. The standalone WebKit view lacks the normal launcher relay used by `NuxelBridge._appBoundToken()` for authority calls. Therefore this harness is not a valid normal-identity PWA acceptance test. Do not treat its denial as a production permission defect or bypass the relay. The temporary token file was removed. Redacted harness output: `pwa-photo.log`. Next graphical experiment must launch CameraPWA through the normal Home/native launcher identity and consent path.
- Battery reached 18% and remained charging. Long stress tests were still withheld; all four CSIS receivers suspended, no test consumer left running.

## 10:40 CET graphical PWA and Home transition

- The normal `nuxel-pwa-host` control path launched `org.nuxel.CameraPWA` with its real launcher relay. The rear ultrawide S5K3P9 preview was visibly live, correctly portrait-oriented, and displayed the active camera indicator. Two screenshots two seconds apart (`pwa-t0.png`, `pwa-t1.png`) changed across the 436×774 preview crop with RGB mean absolute differences 28.77/32.32/23.98. This demonstrates changing images, though camera motion and a hand in the scene contribute.
- Normal shutter tap created `nuxel-20261227T093515Z-4c95bda22d.jpg`; gallery file count increased 19→20 and `ffprobe` decoded MJPEG 1080×1920. The installed PWA source was the photo-scope fix SHA-256 `1b4f18d6…`. This is a genuine PWA photo success, not full gate 06 acceptance; recording, copy accounting and repeated graphical lifecycle remain open.
- **New failure:** Home backgrounded the CameraPWA surface but a PipeWire camera link remained and the rear-wide CSIS receiver remained active after 14+ seconds. `action back-long` through the normal host closed the app and restored zero camera links and all-four-CSIS suspension. An explicit MJPEG URL abort, same-origin iframe background observer and cache refresh were each tested as distinct PWA-local remedies; none cleared the Home transition. Those unverified changes were rolled back to the photo-qualified PWA artifact, and Home's installed file was preserved because it contains unrelated fingerprint work absent from this branch. Do not mark idle/privacy/lifecycle acceptance PASS. Next experiment: inspect the Home background transition and camera iframe lifecycle against the actual installed Home source before a targeted parity-preserving correction.
- All tests ended with PWA closed and CSIS suspended. Battery reached 24%, charging. Long endurance still pending.
