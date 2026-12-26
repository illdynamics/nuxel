# Mission 22 maximum capabilities — offline candidate

Status: **MISSION_22_BLOCKED**. This branch contains a source-backed, default-off S5K2L4 4032×2268 at 60 FPS native RAW candidate. It has not been installed or physically qualified. It must not be advertised as a production preview or recording mode.

## Implementation

- Exact 226-write `sensor_2l4_setfile_A_4032x2268_60fps` from the pinned Samsung setA source is appended to the hashed `.s5k` container. Existing 4032×3024 and 2016×1512 table payloads remain byte identical.
- Native CIS timing uses 4321776000 / (14880 × 4836) = 60.06 FPS. Link frequency is 1088750000 Hz (2177.5 Mbit/s per lane). The receiver checks 4032×2268, four lanes and this link frequency, with VC1 RAW10 4032×566 PDAF input from `config_module_2l4[1]`.
- `rear_main_60=0` by default makes the mode unavailable for ACTIVE format negotiation. A qualified owner-approved physical session may load the candidate with `rear_main_60=1`. The 30 FPS mode remains intact.
- Exact frame intervals are enumerated by the CIS subdevice for enabled modes. Source modes are listed in `mission22-capability-matrix.json`; source presence is not physical qualification.

## Offline gate

`tools/s10plus/tests/test-mission22-mode.py`: 5 PASS, including both native firmware-container parsers. `tools/s10plus/tests/test-camera-runtime.py`: 18 PASS. `git diff --check`: PASS. Full offline kernel build and camera module compilation: PASS. The built modules have a different vermagic from the current handset kernel, so device ABI/deployment qualification is blocked; see `mission22-kernel-candidate-manifest.md`.

## Required physical gate after explicit handover

Confirm ownership release, boot ID, known-good module hashes and rollback. Use the existing native `camera-subdev-fmt`, `camera-vnode-fmt` and `camera-rawcap` tools. Qualify 1/8/30/120/300 frames, 60 seconds, 20 start/stop, 10 immediate restarts, 10 app reopen, 10 recording cycles if recording is supported, 30↔60 and lens transitions, then a 10-minute high-load run. Record DQBUF sequence, timestamps, unique content, receiver/DMA errors, ownership, PM and idle state. No result is claimed here.

## Remaining functional blockers

Many source-backed full-resolution and high-speed modes remain outside the native receiver and pipeline. The built modules cannot be loaded on the current kernel because vermagic differs. 1080p60 processing, 4K60 preview/encoding, hardware MFC, complete controls, still capture and application capability negotiation remain unqualified or unimplemented. Mission 21's production GPU path is below 60 processed FPS and its DMA-BUF/MFC blockers remain. Mission 22 therefore cannot claim PASS, offline readiness, or stock parity.

The guarded device-side first-pass harness is `tools/s10plus/mission22-qualify-rear-main-60.sh`; it requires an explicit handover flag and an armed candidate module. It does not substitute for the full lifecycle, optical, application or 10-minute gates.

## Additional default-off RAW candidates

The matching stock setfiles and receiver contracts now cover S5K3P9 4608×3456@30, S5K3M3 4032×3024@30, S5K3J1 3648×2736@30, and S5K4HA 768×576@120. `maximum_modes=0` keeps them unavailable to ACTIVE format negotiation by default. The 3P9 stock full-size table is appended to its hashed external firmware; the other tables were already present. The 3J1 full mode uses the stock VC1 3648×684 PDAF layout, 3M3 retains VC1 128×736, and 3P9/4HA use VC_ONLY/PD_NONE. These are RAW capture candidates only; full-resolution JPEG/RAW still publication, sustained 120 FPS, controls, and application exposure remain blocked pending implementation and physical evidence.
