# PWN CAM FINAL — current state and branch reconciliation

Snapshot: 2026-12-13; repository illdynamics/nuxel; base main 122f48d1cfc6ac2787bf14fdcdfb71334e24bf6f (v0.9.73-beta, PR #125). Target SM-G975F beyond2lte, Exynos9820, board rev 26 historically; downstream 4.14.253. Current running phone identity must be measured again. This is a repository/static audit, not a live-device or compiled certification. Historical reports are labelled as such. No physical frame is verified by this preparation. No flash, partition write, test capture or software installation performed here.

## Branch provenance

GitHub branch list pages 1–2 and camera-name search returned cs/cam, ds/cam, feat/cam and nuxel/r27-camera-gallery. The only open PR at audit time was #123, release/v0.9.71-beta, not camera. Compared branch change lists against main, then actual tree/blob identities for cs/cam and ds/cam (merge base 4b4e1702e5800cfad7fa145c738eb5c2a8947c1a).

| Ref | Tip | Ahead/behind main | Disposition |
|---|---|---|---|
| cs/cam | 21a56e40df095c0c5de836b90d3477e763a736e9 | 13/474 | Camera prompts, signed-artifact tooling, generated register tables, DT fixtures, readback script and gates already byte-identical in main. Keep newer main SSP patch; exclude unrelated SSP, NFC, fingerprint, modem and removed key.md. |
| ds/cam | 63e6d0792ecce0de4e7d338d1a70db93cf1066fa | 7/474 | Main already has capture probes, architecture, reference docs and tables. Main has more advanced compat port, Kconfig, hold driver, config and Session 7 recovery log; do not revert to modern upstream API driver snapshots. Recover unique cam-report.md as historical source evidence. |
| feat/cam | 414f0b9bb7f7f173dd2d0a353e2f071a5dc4fd36 | 1/477 | Only README trailing blank-line removal; nothing to import. |
| nuxel/r27-camera-gallery | compare ref | 2/683 | Only PROMPT-R27.md; an explicitly unexecuted v0.6.0-era brief, archived as historical reference, superseded by this plan. |

No whole-branch merges: they would bring old code and unrelated changes. Two old upstream research gitlinks omitted because main lacks them and no reproducible submodule mapping was established; use pinned upstream sources in pwn/VERIFIED_PUBLIC_REFERENCES.md and CAMERA_IMPLEMENTATION_LOG.md. Do not recover key.md or accidental shell-output files. Other branches were enumerated by name, not exhaustively diffed one by one; agent must inspect any outstanding camera-related commits hidden under generic refs before claiming total coverage.

## Evidence chronology

* A52 (Oct 22): APPLICATION_READY_HARDWARE_BLOCKED; gallery, permission/store APIs, PWA and GTK UI exist. Offline test claims in docs/a52-camera/FINAL-STATUS.md are historical only.
* Nov 20 vendor FIMC-IS2: eight DTK9 blobs reported hash-matched at /system/vendor/firmware and /usr/lib/firmware. Direct filp_open of vendor path bypassed patch 0022 request_binary fallback. SAK2L4 rev 0xA102, OIS and AK737x init reported. ION camera_heap id 5 DMABUF accepted four two-plane buffers, and private S_SENSOR_SIZE unlocked 2016x1512 SBGGR10 S_FMT. Sensor STREAMON then caused watchdog panic; no DQBUF. Do not replay old capture3 or leader probes with streaming enabled. Evidence: cam-report.md and pwn/CAMERA_IMPLEMENTATION_LOG.md, CAMERA_LIVE_ACCEPTANCE.md. Vendor firmware hash identity is not executable DDK ABI validation; old report's 3j1/4ha hash duplication needs provenance investigation, not an automatic change.
* Strategy B: butztill/s10-linux reference d8135b2465b3 (beyond1lte, not exact phone); gangg111/S10Plus_Linux b194b70acf90 topology reference only, Android runtime rejected. Main now contains ported CSIS, S5K, AK7374, s10-isppre-hold, s10-compat.h, Kconfig and Makefile. Old Nov 21 audit saying they are missing is superseded by source inventory, not by live success.
* Session 7 in main implementation log: new BOOT + merged DTBO returned to recovery with no pstore. Suspected root target-path="/" fragment unsupported; not definitively proved. With original DTBO, candidate kernel booted then ABOX panicked ~37.9s. Later source analysis attributed ABOX/NFC faults to omitted Nuxel patches 0004 and 0007, rather than compiler version. Historical rebuilt patched kernel Image 45,848,584 bytes with media config and camera modules reported built. Triple partition replacement (base DTB + no-op DTBO + BOOT) led to hard hang/no USB; no native capture. These are previous incidents, NOT today's live state. Do not apply those old images or assume their partition mapping. Current recovery and original active DT provenance are mandatory.

## Source inventory and remaining gates

| Layer | Present in main | Assessment |
|---|---|---|
| Sensor register tables | pwn/camera-tables-src, camera-tables-out, s5k-firmware-out, drivers/s10-camera-v4l2/s5k-fw*.h | Four generated runtime containers exist. Reproduce pinned GPL inputs, check hashes, package in exact request_firmware path. No physical validation. |
| Camera kernel | drivers/s10-camera-v4l2/{exynos9820-csis.c,s5k-cis.c,ak7374.c,s10-isppre-hold.c,s10-compat.h,Kconfig,Makefile} | Port is staged; compat and old API changes exist, not equivalent to current-kernel build or successful streaming. |
| Kernel build | kernel/s10plus/build-kernel.sh, configs/nuxel-camera-v4l2.fragment | Default build script uses nuxel-drm-kbase.fragment and supports a single override; camera config not default. Must combine capabilities without replacing GPU/NFC/SSP/network/audio config, wire driver into pinned kernel and verify .config/module ABI. |
| Device tree | kernel/s10plus/dts/nuxel-camera-v4l2.dtso and merged/beyond2lte_eur_open_26-camera-merged.dts | Four CSIS/sensor links, FIMC disable entries, fragment@100 target-path="/", test hold/clock compatibles. Existing candidate is unsafe to flash unchanged. Check clocks/PM domains/PHY/reset/pinctrl/I2C/lanes/DMA/SysMMU ownership and exact board variants. |
| Boot and trust | tools/s10plus/{camera-dt-gate.py,camera-dt-diff.py,camera-release-gate.py,verify-boot-image.py,dt_graph.py,fdt_binary.py}; scripts/camera_readback_host.py, owner_init_camera_trust.sh, owner_sign_camera_manifest.sh; test-camera-offline-gates.py | Use existing fail-closed gates; verify current key, signed manifest, candidate and readback. Never sign for owner or use template as signed proof. |
| Sensor coverage | configs/nuxel/camera/camera.json and older vendor log | Rear-main S5K2L4, tele S5K3M3, ultrawide S5K3P9, front-main S5K3J1, front depth vendor name 4HA vs policy s5k4h7/front_ir. Four native drivers' sensor data sets, depth not implemented/proven; resolve exact identity and role. |
| ISP | raw Bayer native CSIS path | Need pinned libcamera pipeline/soft ISP and sensor tuning for usable RGB/YUV, AE/AWB/AF, orientation and calibration. No proof of first light. |
| PipeWire/WirePlumber | configs/s10plus/wireplumber/99-nuxel-no-v4l2.conf | Intentionally disables hardware.video-capture because Samsung MFC opens blocked in firmware load/D state, stalling audio policy. Do not globally re-enable monitor until safe enumeration/filtering or isolated camera provider proven. |
| Private broker | shell/nuxel-camera-portal/nuxel_camera_portal.py | Selects private FIMC nodes (first discovered or explicit), generic v4l2src mmap, fixed 1440x1080 YUYV, no RAW10-to-ISP integration. Pipeline PLAYING/node ID does not prove physical frames. Synthetic path VM-only. |
| Public portal integration | shell/nuxel-camera-portal/nuxel_camera_portal_impl.py, .portal, service, configs/nuxel/portals.conf | Wrong assumption: separate impl Camera backend takes public portal-like methods. Public XDG camera is managed by xdg-desktop-portal with PipeWire restricted connection and access-dialog/permission store. Existing implementation opens socket via os.open (invalid), checks FIMC + socket existence, queries CameraStatus.permission absent in bridge, has test env bypass and permissive fallback. Must reconcile actual installed upstream XML/ABI, enforce global and app policy, never expose unrestricted PipeWire FD. |
| Bridge | services/nuxel-bridge/src/bridge.py ~3312 onward | capture_verified hardcoded false; node enumeration from topology snapshot not frame proof. CameraStatus lacks permission field; CheckPermission(app_id, camera:capture) is canonical bridge method. CameraCapture stores caller bytes, not a hardware test. Native capture acquisition and runtime indicator missing. |
| Nuxel GTK | shell/nuxel-camera-native/nuxel_camera_native.py | Gtk4 viewfinder gated on capture_verified and PipeWire node; retry/photos/close actions; no complete shutter/recording UX or capture lifecycle evidence. |
| Nuxel PWA | pwa/nuxel-apps/camera-gallery/js/camera.js, Photos PWA | getUserMedia/MediaRecorder and bridge store exist; validate actual WebKit media source, secure context, device selection, audio capture, playback. |
| Reference apps | GNOME Camera/Snapshot org.gnome.Snapshot from Flathub or Fedora Software | Not installed/tested in this session. Independent app required; actual audio stream must be verified, not assumed from app marketing. |
| Release | v0.9.73-beta base | PR #125 repaired live payload for missing built fimc probe binary and source-only mapping. Rebuild source, avoid stale tracked probe executables and protect current release workflow. |

## Offline changes in this branch

1. Preserve ds/cam's unique historical cam-report.md and archive R27 prompt. Preserve main's newer implementation log and driver source.
2. Fix s10-compat.h media remote-pad lookup: destination entity can hold backlink for sensor->CSIS, so skipping backlinks can falsely return -ENOLINK on the sink. Only enabled links with the exact pad match are eligible. Move include guard end after final helpers to prevent repeated definitions.
3. Bridge camera storage and status fail closed when privacy provider is unavailable/throws; add regression cases for absent and throwing provider. This is a policy/store fix, not sensor acquisition enforcement. Kernel and portal capture enforcement still requires implementation.
4. This state report and final agent implementation plan.

No local compilation or test execution through the GitHub connector. All code edits are static candidates to build and test before use. Current live boot, native CSI registration, buffer IRQs, first frame, ISP, real preview, JPEG, video/audio, third-party camera interoperability, reboot and stress gates remain NOT VERIFIED. Do not report a percentage or a green camera status based on code presence.

## Go/no-go

GO for offline code/build, read-only live baseline and recovery planning. NO-GO for unqualified boot/DT/DTBO writes, vendor STREAMON, automatic scanning of private video nodes, insecure portal FD forwarding, or declaring CAMERA_FULLY_FUNCTIONAL. See pwn-cam-final-implementation-plan.md for ordered closure and evidence.
