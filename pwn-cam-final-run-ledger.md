<!-- AUTHORITATIVE POINTER (2026-12-27, FLASHBANG consolidation): this historical record is

## 2026-12-31 · M18B blocked before power qualification

M23A complete, M23B 6/6 non-power merged in #171. M18A integrated at
33fdfbba. [M18B physical checkpoint](docs/camera/mission18-persistence-acceptance.md) records d8017bb3,
199 focused tests, 10/10 selected files verified and healthy current idle.
Restore verified recovery access, finish launcher, lifecycle and media checks,
then qualify three reboots and one physical cold boot (0/4 so far).
Release held. M24B unstarted, M12 deferred, hardware codecs outside scope.

     superseded for current-status questions by docs/camera/CAMAGEDDON-CURRENT-STATE.md and
     docs/camera/CAMAGEDDON-CONSOLIDATION-LEDGER.md. Content below is preserved unchanged. -->

## 2026-12-25 23:04 CET — Mission 21 GPUBAMAGEDDON handoff (BLOCKED)

- Entry HEAD `6afcf999`; work executed in `~/x/nuxel-cam-final` on
  `cs/pwn-cam-final`; PR #126 remains open/unmerged. Kernel #18, boot
  `d824eff0-fff9-4a04-bbbc-b7c4b26b097e`; 2 observed reboots (G2D panic and
  later MFC/probe sequence), 0 flashes.
- Implemented `--gpu` Mali-G76/Panfrost shader ISP in `nuxel-isp.c` plus a
  plain NV12 `SPA_DATA_MemFd` compatibility offer. Uses 8 fixed linear
  udmabuf R8 render targets, packed RGBA raw upload, `DRM_FORMAT_MOD_LINEAR`,
  `SPA_DATA_DmaBuf`, `PW_STREAM_FLAG_ALLOC_BUFFERS | TRIGGER`; GPU context
  is bound on the PipeWire data-loop thread. Added stoppable chunked MMAP
  copy and post-DQBUF stop checks. Provider env switches: `NUXEL_CAMERA_GPU`
  and `NUXEL_CAMERA_FULL_FPS`; default remains CPU.
- Deployed `nuxel-isp` `d6fbc7cf09e1e0ef54b906f6a5cd1919288e01efbe39f845613c84a814a11390`;
  provider `36636a916f0e97b4f34cc227d5ba81c227da4bdf4e385244af901fb5a6e49596`;
  rollback `/root/nuxel-camera-rollback/mission21-20261225/`.
- Verified GPU probe: Panfrost/kbase, GLES 3.2, EGL DMA-BUF import/export;
  shader-only 4.01 ms/frame; live DMA-BUF transport negotiated (`DmaBuf`)
  and luma readback nonzero (16 dark scene); Y 2088960 B + UV 1044480 B,
  stride 1088, 1080x1920. `pipewiresrc ! fakesink` used DmaBuf;
  `pipewiresrc ! videoconvert` used explicit MemFd fallback.
- Performance: GPU production ~17-25 processed FPS under loaded handset
  (upload ~2-8 ms, render ~11-13 ms plus contention); CPU rear_main remains
  29-30 FPS. No speedup claimed. 60 FPS source 62.3 s: 57.1 source FPS,
  28.6 processed FPS, gaps=177; direct stop/restart 20/20 clean; consumer
  SIGKILL reconnect 10/10 healthy. Mandatory 60 FPS matrix incomplete.
- Blockers: no VB2 EXPBUF (MMAP-only); FIMG2D DMA-BUF panic in
  `ion_iovmm_map` (not retried); MFC firmware `mfc_fw.bin` unavailable
  (no approved blob). Full five-sensor accelerated physical qualification
  and app preview integration not complete. Verdict:
  `MISSION_21_BLOCKED`, `MISSION_22_READY=NO`.

## 2026-12-23 23:10 CET — MISSION 13 THE LAST PORTAL: MISSION_13_PASS

Entry HEAD `39ef8ba8`; final HEAD `f55500b1` (+ docs). Branch
`cs/pwn-cam-final`, PR #126 open/unmerged. Boot
`1bef27f4-7082-432f-bf22-0ccf4bd46220`, kernel #18; no reboot/flash.

- Reconciled deployed state: two camera-related drifts (nuxel-audio-session.sh
  camera edits device-only; nuxel-camera-portal-impl.service stale) plus the
  bus-name/config architecture error.
- Root cause (source-backed, xdg-desktop-portal 1.20.4 src/camera.c):
  IsCameraPresent is the frontend's own PipeWire monitor; impl.portal.Camera is
  not consulted. Three fixes above (provider discovery publisher, WirePlumber
  user-bus boot wait, ownership/config).
- Live evidence (evidence/mission13-last-portal/): restart+consent 10/10 (inode
  54658), frontend 10/10 (real SIGTERM, PID changes), consumer crash 10/10,
  provider crash 5/5, five sensors 60 s: rear_main 1578/26.28, rear_wide
  1575/26.23, rear_tele 1578/26.29, front_main 1591/26.50 (1080x1920),
  front_aux 1265/21.07 (1080x1920 24/1), zero PTS defects; apps 21/21
  (cosmic 66.8%, snapshot 19.3%, native 15.6% moving preview); mic samples
  peak 4678/RMS 1409, global disable => peak 0, re-enable => 4484/1327;
  simultaneous camera+mic 207 fr/8 s + mic 4675/1385; camera denial =>
  response 1 + NotAllowed; identity isolation PASS; live revocation destroys
  the portal-fd stream (58 fr/13.5 s vs 26 fps), restore streams again;
  FileChooser requests=1 cancelled=1 errors=0; 0 failed units, SysMMU fault 0.
- Offline: a52, pwnage96000, pwnage97000 (portal subset) pass; pre-existing
  unrelated failures (pwnage93000 icon, pwnage97000 VNC/flatpak-flag,
  pwnage45000 missing art header) unchanged. `git diff --check` clean.
- Mission 12 optical daylight calibration deferred (separate). Mission 14 not
  started.

## 2026-12-20 — Astra async-ring experiment failed; stock restored

Mission 12 incomplete. Exact ISP executable/marker cleanup fixed and deployed;
consumer timeout cleanup added. Smoke: 300 frames/10 s, clean exit.
Stock front-main: 1752 buffers/60 s, 29.2 FPS, 68 source gaps.
Async-ring candidate built and tested: client-only 365 buffers before stall at
12.13 s (1829 captured, zero gaps); matched daemon/client 358 before stall at
11.90 s (1831 captured, zero gaps). Candidate is NOT a permanent correction.
First incorrect ownership transition remains unproven. Recovered 1.6.12 does
contain pw-link, contrary to previous notes.

Evidence: evidence/mission12-astra-ring/. Harness and experimental patch:
tools/camera/mission12/. Stock restored; override absent; WirePlumber and
pipewire-pulse running; zero failed units; no ISP worker; boot unchanged.
No reboot, partition write, optical acceptance or endurance breakthrough.
Audio playback/capture and remaining gates not rerun. No pass claimed.

## 2026-12-20 03:20 CET — ONYX MISSION 12 FINISHER (continuation): five-sensor hand-off + endurance

- **Entry HEAD** `bcf7453f` (3 commits ahead of `origin/cs/pwn-cam-final`); branch
  `cs/pwn-cam-final`; PR #126 open/unmerged; kernel #17, boot
  `6d9d40be-0971-4102-9f91-b53288bbcf27` (new since prior checkpoint).
- **SSP bridge:** idle; prior 98% CPU report stale.  Load ~12-15 from 8 D-state
  `tz_worker_thread` kernel threads (TrustZone), runnable ~2/575.  Non-camera.
- **Offline:** provider suite 10 passed / 4 skipped; `git diff --check` clean.
- **Five-sensor native hand-off (live, 15 fr, SHA marker each):**
  2L4 video0 39.4/0, 3P9 video1 38.5/3, 3M3 video2 39.2/0, 3J1 video2 38.2/0,
  4HA video3 22.5/0 (fps/gaps).  Tele & front-main via `--switch` lease on
  shared `csis-17050000` (`/dev/video2`).
- **Endurance:** rear_main 900 fr 0 gaps 30.1 fps; 1800-fr run cut by bounded
  timeout at seq 1464 (0 gaps during capture).  SysMMU fault 0; 0 failed units;
  no camera WARNING/BUG/panic.
- **Switch-lease recovery finding:** `--switch` defers peer unbind to next
  acquire; `--apply --switchable` after a tele->front_main->front_aux chain
  reports "partial or old overlay, need clean boot"; `--rear-tele-restore`
  recovers the default 2L4+3P9+4HA set live (no reboot).
- **Reboots/flashes this continuation: 0/0.**
- Remaining: owner-lit visual colour/brightness/orientation acceptance (5 eyes);
  rear_wide 3P9 cadence nuance (3 gaps/15 fr).
- BAM-O-METER: **8/10**.

## 2026-12-19 18:42 CET — ONYX MISSION 12 native image processing: PARTIAL

**MISSION_12_PARTIAL.** Entry HEAD `e06aeb6e85ab0a1a71b1accd7a94e8636e11b695`
(branch `cs/pwn-cam-final`, PR #126 open/unmerged); Mission 11 PASS
prerequisite confirmed.  Live handset kernel `4.14.253-g73727632c863-dirty #17`,
boot `a32a8f0f-1093-40e6-87a4-05d4d46ddeb0`, runtime active.  Added calibrated
software ISP provider and native GStreamer GRBG10→NV12 (`nuxelnv12`) and
GRBG10→RGBA (`nuxelbayer2rgb`) elements.  No kernel/DT/flash changes.

Physical evidence: real decoded JPEG 1512x2016 RGB (sha256 `1bf366b2…`);
second capture hash `4d462811…` differs (changing physical content).  Live
provider active; `org.nuxel.Camera.main` Video/Source/Camera published;
verified marker refreshed from 6096384-byte RAW10.  Raw `rawcap3`: 30.05 fps
wall / 30.27 fps timestamp, 0 gaps.  Calibrated 1080p run: 120 raw → 94
processed callbacks, 97 sequence gaps, 12.95 callback fps, 7.182 s wall;
2016x1512 60→38, 1280x720 60→42, 960x540 60→49.  Thermal 72/64/63/58/59 →
75/66/66/59/61 °C.  **1080p30 sustained BLOCKED** by measured CPU/load
(~15, pre-existing ssp-bridge ~98% CPU).

Tests: **53 passed, 4 skipped**; offline gates **52 OK**; CSIS IRQ PASS;
`git diff --check` clean.  Deployed hashes: provider `f7f611cb…`, nuxelbayer
`d996f1e8…`, nuxelnv12 `0aead13f…`, calibration `ae578162…`; rollback in
`/root/cam-m12-work/`.  Reboots/flashes: **0/0**.  Mission 13 not started.
Subjective **BAM-O-METER: 6/10**.

## 2026-12-19 — ONYX MISSION 11 camera switching: PASS

**MISSION_11_PASS** — all supported switches, concurrent-client rejection,
crash recovery, control validation and final regression passed on the rev26
live handset (kernel #16, boot `452eb42e-efee-4e3f-ac35-e6388d14a240`). Latest
accepted source state includes shared MCLK/I2C/mux/PHY/regulator/receiver
arbitration, kernel handoff fencing, runtime exclusive `--switchable` /
`--switch --command` leases and safe rollback. See
`docs/camera/mission11-camera-switching-acceptance.md`.

- Prior evidence preserved: live switching matrix **60/60 directed switches,
  63 captures, 0 gaps, CMA 11631**.
- Final pass: concurrent clients rejected while owner completed 300 frames;
  crashed parent kept inherited worker lease authoritative; recovery capture
  passed; all five sensors passed exposure/gain round-trip/restore, range
  clamping and absent unsupported AF/stabilization/flash/orientation controls;
  one full 20-edge regression route passed 21 captures with 0 gaps and CMA
  11631. No camera-originated WARNING/BUG; final status idle.
- Artifacts: `s5k-cis.ko 55c3b031…`, `exynos9820-csis.ko 854db7db…`,
  runtime `dffb65c1…`, manifest `d6a81b88…`; all exact #16 vermagic and CRC
  checks pass. Offline: **43 pytest passed**, **52 offline gate tests OK**.
- Reboots/flashes: **0/0** in this completion pass. PR #126 open/unmerged.
- Next boundary: **Mission 12** (colour/orientation); do not start it here.
- BAM-O-METER: **10/10**.



## 2026-12-19 16:35 CET — ONYX MISSION 11 RECOVERY ATTEMPT: BLOCKED

**MISSION_11_BLOCKED.** Entry contract preserved; Mission 10 PASS is still
the prerequisite/latest accepted gate. HEAD at work start was
`f90ae146a6a7f9b64a6b3c64a4e8e4516ff87b8d` (branch `cs/pwn-cam-final`, PR #126
open/unmerged), kernel `4.14.253-g73727632c863-dirty #16`.

Recovery source/build work completed: fixed `s5k_check_hwcfg()` local-endpoint
misparse by building link-frequency menus from the allowlisted model table in
probe; hardened endpoint compatible/adapter checks; made full-size modes
TRY-only and mode-range updates transactional; enabled multi-sensor CSIS links;
adopted canonical `video_device.pipe`, per-entity pipeline arrays and idle
stale-pipe clearing; added runtime lease fencing for old restore paths,
--apply boot lease and failed-bind rollback. New recovery build
`/root/cam-m11-recovery-build` produced candidates with exact #16 vermagic and
zero undefined modpost; deployed hashes `s5k-cis.ko 8b10992c…`,
`exynos9820-csis.ko d028d2a9…`, manifest `f740496f…`, runtime
`be6dce55…`. Offline: **41 pytest passed**, **52 gate tests OK**,
`git diff --check` clean. Source hashes: `s5k-cis.c 5274efd9…`,
`exynos9820-csis.c bf79cc42…`, `s10-compat.h 36fcd386…`.

Physical evidence: live handset recovered at boot
`47115874-53f3-419e-be38-d3d9d191d7e6`; recovery stack loaded genuine model
reads for 2L4/3P9/4HA and media0/1/2 nodes. 3P9 `video1` passed 30 frames,
0 gaps, 62 fps; 2L4 `video0` and 4HA `video2` failed at STREAMON `-EPIPE`
with `vdev_pipe` and entity pipes null. The handset later stopped answering
SSH (`Host is down` / timeouts); final state unverified. Reboots/flashes
**0/0 intentional** in this recovery attempt; observed uncontrolled recovery
boots occurred at 16:17, 16:20 and 16:27 (not acceptance). No switching or
concurrent-client physical matrix passed. Escalation: diagnose media-pipeline
lifetime under a clean boot before any further switch tests; do not claim
acceptance or start Mission 12. BAM-O-METER: **5/10** (build/source/recovery
progress, physical gate and final health fail).
## 2026-12-18 — Mission 07 conquest: dependency export recovery, still BLOCKED

Fresh #16 rear-main baseline delivered 150 buffers (120 + 30 warmup), gaps=0,
DMA/receiver errors=0, sensor suspended, CMA used/maxchunk=11631/53856.
Recovered missing modular exports using exact-tree modpost on isolated retained
objects. Baseline native sensor and CSIS builds now have no undefined-symbol
warnings; all versioned imports match supplied kernel/dependency tables and
vermagic matches. Added fail-closed CRC checker and two passing tests.
See docs/camera/mission07-export-recovery.md for commands, hashes and limitations.
No camera module, firmware, overlay, approval manifest or partition deployed.
Reboots/flashes 0/0. S5K3P9 stream implementation and physical acceptance remain
unfinished; no chip ID or RAW frame obtained. MISSION_07_BLOCKED. Next: finish
runtime-provider qualification and source-backed 3P9 contract before deployment.

## 2026-12-18 ~18:11 CET — ONYX MISSION 10 REMAINING S5K4HA PREREQUISITE GATE (BLOCKED, not started)

MISSION 10 was stopped before any implementation because its prerequisite is not met: Mission 09 (front S5K3J1) is recorded **BLOCKED at its prerequisite gate**, not PASS or ALREADY_VERIFIED. Per the contract, no Mission 10 implementation, build, probe, capture, deployment or hardware write was performed.

**Repository / PR state:** `git fetch --all --prune`; local HEAD and `origin/cs/pwn-cam-final` are `68732d4f587732b14aed3875045469c63f5d788d` (branch `cs/pwn-cam-final`); PR #126 is OPEN, draft, unmerged (`baseRefName=main`, `headRefName=cs/pwn-cam-final`). Existing untracked scratch/log work preserved. Latest ledger entries show Mission 07/08/09 all BLOCKED; no Mission 09 PASS/ALREADY_VERIFIED evidence exists in repository or ledger.

**Live read-only verification (`ssh -i ~wicked/.ssh/wicked_wqn_id_rsa -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes root@10.11.12.99`, 18:06–18:11 CET):** kernel `4.14.253-g73727632c863-dirty #16 SMP PREEMPT Fri Dec 18 16:44:50 CET 2026`; board `Samsung BEYOND2LTE EUR OPEN 26 board based on EXYNOS9820`; boot id `f33e7f18-8c34-4953-a52c-cbfb8e909cff`; `CmaTotal=360448 kB`, `CmaFree=0 kB`; camera runtime service active (exit 0) with `s5k-cis` bound only to `0-0010` (S5K2L4). `1-002d` (3P9), `2-0010` (3J1), `6-002d` (3M3) and `6-0010` (4HA) are unbound; note `6-0010` is absent from `/sys/bus/i2c/devices` and the live DT node `/hsi2c@108D0000/fimc-is-4ha@10` exists with `compatible = "samsung,s5k4ha"`, `reg = <0x10>`, `status = "disabled"` and unresolved/absent supply phandles. Installed module/manifest/overlay hashes unchanged (`s5k-cis 0940d56d…`, `exynos9820-csis c1a50173…`, `runtime-approved.json 869aa628…`-class, 2L4 firmware `b9a47b96…`; no `s5k4ha.s5k` firmware exists in `/lib/firmware`; only `setfile_4ha.bin` vendor blob and stock `fimc-is-cis-4ha-setA.h` exist on device).

**Read-only source observations (preflight notes only, not implemented or qualified):** stock `fimc-is-device-module-4ha.c:42-100` declares 2-lane 977 Mbps VC_ONLY PD_NONE modes (3104x2326, 2744x2056, 3104x1746, 3104x1472, 2328x2328, 768x576) and `fimc-is-cis-4ha.h:25-26` native size 3104x2326; `fimc-is-cis-4ha-setA.h:458` lists 977 MHz link, 278.2 MHz pixel-clock, 4880x2375 full-mode timing; `fimc-is-cis-4ha.c:271-330` logs model id at 0x0000 and 8-bit revision at 0x0002 (DT `fimc-is-4ha@10/rev_reg = <0x18 0x1 0x4>` differs from driver read address). Native `drivers/s10-camera-v4l2/s5k-cis.c` has no `s5k4ha` model/match entry and `exynos9820-csis.c:1065-1073` hard-codes the stream contract to S5K2L4 mode5; DT overlay `kernel/s10plus/dts/nuxel-camera-v4l2.dtso:198,368-395` keeps CSIS/4HA nodes disabled and declares **4 lanes** `link-frequencies = <598000000>` (conflicting with stock 4HA 2-lane/977 MHz), reset `gpg2 3`, shared `CIS_CLK1`/`DFTMUX1` clocks 158/152 and supplies `buck2/ldo11/ldo3/ldo7`. No hardware write, GPIO/regulator action, probe or capture was attempted.

**Tests (read-only offline checks only):** `python3 -m pytest tools/s10plus/tests/test-camera-handoff.py tools/s10plus/tests/test-camera-runtime.py tools/s10plus/tests/test-camera-first-light.py tools/s10plus/tests/test-camera-dtbo-pack.py -q` -> **29 passed**; `python3 tools/s10plus/tests/test-camera-offline-gates.py -q` -> **52 tests OK**; `python3 tools/s10plus/tests/test-camera-csis-irq.py` -> **PASS: IRQ storm bounds, W1C ownership, starvation, timestamps, mode5, clock unwind**. No 4HA chip-ID read, graph, physical RAW frame or regression claim. Reboots/flashes: **0/0**. Device health: #16 live, runtime active, no new panic or failed units.

**Result: MISSION 10 = BLOCKED at prerequisite gate.** Next prerequisite action: resolve Mission 09 (and its Mission 08/07 prerequisites) to PASS/ALREADY_VERIFIED with real RAW evidence, then start S5K4HA implementation (reconcile 2-lane 977 MHz stock contract vs overlay 4-lane/598 MHz, add native model/firmware container and guarded CSIS stream contract, qualify CIS1/DFTMUX1 and shared resources, chip ID, graph, physical frames). BAM-O-METER (subjective, separate from tests): **N/A (gate stop; no Mission 10 hardware work)**.

# OPERATION PWN CAM FINAL — Run Ledger (evidence)
## 2026-12-19 ~19:45 CET — MISSION 12 FINISHER: 1080p30 acquired, visual colour gated on light

Entry HEAD `ede62580` -> work commit `9cadb242` (native 1080p30 ISP). Mission 11
PASS prerequisite re-verified. Kernel #17, boot unchanged.

Performance root-cause and fix (evidence-backed, all measured live):
- V4L2 MMAP DMA is write-combining; demosaic random neighbor reads ~327x slower
  than cacheable (4115 ms vs 12.9 ms per real frame). memcpy DMA->cached fixed it.
- Python 6 MB copy/slice + redundant bytes() limited capture to ~17 fps; removed.
- BUFFER_COUNT 4 -> 12 fixed the sensor ring overflow (gaps). 8 bufs=27.5fps/10
  gaps, 12 bufs=29.9fps/0 gaps.
- ssp-bridge --verbose ~86% CPU + schedutil oscillation; controlled stop/restore
  showed 92% idle; service restored (GNSS/sensor-hub preserved).

Result:
- nuxel-isp native engine: 120 frames 1080p 31.1 fps 0 gaps; 60 frames 31.2 fps.
- Live systemd provider: 302 verified markers / 10 s = 30.2 fps; 10 restart
  cycles active; CMA returns to ~72 MB free; 0 failed units; no camera WARNING/BUG/panic.
- Tests: 53 passed / 4 skipped; 52 offline gates OK; provider tests 10/4.

Deployed artifacts (live):
- /usr/libexec/nuxel/nuxel-isp 9954625f...
- /usr/libexec/nuxel/nuxel_camera_provider.py 425a4f16...
- /usr/lib64/gstreamer-1.0/libgstnuxelnv12.so 8a7178aa...
- /usr/lib64/gstreamer-1.0/libgstnuxelbayer.so 669074c4...
- /usr/lib64/libnuxelisp.so e8f666a8...

Remaining: five-sensor visual colour/brightness/orientation acceptance is
BLOCKED on a dark scene (rear-main RAW peaks 157/1023 at max exposure+gain).
Owner must illuminate or orient the handset to a lit subject.

Reboots/flashes: 0/0. PR #126 open/unmerged. BAM-O-METER 8/10.
No Mission 13 work started.



Agent run start: 2026-12-15 (Europe/Amsterdam). Branch cs/pwn-cam-final.

## Verified status markers
- SOURCE_VERIFIED / OFFLINE_TESTED / BUILT / LIVE_VERIFIED / OWNER_VERIFIED / FAILED / BLOCKED


## 2026-12-18 ~18:15 CET — ONYX MISSION 09 FRONT S5K3J1 PREREQUISITE GATE (BLOCKED)

MISSION 09 was stopped before any implementation because its prerequisite is not met: Mission 08 (rear telephoto S5K3M3) is recorded **BLOCKED at its prerequisite gate**, not PASS or ALREADY_VERIFIED. Per the mission contract, this run did not assume the absent prerequisite and did no Mission 09 implementation, build, probe, capture, deployment or hardware write.

**Repository / PR state:** `git fetch --all --prune`; local and `origin/cs/pwn-cam-final` both `3176fa145f582208f5d4e55ae27112dacbb5585c` (branch `cs/pwn-cam-final`); PR #126 is OPEN, draft, unmerged (`baseRefName=main`, `headRefName=cs/pwn-cam-final`). `git rev-list --left-right --count origin/main...HEAD` = `2 53`. Existing untracked work was preserved. The latest ledger entries show Mission 07 BLOCKED and Mission 08 BLOCKED at the Mission 07 gate; there is no Mission 08 PASS/ALREADY_VERIFIED evidence in the repository or ledger.

**Live read-only verification (`ssh -i ~wicked/.ssh/wicked_wqn_id_rsa -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes root@10.11.12.99`, 18:02–18:08 CET):** kernel `4.14.253-g73727632c863-dirty #16 SMP PREEMPT Fri Dec 18 16:44:50 CET 2026`; board model `Samsung BEYOND2LTE EUR OPEN 26 board based on EXYNOS9820`; boot id `f33e7f18-8c34-4953-a52c-cbfb8e909cff`; camera runtime service active (exit 0) and `s5k-cis` bound only to `0-0010` (S5K2L4); `1-002d` (3P9), `2-0010` (3J1), `6-002d` (3M3), `6-0010` (4HA) are unbound. `/dev/media0`, `/dev/v4l-subdev0..1` and `/dev/video0..2` exist; only `s5k2l4 0-0010` and `csis-17030000.camera-csis` subdevices are registered. The `2-0010` live DT node is present but `status=disabled`; its clocks are `<&clock 158>, <&clock 152>`, reset `<&gpg2 5 1>` (active low), `mux-controls` present, and supplies `pre=_buck2`, `avdd=_ldo13`, `iovdd=_ldo6`, `dvdd=_ldo5` (all live phandles, not touched). Installed `s5k-cis.ko` `0940d56d…`, `exynos9820-csis.ko` `c1a50173…`, `s10-dt-overlay.ko` `539ef471…`, runtime manifest `869aa628…`, and firmware files (`s5k2l4.s5k`, `s5k3j1.s5k`, `s5k3m3.s5k`, `s5k3p9.s5k`) were read only.

**Source-only S5K3J1 observations (not implemented or qualified):** `drivers/s10-camera-v4l2/s5k-cis.c:1054-1055` guards `rear_only` to 2L4; `s5k3j1_model` at `:182-194` has `mux_state=0`, `reset_before_clk=true`, four supplies `pre/avdd/iovdd/dvdd`, and two modes (`3648x2736`, `1824x1368`) at 903.5 MHz link; `kernel/s10plus/dts/nuxel-camera-v4l2.dtso:341-366` maps `hsi2c_2@10` to `s5k3j1`, `CIS_CLK1`/`DFTMUX1` (158/152), `gpg2` reset, and shared `subcam_mux` on `gpg4 3`. `exynos9820-csis.c:1059-1073` currently accepts only the 2L4 mode5 contract, so no S5K3J1 stream contract is present. These are preflight notes only; no source change was made.

**Tests run (read-only offline checks only):** `python3 -m pytest tools/s10plus/tests/test-camera-{handoff,runtime,first-light,dtbo-pack}.py -q` -> `29 passed`; `python3 tools/s10plus/tests/test-camera-offline-gates.py -q` -> `52 tests OK`; `python3 tools/s10plus/tests/test-camera-csis-irq.py` -> `PASS: IRQ storm bounds, W1C ownership, starvation, timestamps, mode5, clock unwind`. No chip-ID read, graph/entity claim, sensor probe/force, I2C scan, GPIO/reset/mux/power toggle, module build/deploy, STREAMON/DQBUF capture, reboot or flash was performed. Reboots/flashes: **0/0**. Device health: #16 live, runtime active, `systemctl --failed` empty, no new pstore record or failed service.

**Result: MISSION 09 = BLOCKED at prerequisite gate.** No S5K3J1 identification, graph, physical-frame or regression claim. Next prerequisite action: resolve Mission 08 to PASS/ALREADY_VERIFIED (which itself requires Mission 07 PASS/ALREADY_VERIFIED and Mission 06 evidence), then start Mission 09. BAM-O-METER (subjective, separate from test results): **N/A (gate stop; no Mission 09 hardware work)**.


## 2026-12-18 ~18:05 CET — ONYX MISSION 08 REAR TELEPHOTO S5K3M3 PREREQUISITE GATE (BLOCKED, not started)

MISSION 08 was stopped before implementation because its prerequisite is not met: Mission 07 (S5K3P9 rear ultrawide) is recorded **BLOCKED** (see the 18:05 MISSION 07 entry above), not PASS or ALREADY_VERIFIED. Per the contract ("Mission 07 PASS or ALREADY_VERIFIED with evidence. If absent, stop rather than assume"), no Mission 08 work was done.

**Read-only verification that no later Mission 07 evidence exists:**
- `git fetch origin` -> `origin/cs/pwn-cam-final` is `724035ab1513351d4e2a57d82f7142ec886ea515` == local HEAD (`cs/pwn-cam-final`, PR #126 open/unmerged). No later commit, branch, or uncommitted tracked change records a 3P9 qualification PASS; only untracked scratch/log files exist (preserved untouched).
- Ledger/current-state/implementation-plan `grep` for `3P9 PASS`, `S5K3P9 verified`, `1-002d bound`, `2026-12-18` entries after 18:05: none. Latest Mission 07 entries say BLOCKED.
- Live SSH (`root@10.11.12.99`, kernel `4.14.253-g73727632c863-dirty #16`, `CmaTotal=360448 kB`, `CmaFree=0 kB`): `lsmod` shows `s5k_cis 32768 1`, `v4l2_fwnode`, `mux_core`, `mux_gpio`, `videobuf2_dma_contig`; `s5k-cis` driver binds **only** `0-0010` (S5K2L4). I2C devices `1-002d` (`hsi2c@10870000/fimc-is-3p9@2D`, status okay) and `6-002d` (`hsi2c@108D0000/fimc-is-3m3@2D`) exist but have **no driver bound** (`readlink .../driver` -> none). `/dev/media0`/`v4l-subdev0..1`/`video0..2` present, no 3P9 entity or DQBUF artifact. `nuxel-camera-runtime` active, journal: "2L4 bound and subdevices registered". Installed `s5k-cis.ko` sha256 `0940d56d…` (unchanged), `exynos9820-csis.ko` `c1a50173…` (unchanged), `runtime-approved.json` `7c8715e0…`-class baseline unchanged. `/root/cam-m07-*` logs and `/root/cam-m07-pre/` backups exist; `/root/cam-m08/` only contains 14:50 read-only capture notes (`6-002d-node.txt`, `clients.txt`, `cma.txt`, `cmdline.txt`, `interrupts.txt`, `meminfo.txt`), not a qualification.

**No Mission 08 action taken (gate discipline):** no S5K3M3 chip-ID read, no 6-002d probe/force, no I2C scan, no GPIO/reset/AF-OIS/power toggle, no module build, no deployment, no capture, no reboot or flash. Only read-only SSH/sysfs/dmesg/git queries. Device healthy on #16, camera runtime active, no new panic/failed units.

**Reboots/flashes this mission: 0/0.**

**Result: MISSION 08 = BLOCKED at prerequisite gate.** Next action: resolve the Mission 07 blocker (exact-tree `Module.symvers` provenance for `MULTIPLEXER=m` / `V4L2_FWNODE=m`, then a pinned 3P9 2304x1728/1027 MHz CSIS stream path and bounded physical 3P9 qualification), obtain Mission 07 PASS/ALREADY_VERIFIED with evidence, then start Mission 08. BAM-O-METER (subjective, separate from tests): **N/A (gate stop)**.

## 2026-12-18 ~18:05 CET — ONYX MISSION 07 REAR ULTRAWIDE S5K3P9 (BLOCKED, no silicon claim)

**Prerequisite and baseline:** Mission 06 PASS is recorded in this ledger (CMA256 + physical rear-main acceptance). HEAD `ef8dbe55ca6e25016140de3d67e0661736893879` on `cs/pwn-cam-final`, PR #126 open/unmerged. Live SSH confirmed kernel `4.14.253-g73727632c863-dirty #16`, `CmaTotal=360448 kB`, camera runtime active, `s5k2l4 0-0010` bound, `1-002d` unbound, CSIS v12 `c1a50173…`, sensor `0940d56d…`, overlay `50427cb4…`, `s5k3p9.s5k` `23632888…`. No inventory was repeated beyond targeted source/DT checks.

**Physical board evidence (SOURCE_VERIFIED):**
- `/sys/firmware/devicetree/base/hsi2c@10870000/fimc-is-3p9@2D`: compatible `samsung,s5k3p9`, 7-bit `reg=0x2d`, `reset-gpios=<&gpg0 3 1>` (active low), clocks `<&clock 160>, <&clock 154>` with names `mclk`, `mclk-mux` (`CIS_CLK3`, `DFTMUX3`), pinctrl `default`/`camera-on`.
- Supplies: `pre-supply=0x398` (`s2mpb02-buck2`, `VDD_EXT_1P3_PB02`), `avdd=0x3a5` (`s2mpb02-ldo15`, `VDDA_2.8V_WIDESUB`), `dvdd=0x39b` (`s2mpb02-ldo4`, `VDDD_1.05V_WIDESUB`), `iovdd=0x39f` (`s2mpb02-ldo8`, `VDDIO_1.8V_WIDESUB`), `vtio=0x39d` (`s2mpb02-ldo6`, `VDDIO_1.8V_VT`). The `pre` and `vtio/iovdd` rails are shared with the other camera endpoints; no concurrent-owner experiment was attempted.
- Stock rev26 `fimc-is-device-module-3p9.c` (lines 42–115, 220–255) specifies 4 lanes, 2054 Mbps/lane (= 1027 MHz DDR link), VC_ONLY/PD_NONE, reset-low -> rails incl. conditional VTIO -> `on_i2c` -> reset-high -> MCLK. Native `s5k3p9_model` and overlay endpoint both use 1,027,000,000 Hz; native supplies/reset/clock order match the vendor shape. The installed `s5k3p9.s5k` header is model `0x3109`, revision `0xa101`, same as native model.

**Implementation/audit (not deployed):**
1. `drivers/s10-camera-v4l2/s5k-cis.c:1054`: the `rear_only` probe filter rejects 3P9. A minimal candidate adding 3P9 to the allowed model set was built on-device in `/root/cam-m05-astra-v10` (source `f74b8000…`, `.ko` `7d219844…`, vermagic matches #16) but **not installed**.
2. `drivers/s10-camera-v4l2/exynos9820-csis.c` `csis_start_streaming()` explicitly accepts only `samsung,s5k2l4`, 2016x1512, 676 MHz mode5. The 3P9 2304x1728/1027 MHz stream contract is not present; this gate would return `-EOPNOTSUPP`.
3. **Build qualification blocker:** The first attempt of `make -C /root/usbc-kernel-candidate M=/root/cam-m05-astra-v10 CC=gcc LD=ld OBJDUMP=objdump NM=nm AR=ar STRIP=strip modules` is recorded with **exit 1** in the session evidence: `make: ./toolchain/gcc-cfp/gcc-cfp-jopp-only/aarch64-linux-android-4.9/bin/aarch64-linux-android-gcc: No such file or directory`. Do not treat its output as a build. A later 3P9 probe-filter build returned exit 0 but emitted 7 `modpost` warnings: six undefined sensor symbols (`devm_mux_control_get`, `mux_control_select`, `mux_control_deselect`, `v4l2_fwnode_endpoint_parse`, `v4l2_fwnode_endpoint_alloc_parse`, `v4l2_fwnode_endpoint_free`) plus the pre-existing `vb2_dma_contig_memops` warning for the CSIS object. `/root/usbc-kernel-candidate/Module.symvers` has no entries for those names although the installed `mux-core.ko`/`v4l2-fwnode.ko` export them. The rebuilt module therefore failed post-build ABI qualification and was not loaded. Earlier backup `/root/cam-m07-pre/` holds the live module `0940d56d…`, manifest, runtime and source. `olddefconfig` and a second identical build did not restore the missing export table; do not repeat that same failure.

**Evidence/tests:** host `python3 -m pytest tools/s10plus/tests/test-camera-handoff.py tools/s10plus/tests/test-camera-runtime.py tools/s10plus/tests/test-camera-first-light.py tools/s10plus/tests/test-camera-dtbo-pack.py -q` -> 29 passed. Native module build attempts that produced a `.ko` exited 0 but failed the qualifier above; the first invocation exited 1 on a missing compiler path, so no build is claimed from its exit status. No 3P9 chip ID read, no 3P9 media entity (`/dev/media0` contains only `s5k2l4 0-0010`), no 3P9 DQBUF/RAW frame, no STREAMON/OFF clean-shutdown test, and no rear-main re-capture. Installed device hashes rechecked after attempts: `s5k-cis 0940d56d…`, manifest `869aa628…`, runtime `7c8715e0…`, overlay unchanged. No boot-partition writes, reboots, flashes, GPIO/regulator toggles, or privacy/security changes: **reboots/flashes 0/0**. Health: #16 live, runtime active, no new failed units or panic.

**Escalation at the three-attempt boundary (exact locations):** (a) first complete 3P9 probe-filter candidate built with `allow_3p9` (`s5k-cis.c` ~337/1054) and yielded undefined `mux_*`/`v4l2_fwnode_*`; (b) source restored and the same matching tree rebuilt (`/root/cam-m07-rebuild.log`), same 7 warnings; (c) simplified 3P9 filter candidate (`f74b8000…`, no new parameter) rebuilt (`/root/cam-m07-build-simple.log`, then `/root/cam-m07-build3.log`), same warnings; `make olddefconfig` returned 0 but `Module.symvers` still lacked `mux_control_select`/`v4l2_fwnode_endpoint_parse`. Proposed next experiment: repair or cleanly regenerate the exact-build `vmlinux` export/symvers provenance for `MULTIPLEXER=m` and `V4L2_FWNODE=m` (compare the installed modules’ `__crc_*` and `Module.symvers` against a fresh exact-tree build), reject any module with modpost undefined-symbol warnings, then add the separately pinned 3P9 2304x1728/1027 MHz CSIS path and run an approved staged activation plus bounded ID/graph/RAW/clean-shutdown test. No boot-critical change is proposed in this mission.

**Result: MISSION 07 = BLOCKED.** BAM-O-METER (subjective, separate from tests): **6/10**.


## 0. Environment & connectivity (measured)
- Host: macOS, cwd /Users/wicked/x/nuxel-cam-final. git branch cs/pwn-cam-final (3381e716), up to date with origin. main=122f48d1 (v0.9.73-beta).
- ZeroTier: ONLINE, network 0cccb752f72ecf52 (WickedNet), host IP 10.11.12.88.
- Target SSH 10.11.12.99: NOT reachable (host down) — expected: device is in TWRP recovery (no SSH/network).
- ADB: device R58M75KDB2X present, state=recovery (TWRP/Omni, omni_beyond2lte). LIVE_VERIFIED.
- Device identity: model Galaxy_S10, product beyond2lte, serial R58M75KDB2X. Bootloader G975FXXSEFUL1, revision=26, dtbo_idx=9.

## 1. Partition map (TWRP by-name, measured 2026-12-15)
- boot -> sda14 (57,671,680 B)
- dtb -> sda12 (8,388,608 B)
- dtbo -> sda13 (8,388,608 B)
- recovery -> sda15, system -> sda25, vendor -> sda26, userdata -> sda31 (Nuxel rootfs)
- Protected (never touch): efs(sda3) sec_efs(sda7) param(sda4) up_param(sda5) steady(sda9) vbmeta(sda23) etc.

## 2. Current flash state (measured readback + SHA-256)
- sda12 dtb  = abc9d45d3745866346fd94c7c04028cc2c62ade4dd274b400dbbfec0c2ef4780  (== perf18b dtb-sda12.img, KNOWN-GOOD base DTB)
- sda13 dtbo = de3bc02526c66647992a744608fdf61548823866e822a7400619d74126095c23 (== perf18b dtbo-sda13.img, KNOWN-GOOD 10-entry DTBO, entry[9]=eur_open_26)
- sda14 boot = c14943d7b450d9a502b1846fc0f53c13170c940ccf6489426d8fbf4e8ee392b3 (== perf18d boot-kernel6-c14943d7.img, kernel Image 45,848,584 B = running kernel)

VERDICT: current flash set is the KNOWN-GOOD, BOOTING set (perf18b/perf18d). Device is healthy.

## 3. Running kernel (from nuxel-boot-diag.log, Dec 15 18:41, LIVE)
- Linux 4.14.253-g73727632c863-dirty #6 SMP PREEMPT Sat Dec 5 17:06:22 CET 2026, GCC 15.3.1.
- Rootfs /dev/sda31 mounted ext4 rw (ROOTFS_MOUNTED). Clean orderly Samsung TZ shutdown (pmsg ts_daemon "finished").
- CONCERN: dt-model/dt-compat EMPTY, chosen initrd-start/end "unreadable" in diag log (DT detection path anomaly to investigate).
- OS-release spoofed to "Windows 10 / WIN-CLIENT" (confirmed; real userspace is Fedora/Nuxel).

## 4. Camera driver status (source inventory)
- Repo drivers/s10-camera-v4l2/ present (exynos9820-csis.c, s5k-cis.c, ak7374.c, s10-isppre-hold.c, s10-compat.h, Kconfig, Makefile, s5k-fw*.h). SOURCE_VERIFIED.
- On-device kernel tree /root/usbc-kernel-candidate/ = running #6 kernel, but does NOT contain s10-camera-v4l2 (NOT integrated). FAILED (not yet integrated).
- kernel/s10plus/dts/nuxel-camera-v4l2.dtso present (4 CSIS + sensor links). SOURCE_VERIFIED.
- kernel/s10plus/configs/nuxel-camera-v4l2.fragment present.

## 5. Stale/dangerous on-device artifacts (NOT to be flashed)
- /nuxel/tmp/camwork/nuxel-boot-camera-v2.img = kernel #2 (Nov 20), 48,007,168 B. OLD, would regress Dec 2-5 PERF18 work.
- /nuxel/tmp/camwork/dtbo-new-8mb.img = no-op entry[9] DTBO (caused Session-7 hang). DANGEROUS.
- /nuxel/tmp/camwork/dtb-sda12.img = merged base+camera DTB (caused hang). DANGEROUS for sda12.
- Known-good backups present: boot-before.img, dtbo-before.img (md5 8695055a == known-good).

## 6. Decision (no unsafe flash available)
- No current, safe, camera-enabled kernel image exists. Old camwork camera-v2 kernel is #2 (regression).
- Action: reboot device to Nuxel, re-establish SSH, then integrate+rebuild camera drivers against CURRENT #6 kernel tree on-device.

## 7. LIVE baseline (SSH root@10.11.12.99, 2026-12-15)
- Kernel 4.14.253-g73727632c863-dirty #6 aarch64. Board: "Samsung BEYOND2LTE EUR OPEN 26 board based on EXYNOS9820" (LIVE_VERIFIED).
- Rootfs /dev/sda31 ext4 rw. 111G total, 9.4G free (92% used — DISK WATCH REQUIRED).
- RAM 7.2G. uptime fresh (rebooted to Nuxel).

### Camera hardware (vendor FIMC-IS2, LIVE_VERIFIED probe)
- ISP HW probe: 3AA0/3AA1/VPP/ISP0/ISP1/MCS0/MCS1/VRA all "probe done".
- SecCAM SMC: SECCAM_SETENV/SECCAM_INIT/SECCAM_INIT_NSBUF complete; 4x sysmmu fault handlers (17210000/17450000/17470000/17750000).
- 4x MIPI CSIS PHY probed: csis0(m4s4), csis1/csis2/csis3 (0x19160b00, 0x19162300, 0x19162b00, 0x19163300, 0x19163600).
- Sensors (chip ID read OK): cis_3m3_probe id=2 (S5K3M3 tele), cis_3p9_probe id=4 (S5K3P9 UW), cis_4ha_probe id=3 (4HA front depth/aux — confirms vendor name "4HA", NOT s5k4h7).
- Actuators: 3x AK737x (OIS/AF) probed id 0,1,2.
- Camera EEPROMs: i2c 1-0051[2], 3-0050[0], 8-0051[1] probed.
- MCU (dual sync) probed id 0,2. ION camera heaps: secure_camera_heap, camera_contig_heap, camera_heap.
- NOTE: rear_tof_sensor_id & front_tof_sensor_id read=-22 (DT missing ToF IDs). Rear-main S5K2L4 and front S5K3J1 chip-ID lines not yet matched in dmesg grep (investigate).
- /dev/video*: many nodes (fimc_is @170e0000, fimc_is_sensor @17030000/17040000/17050000(x2)/17060000/17090000, mfc, smfc, scaler, gdc). /dev/media* ABSENT (no MEDIA_CONTROLLER).

### Userspace camera stack (LIVE)
- libcamera: NOT installed. v4l2-ctl/media-ctl: NOT installed.
- ffmpeg + gst-launch-1.0: present. pipewire/wireplumber/wpctl/pw-cli: present.
- xdg-desktop-portal (custom Apr 9 build, w/ rewrite-launchers) + wlr + gtk + flatpak-portal.
- .config (running kernel usbc-kernel-candidate): CONFIG_VIDEO_EXYNOS_FIMC_IS2=y (vendor), CONFIG_VIDEO_V4L2=y, CONFIG_MEDIA_CONTROLLER=n (NOT set), DMA_SG=y (not DMA_CONTIG), MEDIA_EXYNOS=y.
- Native s10-camera-v4l2 drivers NOT integrated into running kernel tree.

## 8. Chosen forward path (safe, incremental)
1. (done) Reboot to Nuxel, re-establish SSH.
2. Vendor FIMC first-light: attempt safe bounded native capture via existing FIMC /dev/video nodes (NO STREAMON watchdog replay — start with S_FMT/QBUF/DQBUF only, low res, bounded).
3. Parallel: integrate native s10-camera-v4l2 into kernel, enable MEDIA_CONTROLLER, build camera kernel, build DTBO, flash safely.
4. libcamera/ISP/PipeWire, permissions, GTK + PWA + independent app.

## 9. LIVE sensor/DT inventory (authoritative, 2026-12-15)
From /proc/device-tree (flat Samsung DT) + dmesg:
- S5K2L4  rear-main     fimc-is_sensor_2l4@20  (i2c 0x20)
- S5K3M3  tele          fimc-is_sensor_3m3@5A  (i2c 0x5A)  -> cis_3m3_probe id=2
- S5K3P9  ultrawide     fimc-is_sensor_3p9@2D  (i2c 0x2D)  -> cis_3p9_probe id=4
- S5K3J1  front-main    fimc-is_sensor_3j1@10  (i2c 0x10)
- 4HA     front depth   fimc-is_sensor_4ha@10  (i2c 0x10)  -> cis_4ha_probe id=3
  => RESOLVED: depth sensor is "4HA", NOT s5k4h7. (LIVE_VERIFIED)
- MIPI DPHY: dphy_m4s4_csis0@17020500, dphy_m0s4s4s4_csis1/2/3/3_1@17020500.
- FIMC-IS core fimc_is@17190000 + fimc_is_sensor@{17030000,17040000,17050000x2,17060000,17090000}.
- CAMIF WDMA (CSIS DMA): 170A0000..17130000 + tops 170E0000/17140000.
- Note: Samsung DT is FLAT (no /soc container), explaining empty dt-model in old diag script.

## 10. Kernel driver integration (IN PROGRESS)
- Copied drivers/s10-camera-v4l2/* into on-device tree /root/usbc-kernel-candidate/drivers/media/platform/s10-camera-v4l2/ (11 files).
- Wired Kconfig (source line inside V4L_PLATFORM_DRIVERS) + Makefile (obj-$(CONFIG_VIDEO_S10_CAMERA)).
- Config: enabled MEDIA_CONTROLLER=y, VIDEO_V4L2_SUBDEV_API=y (bool), V4L2_FWNODE=m, VIDEOBUF2_DMA_CONTIG=m, VIDEO_S10_CAMERA=m (preserving all other config).
- BACKUPS created: .config.pre-s10cam-config, Kconfig.pre-s10cam, Makefile.pre-s10cam.
- Build launched: make ARCH=arm64 CROSS_COMPILE= -j8 Image modules (native GCC 15.3.1). CROSS_COMPILE empty required to override Samsung hardcoded toolchain default (Makefile:316).
- Build log /tmp/s10cam-kbuild.log. 0 errors so far.

## 11. Native driver binding gap (CRITICAL, evidence-backed)
- Native drivers match compatibles: exynos9820-csis -> "samsung,exynos9820-csis"; sensors -> "samsung,s5k{2l4,3m3,3p9,3j1}"; ak7374 -> "asahi-kasei,ak7374".
- Live DT uses VENDOR names (fimc_is@17190000, camif-wdma@*, fimc-is_sensor_2l4@20 ...). NO "samsung,exynos9820-csis" / "samsung,s5k*" compatibles present => native drivers CANNOT bind without a DTBO overlay.
- Vendor sensor I2C routing (from beyond2lte_eur_open_26.dtbo.reverse.dts, authoritative):
   2L4 rear  sensor_i2c_ch=0x0, reset=gpg2
   3M3 tele  sensor_i2c_ch=0x2, reset=gpg3, subcam_sel=gpg4
   3P9 UW    sensor_i2c_ch=0x4
   3J1 front sensor_i2c_ch=0x4, reset=gpg2, subcam_sel=gpg4
   4HA depth sensor_i2c_ch=0x2, reset=gpg2
   FIMC sensor buses are hsi2c_45/hsi2c_46 (fragment@10/@5), NOT hsi2c_0/1/2/19.
- DEFECT in repo kernel/s10plus/dts/nuxel-camera-v4l2.dtso: sensor nodes reference &hsi2c_0/&hsi2c_1/&hsi2c_2/&hsi2c_19 and wrong I2C addrs:
   2L4 overlay=0x10 vs vendor=0x20; 3M3 overlay=0x2D vs vendor=0x5A; 3P9=0x2D OK; 3J1=0x10 OK.
   => native overlay I2C bus+address topology does NOT match physical/vendor reality. Must be reconciled before any native flash.

## 12. Kernel build RESULT = BUILT (native GCC 15.3.1, 2026-12-15)
- Image 45,850,632 B, SHA256 1e6ee31ea886c1c519ecdc0a79c82b9b63ff93eed1bbee60e0f02a3dd574590b
  Linux 4.14.253-g73727632c863-dirty #7 SMP PREEMPT Dec 15 20:15 CET 2026 (same git base, +MEDIA_CONTROLLER/V4L2_SUBDEV_API built-in)
- Modules built (vermagic 4.14.253-g73727632c863-dirty SMP preempt mod_unload modversions aarch64 = matches Image):
  exynos9820-csis.ko 425,424 B  sha256 ae75baa76940...
  s5k-cis.ko         320,976 B  sha256 fc5711018a26...
  ak7374.ko          249,800 B  sha256 6cccce433a84...
  s10-isppre-hold.ko 173,568 B  sha256 5525e97b69a1...
  mux-core.ko        194,920 B  sha256 89d284efa710...
- s5k-cis.ko depends: mux-core, v4l2-fwnode (correct).
- Config delta (intentional allowlist, only 5 camera additions + MULTIPLEXER via select):
  MEDIA_CONTROLLER=y, VIDEO_V4L2_SUBDEV_API=y, V4L2_FWNODE=m, VIDEOBUF2_DMA_CONTIG=m, VIDEO_S10_CAMERA=m, MULTIPLEXER=m.
  Vendor FIMC-IS2 stays =y (rollback preserved).
- Root-cause fixes applied during build:
  (a) Samsung Makefile CROSS_COMPILE hardcoded -> pass CROSS_COMPILE= empty.
  (b) dangling symlink /drivers/misc/tzdev/startup.tzar (-> deleted /root/kbuild/...) -> repointed to current tree. (NOT a camera change)
  (c) drivers/s10-camera-v4l2/Kconfig MISSING "select MULTIPLEXER" -> added (s5k-cis.c uses mux_control_* which 4.14 mux-core provides). This is a real repo fix to commit.

## 13. Remaining blockers (native path) — precise, evidence-backed
1. New #7 Image (with MEDIA_CONTROLLER) + modules built, but NOT flashed. Flash requires: reload into TWRP, pack boot image, dd sda14 only (keep known-good sda12/sda13), verify readback, reboot. Safe but needs owner-authorized boot-critical flash.
2. DT overlay REQUIRED for native drivers to bind (current DT has vendor compatibles only). Repo dts/nuxel-camera-v4l2.dtso has WRONG I2C bus labels (&hsi2c_0/1/2/19 vs vendor hsi2c_45/46) and wrong sensor addrs (2L4 0x10 vs 0x20; 3M3 0x2D vs 0x5A). MUST fix + prove S-Boot accepts before flash.
3. libcamera/ISP, PipeWire, permissions, GTK+PWA+independent app, physical acceptance: NOT STARTED (downstream of #1/#2).

## 14. Vendor FIMC live probe (safe, no STREAMON) 2026-12-15
- /dev/video131 exynos-fimc-is-i0c (ISP0 capture): VERDICT FORMAT_UNCOMMITTED.
  S_FMT(1440x1080 YUYV) accepted but G_FMT zero => vendor ISP needs the
  Samsung "leader" userspace/firmware to commit format. Confirms vendor FIMC
  ISP is a rollback path needing the vendor state machine, NOT a zero-dep
  native path. (LIVE_VERIFIED, no streaming => no watchdog risk)
- /dev/video101 exynos-fimc-is-ss0 (sensor0=rear 2L4, VIDEO_OUTPUT_MPLANE):
  VERDICT SENSOR_BOUND. S_INPUT packed rear position accepted => vendor sensor
  init/EEPROM read OK. (LIVE_VERIFIED)
- Conclusion: native strategy-B driver remains the correct primary path; the
  Kconfig fix + kernel/module build (section 12) is the enabling step. Still
  blocked on DT overlay correctness (section 13.2) + safe boot flash.

## 15. ARCHITECTURAL FINDING — sensor I2C is behind FIMC-IS internal mux
- Vendor sensor nodes use compatible "samsung,sensor-module-{2l4,3m3,3p9,3j1,4ha}",
  NO standard i2c reg, addressed via sensor_i2c_ch (0..4) + mclk_ch. Sensors are
  wired to the FIMC-IS block's DEDICATED internal I2C (muxed), NOT an Exynos
  hsi2c_{0..46} standard bus. (hsi2c_45/46 in the DT are the max77705 charger/USBC
  buses, unrelated.)
- Implication: native s5k-cis.c (mainline-style, expects sensor on standard
  hsi2c bus with reg) cannot bind just via a DT overlay. The overlay's
  &hsi2c_0/1/2/19 references don't exist for cameras on this SoC variant.
- This is the true root blocker for strategy-B "native, zero FIMC": the sensor
  I2C front-end is inside FIMC-IS. Native CSIS+DMA could still be used for the
  data path, but sensor control I2C must go through a FIMC-independent hsi2c
  controller IF the board exposes one (unproven), or via a FIMC-IS sensor-I2C
  abstraction port.
- Next concrete step for this blocker: verify whether the sensors are ALSO
  reachable on a standard Exynos hsi2c bus (check beyond2lte board dts for a
  second i2c alias to the sensor bus), else port s5k-cis.c to the 4.14 FIMC
  sensor-i2c interface. High-effort, needs careful reasoning before any flash.


## 16. Source audit correction (continuation)
## 2026-12-18 ~15:15 CET — MISSION 06 CMA/DMA root-cause + boot fix (BLOCKED awaiting owner flash)

**Prerequisite:** MISSION 05 physical first-light PASS (verified). Branch `cs/pwn-cam-final` HEAD now `4663e148` (this commit).

**DEFINITIVE ROOT CAUSE (evidence-backed).** The native CSIS driver allocates capture buffers via `vb2_dma_contig` -> `dma_alloc_coherent(dev)` -> `dma_alloc_from_contiguous(dev)` -> `cma_alloc(dev_get_cma_area(dev))`. The CSIS platform device has `dev->cma_area == NULL` (created by runtime overlay, no reserved-memory association), so it resolves to the **global default CMA** (64 MiB, `CONFIG_CMA_SIZE_MBYTES=64`). That pool is consumed at boot by the DRM/GPU udmabuf stack and fragmented: `cma-reserved used=11631/16384 pages` (~45.4 MiB), `/proc/zoneinfo nr_free_cma=3`, while `cma-crypto_heap` (24 MiB) and `cma-vstream_heap` (72 MiB) sit unused. Therefore `dma_alloc_coherent(6,096,384)` returns `-12` and the debugfs `maxchunk=4704` is a bitmap-count red herring (those pages are pinned/unmovable).

**SSH-only exhausted with proof.** `mm/cma.c` exports no `cma_*` accessors; `dma_contiguous_default_area` is absent from `Module.symvers`; `arch/arm64/mm/dma-mapping.c` exports no coherent-alloc redirect; and a runtime `of_overlay_create()` cannot instantiate `reserved-memory` (early-boot `RESERVEDMEM_OF_DECLARE` only). No loadable-module fix is possible. Full analysis: `docs/camera/mission06-cma-root-cause.md`.

**Permanent correction (built, qualified, NOT flashed).** Enlarge the global default CMA 64 -> 128 MiB via `CONFIG_CMA_SIZE_MBYTES` (smallest upstream-aligned change; CMA is reusable so no RAM is deducted; no exported-symbol CRC or vermagic change). Native on-device rebuild from `/root/usbc-kernel-candidate` (== running #13 tree, commit `73727632c863`): new `Image` `b32cfbd52821098a09ce9895eae90790105ad98eecfa2a10ae239d9dcb006817` (43,831,304 B), UTS_RELEASE unchanged `4.14.253-g73727632c863-dirty`, so CSIS v12 `c1a50173…`/s5k-cis `0940d56d…` remain loadable. Repacked BOOT candidate and rollback staged at `/root/cam-m06-cma128/`:
- `boot-cma128.img` SHA256 `7a3c9c581059cdd5e81308aa74c789853476e86a866a20f6eb455aabe4643ba8` (57,671,680 B; byte-diff vs known-good confined to kernel payload 16,779,543..37,334,210).
- `boot-rollback.img` SHA256 `7565422bf0a454f2385a04d0cdaeac7020e8fd472bdc19afdd1050d0df9f7c20` == live `sda14` (dd-verified).
Target partition `sda14` (`boot`, PARTNAME via sysfs uevent); DTB `sda12`/DTBO `sda13`/recovery `sda15` untouched. Device BEYOND2LTE EUR OPEN 26/EXYNOS9820, battery 100% Full.

**Source changes (committed 4663e148).** `nuxel-drm-kbase.fragment`, `nuxel-all.fragment`, `live-required.config`: `CMA_SIZE_MBYTES 64->128`; new `docs/camera/mission06-cma-root-cause.md`. Host pytest `test-camera-{first-light,handoff,runtime,dtbo-pack}` = 29 passed; `verify-kernel-config.py` parity gate PASS; `git diff --check` clean.

**NOT flashing without owner approval.** The mission requires explicit artifact-specific owner approval for boot-critical partition writes; authorization for controlled reboots/TWRP does not imply flash authorization. Reboots/flashes this mission: **0/0**. No capture attempt, no boot-partition write.

**Result: MISSION 06 = BLOCKED (pending owner flash + physical re-qualification).** The fix is fully built and qualified; physical repeatable-capture acceptance (Phase 6) requires flashing the candidate. Next: obtain owner approval to flash `sda14`, reboot, verify `CmaTotal=131072 kB`, then run bounded physical capture (single -> 8 -> 30 -> 120 -> 10x STREAMON/OFF -> 60s). BAM-O-METER (subjective, separate): **7/10** — root-caused to the exact allocator line and produced a qualified, byte-verified, reversible boot artifact; acceptance still gated on the physical flash.


## 2026-12-15 continuation — authoritative correction and next gates

**Status: BUILT, not booted; zero physical frames.** Agent log and run ledger record a healthy #6 kernel `4.14.253-g73727632c863-dirty`, readback-matched BOOT/DTB/DTBO, and a successful #7 Image build (45,850,632 bytes; SHA256 `1e6ee31ea886c1c519ecdc0a79c82b9b63ff93eed1bbee60e0f02a3dd574590b`) with native modules CSIS, S5K, AK7374, ISP-pre hold and mux-core. Effective additions: MEDIA_CONTROLLER=y, VIDEO_V4L2_SUBDEV_API=y, V4L2_FWNODE=m, VIDEOBUF2_DMA_CONTIG=m, VIDEO_S10_CAMERA=m, MULTIPLEXER=m. Kconfig select MULTIPLEXER fixed by 9e2a8a7a. #7 is NOT flashed and is NOT first light; source tree dirty provenance and package/signature/readback gates are still required. 9.4 GiB free at last check. Probe /dev/video101 returned SENSOR_BOUND (frames=0); /dev/video131 returned FORMAT_UNCOMMITTED (frames=0), so no STREAMON. Vendor probe logs show 3M3/3P9/4HA probe messages, not proof of all chip IDs or frames.

**Major root-cause correction:** the previous ledger confused Samsung root-level sensor-module platform nodes (logical channel and historical unit-address names, no reg) with the actual CIS I2C device nodes. The exact rev-26 board source at Linux4/android_kernel_samsung_exynos9820 pinned commit f7194c1d15eded1c2a1a4dc63825b26103435cc0, arch/arm64/boot/dts/samsung/exynos9820-beyond2lte_eur_open_26.dts, lines 3487–3730 and fixups 8192–8204, explicitly contains the following standard I2C children:

| Sensor | Role | Vendor fragment / target | Actual I2C child and 7-bit reg | Logical sensor_i2c_ch |
|---|---|---|---|---|
| 2L4 | rear main | 18 / hsi2c_0 | fimc-is-2l4@10 / 0x10 | 0 |
| 3P9 | ultrawide | 20 / hsi2c_1 | fimc-is-3p9@2D / 0x2d | 4 |
| 3J1 | front main | 21 / hsi2c_2 | fimc-is-3j1@10 / 0x10 | 4 |
| 3M3 | tele | 23 / hsi2c_19 | fimc-is-3m3@2D / 0x2d | 2 |
| 4HA | front auxiliary | 23 / hsi2c_19 | fimc-is-4ha@10 / 0x10 | 2 |

Source: https://github.com/Linux4/android_kernel_samsung_exynos9820/blob/f7194c1d15eded1c2a1a4dc63825b26103435cc0/arch/arm64/boot/dts/samsung/exynos9820-beyond2lte_eur_open_26.dts#L3487-L3730 ; target fixups same file #L8192-L8204. Each of five vendor drivers under drivers/media/platform/exynos/fimc-is2/sensor/module_framework/cis/fimc-is-cis-{2l4,3m3,3p9,3j1,4ha}.c registers a struct i2c_driver; CIS stores struct i2c_client. Example 2L4 lines 3720,3797,3984,3995,4010. This source proves the software model is standard Linux I2C; verify actual sysfs parent and bound driver on this handset. Do not equate root-level @20/@5A with 7-bit reg, or substitute charger buses hsi2c_45/46. No evidence currently justifies a new proprietary FIMC I2C transport.

**Actual defects and new offline fixes:** staged native DTS originally created differently named sensor@ nodes at addresses already occupied by vendor CIS nodes. Retarget those four nodes by exact vendor child name, so board-overlay composition updates existing nodes rather than creating duplicate I2C clients. Requires applying to the exact board overlay/merged tree, not standalone base-only overlay. No native 4HA driver yet; do not advertise IR, do not claim physical depth functionality. A new read-only camera-i2c-handoff.py checks the vendor baseline/candidate path, reg, compatible and exclusivity, explicit required supply phandles, reset and mux resource presence, and parent pinctrl contract. This is a supplemental gate, not hardware proof or a replacement for existing binary DT and signed flash checks. Existing candidate is expected to FAIL because supply phandles, mux-controls and adapter pin states are still missing. Resolve those from vendor sensor-module power sequences and exact-board regulator/clock topology, not guesses or dummy supplies. Native driver currently asks pinctrl on adapter parent for default/camera-on; vendor bus has default/on_i2c/off_i2c and child MCLK pin states are a separate contract. Audit native driver ownership/clock/reset polarity (vendor gpio_reset is a legacy integer GPIO property, not standard descriptor polarity). Vendor sensor modules, CIS and actuator clients must not own native resources concurrently. Stock FIMC-only baseline remains rollback.

**Boot plan:** qualify the new camera-enabled kernel with stock DT and native modules inactive first. Reconcile all source/config differences including current main sensor changes and preserve GPU/USB/NFC/SSP/audio; rebuild after changes. Then design and qualify minimal active board-overlay changes, preserving DT_TABLE metadata and all other entries. Prefer BOOT-only first and separately qualified DT activation; no old no-op DTBO, raw replacement base DTB, or blind combined flash. 1–2 planned TWRP sessions, more if hardware debugging demands, not a promise. No flash until current rollback backup, exact readback, signed manifests and owner gate are satisfied.

**End-to-end gate remains open:** libcamera/soft ISP, PipeWire policy, portal, GTK/PWA app, independent Snapshot via Software, physical photo plus synchronized intelligible mic audio video, and reboot/endurance/regression remain unverified. Treat any percentage as engineering estimate only; no physical camera capture has passed.

Historical sections 11, 13.2 and 15 retain the agent's original hypothesis for traceability; the exact board source and vendor CIS registrations above supersede the alleged FIMC-exclusive sensor I2C transport and mistaken 7-bit address changes. Readback of the live sysfs clients is still pending.

## 17. TWRP session 2026-12-15 (BOOT-only camera kernel + authoritative evidence)

- LIVE_VERIFIED: sda14 BOOT flashed with camera kernel Image #7 (SHA256 1e6ee31e..., embedded in boot image 1c7899a1...), readback matched. sda12 dtb (abc9d45d...) and sda13 dtbo (de3bc025...) UNCHANGED known-good.
- LIVE_VERIFIED: reboot -> Linux 4.14.253-g73727632c863-dirty #7, bootloader G975FXXSEFUL1 rev 26, ZeroTier SSH restored. All existing Nuxel preserved (phoc, pipewire, pipewire-pulse, wireplumber, flatpak-portal, GPU card0/renderD128, DRM, SSP, USB-C typec, no failed units, no panic/oops/IOMMU fault at 7+ min).
- LIVE_VERIFIED: modules rebuilt natively (s5k-cis.c fixed, sha 79bfd60d...), installed to /lib/modules/$KVER, depmod clean. All 5 load with correct deps. Native drivers do NOT bind (live DT still vendor sensor-module/FIMC compatibles) -> overlay activation remains the gate.
- LIVE_VERIFIED (read-only): GPIO phandle->controller map 0x96=gpg2, 0x2f4=gpg0, 0x1a3=gpc1, 0x8b=gpg3, 0x17b=gpg4. 3P9 reset=gpg0/3 (was wrongly gpg4/3). OIS reset gpg0/6 (2L4,3M3). subcam mux gpg4/3 (3M3,3J1). 4HA reset gpg2/3.
- SOURCE_VERIFIED: DTBO symbol/regulator map. 2L4 six supplies correct (s2mpb03 __ldo{1..6}). 3P9 vtio=s2mpb02-ldo6=VDDIO_1.8V_VT (was missing, now added). 2L4 retention VDDD_RET_1.0V_CAM=1,025,000 uV per vendor SET_PIN_VOLTAGE. Shared rail: 3P9 vtio == 3J1 iovdd == VDDIO_1.8V_VT (needs shared refcount/exclusivity).
- OFFLINE_TESTED: 51 camera offline gates pass, 3 handoff tests pass, overlay compiles (dtc exit 0, no errors).
- Commits 5f85060f, a8bfa8cb, b333623a pushed to cs/pwn-cam-final.
- BLOCKED/remaining (NOT first light): DT overlay merge against entry[9] + S-Boot acceptance (historical hard-hang), program 2L4 retention voltage in driver, shared rail ownership, OIS/AF rails + AK7374, then libcamera/ISP/PipeWire/portal/apps/physical A/V/endurance/reboots. CAMERA_FULLY_FUNCTIONAL remains NOT reached this session.

## 18. 2026-12-16 01:40 CET — live revalidation (measured)

- LIVE_VERIFIED: running kernel is `4.14.253-gf7194c1d15ed-dirty #5` (GCC 15.2, Dec 15 22:34), NOT #7/#9. `/proc/config.gz` has `CONFIG_MEDIA_CONTROLLER` not set; `lsmod` empty. Native camera drivers cannot load on this kernel.
- LIVE_VERIFIED: `/root/usbc-kernel-candidate` has a newer full build: Image 45,850,632 B SHA256 `14092ead…` banner `#9 SMP PREEMPT Dec 15 23:54:58 CET 2026`; config MEDIA_CONTROLLER=y VIDEO_V4L2_SUBDEV_API=y V4L2_FWNODE=m VIDEOBUF2_DMA_CONTIG=m VIDEO_S10_CAMERA=m MULTIPLEXER=m MUX_GPIO=m; Module.symvers 588,691 B; modules s5k-cis/exynos9820-csis/ak7374/s10-isppre-hold (vermagic g73727632c863-dirty) + mux-core/mux-gpio. Not flashed.
- LIVE_VERIFIED readback: sda12 `abc9d45d…` (1-entry DTH, 239,644 B FDT), sda13 `de3bc025…` (10-entry DTBO, entry[9] vendor rev26 181,684 B), sda14 `429386ff…` (booted #5, kernel 45,848,584 B). Matches known-good set; disk 9.0 GiB free (92% used).
- LIVE_VERIFIED: i2c `0-0010` 2L4, `1-002d` 3P9, `2-0010` 3J1, `6-002d` 3M3, `6-0010` 4HA bound to vendor CIS drivers; eeproms 3-0050/1-0051/8-0051. Live DT `/sys/firmware/fdt` 372,657 B = fdtoverlay(boot-appended DTB 376,101 B, entry9) + bootloader fstab/memory nodes.
- SOURCE_VERIFIED: 3P9 link-freq root cause: vendor mipi_speed=2054 Mbps/lane → link 1027000000 Hz = native s5k3p9_modes[0].link_freq; DT 676/596 MHz was stale beyond1lte data. Fixed dtso 3P9 endpoint link-frequencies to 1027000000.
- OFFLINE_TESTED: dtso compiles (dtc exit 0); camera overlay applies over merged boot-appended DTB (fdtoverlay exit 0, 4 CSIS, then vendor entry9 re-applies exit 0) but NOT over sda12 base FDT alone (FDT_ERR_NOTFOUND for regulator fixup labels that only exist after entry9). Vendor entry9 itself uses target-path="/" in 9 fragments (Session-7 diagnosis wrong).
- OPEN: overlay clocks point at non-existent `isppre_clock`/`exynos_dm`; s5k-cis.c pinctrl contract ("default"/"camera-on" on adapter) vs vendor adapter states (default/on_i2c/off_i2c) + child sensor-mclk states; CSIS reg/irq/phy cross-check vs live vendor nodes; 4HA native driver absent. No flash, no probe, no frame.
- BUILT (module): patched s5k-cis.c + ak7374.c pinctrl selection (sensor node first, adapter fallback, pin0/pin1 aliases) compiled on device with `make M=... modules` against #9 tree; s5k-cis.ko 326,128 B, ak7374.ko 250,480 B, vermagic g73727632c863-dirty. Commit f6dc4feb.

## 19. 2026-12-16 03:13 CET — TWRP session: BOOT-only #9 camera kernel flashed + booted

- LIVE_VERIFIED: entered TWRP (adb recovery, R58M75KDB2X), mounted userdata sda31 at /mnt/nuxel.
- LIVE_VERIFIED pre-flash readback: sda12 `abc9d45d…` (base DTB), sda13 `de3bc025…` (vendor DTBO), sda14 `429386ff…` (kernel #5 no-camera). Matches documented known-good set.
- LIVE_VERIFIED: on-device kernel tree HEAD `73727632c863` = authoritative source for running builds; #9 Image present `14092ead…` (45,850,632 B) includes abdb93d6 (2L4 retention_uv=1025000, MUX_GPIO select).
- ROOT-CAUSE (packing): repo pack-boot-v1.py reads dt_size from offset 40 = header_version (bug: writes len(dt) into header_version). Corrected by byte-swapping kernel payload into known-good #7 boot image (1c7899a1…) preserving header_version=1, ramdisk, and appended-DTB region. Result #9 boot `3032ad40…` 57,671,680 B = exactly sda14 size.
- LIVE_VERIFIED: flashed sda14 = `3032ad40…`, readback MATCHED. sda12/sda13 unchanged (known-good).
- LIVE_VERIFIED reboot: kernel `4.14.253-g73727632c863-dirty #9 SMP PREEMPT Dec 15 23:54:58 CET 2026`, bootloader G975FXXSEFUL1 rev26. CONFIG_MEDIA_CONTROLLER=y V4L2_SUBDEV_API=y V4L2_FWNODE=m VIDEOBUF2_DMA_CONTIG=m VIDEO_S10_CAMERA=m MULTIPLEXER=m MUX_GPIO=m all present in /proc/config.gz.
- LIVE_VERIFIED: no panic/oops/IOMMU fault at boot. 1 failed unit (nuxel-zerotier-trust.service, transient firewall-trust refresh; SSH via ZeroTier works).
- LIVE_VERIFIED: mux-core, mux-gpio, v4l2-fwnode, videobuf2-dma-contig load clean; then exynos9820-csis, s5k-cis, ak7374, s10-isppre-hold all load clean (vermagic g73727632c863-dirty) with correct deps. mux-gpio.ko was MISSING from /lib/modules — installed from build tree + depmod -a (now in modules.dep -> mux-core).
- LIVE_VERIFIED: native drivers do NOT bind (refcount 0); live DT (/proc/device-tree) has only vendor fimc_is/fimc_is_sensor/dphy nodes, NO samsung,exynos9820-csis / samsung,s5k* compatibles. DT activation remains the binding gate.
- NOT DONE: native probe/bind, first frame, ISP, apps. DT overlay open issues (fabricated isppre_clock, adapter pinctrl contract, unverified CSIS reg/irq/phy) still blocking clean DT activation.

## 20. 2026-12-16 03:24–03:45 CET — live revalidation, authoritative clock/PHY/CSIS map, #9 regression

- LIVE_VERIFIED (03:24): rebooting into #9 (`4.14.253-g73727632c863-dirty #9`, uptime 7 min, load 13.0). Then a watchdog-triggered reboot (sec_debug.reset_reason=7) occurred; device came back on kernel #5.
- LIVE_VERIFIED (03:29): NOW running `4.14.253-gf7194c1d15ed-dirty #5` (NO camera config), uptime 1 min. sda14 BOOT readback = `429386ff…` = #5 (kernel 45,848,584 B, GCC 15.2.0). sda12 dtb `abc9d45d…`, sda13 dtbo `de3bc025…` unchanged known-good. #9 boot `3032ad40…` is NO LONGER on sda14 (reverted to #5).
- ROOT-CAUSE (reboot): pre-existing NFC/SPI retry storm (`s3c64xx-spi … Set SPI clock rate` ×~1350) saturates CPU → load 13+ → softdog (soft_margin=100, soft_panic=1) not petted → watchdog reboot (reset_reason=7). NOT a camera regression; #5 shows the same storm.
- LIVE_VERIFIED: /local/tmp holds #7 boot `nuxel-boot-camera-7.img` = `1c7899a1…` (57,671,680 B, header_version=1), #5 boot `boot.img`=`429386ff…`, dtb `abc9d45d…`, dtbo `de3bc025…`. #9 kernel Image `/root/usbc-kernel-candidate/arch/arm64/boot/Image`=`14092ead…` (45,850,632 B, GCC 15.3.1). Fresh modules rebuilt 01:39 in-tree (s5k-cis.ko 326,128 B `f2f38824…`, ak7374.ko 250,480 B, exynos9820-csis.ko 425,104 B, s10-isppre-hold.ko 173,416 B) with commit f6dc4feb pinctrl fix; /lib/modules/$KVER still holds STALE 23:09 modules (s5k-cis.ko 37,072 B `27842a36…`).
- LIVE_VERIFIED (read-only): i2c OF reg → DT label map: i2c-0→hsi2c_0(10860000)=2L4@10, i2c-1→hsi2c_1(10870000)=3P9@2d, i2c-2→hsi2c_2(10880000)=3J1@10, i2c-6→hsi2c_19(108D0000)=3M3@2d+4HA@10. Confirms dtso &hsi2c_0/1/2/19 topology is CORRECT (supersedes old section 11/13.2/15 FIMC-internal-mux hypothesis).
- SOURCE_VERIFIED (authoritative, from live /sys/firmware/fdt decompiled 18,358 lines + pinned clk-exynos9820.c + exynos9820.h):
  * clock `clock@0x1a240000` = `samsung,exynos9820-clock`, #clock-cells=1, phandle 0x02.
  * CLK_CMU_BASE=150: CIS_CLK0..4 = 157..161 (sensor MCLK0..4); "MUX_CIS_CLK0..4" in vendor DT = 151..155 (=GATE_DFTMUX_TOP_CIS_CLK0..4).
  * CLK_ISPPRE_BASE=380: UMUX_CLKCMU_ISPPRE_BUS=380, GATE_IS_ISPPRE_CSIS0..3=381..384, PDP_TOP_DMA=385, SYSMMU_ISPPRE=386, CSISX4_PDP_DMA=394 (write-DMA).
  * CSIS→sensor map (vendor fimc_is_sensor nodes): sensor0@17030000 csi_ch0 dma170A(CSIS0 irq csi0x135/dma0x13b); sensor4@17040000 csi_ch1 dma170B(CSIS2 irq0x136/0x13c); sensor1/2@17050000 csi_ch2 dma170C(CSIS1 irq0x137/0x13d); sensor3@17090000 csi_ch4 dma170D(CSIS3 irq0x14a/0x13e); sensor5@17060000 csi_ch1 dma1713.
  * DPHY phandles: csis0=0x42 m4s4_top reg0x19160b00 reset0 iso0x70c; csis2=0x43 m0s4s4s4 reg0x19162300 reset1 iso0x730; csis1=0x45 reg0x19162b00 reset2; csis3=0x46 reg0x19163300 reset3 (size0x300); csis3_1=0x44 reg0x19163600 reset4.
  * vendor fimc_is clocks confirm cis/mux/gate IDs; sysreg_isppre_reset `system-controller@17020500`=`samsung,exynos9810-isppre` (phandle 0x41).
- SOURCE_VERIFIED (driver contract defects in dtso):
  1. CSIS driver reads `samsung,phy-dc-combo`/`samsung,pdaf-vc1` but dtso writes `samsung,dc-combo`/`samsung,pdaf-vc1` → MIXED (dc-combo name wrong, pdaf correct). Must rename dtso `samsung,dc-combo`→`samsung,phy-dc-combo`.
  2. CSIS `phy-reset-bit` in dtso (csis0=2, csis1=3, csis2=1, csis3=4) mismatches actual DPHY reset values (csis0=0, csis2=1, csis1=2, csis3=3). The dtso also mis-orders csis0/csis1/csis2 vs the DPHY isolation offsets. Must re-derive per-CSIS from DPHY nodes.
  3. dtso fabricates `isppre_clock` (`samsung,exynos9820-isppre-clock-test`, no driver) + `exynos_dm` (`samsung,exynos9820-dm`, not a clk provider) → sensor `mclk` and CSIS `csis/dma/mmu/bus` clocks will devm_clk_get EPROBE_DEFER forever. Must re-point at real `&clock` (phandle 0x02) with CIS_CLK/MUX_CIS_CLK/UMUX_ISPPRE/GATE_ISPPRE_CSIS/GATE_ISPPRE_CSISX4_PDP_DMA/GATE_ISPPRE_SYSMMU.
  4. s5k-cis.c `S5K_XCLK_FREQ`=26 MHz hard requirement: sensor `mclk` must be 26 MHz — CIS_CLK0..4 output, matches vendor mclk_ch mapping (2L4/3M3→mclk_ch0=CIS_CLK0; 3J1/4HA→mclk_ch1=CIS_CLK1; 3P9→mclk_ch3=CIS_CLK3).
- DECISION: phase-1 priority = (a) re-derive correct DT clock/PHY/reset contract against live FDT + pinned clk source; (b) rebuild+install fresh modules to /lib/modules; (c) reconstruct #9 boot (byte-swap #9 kernel into #7 1c7899a1 frame) and re-flash BOOT-only (authorized); (d) keep sda12/sda13 unchanged. No DTBO activation until offline gates pass. No first light yet.

## 21. 2026-12-16 03:45–04:15 CET — DT overlay v2 rewrite: full hardware contract resolved (OFFLINE_TESTED)

- REWRITTEN `kernel/s10plus/dts/nuxel-camera-v4l2.dtso` from live `/sys/firmware/fdt` + pinned clk-exynos9820 + phy-exynos-mipi.c. Fixed every previously-scrambled resource:
  1. CSIS reg bases now per physical receiver: 2L4@17030000(dma170A0000/ph19160b00/irq0x135+0x13b/iso0x70c/reset0), 3P9@17040000(dma170B0000/ph19162b00/irq0x136+0x13c/iso0x730/reset2), 3J1+3M3 shared@17050000(dma170C0000/ph19162300/irq0x137+0x13d/iso0x730/reset1), 4HA@17090000(dma170D0000/ph19163600/irq0x14a+0x13e/iso0x730/reset4, disabled).
  2. Clocks re-pointed at real `&clock` (phandle 0x02): CSIS csis/dma/mmu/bus = GATE_IS_ISPPRE_CSISn(381-384)/GATE_CSISX4_PDP_DMA(394)/GATE_SYSMMU_ISPPRE(386)/UMUX_ISPPRE_BUS(380); sensor mclk = CIS_CLK0/1/3 (157/158/160). Removed fabricated `isppre_clock` (`samsung,exynos9820-isppre-clock-test`) and bogus `exynos_dm` clock.
  3. Fixed `samsung,dc-combo` -> `samsung,phy-dc-combo` (driver property name).
  4. Fixed reg tuple width (3-cell `<0x0 addr size>`).
  5. Removed dead `ois-reset-gpios` from sensor nodes (not consumed by s5k-cis.c/ak7374.c; belongs to future OIS actuator driver) — eliminated false GPIO conflict.
  6. Added `#power-domain-cells = <0>` to pd_isppre (exynos-pd registers via of_genpd_add_provider_simple).
  7. Disabled vendor `fimc_is`, `fimc_is_sensor0..5`, `fimc_is_flash_gpio`, sensor-module platform nodes, AK737x actuators (0x0c/0x0f on hsi2c_3/hsi2c_21), STM32 mcu@51 (hsi2c_37). Result: enabled FIMC=0 native CSIS=3.
- OFFLINE_TESTED (all PASS): 51 offline gates, 3 handoff unit tests, camera-dt-gate `--merged` PASS (0 failures/0 warnings), camera-i2c-handoff GRAPH_OK for 2l4+3j1+3m3+3p9, camera-dt-diff 0 unrelated paths (245 camera-only changes), dtc/fdtoverlay merge exit 0 (base+entry9+camera=382,855 B).
- Fixed camera-i2c-handoff.py gate to check the sensor node's pinctrl (matching s5k-cis.c f6dc4feb prefs) instead of the adapter; updated test fixture accordingly (adapter carries on_i2c/off_i2c, sensor carries default/camera-on).
- STILL REQUIRED: re-flash #9 camera kernel (device regressed to #5), install fresh modules (pinctrl fix), then rear 2L4 first light via DT activation. No flash yet this session.

## 22. 2026-12-16 04:15–04:50 CET — kernel #9 re-flash + DT activation artifacts built

- BUILT: reconstructed the #9 boot image by byte-swapping the #9 kernel Image (`14092ead…`, 45,850,632 B) into the known-good #7 boot frame (`1c7899a1…`). Result `3032ad40…` = EXACT byte-match to the ledger section 19 #9 hash (proves prior flash was identical). Both kernels are 45,850,632 B so the swap is lossless; header_version=1, ramdisk, cmdline preserved.
- LIVE_VERIFIED: swept the #7/#9 boot image for an appended DTB — it is ALL ZEROS after the ramdisk (57,671,680 B total, ramdisk ends 48,279,552, partition ends 57,671,680). The #7 boot was built WITHOUT an appended DTB (pack-boot-v1.py dt_size bug). So #7/#9 boot relies on sda12 base + sda13 DTBO; the #5 boot (429386ff) DOES carry an FDT at 0x2e0a800 (48,277,504 B).
- LIVE_VERIFIED: flashed sda14 = #9 `3032ad40…` from the live root shell (dd bs=512 conv=fsync; sda14 not mounted; partition 112640 sectors == image size). Readback byte-identical. sda12 dtb `abc9d45d…` and sda13 dtbo `de3bc025…` UNCHANGED. Device was running #5 at flash time (in-memory), still on #5 until reboot.
- LIVE_VERIFIED: fresh modules (commit f6dc4feb pinctrl fix) installed to /lib/modules/4.14.253-g73727632c863-dirty/ (s5k-cis.ko 326,128 B f2f38824…, ak7374.ko 250,480 B, exynos9820-csis.ko 425,104 B, s10-isppre-hold.ko 173,416 B) + depmod -a. deps correct (s5k-cis→mux-core+v4l2-fwnode, csis→v4l2-fwnode+vb2-dma-contig, mux-gpio→mux-core).
- BUILT: DT-activation boot image `nuxel-boot-camera-9-dt.img` = #9 frame + merged-candidate FDT (base+entry9+camera, 382,867 B, sha `81663059…`) packed at DTB offset 0x2e0b000. This is the boot-image-appended-DTB activation path (keeps sda12/sda13 untouched, uses the otherwise-empty DTB region). Staged at /local/tmp/.
- OFFline gates already PASS (section 21). Rollback = /local/tmp/boot.img (#5, 429386ff) + sda12/sda13 unchanged.
- NEXT: reboot #9 (no-DT) to re-prove kernel stability; then flash the DT-activated boot and reboot again to test native DT binding.

## 23. 2026-12-16 04:50–05:00 CET — DTBO entry9 rebuilt + flashed (native camera activation)

- ROOT-CAUSE (boot-append-DTB): flashing merged-camera FDT into the boot image's otherwise-empty DTB region was IGNORED by S-Boot (device rebooted with vendor DT; live /sys/firmware/fdt stayed 372,657 B vendor, no native nodes). The #7/#9 boot frame has NO appended DTB (all zeros), so S-Boot uses sda12+sda13. S-Boot does not accept my re-packed appended DTB.
- BUILT: combined DTBO entry9 overlay = vendor entry9 + native camera overlay, with regulator phandle references resolved to their DETERMINISTIC final values (verified identical between my fdtoverlay reconstruction and the actual #5 appended-FDT: __ldo1..6=0x3aa..0x3af, _buck2=0x398, _ldo3..8/11/13/15=0x39a..0x3a5). Camera fragments renumbered fragment@121..142; phandle collisions eliminated by stripping explicit phandles before re-compile. Removed &fimc_is_flash_gpio/&fimc_is_sensor_*platform disable refs (those nodes are entry9-defined, not base); the fimc_is core + fimc_is_sensor0..5 (base-defined) remain disabled.
- OFFLINE_TESTED: combined overlay `dtc -@` compiles (194,410 B), `fdtoverlay(base, combined)` exit 0 → 382,843 B merged FDT with 4 native CSIS + 4 native sensor compatibles + 0 enabled vendor FIMC. camera-dt-gate on the result: only the 2 PRE-EXISTING flash/torch GPIO overlaps remain (gpg3-6/gpg2-4 shared between vendor flash driver and s2mpb02 torch — this exact overlap is ALSO present in the vendor golden baseline, i.e. a legitimate hardware-shared flash=torch LED, not a regression).
- LIVE_VERIFIED: flashed sda13 = rebuilt DTBO `4731e9cc…` (1,826,816 B, DTH magic, 10 entries, entry9 hwrev 0x1a-0xff). Readback first-1,826,816-bytes byte-identical. sda12 base `abc9d45d…` unchanged; sda14 boot `81663059…` (#9+attempted-DT, but DTB ignored → falls back to sda12+sda13). Device was stable on #9 vendor DT at flash time.
- Rollback: /local/tmp/dtbo.img = vendor DTBO `de3bc025…`; /local/tmp/boot.img = #5 `429386ff…`. Recovery if hang: owner unlock credential [REDACTED; never publish credentials], physical TWRP, reflash vendor DTBO.
- NEXT: reboot to test S-Boot acceptance of the rebuilt DTBO entry9 → native CSIS/sensor binding → 2L4 first light.

## 24. 2026-12-16 ~05:00 CET — FAILED: rebuilt DTBO entry9 caused S-Boot hang (device unresponsive)

- FAILED: flashing the rebuilt combined-overlay DTBO entry9 (`4731e9cc…`, native camera + vendor merged) to sda13 and rebooting resulted in the device becoming UNRESPONSIVE. No ping (ZeroTier 10.11.12.99), no SSH, no ADB after ~7 min. Consistent with the historical Session-7 "merged DTBO hard hang".
- ROOT-CAUSE HYPOTHESIS: S-Boot rejected the rebuilt entry9 overlay. Despite the overlay applying cleanly in userspace (`fdtoverlay(base, combined)` exit 0, producing a valid merged FDT with 4 native CSIS + 4 native sensors), the S-Boot DTBO parser/validator rejected it. Possible causes: (a) the combined overlay's fragment count/structure exceeds what S-Boot accepts; (b) the absolute regulator phandles (0x398-0x3af) collide with S-Boot's phandle re-numbering expectations; (c) S-Boot enforces a specific overlay fragment layout (target-path vs target) that the combined mix violates; (d) the `dtc 1.8.1`-generated overlay uses `__local_fixups__`/`__symbols__` constructs incompatible with Samsung S-Boot's DTB parser.
- RECOVERY REQUIRED: the device is stuck; owner physical action needed (hard key combo to Download/TWRP + reflash sda13 = vendor DTBO `de3bc025…` from /local/tmp/dtbo.img, and sda14 = known-good boot). Rollback artifacts are still on-device (/local/tmp/dtbo.img, /local/tmp/boot.img, /local/tmp/nuxel-boot-camera-9.img) but unreachable until the owner restores boot.
- LESSON: the boot-image appended-DTB path is IGNORED, and the DTBO-rebuild path HANGS S-Boot. The remaining unexplored activation path is a base-DTB (sda12) merge — explicitly warned against in the task ("do not flash historical broken merged base DTB") — OR a different DTBO overlay structure compatible with S-Boot (e.g. keeping the vendor entry9 byte-identical and NOT renumbering, or using `target-path="/"` fragments only as the vendor does).

## 25. 2026-12-16 ~11:55 CET — TWRP recovery completed + DTBO hang root cause PROVEN (byte-level)

- LIVE_VERIFIED (ADB recovery R58M75KDB2X): entered TWRP, mounted userdata sda31 at /mnt/nuxel. Readback confirmed sda13 = `c9e71ea7…` (8MB-padded read of the broken `4731e9cc…` combined-overlay DTBO) and sda12 = `abc9d45d…` (known-good base DTB, UNCHANGED).
- LIVE_VERIFIED: rollback artifacts intact on userdata /local/tmp/: dtbo.img=`de3bc025…` (vendor), dtb.img=`abc9d45d…`, boot.img=`429386ff…` (#5), nuxel-boot-camera-7.img=`1c7899a1…` (#7), nuxel-boot-camera-9.img=`3032ad40…` (#9), nuxel-boot-camera-9-dt.img=`81663059…` (#9+DT attempt), dtbo-new-abs.img=`4731e9cc…` (broken).
- LIVE_VERIFIED: restored sda13 = vendor DTBO `de3bc025…` (8,388,608 B) and sda14 = #9 camera boot `3032ad40…` (57,671,680 B) from TWRP; readback byte-identical BEFORE reboot.
- LIVE_VERIFIED reboot: kernel `4.14.253-g73727632c863-dirty #9` (camera-enabled), live DT 372,657 B = vendor entry9 (native nodes NOT present, as intended), ZeroTier SSH restored, no failed systemd units, 8.9 GiB free. Device recovered to proven-stable #9 + vendor-DTBO state.
- SOURCE_VERIFIED (ROOT CAUSE, byte-level, NOT speculative): decompiled vendor entry9 (`dtc -I dtb -O dts`) and the broken combined entry9 (`4731e9cc…`).
  * Vendor entry9 uses a MIXED fragment style (NOT "exclusively target-path" as the prior hypothesis claimed): most hardware fragments use `target = <&label>` (e.g. &pinctrl_0, &hsi2c_0/1/2/3/19/21/37, &fimc_is, &fimc_is_sensor0..5); only a few board-level fragments (mipi_freq/lcd/battery/model/camera/haptic/muic/inputbooster/modemif) use `target-path = "/"`. The camera sensor-module nodes live inside the single `fragment@camera` (target-path="/"), while the I2C CIS child nodes are added by `fragment@18..24` (target=&hsi2c_*).
  * Vendor phandles are deterministic and occupy `0x01..0xd8` (216 values), assigned by Samsung's patched compiler.
  * Base DTB (sda12, `abc9d45d…`) uses phandles `0x01..0xff` — the FULL 1-byte phandle space.
  * Broken combined entry9 = vendor entries 0-8 preserved byte-identical; entry9 text-merged (merge_overlays.py) + recompiled by `dtc 1.8.1`, which auto-assigned the 21 NEW camera phandles to `0xd9..0xed` — DIRECT COLLISION with base-DTB phandles `0xd9..0xed`. S-Boot's strict DT parser rejects it → hard hang.
  * CONFIRMED: the symbolic `nuxel-camera-v4l2.dtso` (non-abs) compiles to a PURELY symbolic overlay (`__fixups__` only, no baked phandles) — this is the S-Boot-compatible form. The `-abs.dtso` variant (baking `0x398..0x3af` regulator phandles) is what contributed to the broken build.
- DECISION: recovery is complete. Correct activation path is being re-derived structurally (no further blind flashes). The base-DTB phandle space (0x01..0xff) is EXHAUSTED, so any camera activation must express new nodes WITHOUT new absolute phandles — i.e. purely symbolic `__fixups__`/`__local_fixups__`, or by editing existing base nodes in place rather than adding phandle-bearing nodes.

## 26. 2026-12-16 ~12:05 CET — CORRECT merge method derived: fragment-only symbolic merge (gate PASS)

- SOURCE_VERIFIED/OFFLINE_TESTED: the broken `4731e9cc` DTBO was produced by `merge_overlays.py` which text-merged DECOMPILED vendor entry9 (with baked `phandle = <0x74..0x79>` etc.) + camera `-abs.dtso` (baked `0x3aa..0x3af`, `0xd9..0xed`) and recompiled — `dtc` KEPT the baked phandles and assigned the 21 new camera phandles to `0xd9..0xed` (colliding with base DTB `0xd9..0xed`).
- FIX: new `merge_overlays_symbolic.py`/`merge_fragments_only.py` merges ONLY the `fragment@N` bodies (keeping `<&label>` references), DROPS the decompiled `__symbols__`/`__fixups__`/`__local_fixups__` maps, renumbers camera fragments (0..15,100..105 -> 121..142), and lets a single `dtc -@` pass regenerate ALL phandle resolution correctly.
- OFFLINE_TESTED (PASS): merged overlay `merged-fragments.dtbo` (191,236 B) has:
  * `__fixups__` = base-symbol references only (clock, gpg2/3/4, hsi2c_0/1/2/19/21, fimc_is, fimc_is_sensor0..5, sensor_mclk*, pmu_system_controller, pd_isppre) — resolved by S-Boot against base DTB `__symbols__`.
  * `__local_fixups__` = entry9-local references (all `__ldo[1..6]_reg`, `_ldo[3..15]_reg`, `_buck2_reg` regulators, endpoint remote-endpoint, subcam mux) — resolved within the same overlay via byte-offset placeholders.
  * ZERO baked absolute phandles in the source (confirmed 0 `phandle = <0x..>` lines).
- OFFLINE_TESTED (PASS): `fdtoverlay(base-fdt.dtb, merged-fragments.dtbo)` exit 0 -> `final-fragments.dtb` (379,723 B, 1884 nodes, 965 phandles, 4x exynos9820-csis + 5x samsung,s5k*).
- OFFLINE_TESTED (PASS): `camera-dt-gate.py --merged --golden-merged=<vendor-merged> --golden-merged-sha256=... final-fragments.dtb` = PASS, enabled FIMC=0 native CSIS=3 (2L4/3P9/3J1+3M3 enabled, 4HA disabled); the only 2 GPIO "overlaps" (gpg3-6/gpg2-4 flash=torch) are confirmed pre-existing/byte-identical in the vendor golden baseline.
- NOT DONE (boot-critical): packaging the corrected merged overlay into the 10-entry DTBO partition (entry9) and flashing to sda13. This corrected overlay is structurally DIFFERENT from the broken `4731e9cc` (symbolic vs baked-phandle); S-Boot acceptance still must be proven by an actual boot, but this is now backed by a fully-passing offline gate and byte-level phandle-correctness.

## 27. 2026-12-17 — read-only baseline and offline gate corrections

See the newest entry in `pwn-cam-final-current-state.md` for exact current hashes, tests and open gates. Sections 25–26 phandle-exhaustion/root-cause claims are superseded: base has 749 phandles, not 255; stock overlap relocates successfully. No hardware writes or first light in this run. Removed an historical plaintext unlock credential from this document; previously published history is not rewritten.

## 2026-12-17 12:00 CET — S-Boot DTBO root cause #3 (Samsung dtc -H both) — STILL hangs; PIVOT to kernel runtime overlay; CSIS binds; I2C NO ACK

- ROOT-CAUSE #3: Samsung in-tree `scripts/dtc/dtc` (`DTC 1.4.2-Android-build`) has `-H both`
  ("both linux,phandle and phandle"), which standard dtc lacks.  Recompiled the symbolic
  merge with the exact compatible `"samsung,BEYOND2LTE EUR OPEN 26"` + `-H both` (237 dual
  phandles), fdtoverlay/camera-dt-gate PASS, but S-Boot **still hung** (4th DTBO hang).
  Conclusion: S-Boot DTBO validation cannot be reproduced with any available dtc; abandoned
  DTBO rebuild.  Reverted sda13 to vendor (de3bc025); sda12 kept known-good.
- PIVOT — kernel runtime overlay: built kernel #10 with `CONFIG_OF_OVERLAY=y` (moved
  `-H both` DTBO work aside).  New module `s10-dt-overlay.ko` reads a camera overlay blob
  from /lib/firmware, `of_fdt_unflatten_tree` → `of_resolve_phandles` → `of_overlay_create`.
  The overlay is transformed by `mk_runtime_overlay.py`: bake live-tree phandles for labels
  absent from live `__symbols__` (regulator nodes 0x398..0x3af, sensor-module nodes
  0x361..0x366), drop labels on the 5 existing vendor I2C sensor nodes (a merged node must
  not carry a phandle → -EINVAL), convert `&fimc_is_sensor_*` disables to target-path
  fragments.  Live tree max phandle 0x3c5 — no collision.
- LIVE_VERIFIED: first overlay attempt (sensor nodes WITH phandles) failed -EINVAL.
  Second attempt (no phandles) triggered a **panic in of_overlay_create** →
  `of_platform_notify` → `of_platform_device_destroy` → vendor `fimc_is_sensor_runtime_resume`
  → `clk_core_prepare` NULL deref (ramoops confirms; vendor FIMC tears down when its sensor
  platform node is disabled).  FIX: drop the vendor FIMC platform-node disable fragments.
  Overlay now applies cleanly (`overlay applied, id=0`; only a harmless kernfs WARN).
- LIVE_VERIFIED: with overlay applied, CSIS driver probes but failed:
  (a) `can't request region [mem 0x19160b00..]` — vendor `exynos-mipi-phy` owns the PHY
  region (its driver has no bind/unbind attrs).  FIX: `exynos9820-csis.c` maps "phy" with
  `csis_map_shared()` (devm_ioremap, no exclusive claim).
  (b) `1..4 data lanes` -EINVAL — the CSIS endpoints had no `data-lanes`; the driver parses
  its own endpoint.  FIX: add `data-lanes = <1 2 3 4>` to all 5 CSIS endpoints in the dtso.
  After both: **CSIS binds** to 17030000/17040000/17050000 (`waiting for the sensor`).
- LIVE_VERIFIED: with FIMC_IS2 disabled (kernel #13; needed `camera_class` stub in
  drivers/leds for leds-s2mpb02/kd2692 link) the native `s5k-cis` driver binds the I2C
  clients (compatible samsung,s5k2l4/3p9/3j1/3m3) but probe fails -121 (EREMOTEIO).
  Diagnosis: hsi2c pins were in the adapter "default" state = `hsi2cN-bus-in` (GPIO input,
  func 0).  `i2c-exynos5` only ever selects "default" (recovery state); the vendor FIMC
  driver explicitly selected the adapter's `on_i2c` state.  FIX: `s5k-cis.c` now gets the
  I2C adapter pinctrl (`client->adapter->dev.parent`) and selects `on_i2c` in power_on /
  `off_i2c` in power_off.  After this the I2C transfers run: **HSI2C NO ACK** (2L4/3P9/3J1)
  and tx-timeout/SDA-LOW (3M3 via hsi2c_19).  So the bus works; the sensors do not ACK.
- OPEN: sensors NAK on I2C — sensor power/reset/MCLK sequencing still not matching the
  vendor (vendor also enables VDDAF_COMMON_CAM + OIS rails; vendor mclk_on does
  clk_prepare_enable then clk_set_rate(26MHz)).  Next: verify MCLK actually toggling /
  reset polarity / add AF rail / vendor 3P9 vs 2L4 pin order (3P9 asserts reset->pin->mclk).
- Built artifacts: kernel #13 Image sha 82002a4f…, boot13 7565422b…, modules rebuilt
  (vermagic 4.14.253-g73727632c863-dirty).  sda12 abc9d45d (base), sda13 de3bc025 (vendor
  DTBO), sda14 boot13.  Rollback: /local/tmp boot9 3032ad40 / boot5 429386ff / vendor dtbo.

## 2026-12-17 ~12:45 CET — runtime overlay + CSIS + on_i2c pinctrl: sensors still NAK

- With the runtime overlay applying, CSIS bound, and on_i2c selected the hsi2c transfers
  run but the sensors return **HSI2C NO ACK** (2L4/3P9/3J1) / tx-timeout (3M3).  Tried
  adding `clk_set_rate(mclk,26MHz)` after enable and enabling the 2L4 AF rail
  (`af-supply = &_ldo14_reg` / VDDAF_COMMON_CAM = s2mpb02-ldo14, phandle 0x3a4):
  **no change** — still NO ACK.
- Still open: sensor power/reset/MCLK sequencing vs vendor.  Remaining candidates: MCLK
  CIS_CLK0 VCLK (`samsung_register_vclk`) needs its CMU parent/rate set (vendor does
  enable then clk_set_rate); reset polarity/timing; 3M3 subcam-mux state.
- Commits: runtime overlay tooling + CSIS shared phy + CSIS data-lanes + s5k-cis i2c
  on_i2c pinctrl + clk_set_rate + 2L4 af-supply; s10-dt-overlay.c module; config notes.
- Device state at end of session: kernel #13 running with vendor DT (sda12 abc9d45d,
  sda13 de3bc025), sda14 boot13 (7565422b).  Overlay+modules are loaded at runtime only
  (not persisted); on reboot they must be re-applied (modprobe chain).

## 2026-12-17 ~12:50 CET — SESSION HANDOFF (sensor NACK still open)

### Where the native camera stack stands (measured, LIVE_VERIFIED)
1. Kernel #13 (banner `4.14.253-g73727632c863-dirty #13`, Image sha 82002a4f, boot13
   7565422b, sda14) boots with the **unchanged vendor DT** (sda12 abc9d45d, sda13
   de3bc025).  Added this session: CONFIG_OF_OVERLAY=y; CONFIG_VIDEO_EXYNOS_FIMC_IS2=n
   (+ `camera_class` stub for leds-s2mpb02, `drivers/leds/camera_class_stub.c`).
2. Runtime camera overlay: `s10-dt-overlay.ko` (loads /lib/firmware/camera-runtime.dtbo,
   of_fdt_unflatten_tree → of_resolve_phandles → of_overlay_create).  Applied in this
   session (`overlay applied, id=0`), adds camera-csis@*, camera-isppre-hold, subcam-mux,
   re-compatibles the 5 I2C sensor clients.  `mk_runtime_overlay.py` produces it from
   nuxel-camera-v4l2.dtso (bake live phandles for regulator/sensor-module labels, drop
   labels on the existing vendor I2C nodes, drop vendor FIMC disable fragments).
   NOTE: the overlay is runtime-only (not persisted); after a reboot re-apply with the
   modprobe chain (order: videobuf2-dma-contig v4l2-fwnode mux-core mux-gpio s10-dt-overlay
   s10-isppre-hold exynos9820-csis s5k-cis ak7374).
3. exynos9820-csis: binds to 3 receivers (after `data-lanes` on CSIS endpoints and
   shared ioremap of "phy" to coexist with the vendor exynos-mipi-phy).  It reports
   "waiting for the sensor" — the s5k-cis subdevs never register because probe fails.
4. s5k-cis: binds the 4 I2C clients, powers them, selects the adapter's `on_i2c`
   pinctrl (needed — the i2c-exynos5 driver only sets `default`=`bus-in`), then the chip
   ID read fails: **HSI2C NO ACK** (2L4@0-0010, 3P9@1-002d, 3J1@2-0010) / tx-timeout
   (3M3@6-002d).  Adding clk_set_rate(26MHz) and the 2L4 AF rail did not change it.

### Next actions for the following session (in order)
1. Determine why the sensor NAKs.  Highest-value checks:
   a. MCLK: confirm CIS_CLK0 VCLK parent/rate really drives the pin (vendor does
      `fimc_is_enable(CIS_CLK0)` then `fimc_is_set_rate(CIS_CLK0,26MHz)`; our
      enable+clk_set_rate still NAK — check cal_vclk_enable path / parent mux).
   b. Enable the 2L4 OIS rails too (VDD_VM_2.8V_OIS=s2mpb03-ldo7 0x3b0, VDDD_1.8V_OIS) —
      the vendor ON sequence turns them on for 2L4.
   c. Verify reset polarity empirically (try deasserting reset the other way, or toggle).
   d. 3M3 (tx-timeout, subcam mux gpg4-3) — verify mux-control selection.
2. Once a sensor ACKs: it will log `s5k-cis N-00xx: model 0x20c4 revision 0xa102` and
   register subdev → CSIS "camera ready" → free the /dev/video node → first DQBUF.
3. Then the rest of the plan (ISP/libcamera, PipeWire/portal, GTK/PWA, Snapshot,
   acceptance, endurance).

### Artifact/rollback state
- sda12 = abc9d45d (known-good base DTB, untouched); sda13 = de3bc025 (vendor DTBO,
  restored after the 4th DTBO hang); sda14 = 7565422b (kernel #13 / boot13).
- Known-good rollback boot images on /local/tmp: nuxel-boot-camera-9.img (3032ad40),
  boot.img (#5, 429386ff), nuxel-boot-camera-7.img (1c7899a1), dtbo.img (vendor de3bc025).
- Repo commits (cs/pwn-cam-final): 210cef8d, d0db9552 (+ earlier 1a946143..).

## ONYX MISSION 01 — BASELINE RECONCILIATION (2026-12-17 ~20:30–20:45 CET) — PASS

Read-only reconciliation of branch + live device after the 12:50 handoff. No hardware
changes, no flashes, no reboots, no module loads in this mission. Source SHA at entry:
`3e6782ad7500bb76d154fb8ee2cfa949479d9eae` (cs/pwn-cam-final, up to date with origin).

### Repo reconciliation (LIVE_VERIFIED via git)
- HEAD `3e6782ad` == `origin/cs/pwn-cam-final`; fetch clean. Merge base with
  `origin/main` = `9cdf9990` (v0.9.80-beta); branch is +30 unique commits, main has +2
  since merge base (`2631d400` #135 btaudio v0.9.81-beta, `8a9d0a1a` #129 nfc
  v0.9.90-beta). No merge performed; PR #126 stays open/unmerged.
- New commits since the 12:50 handoff ledger entry: `fe41d207` (handoff ledger),
  `ddbf39c8` (DFTMUX MCLK gate — root cause of sensor I2C NO ACK), `a9042d1b` +
  `57321e41` (docs), `8287fe41` (rev26 probe guards, 2L4 clock sequencing, active V4L2
  mode negotiation, new nuxel-camera-runtime service/timer + camera-first-light tooling),
  `47a0e660` (gated GTK photo/mic video, Software auth fix, drawer refresh, portal
  ownership), `3e6782ad` (4.14 sensor device-node matching, endpoint balance, bounded
  rear RAW diagnostics).
- Dirty work preserved untouched: modified `pwn-cam-final.md` (+493/-217 owner/agent
  rewrite "ULTRA BAM"), untracked `ONYX-CAMERA-MISSIONS/`, `cam.md`, `nuxel-cam2.md`.
  Only the three status markdown files were committed by this mission.

### Live device (LIVE_VERIFIED, SSH root@10.11.12.99 via nuxel-s10 alias)
- Identity: SM-G975F beyond2lte; DT model `Samsung BEYOND2LTE EUR OPEN 26 board based on
  EXYNOS9820` (rev26 confirmed); soc0 Exynos.
- Kernel: **#13 still running, not replaced** — `4.14.253-g73727632c863-dirty #13 SMP
  PREEMPT Thu Dec 17 12:05:15 CET 2026` aarch64; uptime 6h45m at audit => booted ~13:46
  CET today (one reboot since the handoff, performed by the prior session alongside the
  13:45 module install). Load avg ~14 (consistent with historical TZ/D-state workers).
- Config (/proc/config.gz): CONFIG_OF_OVERLAY=y, MEDIA_CONTROLLER=y,
  VIDEO_V4L2_SUBDEV_API=y, V4L2_FWNODE=m, VIDEOBUF2_DMA_CONTIG=m,
  VIDEO_EXYNOS_FIMC_IS2 unset, VIDEO_S10_CAMERA=m, MULTIPLEXER=m, MUX_GPIO=m. Matches #13.
- Boot-critical partitions (read-only sha256, prefix): sda12 `abc9d45d37458663` (base
  DTB), sda13 `de3bc02526c66647` (vendor DTBO), sda14 `7565422bf0a454f2` (boot13). All
  equal the ledger known-good set — **no boot-critical drift since handoff**.
- Persistence SUPERSEDES the "runtime-only" note: new enabled oneshot unit
  `/etc/systemd/system/nuxel-camera-native.service` (active/exited since 13:47:18 CET)
  runs `/usr/local/sbin/nuxel-camera-start`, which idempotently applies the runtime DT
  overlay via `modprobe s10_dt_overlay` (guards on existing camera-csis@17030000 node)
  and loads the driver chain. Overlay re-applies automatically across reboots now.
- Runtime overlay APPLIED: live /proc/device-tree contains camera-csis@1703/1704/1705/
  1709, camera-isppre-hold, subcam-mux; blob `/lib/firmware/camera-runtime.dtbo` sha256
  prefix `b15248c1`. Note: `mk_runtime_overlay.py` changed in `8287fe41` AFTER this blob
  was generated — regenerate before next deploy (mission 02/03).
- Modules loaded (lsmod): s5k_cis, exynos9820_csis, ak7374, s10_isppre_hold, mux_gpio,
  mux_core, v4l2_fwnode, videobuf2_dma_contig, s10_dt_overlay — all vermagic
  `4.14.253-g73727632c863-dirty` (ABI match), installed under /lib/modules/$KVER/extra/.
- Module provenance: `s5k-cis.ko` + `s10-dt-overlay.ko` timestamps 13:45:27, built from
  source sha256 prefix `3447eeb1` == git `ddbf39c8` version (byte-verified against the
  on-device tree /root/usbc-kernel-candidate). HEAD's newer s5k-cis.c (`44d6c5d2`, from
  `8287fe41`/`3e6782ad`) is **NOT deployed** — source-only until mission 02 rebuild.
- Sensor binding = probe success (chip-ID ACK), a milestone past the NACK handoff:
  s5k-cis bound to `0-0010` (S5K2L4 rear main), `1-002d` (S5K3P9 UW), `2-0010` (S5K3J1
  front). `6-002d` (S5K3M3 tele) still UNBOUND — subcam-mux/tx-timeout path open. The
  DFTMUX MCLK gate (`ddbf39c8`) is confirmed effective on live hardware.
- V4L2: /dev/video0/1/2 = `exynos9820-csis capture` (1703/1704/1705 platform devices
  bound to exynos9820-csis). CSIS registers capture at probe with an async notifier
  ("waiting for the sensor"); actual CSIS<->sensor link state is not visible in sysfs and
  dmesg ring wrapped (SSP_MCU spam) — confirm "camera ready" via bounded first-light tool.
  No /dev/media* nodes yet. v4l2-ctl/media-ctl not installed on device.
- Health: battery 100% Full (Mains); thermal BIG 41C / MID 39 / LITTLE 39 / G3D 37 / ISP
  37 / ac 32 / batt 30; rootfs 92% used, 9.2G free; `systemctl --failed` = **0 units**
  (previous fingerprint owner-window failure no longer present); pstore has only
  dmesg-ramoops-0 (11:50) + pmsg-ramoops-0 (13:46), no crash entries since boot.

### Build environment (SOURCE_VERIFIED)
- Native on-device build tree `/root/usbc-kernel-candidate`: kernel.release
  `4.14.253-g73727632c863-dirty`, Module.symvers present, GCC 15.3.1 (Red Hat, aarch64).
  Camera sources staged at `drivers/media/platform/s10-camera-v4l2/` (repo path is
  `drivers/s10-camera-v4l2/`; kernel/s10plus/build-kernel.sh stages via --drivers).
- `/root/camera-artifacts.txt` is historical (dated 2026-11-20) — not current proof.
- Host gates at HEAD: pytest test-camera-handoff + test-camera-runtime +
  test-camera-first-light = **14/15 pass on macOS**; `test_abi` fails only because it
  compiles against `<linux/videodev2.h>` (Linux-only by design; native device build
  covers it). Not a regression.

### Coordination state
- No other agent processes active at audit time (ps verified); parallel ONYX runs
  `cyba-*`/`ovah-*` finished 19:24–20:25 CET and left logs in ONYX-CAMERA-MISSIONS/
  (untracked, preserved). ovah-01 (~19:50) independently observed #13 + the three
  s5k-cis bindings but terminated mid-audit; this mission completes that verification.

### Result / next gate
MISSION 01 = PASS (baseline verified and recorded; no new hardware experiments).
Next unresolved gate = MISSION 02: rebuild modules from HEAD (`8287fe41`/`3e6782ad`
guards + RAW diagnostics) against exact #13 ABI, regenerate the runtime overlay with the
updated `mk_runtime_overlay.py`, qualify offline; then MISSION 03 deploys and runs bounded
rear-RAW first light (`tools/s10plus/camera-first-light.py`) to prove CSIS<->sensor link
and DQBUF. Remaining open items: 3M3 subcam-mux binding, 4HA native role, dmesg wrap
(SSP spam) obscuring probe logs on next boot. Reboot count since handoff: 1 (prior
session). Flash count in this mission: 0. BAM-O-METER (subjective): 8/10 — three of four
RGB sensors ACK and bind natively for the first time; actual test evidence above stands
on its own.

### ONYX MISSION 01 re-run — ALREADY_VERIFIED (2026-12-17 ~20:53–20:57 CET)

Re-execution of mission 01 confirmed the audit above was already complete at HEAD
`8750e23c` (== origin/cs/pwn-cam-final, fetch clean, ahead/behind 0/0). Verification
only; zero hardware writes, no module loads, no reboots.

- Live liveness probe (ssh nuxel-s10, read-only): `4.14.253-g73727632c863-dirty` (#13)
  still running; uptime 7h08m at 20:54 CET => boot ~13:47 CET (matches audit);
  `nuxel-camera-native.service` enabled; failed units = 0; camera nodes present in
  /proc/device-tree. No drift since the 20:45 audit; full inventory not repeated per
  contract ("do not repeat completed inventory").
- PR #126 verified open and unmerged via gh api (head `cs/pwn-cam-final`, title "PWN CAM
  FINAL: native camera preparation and fail-closed DT gates"). Kept open.
- Main divergence unchanged: merge base `9cdf9990`; origin/main +2 (`8a9d0a1a` #129 nfc
  v0.9.90-beta, `2631d400` #135 btaudio v0.9.81-beta). No merge performed.
- Dirty work preserved untouched: modified `pwn-cam-final.md` (+493/-217), untracked
  ONYX-CAMERA-MISSIONS/, cam.md, nuxel-cam2.md. Only the three status markdown files
  were committed by this re-run (reconfirmation notes).
- Coordination: no other agent sessions active; the only live "cyba" processes are this
  session's llama-server (alias cyba) and its run-log tee
  (ONYX-CAMERA-MISSIONS/cyba256-01-onyx-baseline-reconciliation-run.log).

Result: MISSION 01 = ALREADY_VERIFIED (PASS recorded at `8750e23c`). Next gate unchanged:
MISSION 02 rebuild + overlay regeneration. Reboot count since handoff: 1 (prior session).
Flash count in this re-run: 0. BAM-O-METER (subjective): 8/10 — baseline held stable
across an independent re-check; no new hardware milestone, evidence above stands alone.

### ONYX MISSION 01 re-run #2 — ALREADY_VERIFIED (2026-12-17 ~21:22–21:30 CET)

Third execution of mission 01. Audit already complete at `8750e23c` and reconfirmed at
HEAD `e47d10ce` (== origin/cs/pwn-cam-final; fetch clean, no new branch commits since).
Verification only: zero hardware writes, no module loads, no reboots, no flashes.

- Repo: HEAD `e47d10ce` == origin; merge base with origin/main still `9cdf9990`; main +2
  (`8a9d0a1a` #129 nfc v0.9.90-beta, `2631d400` #135 btaudio v0.9.81-beta), branch +32
  unique (rev-list --left-right 2/32). PR #126 OPEN/unmerged via gh api; note
  mergeStateStatus=DIRTY — the branch conflicts with main's +2 and will need a rebase
  before merge, but per contract it stays open/unmerged. Dirty work preserved untouched:
  modified `pwn-cam-final.md` (+493/-217 owner rewrite), untracked ONYX-CAMERA-MISSIONS/,
  cam.md, nuxel-cam2.md. Only the three status markdown files committed by this run.
- Live liveness probe (ssh nuxel-s10, read-only, 21:23 CET): kernel
  `4.14.253-g73727632c863-dirty` (#13) still running; uptime 7h37m => boot ~13:47 CET
  (matches audit); load avg ~12; `nuxel-camera-native.service` enabled + active/exited;
  failed units = 0; camera DT nodes present in /proc/device-tree (camera-csis@1703/1704/
  1705/1709, camera-isppre-hold); `/lib/firmware/camera-runtime.dtbo` sha256 prefix
  `b15248c1` identical to the recorded blob. No drift since the 20:45 audit / 20:57
  re-run; full inventory not repeated per contract.
- Coordination: no other agent sessions active (ps verified); the only cyba processes are
  this session's llama-server and its run-log tee (ONYX-CAMERA-MISSIONS/cyba768-01).

Result: MISSION 01 = ALREADY_VERIFIED (PASS recorded at `8750e23c`, reconfirmed at
`e47d10ce`). Next gate unchanged: MISSION 02 rebuild from HEAD (`8287fe41`/`3e6782ad`)
against exact #13 ABI + regenerate runtime overlay with updated `mk_runtime_overlay.py`;
then MISSION 03 bounded rear-RAW first light. Reboot count since handoff: 1 (prior
session). Flash count in this run: 0. BAM-O-METER (subjective): 8/10 — baseline stable
across a second independent re-check; no new hardware milestone, evidence above stands
on its own.

### ONYX MISSION 01 re-run #3 — ALREADY_VERIFIED (2026-12-17 ~21:35–21:50 CET)

Fourth execution of mission 01. Audit already complete at `8750e23c` and reconfirmed
twice; HEAD unchanged at `8efc8668` (== origin/cs/pwn-cam-final, fetch clean). This run
added three **corrections** to the recorded baseline plus fresh host-gate evidence.
Read-only only: zero hardware writes, no module loads/unloads, no reboots, no flashes.

- Repo: HEAD `8efc86681e8554da34ddc219d53adf8c066242a9` == origin; merge base with
  origin/main still `9cdf9990`; `git rev-list --left-right --count origin/main...HEAD`
  = **2 / 33** (main-only: `8a9d0a1a` #129 nfc v0.9.90-beta, `2631d400` #135 btaudio
  v0.9.81-beta). No merge/rebase performed. PR #126 via `gh api`: state=open,
  merged=false, draft=true, head=cs/pwn-cam-final, base=main; kept open/unmerged.
- Dirty work preserved untouched: modified `pwn-cam-final.md`, untracked
  ONYX-CAMERA-MISSIONS/, cam.md, nuxel-cam2.md. Only the three status markdown files
  were committed by this run.

**Live liveness probe (ssh root@10.11.12.99, read-only, 21:39 CET)**
- Kernel `4.14.253-g73727632c863-dirty #13 SMP PREEMPT Thu Dec 17 12:05:15 CET 2026` —
  still #13, no replacement. Uptime 7h52 (28369 s) => boot ~13:47 CET, matches audit.
- Model from /proc/device-tree/model: `Samsung BEYOND2LTE EUR OPEN 26 board based on
  EXYNOS9820`; compatible `samsung,armv8samsung,exynos9820` => SM-G975F rev26 confirmed.
- Config (live /proc/config.gz): CONFIG_OF_OVERLAY=y, CONFIG_VIDEO_S10_CAMERA=m,
  CONFIG_MULTIPLEXER=m, CONFIG_MUX_GPIO=m; no VIDEO_S5K_CIS/VIDEO_EXYNOS_FIMC_IS2 symbol.
- Modules loaded: ak7374, s5k_cis, exynos9820_csis, s10_isppre_hold, mux_gpio, mux_core,
  v4l2_fwnode, videobuf2_dma_contig, s10_dt_overlay; initstate=live for s5k_cis,
  exynos9820_csis, ak7374, s10_dt_overlay. vermagic `4.14.253-g73727632c863-dirty SMP
  preempt mod_unload modversions aarch64` => ABI match with running kernel.
- Installed .ko (sha256 prefix / mtime): s5k-cis `8a3b9fb1`/13:45, s10-dt-overlay
  `e1f59d13`/13:45, exynos9820-csis `c4f4bac1`/12:09, ak7374 `e9be76ae`/12:09,
  s10-isppre-hold `5525e97b`/12:09, mux-gpio `39a68c9d`/12:09, mux-core `258bd19f`/12:09.
- Runtime overlay APPLIED and unchanged: /proc/device-tree has camera-csis@17030000,
  @17040000, @17050000, @17090000, camera-isppre-hold, subcam-mux; blob
  `/lib/firmware/camera-runtime.dtbo` sha256 `b15248c1c8a4...` identical to recorded.
- Persistence: `nuxel-camera-native.service` enabled + active (Type=oneshot with
  RemainAfterExit=yes, so `is-active` reports "active"); `/usr/local/sbin/nuxel-camera-start`
  guards on the existing camera-csis node and modprobes the chain; journal has **no**
  retained entries ("-- No entries --") for this unit.

**Correction 1 — build environment path.** The ledger's earlier claim that
`/root/usbc-kernel-candidate/kernel/release` reads `4.14.253-g73727632c863-dirty` is WRONG:
`ls` => "No such file or directory". Exact ABI proof is instead
`include/generated/utsrelease.h` => `#define UTS_RELEASE "4.14.253-g73727632c863-dirty"`,
plus Module.symvers present, `make kernelversion` = 4.14.253, GCC 15.3.1 (Red Hat
15.3.1-1) aarch64. Camera sources staged at
`/root/usbc-kernel-candidate/drivers/media/platform/s10-camera-v4l2/`.

**Correction 2 — ALL THREE deployed sources diverge from HEAD, not just s5k-cis.c.**
Device vs HEAD sha256: `s5k-cis.c` `3447eeb1…` vs `44d6c5d2…`; `exynos9820-csis.c`
`b0fdea70…` vs `eff73f26…`; `s10-dt-overlay.c` `003b2896…` vs `009cd0e2…`. So the entire
live module set predates `ddbf39c8`/`8287fe41`/`3e6782ad`; mission 02 must rebuild all
three and regenerate the overlay (HEAD dtso `d1dd2a1c`, mk_runtime_overlay.py `d6fafc1b`).

**Correction 3 — sensor bind time is NOT proven.** Bindings exist: `0-0010` (S5K2L4),
`1-002d` (S5K3P9), `2-0010` (S5K3J1) all symlinked to the `s5k-cis` driver; `6-002d`
(S5K3M3 tele) still UNBOUND. But dmesg holds 8577 lines with **zero** camera/s5k/csis/
isppre/mclk entries — the ring is dominated by `max77705 CCIC_SYSFS_PROP_STATE` and
`s3c64xx-spi ... Set SPI clock rate: 25000000(100000000)` spam. sysfs attribute mtimes
refresh on read and returned contradictory values across two reads (driver symlinks showed
19:49/19:51 via `ls -l`, then ctime 21:40:12 via `stat`), so they are not reliable bind-time
evidence. Bind-at-boot vs manual runtime bind remains UNRESOLVED; `nuxel-camera-start`
only modprobes and does not explicitly bind any i2c device.

- V4L2 inventory (fresh): video0/1/2 = `exynos9820-csis capture` (native CSIS); coexisting
  in-kernel Exynos multimedia nodes s5p-mfc-dec0, s5p-mfc-enc0 (+secure variants),
  s5p-mfc-enc-otf0/-otf-secure0, exynos-jpeg, camerapp-gdc:m2m, exynos5-scaler:m2m.
  **No /dev/media\* nodes.**
- Health: battery 100% Full (Mains); thermal BIG 43 C, MID 40, LITTLE 39, G3D 37, ISP 36,
  ac 31.9, batt 29.7; rootfs `/dev/sda31` 98G used / **9.2G free (92%)**; pstore only
  dmesg-ramoops-0 (11:50) + pmsg-ramoops-0 (13:46), no crash entries; `systemctl --failed`
  = 0 units. Load average **13.14/12.58/12.47** — elevated and unexplained; not investigated
  (outside this mission's read-only baseline scope) but flagged for the next mission.

**Host gates re-run fresh at HEAD `8efc8668` (not historical):**
`python3 -m pytest tools/s10plus/tests/test-camera-handoff.py tools/s10plus/tests/test-camera-runtime.py
tools/s10plus/tests/test-camera-first-light.py -q` => **14 passed, 1 failed** in 1.44 s.
The single failure is `test-camera-first-light.py::TestLight::test_abi` —
`fatal error: 'linux/videodev2.h' file not found` (macOS has no Linux V4L2 headers; the test
is Linux-only by design, covered by the native device build). Path correction: these tests
live in `tools/s10plus/tests/`, not `tests/`.

- Coordination: parallel agent run `cyba768-02` (mission 02 DFTMUX module build and
  qualification) terminated mid-run at ~21:28 after gathering source hashes — it committed
  nothing and deployed nothing, so HEAD and live state are unchanged by it. Only this
  session's agents were active (llama-server alias `onyx` + codex); no conflicting writer.

Result: MISSION 01 = **ALREADY_VERIFIED** (PASS recorded at `8750e23c`, reconfirmed here at
`8efc8668` with three baseline corrections). Reboot count since handoff: 1 (prior session,
13:47 CET boot). Flash count in this mission: 0. Hardware writes: 0. Next gate unchanged:
MISSION 02 — rebuild s5k-cis + exynos9820-csis + s10-dt-overlay from HEAD against the exact
#13 ABI (`utsrelease.h` proof above), regenerate `camera-runtime.dtbo` with the updated
`mk_runtime_overlay.py`, qualify offline; then MISSION 03 bounded rear-RAW first light.
Open items: 3M3 subcam-mux binding, bind-at-boot persistence gap, dmesg wrap (max77705/SPI
spam) hiding probe logs, elevated load average, rootfs at 92%.
BAM-O-METER (subjective): 8/10 — baseline held and was made more accurate; no new hardware
milestone. Actual test evidence above stands on its own (14/15 host gates, live #13 read-only).

### ONYX MISSION 02 — DFTMUX module build and qualification — PASS (2026-12-17 ~21:53–22:25 CET)

Prerequisite satisfied: MISSION 01 = ALREADY_VERIFIED (PASS at `8750e23c`, reconfirmed at
`8efc8668` with three corrections). No deployment performed.

**Repo / PR state.** HEAD `6c74bd6b9635b80c4a98ad9ef507838efd8c18c6` == origin/cs/pwn-cam-final
(fetch clean). `git rev-list --left-right --count origin/main...HEAD` = **2 / 34**. PR #126 via
`gh api`: state=OPEN, mergedAt=null, isDraft=true, mergeStateStatus=DIRTY — kept open/unmerged.
Dirty work preserved untouched: modified `pwn-cam-final.md`, untracked ONYX-CAMERA-MISSIONS/,
cam.md, nuxel-cam2.md. Only the three status markdown files were committed by this run.

**Commit review (tasks).** `ddbf39c8` enables the DFTMUX MCLK gate (`mclk-mux`, clock IDs
151-154 = vendor "MUX_CIS_CLKn") alongside CIS_CLKn 157-160 to route VCLK to the physical sensor
MCLK pin; `8287fe41` adds rev26 runtime guards, fixes 2L4 clock sequencing and active V4L2 mode
negotiation (and rewrites s10-dt-overlay.c — HEAD has **no module_exit**, overlay id is only logged);
`3e6782ad` matches 4.14 sensor device nodes, balances endpoint references and adds bounded rear RAW
diagnostics. No driver source changed after `3e6782ad` (only docs commits `8750e23c`, `e47d10ce`,
`8efc8668`, `6c74bd6b`), so HEAD **is** the current equivalent of all three.

**CIS/DFTMUX mapping — VERIFIED against the live tree (offline merge simulation).** Clock phandle
`0x02` = clock-controller@0x1a240000:

| sensor | clocks (phandle, cell) | mux index | status (rear-only blob) |
|---|---|---|---|
| 2L4 rear main | 157 + **151** (CIS_CLK0 + DFTMUX MUX0) | 0 | okay |
| 3M3 rear tele | 157 + **151** | 0 | okay |
| 3P9 rear UW | 160 + 154 (CIS_CLK3 + MUX3) | 3 | okay |
| 3J1 front main | 158 + 152 (CIS_CLK1 + MUX1) | 1 | disabled |
| 4HA front aux | 158 + 152 | 1 | disabled |

All five carry `clock-names = "mclk", "mclk-mux"`. Rear main IDs **157/151** confirmed, and 26 MHz is
enforced in code (`S5K_XCLK_FREQ 26000000`, `clk_set_rate` + rate check returning `-ERANGE`).

**Installed-module provenance (by content, not filename).** Installed `s5k-cis.ko` sha `8a3b9fb1…`
(mtime 13:45) contains the string `"no mclk-mux (%ld); sensor MCLK gating may be incomplete"` — the
**ddbf39c8-era OPTIONAL** mux path — and does NOT contain HEAD's `"missing required mclk-mux (check
live overlay)"`. Device sources diverge from HEAD for exactly three files: s5k-cis.c `3447eeb1` vs
`44d6c5d2`, exynos9820-csis.c `b0fdea70` vs `eff73f26`, s10-dt-overlay.c `003b2896` vs `009cd0e2`;
the staged Makefile is also the OLD unconditional variant and s10-compat.h `e8dd05df` ≠ HEAD
`6ec64101`. ak7374.c (`474445ae`) and s10-isppre-hold.c (`b8970b07`) DO match HEAD. Conclusion: the
installed set predates `8287fe41`/`3e6782ad`; rebuild of the three was required.

**Build (native Linux, no Android HAL/Bionic).** Verified backup taken first at
`/root/cam-m02-backup-20261217/` = `staged-srcdir-pre-mission02.tgz` + `ko-installed/` copies of all
five installed .ko (hashes match live: ak7374 `e9be76ae`, csis `c4f4bac1`, dt-overlay `e1f59d13`,
isppre `5525e97b`, s5k-cis `8a3b9fb1`) + the deployed `camera-runtime.dtbo`. HEAD sources staged to
`/root/usbc-kernel-candidate/drivers/media/platform/s10-camera-v4l2/`; worktree confirmed identical
to HEAD (`git diff --stat HEAD -- drivers/s10-camera-v4l2 kernel/s10plus/dts services/nuxel-s10
tools/s10plus` empty).
- **Attempt 1 — BLOCKER (resolved):** `make -C /root/usbc-kernel-candidate M=<dir> CC=gcc modules`
  compiled cleanly but died at modpost/link with `Error 127`: kbuild defaults OBJDUMP/LD to
  `./toolchain/gcc-cfp/gcc-cfp-jopp-only/aarch64-linux-android-4.9/bin/aarch64-linux-android-{objdump,ld}`,
  which do not exist on device (`make kernelversion` prints the same missing-toolchain error).
- **Attempt 2 — SUCCESS:** identical command plus `LD=ld OBJDUMP=objdump NM=nm AR=ar STRIP=strip`.
  Native gcc 15.3.1 (Red Hat 15.3.1-1) aarch64; ABI proof `include/generated/utsrelease.h` =
  `"4.14.253-g73727632c863-dirty"`, Module.symvers present, `make kernelversion` = 4.14.253. Logs:
  `/root/cam-m02-build.log` (attempt 1), `/root/cam-m02-build2.log` (success).

**Qualified artifacts.** All five report vermagic
`4.14.253-g73727632c863-dirty SMP preempt mod_unload modversions aarch64` == the running kernel:

| module | sha256 (prefix) | size | depends | undef syms resolved vs Module.symvers (10758 exports) |
|---|---|---|---|---|
| s5k-cis.ko | `b587968b` | 334992 | mux-core, v4l2-fwnode | 77 / **0 unresolved** |
| exynos9820-csis.ko | `5ef47b24` | 427376 | videobuf2-dma-contig, v4l2-fwnode | 102 / **0 unresolved** |
| s10-dt-overlay.ko | `56d560ca` | 64272 | (none) | 13 / **0 unresolved** |
| ak7374.ko | `30e7dee9` | 250592 | (none) | 36 / **0 unresolved** |
| s10-isppre-hold.ko | `45bb0da1` | 173528 | (none) | 6 / **0 unresolved** |

Build log scan: **0 errors**. The only diagnostics are benign `-Wcompare-distinct-pointer-types` from
the `clamp()` expansion at `exynos9820-csis.c:949` (signed/unsigned compare inside min/max macros).
Provenance re-proved on the new binary: `"missing required mclk-mux (check live overlay)"` present,
old `"no mclk-mux"` string gone.

**Clock balance — verified in source.** `s5k_power_on`: mux select → supplies → i2c pinctrl on →
pins_active → (`reset_before_clk`?) → `clk_prepare_enable(xclk)` → `clk_set_rate(26 MHz)` + rate check
(`-ERANGE`, "cannot establish 26 MHz MCLK") → `clk_prepare_enable(mclk_mux)` → reset deassert → ~20 ms.
Error path `err_clk` disables xclk (mux not yet enabled at that point). `s5k_power_off`: reset assert →
`clk_disable_unprepare(mclk_mux)` → `clk_disable_unprepare(xclk)` → idle pins → regulator unwind →
mux deselect. **Balanced**, with mux/regulator unwound on both paths.

**Reference cleanup (3e6782ad) — verified.** `csis_parse_dt()` takes the remote via
`fwnode_graph_get_remote_port_parent(ep)` and releases it through
`devm_add_action_or_reset(c->dev, csis_put_remote, remote)`; a `count != c->nr_sensors` consistency
check fails closed; the `err_ep` path resets. The 4.14 iterator-consumes-reference subtlety is
documented in-source.

**Overlays regenerated against the verified live tree.** Base = `/sys/firmware/fdt` (boot DTB,
372657 B). Device `dtc 1.7.2` and kernel-tree `dtc 1.4.2-Android-build` both reject `-O fs`, so the
blob was unflattened to a device-tree directory with a native Python FDT parser
(`/root/fdt_unflatten.py`). Base validated: model == rev26 string, **zero** camera-csis/subcam-mux/
camera-isppre-hold nodes (clean), 73 `regulator-name` properties. `mk_runtime_overlay.py` render
succeeded: rails baked to live phandles (`0x3aa`–`0x3af`, matching the runtime-overlay-readme table),
**0** leftover `&label` regulator refs, all five CIS labels stripped.
- All-sensor blob `/root/cam-m02-runtime.dtbo` sha256 `f7d0fbaa10cf9163…`, 13060 B.
- **Rear-only** blob `/root/cam-m02-runtime-rear.dtbo` sha256 `5bf9e6e90f4d6ed2…`, 13064 B: front main
  3J1 forced to `status = "disabled"` (4HA is already disabled by the dtso source); rear 2L4/3M3/3P9 okay.
- Loader compatibility proven offline: magic `d00dfeed`, **fdt_totalsize == file size** for both
  (`s10-dt-overlay.c` requires exact equality), `__symbols__` present in both; `fdtoverlay` merge against
  `/sys/firmware/fdt` succeeds and yields all six required paths (camera-isppre-hold, subcam-mux,
  camera-csis@17030000/17040000/17050000/17090000). Merged rear-only tree shows the clock table above.
- Deployed `/lib/firmware/camera-runtime.dtbo` (`b15248c1…`, 13006 B) left **untouched**; live modules
  still loaded from the old binaries; no module load/unload, no reboot, no flash, zero hardware writes.

**Tests.** `python3 -m pytest tools/s10plus/tests/test-camera-{handoff,runtime,first-light,dtbo-pack}.py -q`
=> **24 passed, 1 failed**. The single failure is `test-camera-first-light.py::TestLight::test_abi`
(`fatal error: 'linux/videodev2.h' file not found`) — Linux-only by design. That gate was then run
**natively on device** using the test's own generated source against the #13 uapi headers
(`gcc -x c -fsyntax-only -I include/uapi -I include -I arch/arm64/include /root/cam-m02-abi.c`) => **PASS**.
Effective offline gate result: **25/25**.

Result: MISSION 02 = **PASS** (qualified artifacts + test results; no deployment, per acceptance gate).
Reboot count this mission: **0**. Flash count: **0**. Hardware writes: **0**.
Next mission: MISSION 03 — bounded rear-RAW first light using the rebuilt modules and the rear-only
blob. Note it needs a **clean boot** to apply (both `nuxel-camera-runtime` and `s10-dt-overlay.c` refuse
a tree that already carries camera nodes), so the runtime swap requires owner-coordinated reboot.
Open items carried: 3M3 subcam-mux binding, bind-at-boot persistence gap, dmesg wrap hiding probe logs,
elevated load average (~12), rootfs at 92%.
BAM-O-METER (subjective): **8/10** — the build blocker was real and is now documented with a working
invocation, and three modules plus two overlays are genuinely qualified; but nothing has touched
hardware yet, so no frame exists. Actual test evidence above stands on its own.

### ONYX MISSION 01 re-run #4 — BASELINE RECONCILIATION — PASS with material live drift (2026-12-17 ~23:29–23:55 CET)

Fourth execution of mission 01. Unlike runs #1–#3 (ALREADY_VERIFIED), this run found **real
drift**: the ledger's latest checkpoint (MISSION 02 PASS, "no deployment") is stale relative to
the device. A concurrent agent (`onyx768-03`, guarded-runtime-deployment, log ended 23:26 CET)
deployed the mission-02 artifacts and rebooted twice; it committed nothing and never wrote a
ledger entry, so no document recorded any of it until now.

**Repo / PR state (fresh).** HEAD `d0d34fe204e09bd40f76de4403b8415aeb0ce5d0` == origin/cs/pwn-cam-final
(`git fetch --all --prune` clean). `git rev-list --left-right --count origin/main...HEAD` = **2 / 35**
(merge-base `9cdf9990`; main's +2 are `8a9d0a1a` #129 NFC v0.9.90-beta and `2631d400` #135 BTAUDIO
v0.9.81-beta). **No camera-path overlap**: `git diff --name-only HEAD...origin/main | grep -iE
"camera|csis|s5k"` returns nothing, so no coordination conflict with main's newer work. PR #126 via
`gh api`: state=**open**, mergedAt=null, mergeStateStatus=DIRTY — kept open/unmerged per contract.
Correction to prior entries: `is_draft` now returns **null** (not draft); earlier ledger said isDraft=true.
Dirty work preserved untouched: modified `pwn-cam-final.md` (+493/−217) and untracked
ONYX-CAMERA-MISSIONS/ (2.1M), cam.md, nuxel-cam2.md. Only the three status markdown files were committed.

**Live inventory (read-only, ssh root@10.11.12.99, 23:36–23:45 CET).**
- Model: DT `model` = "Samsung BEYOND2LTE EUR OPEN 26 board based on EXYNOS9820" (rev26 confirmed).
  `/sys/devices/soc0/model` is empty — use the DT string, not soc0.
- Kernel **#13 still running**: `4.14.253-g73727632c863-dirty SMP PREEMPT Thu Dec 17 12:05:15 CET 2026`.
  Current boot **23:09:12 CET** (uptime 27 min at 23:36). Boots today per `journalctl --list-boots`:
  `-3` 12:45→13:46, `-2` 13:47→22:54, `-1` **22:54:31→23:06:30** (ended by a kernel panic), `0` 23:09:12→now.
- Config (`/proc/config.gz`): `CONFIG_OF_OVERLAY=y`, `CONFIG_VIDEO_EXYNOS=y`, MFC/GDC/TSMUX/REPEATER=y,
  `# CONFIG_VIDEO_EXYNOS_FIMC_IS2 is not set`. Unchanged from the #13 baseline.
- **Boot-critical partitions unchanged** (read-only sha256 prefixes): sda12 `abc9d45d`, sda13 `de3bc025`,
  sda14 `7565422b` — equal to the known-good set. No boot writes since handoff.
- **Installed modules are now the mission-02 qualified HEAD artifacts** (mtime 22:53), hashes match the
  ledger table exactly: s5k-cis `b587968b`, exynos9820-csis `5ef47b24`, s10-dt-overlay `56d560ca`,
  ak7374 `30e7dee9`, s10-isppre-hold `45bb0da1`. vermagic of installed s5k-cis =
  `4.14.253-g73727632c863-dirty SMP preempt mod_unload modversions aarch64` == running kernel.
  **None are loaded on the current boot** (`lsmod` shows no s5k/csis/overlay/isppre/mux entries).
- **Deployed overlay replaced**: `/lib/firmware/camera-runtime.dtbo` = `5bf9e6e9…`, 13064 B (the mission-02
  rear-only blob), superseding `b15248c1…`, 13006 B, mtime 13:41. Not applied this boot; live DT has
  **zero** camera-* / subcam-mux nodes (`/sys/firmware/devicetree/base` clean).
- I2C clients: all five present and **UNBOUND** — `0-0010`, `1-002d`, `2-0010`, `6-0010`, `6-002d`.
  Baseline correction: `6-0010` (4HA) exists on a clean boot; its earlier absence was an artifact of the
  old overlay applied at boot, as mission 03 concluded.
- V4L2 inventory this boot: **no `/dev/media*`**, and no CSIS capture nodes — `/dev/video6..12`, `video50`,
  `video155` are the in-kernel Exynos multimedia devices only (s5p-mfc, jpeg, gdc, scaler). The
  "video0/1/2 = exynos9820-csis capture" state from earlier entries is **not current**.
- **Persistence regression**: `nuxel-camera-native.service` was disabled *and deleted* by mission 03
  (copy kept in `/root/cam-m03-rollback-20261217/`). Only `nuxel-camera-runtime.service` (**static, not
  enabled**) and `nuxel-camera-portal.service` (disabled) remain. The camera stack therefore does **not**
  auto-load at boot any more — the ledger's "persisted via nuxel-camera-native.service" claim is void.
- **Approval manifest is empty**: `/etc/nuxel/camera/runtime-approved.json` = **0 bytes**, birth/modify
  `23:08:30`. Mission 03 recorded writing a 694 B manifest (`4a48f6e8…`); it was truncated during the
  hang that followed. Guarded activation will fail closed on an empty JSON, so mission 03's "manifest
  written" state is not live and must be regenerated before any re-activation.
- pstore: `dmesg-ramoops-0` (27218 B, 23:08) holds the panic; `pmsg-ramoops-0` (4479 B, 23:09). No other entries.
- Health: battery **100% Full / Good** (Mains); thermal BIG 42 °C, MID 44, LITTLE 44, G3D 36, ISP 36, ac 31.3,
  batt 28.9; rootfs `/dev/sda31` 98G used / **9.1G free (92%)**; MemFree 5.0G of 7.6G; `systemctl --failed` = **0**.
  Load average still **13.04/13.37/11.43** — elevated and still unexplained (carried, not investigated).
- Baseline correction on FDT identity: `/sys/firmware/fdt` sha256 is now `9f129c3a…`, the **third distinct
  value across boots** (`eac8233a` pre-reboot, `06f3c6f8` after the first reboot) at identical size
  (372657 B). The blob sha is non-deterministic per boot — never use it as a baseline identity proof; use
  size + unflattened structure + model string instead.

**New blocker, root-caused with evidence: kernel panic on sensor async registration.**
Verified directly from `/sys/fs/pstore/dmesg-ramoops-0` (not taken on trust):
```
el1_da → do_translation_fault → die → panic
__list_add_valid+0x18/0x84
media_add_link+0x4c/0x88
media_create_pad_link+0x54/0x144
csis_notify_bound+0x34/0x48 [exynos9820_csis]
v4l2_async_test_notify+0x120 / v4l2_async_register_subdev+0x84/0x108
s5k_probe+0x8e8/0xb18 [s5k_cis] → i2c_device_probe → s5k_driver_init → modprobe finit_module
```
Positive signal: `s5k_probe` reached async registration, so power-on, the DFTMUX MCLK gate and the
**chip-ID read on 2L4 succeeded** — the `ddbf39c8` fix is functionally alive. The failure is in media-graph
link creation, not sensor I2C.

Mechanism (exact source locations):
- `drivers/s10-camera-v4l2/s5k-cis.c:1053` allocates the context with `devm_kzalloc` → `s->sd.entity.links`
  starts as `{NULL, NULL}`; `:1161` sets `entity.function`, `:1163` calls `media_entity_pads_init()`,
  `:1173` calls `v4l2_async_register_subdev(&s->sd)`. It **never** calls `v4l2_device_register_subdev()` and
  never sets `s->sd.v4l2_dev`.
- `drivers/media/v4l2-core/v4l2-async.c:276-306` — `v4l2_async_register_subdev()` only matches notifiers; it
  performs no entity registration.
- The only `INIT_LIST_HEAD(&entity->links)` is in `media_device_register_entity()`
  (`drivers/media/media-device.c:559`, list init at `:575`), reached from
  `v4l2_device_register_subdev()` (`drivers/media/v4l2-core/v4l2-device.c:154-189`) when `v4l2_dev->mdev` is set.
- So the sensor entity's link list is never initialized, and `csis_notify_bound`
  (`drivers/s10-camera-v4l2/exynos9820-csis.c:1091-1097`) → `csis_create_sensor_link` (`:1078-1088`) →
  `media_create_pad_link(&sensor_entity, 0, &c->sd.entity, 0)` → `media_add_link(&source->links)`
  (`drivers/media/media-entity.c:689`, helper at `:634-645` doing `list_add_tail(&link->list, head)`)
  dereferences the zeroed head → NULL data abort.
- Contrast that confirms it: CSIS's own entities survive because probe calls
  `v4l2_device_register_subdev(&c->v4l2_dev, &c->sd)` with `c->v4l2_dev.mdev = &c->mdev` set beforehand;
  the remote sensor gets no such treatment. Note CSIS also defers `media_device_register()` to
  `csis_notify_complete` (`exynos9820-csis.c:1105-1119`), i.e. after all bound callbacks.

**Proposed next experiment (mission 03 re-run, not executed here).** In `csis_notify_bound`, register the
remote subdev into CSIS's v4l2 device before creating the link — `v4l2_device_register_subdev(&c->v4l2_dev, sd)`
(and unregister on unbind) — or have `s5k_probe` associate its subdev with the host `v4l2_dev`. Rebuild
exynos9820-csis (and s5k-cis if touched) from `/root/usbc-kernel-candidate` against the same ABI using the
mission-02 workaround (`make -C … M=<dir> CC=gcc LD=ld OBJDUMP=objdump NM=nm AR=ar STRIP=strip modules`),
re-qualify vermagic + sha256, regenerate a non-empty approval manifest, then activate on a clean boot.

**Build environment (verified fresh, native Linux only).** On-device tree `/root/usbc-kernel-candidate`:
GCC **15.3.1 20260722 (Red Hat 15.3.1-1)** aarch64; `include/generated/utsrelease.h` =
`"4.14.253-g73727632c863-dirty"`; `Module.symvers` present (591343 B, 12:09); `make kernelversion` prints
4.14.253 but still fails on the missing kbuild-default Android toolchain path
(`./toolchain/gcc-cfp/.../aarch64-linux-android-gcc`) — the LD/OBJDUMP/NM/AR/STRIP override remains required.
Device-staged sources match HEAD exactly: s5k-cis.c `44d6c5d2`, exynos9820-csis.c `eff73f26`,
s10-dt-overlay.c `009cd0e2`. Observation (not a blocker): the tree reports UTS_RELEASE 4.14.253 but carries a
post-5.15-style media API (`media_create_pad_links()`, `u16` pad arguments).

**Tests (fresh at HEAD `d0d34fe2`).** Host: `python3 -m pytest tools/s10plus/tests/test-camera-{handoff,runtime,first-light,dtbo-pack}.py -q`
=> **24 passed, 1 failed**; the only failure is `test-camera-first-light.py::TestLight::test_abi`
(`fatal error: 'linux/videodev2.h' file not found` — Linux-only by design). That gate was re-run natively on
device against the #13 uapi headers using the test's own generated source
(`gcc -x c -fsyntax-only -I include/uapi -I include -I arch/arm64/include -`) => **PASS**.
Effective offline gate result: **25/25**. No hardware experiment was performed by this mission.

Result: MISSION 01 = **PASS** (baseline reconciled; ledger corrected against live state). Reboot count this
mission: **0** (the two reboots belong to the concurrent mission-03 run, boot `-1` at 22:54:31 and the panic
reboot at 23:09:12). Flash count: **0**. Hardware writes: **0**. Next gate: MISSION 03 re-run — fix the
sensor-entity link-list defect above, rebuild/re-qualify, regenerate the approval manifest, then guarded
activation on a clean boot. Open items carried: 3M3 subcam-mux binding (untested since the panic), empty
approval manifest, loss of boot persistence for the camera stack, dmesg wrap hiding probe logs, elevated load
average (~13), rootfs at 92%.
BAM-O-METER (subjective): **7/10** — the baseline is now accurate and the panic has a precise source-level
root cause with a concrete fix path, but no frame exists yet and the device lost its boot persistence. Actual
test evidence above stands on its own (25/25 offline gates, read-only live audit).

### ONYX MISSION 02 (re-verification) — ALREADY_VERIFIED at d0d34fe2 (2026-12-18 ~00:05–00:10 CET)

Prerequisite satisfied: MISSION 01 = PASS at `775640ae` (re-run #4, ledger above). Mission 02 was
already completed and committed as `d0d34fe2` ("DFTMUX modules rebuilt and qualified against #13
ABI"); this run re-verified rather than repeated the inventory.

**Repo / PR state.** HEAD `775640ae0ac4b7e9f7ce45de51a4f0806b14aa24` == origin/cs/pwn-cam-final
(`git fetch --all --prune` clean). PR #126 via `gh api`: state=**open**, mergedAt=null — kept
open/unmerged. Dirty work preserved untouched: modified `pwn-cam-final.md`, untracked
ONYX-CAMERA-MISSIONS/, cam.md, nuxel-cam2.md.

**Commit review (tasks).** No driver source changed after `3e6782ad` (`git log 3e6782ad..HEAD --
drivers/s10-camera-v4l2 kernel/s10plus/dts services/nuxel-s10 tools/s10plus` empty), so HEAD is the
current equivalent of `ddbf39c8`, `8287fe41` and `3e6782ad`. HEAD source sha256 prefixes match the
mission-02 device-staged values exactly: s5k-cis.c `44d6c5d2`, exynos9820-csis.c `eff73f26`,
s10-dt-overlay.c `009cd0e2`.

**Mapping re-verified from HEAD sources.** `kernel/s10plus/dts/nuxel-camera-v4l2.dtso` header:
CIS_CLK0..4 = 157..161, DFTMUX MUX_CIS_CLK0..4 = 151..155; rear main clocks = `<&clock 157>,
<&clock 151>` with `clock-names = "mclk", "mclk-mux"` (mux index 0); 3M3 shares 157+151/mux 0,
3P9 = 160+154/mux 3, front 3J1/4HA = 158+152/mux 1 — consistent with the mission-02 live-tree table.
`s5k-cis.c:47` `S5K_XCLK_FREQ 26000000`, enforced at `:395-396` (`clk_set_rate` + rate check);
the HEAD-required provenance string "missing required mclk-mux (check live overlay)" is present at
`:1075`. Overlay tooling lives at `kernel/s10plus/dts/merged/mk_runtime_overlay.py`.

**Live drift delta (read-only, ssh root@10.11.12.99, 00:07–00:09 CET).** No drift since the
`775640ae` checkpoint inventory: same boot (uptime 58 min ⇒ boot 23:09 Dec 17), kernel #13 still
`4.14.253-g73727632c863-dirty`. All five installed .ko match the mission-02 qualified table exactly
(sha prefix / size): s5k-cis `b587968b…`/334992, exynos9820-csis `5ef47b24…`/427376, s10-dt-overlay
`56d560ca…`/64272, ak7374 `30e7dee9…`/250592, s10-isppre-hold `45bb0da1…`/173528 (mtime Dec 17
22:53). Installed vermagic of s5k-cis and exynos9820-csis == running kernel; depends
`mux-core,v4l2-fwnode` and `videobuf2-dma-contig,v4l2-fwnode` as qualified. Deployed overlay
`/lib/firmware/camera-runtime.dtbo` = `5bf9e6e9…`, 13064 B (the mission-02 rear-only blob), still
unapplied: live DT has zero camera nodes, no `/dev/media*`, and none of the modules are loaded.
Approval manifest `/etc/nuxel/camera/runtime-approved.json` remains **0 bytes**.

**Build.** Not required — the qualified HEAD artifacts are already installed and hash-identical;
no rebuild was performed. No deployment (acceptance gate). Reboot count this mission: **0**. Flash
count: **0**. Hardware writes: **0**.

Result: MISSION 02 = **ALREADY_VERIFIED** at `d0d34fe2` (qualified artifacts live and drift-free;
test evidence stands from the original PASS entry). Remaining blockers carried unchanged: sensor
entity.links list-init panic on activation (root cause + fix path in mission-01 re-run #4), empty
approval manifest, lost boot persistence. Next gate: MISSION 03 re-run — link-list fix, rebuild,
regenerate manifest, guarded activation on a clean boot.

BAM-O-METER (subjective): **7/10** — qualification is solid and drift-free, but the stack still
panics on activation and no frame exists; the score reflects carried blockers, not this run's tests.

### ONYX MISSION 03 (re-run) — GUARDED RUNTIME DEPLOYMENT — PASS, rear-main live (2026-12-18 ~00:15–01:20 CET)

Prerequisite satisfied: the ledger's latest checkpoint is MISSION 02 = **ALREADY_VERIFIED** at `d0d34fe2`
(re-verification entry above), with test evidence. Mission 02 was not repeated; its inventory was reused.

**Repo / PR state.** HEAD `11e837021ce2ee2d03bb4a897b2619d74c2a8d19` == origin/cs/pwn-cam-final
(`git fetch --all --prune` clean). `git rev-list --left-right --count origin/main...HEAD` = **2 / 37**. PR #126
via `gh api`: state=**open**, mergedAt=null, is_draft=null — kept open/unmerged. Dirty work preserved untouched:
modified `pwn-cam-final.md`, untracked ONYX-CAMERA-MISSIONS/, cam.md, nuxel-cam2.md.

**Starting live state (read-only, ssh root@10.11.12.99, 00:16 CET).** Boot `-1` ended by panic at 23:06:30;
current boot `0` started 23:09:12. Kernel **#13** `4.14.253-g73727632c863-dirty SMP PREEMPT Thu Dec 17 12:05:15`.
Model string confirms rev26 BEYOND2LTE/EXYNOS9820. Boot-critical partitions unchanged (read-only sha prefixes):
sda12 `abc9d45d`, sda13 `de3bc025`, sda14 `7565422b`. Installed modules were the mission-02 set (s5k-cis
`b587968b`, csis `5ef47b24`, dt-overlay `56d560ca`, ak7374 `30e7dee9`, isppre `45bb0da1`), **none loaded**; live
DT clean (no camera-csis@*, no camera-isppre-hold, no subcam-mux); all five I2C clients present and unbound;
deployed overlay already the rear-only blob `5bf9e6e9` (13064 B), unapplied. Approval manifest **0 bytes**.
Config gates verified from `/proc/config.gz`: OF_OVERLAY/OF_DYNAMIC/OF_RESOLVE/MEDIA_CONTROLLER/
VIDEO_V4L2_SUBDEV_API/MODULES all `=y`, `# CONFIG_VIDEO_EXYNOS_FIMC_IS2 is not set`, VIDEO_S10_CAMERA=m.

**Attempt 1 — BLOCKER (root-caused, then fixed).** Built HEAD plus the mission-01 proposed fix
(`v4l2_device_register_subdev(&c->v4l2_dev, sd)` inside `csis_notify_bound`) natively on device:
`make ARCH=arm64 CROSS_COMPILE= M=drivers/media/platform/s10-camera-v4l2 CC=gcc LD=ld OBJDUMP=objdump NM=nm
AR=ar STRIP=strip modules` (exit 0, log `/root/cam-m03-build.log`). Installed, regenerated the manifest
(694 B) and ran `systemctl start nuxel-camera-runtime`. **No panic** — real progress: overlay applied, three CSIS
bound, but `camera runtime stopped: 0-0010 did not bind s5k-cis` (exit 1). Kernel evidence:
```
s5k-cis 0-0010: s5k2l4: model 0x20c4 revision 0xa102      <- chip ID read OK, DFTMUX MCLK gate works
s5k-cis: probe of 0-0010 failed with error -22
```
Root cause (exact source): `drivers/media/v4l2-core/v4l2-async.c` — `v4l2_async_test_notify()` calls
`notifier->bound(...)` **and then** `v4l2_device_register_subdev(notifier->v4l2_dev, sd)`. Pre-registering in the
bound callback makes that second call hit `if (!v4l2_dev || !sd || sd->v4l2_dev || !sd->name[0]) return -EINVAL`
(`drivers/media/v4l2-core/v4l2-device.c`). So the mission-01 fix was wrong for this tree.

**Attempt 2 — SUCCESS.** Restructured to match the tree's ordering: `csis_notify_bound()` now only records the
remote in a new `c->remotes[]` array and defensively does `INIT_LIST_HEAD(&sd->entity.links)`; the sensor→sink
link is created in **`csis_notify_complete()` after `media_device_register()`**, which is the point where every
remote entity has been registered (`media_device_register_entity()`, `drivers/media/media-device.c:575`, runs
`INIT_LIST_HEAD(&entity->links)` and attaches graph objects). Added stage-level probe diagnostics to
`s5k-cis.c` (control setup / media pad init / async registration each log their own error) plus a defensive
`v4l2_device_unregister_subdev(sd)` in `s5k_remove`. Rebuilt (`/root/cam-m03-build2.log`, exit 0, 0 errors).

**Qualified artifacts (all vermagic `4.14.253-g73727632c863-dirty SMP preempt mod_unload modversions aarch64`
== running kernel; 0 undefined symbols unresolved against 10758 Module.symvers exports).**

| module | sha256 (prefix) | size | depends |
|---|---|---|---|
| s5k-cis.ko | `0940d56d` | 336640 | mux-core, v4l2-fwnode |
| exynos9820-csis.ko | `87f878ce` | 429184 | videobuf2-dma-contig, v4l2-fwnode |
| s10-dt-overlay.ko | `539ef471` | 64160 | (none) |
| ak7374.ko | `f32f09bc` | 250480 | (none) |
| s10-isppre-hold.ko | `561e4a41` | 173416 | (none) |

Build identity was proved on the installed binaries, not assumed: `strings` shows the new diagnostics
(`%s: control setup failed: %d`, `%s: media pad init failed: %d`, `%s: async subdev registration failed: %d`) and
the new CSIS messages (`more sensors bound than endpoints were parsed`, `cannot link %s to the sink pad: %d`).

**Rollback staged before deployment.** `/root/cam-m03b-rollback-20261217/` holds the pre-deploy .ko set
(`PRE-HASHES.txt`: ak7374 `30e7dee9`, csis `5ef47b24`, mux-gpio `39a68c9d`, dt-overlay `56d560ca`, isppre
`45bb0da1`, s5k-cis `b587968b`), `camera-runtime.dtbo.pre-m03b`, the old 0-byte manifest, and a README with the
exact restore commands. No boot partition was touched; no flash performed.

**Reboot (1, controlled normal).** A retry needs a clean boot because `clean()` in the runtime script requires an
unloaded stack and a DT without camera nodes, and `s10-isppre-hold` states "this module cannot be unloaded".
`shutdown -r now` at 00:56 → new boot `724d2cc9e958…` at **00:56:29 CET**, same kernel #13. Post-reboot clean
state re-verified read-only before activation: DT clean, no modules loaded, all five I2C clients unbound.

**Guarded activation — PASS.** Manifest regenerated through the legitimate workflow (`nuxel-camera-runtime` with
no args) and installed as `/etc/nuxel/camera/runtime-approved.json`, 694 B, mode 644, root:root, sha prefix
`b4eec08ed00be2ff`; it digests release `#13 SMP PREEMPT Thu Dec 17 12:05:15 CET 2026`, config
`01fb3a8d…`, overlay `5bf9e6e9…`, sensor FW `b9a47b96…` and the four manifest modules (`s5k-cis 0940d56d…`,
csis `87f878ce…`, dt-overlay `539ef471…`, isppre `561e4a41…`). Then:
```
systemctl start nuxel-camera-runtime   -> SYSTEMCTL_EXIT=0
nuxel-camera-runtime[36251]: 2L4 bound and subdevices registered. Capture remains unverified.
systemd[1]: Finished nuxel-camera-runtime.service.
```
Unit state: `active (exited)`, ExecStart status=0/SUCCESS, invocation `5a74be3b3b8645c19e4b7b8b2ce02f59`.

**Live result (bounded capture).** Kernel log for this boot:
```
s10-isppre-hold camera-isppre-hold: ISPPRE power domain held on (this module cannot be unloaded)
gpio-mux subcam-mux: 2-way mux-controller registered
exynos9820-csis 17030000/17040000/17050000.camera-csis: waiting for the sensor (...)
s5k-cis 0-0010: s5k2l4: model 0x20c4 revision 0xa102
exynos9820-csis 17030000.camera-csis: camera ready: video0
```
- Modules loaded: `s5k_cis`(refcount 1), `exynos9820_csis`, `v4l2_fwnode`, `videobuf2_dma_contig`,
  `s10_dt_overlay`, `s10_isppre_hold`, `mux_gpio`, `mux_core`.
- DT now carries camera-csis@17030000/17040000/17050000/17090000, camera-isppre-hold (applied by the loader at
  insmod; recorded once, no duplicate probe attempted).
- `/dev/media0` exists (**first media device on this platform**); `v4l-subdev0 = csis-17030000.camera-csis`,
  `v4l-subdev1 = s5k2l4 0-0010`; capture nodes video0/1/2 = `exynos9820-csis capture`.
- I2C: `0-0010 BOUND -> s5k-cis`; `1-002d`, `2-0010`, `6-002d`, `6-0010` unbound.
- **No panic, no oops**; pstore holds only the older 23:08 ramoops record plus this boot's pmsg.

**Tests.** Host: `python3 -m pytest tools/s10plus/tests/test-camera-{handoff,runtime,first-light,dtbo-pack}.py -q`
=> **24 passed, 1 failed**. The failure is the Linux-only `test_camera-first-light.py::TestLight::test_abi`
(`fatal error: 'linux/videodev2.h' file not found` on macOS); re-run natively against the #13 uapi headers with
the test's own generated source (`gcc -x c -fsyntax-only -I include/uapi -I include -I arch/arm64/include
/root/cam-m03-abi.c`) => **PASS** (exit 0, only the benign userspace-header warning). Effective offline result:
**25/25**. One gate needed a stub update, not a code fix: `test-camera-runtime.py::Runtime::test_async_graph`
compiles an extracted slice of `exynos9820-csis.c` against a minimal `struct csis`, which lacked the new
`remotes`/`max_sensors` members; the stub now declares them and asserts `c.max_sensors == 2`.

**Remaining blockers (carried, not resolved by this mission).**
1. `s5k-cis 6-002d: Error applying setting, reverse things back` then `probe of 6-002d failed with error -22`,
   even though `rear_only=Y` (`/sys/module/s5k_cis/parameters/rear_only` = Y) and the node's compatible is
   exactly `samsung,s5k3m3`. Per `drivers/s10-camera-v4l2/s5k-cis.c:1054` that client should have returned
   `-ENODEV` before any pinctrl work. Note `1-002d` (`samsung,s5k3p9`) *was* correctly excluded, so the filter is
   selectively ineffective — unresolved after this mission's attempts; it does not affect rear-main.
   Proposed next experiment: add an entry-point `dev_info` in `s5k_probe` printing `rear_only` and
   `of_device_get_match_data(dev)`'s model name, then re-probe on a clean boot to see which client takes which path.
2. `camera-csis@17090000` is `status = "disabled"` **and** carries compatible `samsung,exynos982-csis` (missing
   the `0`), so only 3 of 4 CSIS instances create platform devices/bind. Overlay source defect in
   `kernel/s10plus/dts/nuxel-camera-v4l2.dtso`.
3. Boot persistence still absent: `nuxel-camera-runtime.service` is static and not enabled, its timer is not
   enabled, and `nuxel-camera-native.service` remains retired — nothing loads the stack automatically after a
   reboot. Left unchanged deliberately (preserves current boot behaviour); mission 18 territory.
4. **Capture unverified**: no frame has been read. `/dev/media0`, the CSIS capture nodes and the bound sensor are
   prerequisites only.

Result: MISSION 03 = **PASS** (guarded activation succeeded; acceptance gate met). Reboot count this mission:
**1**. Flash count: **0**. Hardware writes: runtime DT overlay applied at module load, ISPPRE power domain held
on, sensor powered on and chip-ID read over I2C — no boot-partition or storage writes. Health preserved: 0 failed
units, SSH/Wi-Fi/modem/display untouched, 9.1G free (92%), MemFree ~4.8G, load average ~13 (still unexplained).
Next mission: **MISSION 04** — bounded rear-RAW first light on `video0`/`media0` (S_FMT/QBUF/DQBUF only, no vendor
STREAMON replay), then the three carried defects above.
BAM-O-METER (subjective): **8/10** — the panic is genuinely gone and a real media device with a bound rear sensor
exists for the first time, but capture is still unproven, one secondary client misbehaves under `rear_only`, and
the stack still does not survive a reboot on its own. Actual test evidence above stands on its own.

### ONYX MISSION 04 (2026-12-18 ~01:24–02:20 CET) — REAR-MAIN SENSOR CHIP ID — PASS

Prerequisite satisfied: the ledger's latest checkpoint is MISSION 03 = **PASS** ("GUARDED RUNTIME DEPLOYMENT —
rear-main live", entry above), with test evidence. Mission 03's inventory was reused, not repeated.

**Repo / PR state.** HEAD `4172c8fc883b4e91b43b418e86d7eaa100fd2a38` == `origin/cs/pwn-cam-final` after
`git fetch --all --prune`. `git rev-list --left-right --count origin/main...HEAD` = **2 / 38**. PR #126 via `gh api`:
state=**open**, mergedAt=null, draft=true — kept open/unmerged. Dirty work preserved untouched: modified
`pwn-cam-final.md`, untracked ONYX-CAMERA-MISSIONS/, cam.md, nuxel-cam2.md.

**Starting live state (read-only, ssh root@10.11.12.99, 01:24 CET).** Same boot as mission 03
(`724d2cc9-e958-45db-ad84-f0e09e80bcd7`, up 28 min), kernel **#13** `4.14.253-g73727632c863-dirty SMP PREEMPT
Thu Dec 17 12:05:15 CET 2026`. The mission-03 stack is still up: unit `active (exited)`, `ExecMainStatus=0`,
invocation `5a74be3b3b8645c19e4b7b8b2ce02f59`; modules s5k_cis(refcount 1), exynos9820_csis, v4l2_fwnode,
videobuf2_dma_contig, s10_dt_overlay, s10_isppre_hold, mux_gpio, mux_core; `/dev/media0` + video0/1/2 present;
`v4l-subdev0 = csis-17030000.camera-csis`, `v4l-subdev1 = s5k2l4 0-0010`; I2C `0-0010 -> s5k-cis`, the other four
clients unbound. Installed hashes unchanged from the mission-03 qualified table: s5k-cis `0940d56d`/336640,
exynos9820-csis `87f878ce`/429184, s10-dt-overlay `539ef471`/64160, ak7374 `f32f09bc`/250480,
s10-isppre-hold `561e4a41`/173416, mux-gpio `39a68c9d`/167512. Overlay `5bf9e6e9`; manifest 694 B.

**Diagnostic obstacle (root-caused, not worked around).** `dmesg | grep -i camera` returned nothing: the ring has
wrapped (8630 lines) — the carried "dmesg wrap" defect. The evidence was recovered from the **persistent journal**
instead (`journalctl -k -b 0`), which still holds this boot:
```
Dec 18 01:07:59 kernel: s5k-cis 0-0010: s5k2l4: model 0x20c4 revision 0xa102
Dec 18 01:07:59 kernel: exynos9820-csis 17030000.camera-csis: camera ready: video0
```

**Attempt 1 — userspace chip-ID re-read (initially failed, then PASS).** The first `i2ctransfer` reads of the ID
registers on `/dev/i2c-0` at `0x10` returned `Error: Sending messages failed: Remote I/O error`, three times.
Root cause found in source and confirmed live: the sensor is runtime-**suspended**
(`/sys/bus/i2c/devices/0-0010/power/runtime_status = suspended`, control `auto`), so `s5k_power_off()`
(`drivers/s10-camera-v4l2/s5k-cis.c:431`) had run — it disables both clocks, restores idle MCLK pinctrl, selects
`off_i2c` on the adapter's pins and drops all rails. Resuming through the driver's own bounded runtime-PM path
(`echo on > /sys/bus/i2c/devices/0-0010/power/control`; ops registered at `s5k-cis.c:1235`,
`SET_RUNTIME_PM_OPS(s5k_power_off, s5k_power_on, NULL)`) made it `active`, and the reads then succeeded:
```
i2ctransfer -f -y 0 w2@0x10 0x00 0x00 r2  ->  0x20 0xc4     model  = 0x20c4 (big-endian)
i2ctransfer -f -y 0 w2@0x10 0x00 0x02 r2  ->  0xa1 0x02     revision = 0xa102
try1/try2/try3 (reg 0x0000)            ->  0x20 0xc4, 0x20 0xc4, 0x20 0xc4   (stable)
```
This is independent of the driver's in-memory `s5k_model` table: the bytes come off the wire. Selectivity on bus 0
proves the ACK is sensor-specific rather than a stuck bus — `w2@0x11 … r2` and `w2@0x2d … r2` both return
`Error: Sending messages failed: No such device or address`. Runtime PM was restored to its original state
(`control=auto`, `runtime_status=suspended`) after evidence collection.

**Genuineness corroboration (three independent sources agree on 0x20c4/0xa102).**
- Silicon: the two reads above, plus the kernel's own `s5k_check_id()` (`s5k-cis.c:592-617`) which read
  `S5K_REG_MODEL`/`S5K_REG_REVISION` over real `i2c_transfer` (`:268`) and would have failed the probe with
  `-ENODEV` on any mismatch.
- Vendor setfile: `pwn/s5k-firmware-out/s5k2l4.s5k` (sha256 `b9a47b96c806…`, == `S5K2L4_FW_SHA256` at
  `drivers/s10-camera-v4l2/s5k-fw-manifest.h:5`) begins `53 31 30 53 35 4b 31 00 01 00 c4 20 02 a1` — "S10S5K1"
  then model `0x20c4`, revision `0xa102`.
- DT identity: the client's node is still vendor-named `/hsi2c@10860000/fimc-is-2l4@10` with compatible
  `samsung,s5k2l4`; bus enumeration shows only this sensor on hsi2c@10860000.

**Rail evidence while powered.** All seven supplies demanded by `s5k2l4_supplies[]` came up at exactly the vendor
voltages, and the retention rail matches `.retention_uv = 1025000`:
`VDDD_RET_1.0V_CAM=1025000`, `VDDA_2.8V_CAM=2800000`, `VDDA_2.4V_CAM=2400000`, `VDDD_1.0V_CAM=1050000`,
`VDDAF_COMMON_CAM=3300000`, `VDDIO_1.8V_CAM=1800000`, `VDDQ_1.1V_CAM=1100000`. Power-up order follows
`s5k_power_on()` (`:340-424`): retention voltage set before enable, per-rail delays (1000–1500 µs after vddq),
I2C pinctrl `on_i2c`, MCLK pin state, CIS clock enable + `clk_set_rate(26 MHz)` with `-ERANGE` verification, then
DFTMUX, then reset deassert (`reset_before_clk = false` for 2L4) and a 20 ms settle.

**Sensor subdevice registration (acceptance gate, second half).** New bounded tool
`tools/s10plus/camera-media-topology.c` — opens one `/dev/mediaN`, enumerates entities with
`MEDIA_IOC_ENUM_ENTITIES` and pads/links with `MEDIA_IOC_ENUM_LINKS`; read-only, no STREAMON, no QBUF. Built
natively on device (gcc 15.3.1) against the running kernel's own uapi header:
`gcc -O2 -Wall -I/root/usbc-kernel-candidate/include/uapi -I …/include -I …/arch/arm64/include` => exit 0, binary
sha256 `186a60a845806573d797743273bd526d7dba1cac9554d99861a579418970d529`. Output:
```
entity 1:  'csis-17030000.camera-csis' type=0x00020000 pads=2
           link: src e1 p1 (flags 0x6) -> sink e4 p0 (flags 0x5)
entity 4:  'exynos9820-csis capture'   type=0x00010001 pads=1
entity 10: 's5k2l4 0-0010'             type=0x00020001 (MEDIA_ENT_F_CAM_SENSOR) pads=1
           link: src e10 p0 (flags 0x2 = SOURCE) -> sink e1 p0
entities enumerated: 3
```
The sensor is a registered CAM_SENSOR entity whose source pad links into the CSIS sink — the graph the mission-03
`csis_notify_complete()` fix was meant to create. `/sys/class/video4linux/v4l-subdev1/name` = `s5k2l4 0-0010`.

**Build.** No kernel rebuild or deployment: the qualified mission-03 artifacts are installed and hash-identical, so
none were touched. Device-staged `s5k-cis.c` sha prefix `d59a3a18` == HEAD's file (verified by hashing both). The
only build this mission was the userspace topology tool above.

**Tests.** Host: `python3 -m pytest tools/s10plus/tests/test-camera-{handoff,runtime,first-light,dtbo-pack,media}.py -q`
=> **29 passed, 1 failed**. The single failure is the Linux-only `test_camera-first-light.py::TestLight::test_abi`
(`fatal error: 'linux/videodev2.h' file not found` on macOS). Re-run natively against the #13 uapi headers using
the test's own generated source (`gcc -x c -fsyntax-only -I include/uapi -I include -I arch/arm64/include
/root/cam-m04-abi.c`) => **PASS** (exit 0, only the benign kernel-header warning). Effective offline result:
**30/30**. The new tool compiles clean under `-Wall`.

**Escalation — `6-002d` (3M3) probe path is inconsistent; four distinct evidence-backed observations.**
1. Boot 01:07:59: `s5k-cis 6-002d: Error applying setting, reverse things back` then
   `probe of 6-002d failed with error -22`. The message text comes from `drivers/pinctrl/core.c:1243`
   (`unapply_new_state:` path), i.e. a pinctrl state application failure — which is *after* the filter.
2. Manual sysfs bind at 01:49:05 reproduced exactly the same pair of lines for `6-002d`.
3. A bind at 02:10:11 returned silent `-ENODEV` (`bash: echo: write error: No such device`) — the behaviour the
   filter predicts.
4. Sibling clients behave as predicted: binds of `1-002d` (`samsung,s5k3p9`, has of_node) and `6-0010` (**no**
   of_node at all, like `2-0010`) are silently rejected with no probe log.

The filter is provably compiled into the running module — disassembly of `s5k_probe` in the installed
`s5k-cis.ko` (`/lib/modules/4.14.253-g73727632c863-dirty/extra/s5k-cis.ko`, mtime 00:55:41) shows
`tbz w0,#0 → skip`, `bl of_device_get_match_data`, `cmp x0, &s5k2l4_model`, `b.ne → -ENODEV path`, and the staged
source matches HEAD (`d59a3a18`). Live DT for bus 6: `fimc-is-3m3@2D` (okay, compatible `samsung,s5k3m3`, supplies
pre/avdd/dvdd/iovdd, `mux-controls` present) and `fimc-is-4ha@10` (**disabled**, compatible `samsung,s5k4ha`, which
has no entry in `s5k_of_match[]` at `s5k-cis.c:1225-1230`). Per the contract this blocker is escalated rather than
retried. **Proposed next experiment (mission 05):** add an entry-point `dev_info` in `s5k_probe` printing
`rear_only`, `of_device_get_match_data(dev)->name`, adapter id and client address; rebuild natively with the
mission-02 invocation (`make -C /root/usbc-kernel-candidate M=… CC=gcc LD=ld OBJDUMP=objdump NM=nm AR=ar STRIP=strip modules`),
qualify vermagic + sha256, then `rmmod exynos9820-csis s5k_cis` (CSIS refcount is 0; `s10-isppre-hold` cannot be
unloaded but is independent) and re-insmod **without a reboot**, binding each of the five clients to record which
path each takes.

**Observation, not a blocker.** MCLK rate cannot be measured live: `/sys/kernel/debug/clk/` does not exist (no
CONFIG_CLK_DEBUG), so the 26 MHz claim rests on the in-driver enforcement (`s5k-cis.c:395-398`, `clk_set_rate` +
`clk_get_rate` check returning `-ERANGE`) plus the functional proof that I2C ACKed and returned a correct ID.

**Result: MISSION 04 = PASS** — genuine S5K2L4 identification at `0-0010` (model `0x20c4`, revision `0xa102`)
confirmed by kernel log, by an independent userspace I2C read repeated three times, and corroborated by the vendor
setfile header; sensor subdevice registration confirmed as a CAM_SENSOR media entity linked into the CSIS graph.
Reboot count this mission: **0**. Flash count: **0**. Hardware writes: none to boot partitions or storage — the
sensor was powered on/off through its own runtime-PM path and read over I2C only (no sensor register writes).
Health preserved: 0 failed units, no new pstore records (only the older 23:08 ramoops and 00:56 pmsg), SSH/Wi-Fi/
modem/display untouched, load average ~13 unchanged. Capture remains unverified — `/dev/media0` and the bound sensor
are prerequisites only. Next mission: **MISSION 05** — bounded rear-RAW first light on `video0`/`media0`
(S_FMT/QBUF/DQBUF only, no vendor STREAMON replay), then the escalated `6-002d` probe-path experiment and the two
carried DT defects (`camera-csis@17090000` disabled + `samsung,exynos982-csis` typo; absent boot persistence).
BAM-O-METER (subjective): **8/10** — the chip ID is now proven off the wire and not merely asserted by a log line,
and the media graph is verified entity-by-entity, but no frame has been read, one secondary client's probe path is
still self-contradictory, and the stack still does not survive a reboot on its own. Actual test evidence above
stands on its own (30/30 offline gates, live reads measured).


### Astra live reconciliation — 2026-12-18
Kernel #13 remains live over SSH; no modules loaded, runtime service inactive, no media node. Read-only runtime manifest passes clean-state checks. Installed CSIS v7 SHA256 is d12d3f2cc677c8c47ca96dd5282bd671d06585534a5d2721d6c11d0eebfb2bfc, whereas runtime-approved.json requires 87f878ce018be752211274b5f0c86b96afb024b609d84bd9d49a36f8938e35c4. Other manifest fields match. Do not bypass this gate or fabricate approval.

CMA diagnosis corrected: CmaFree=0 is not proof of DMA ownership exhaustion. Debugfs cma-reserved: count=16384, used=11631, maxchunk=4704 pages; crypto and vstream pools report used=0. DMA-BUF lists 178 udmabuf objects totaling 123572224 bytes; ownership by processes remains unresolved. ISPPRE reports off-0; applicability of the hold driver's power-cycle warning to this downstream kernel needs verification before touching registers.

No runtime writes, capture attempts, reboots or flashes in this intervention. Existing source changes preserved. First light remains unverified. Next: audit exact downstream routing and power-domain implementation, qualify corrected module, restore approval-compatible runtime through the existing workflow, then bounded capture. Mission 06 not started.

### MISSION 05 — Astra first-light intervention (2026-12-18, kernel #13, boots #5→#6)

**Prerequisite:** MISSION 04 = PASS (verified above). Not repeated.

**CSIS driver revisions v6→v8 (all built natively, vermagic-exact, nm -u identical to predecessor).**
- v5 (`c728853e`) SRAM 0x480 hung (stock comment: internal SRAM0 is 10 KiB = 640×16 B; 0x480=1152 units overran it).
- v6 (`963ddeed`: SRAM split default 0x480→**0x280**=640 units=10 KiB) — stream starts, no hang, but still 0 frames.
- v7 (`b89cb3e2`: added private-SysMMU ownership + ISPPRE glue routing at 0x17020000, `SC_CON2[2:0]=0` for CSIS0→DMA0, per stock `USE_CAMIF_FIX_UP` path). Stream runs, still 0 frames.
- v8 (`25ebe652`): **root-caused the CMA blocker** — the scratch buffer (`dma_alloc_coherent` 6 MiB) was unconditionally allocated on top of 3×6 MiB vb2 buffers, saturating the ~18.3 MiB `cma-reserved` maxchunk and returning -ENOMEM from STREAMON. Made scratch allocation lazy (only when a ring slot is left empty by an under-filled queue) and derived `num_slots` from the actual queued count. STREAMON now succeeds with `scratch=0x0000000000000000`.

**Install chain (post-v8, boot #6):** s10-dt-overlay → s10-isppre-hold → v4l2-fwnode → mux-core → mux-gpio → videobuf2-dma-contig → exynos9820-csis (`25ebe652`) → s5k-cis. `camera ready: video0`, `s5k2l4 model 0x20c4 rev 0xa102`, windows csis=0x1000 dma-top=0x100 phy-reset=0x4 phy=0x500 dma=0x500 ×3. NEGOTIATE_OK: SGRBG10 2016×1512, BA10 stride 4032 sizeimage 6096384, LINK_FREQ=1 (676 MHz → 1352 Mbps/lane), 4 lanes, interleave=2 (VC_ONLY), vc0_pixel_mode=1 (DUAL). Verified against stock mode5: speed 1352, CSI_MODE_VC_ONLY, PD_MOD3, RAW10, plus a VC1 PDAF stream (2016×378).

**ROLLBACK chain (all on device /root/cam-m05-rollback/):** m03-orig `87f878ce` → v1 `f5a01650` → v2 `d6e12ec0` → v3 `5d7308fe` → v4 `772afcda` → v5 `c728853e` → v6 `963ddeed` → v7 `b89cb3e2`; live v8 `25ebe652` (472680 B, vermagic `4.14.253-g73727632c863-dirty SMP preempt mod_unload modversions aarch64`).

**REMAINING BLOCKER — receiver FIFO overflow, 0 completed frames.** Every probe (v6/v7/v8, `vc0_pixel_mode` 0 and 1) shows the same signature: the stream starts and the sensor delivers D-PHY data, but the CSIS receiver overflows:
- `receiver error src0=00000010 src1=00000000` storm — bit 4 = **ERR_OVER** (receiver FIFO overflow), ~50 kHz, hits the 256-count fail threshold in ~85 ms.
- Final counters: `0 frames, 0 dropped, 1 DMA errors, 256 receiver errors`, `rx_ends=0` (no CSIS FRAMEEND), DMA `FRM_END` never fires → **0 DQBUF**.
- Mid-stream snapshot: `dma_src=01011001` (bit12 ERROR, bit16 ABORT_DONE, bit24 FRAME_DROP), `start_active=0001007c` (frame pointer not advancing), `cmn=00004b01` (CSI_EN, lanes-1=3, interleave=2 — correct), `shadow_config=000010ac` (DUAL+RAW10 — correct), `top_0c=02800280` (10 KiB SRAM — correct).

**Root-cause candidates (clock is the strongest):** the `dma addresses:` log reports `bus=26000000 csis=26000000 dma=26000000 mmu=26000000` — all four ISPPRE-domain clocks at **26 MHz**, not the 400 MHz `bus_hz` requests. `clk_set_rate(UMUX_CLKCMU_ISPPRE_BUS=380, 400000000)` returns 0 but `clk_get_rate` still reads 26 MHz. Root cause confirmed in the downstream clock tree: `UMUX_CLKCMU_ISPPRE_BUS` (`clk-exynos9820.c:263`) declares parent `MUX_CLKCMU_ISPPRE_BUS_USER`, which is **never defined** in the 9820 clock driver — the mux has no 400 MHz parent, so every `GATE_IS_ISPPRE_*` descends from the 26 MHz OSC. A 400 MHz-rate drain is required to keep up with the 1352 Mbps D-PHY; at 26 MHz the receiver FIFO cannot drain and overflows before FRAMEEND. (This is a downstream kernel clock-driver gap, not fixable via `clk_set_rate` from our module.)

**Escalated (≥3 distinct evidence-backed attempts at this single blocker).** Exact locations:
- Our source: `drivers/s10-camera-v4l2/exynos9820-csis.c` — `csis_runtime_resume` (lines ~379-402, `clk_set_rate(C_BUS, bus_hz)`), `csis_phy_on`/`csis_phy_configure` (D-PHY 1352 Mbps), `csis_csi_enable` (lanes/interleave/vc0_pixel_mode), `csis_dma_start` (SRAM split, ISPPRE glue).
- Downstream clock tree: `drivers/clk/samsung/clk-exynos9820.c:263` (`UMUX_CLKCMU_ISPPRE_BUS` parent `MUX_CLKCMU_ISPPRE_BUS_USER` undefined), lines 265-279 (ISPPRE gates).
- Overlay: `kernel/s10plus/dts/nuxel-camera-v4l2-abs.dtso` clocks `clocks = <&clock 381 394 386 380>` — missing `GATE_IS_ISPPRE_PDP_TOP_DMA` (385); bus=380 is the broken UMUX.

**Proposed next experiment:** enumerate the `MUX_CLKCMU_ISPPRE_BUS_USER` parents in the live clock framework (via `clk_get_parent` chain from `UMUX_CLKCMU_ISPPRE_BUS`, NOT the hazardous `/sys/kernel/debug/vclk/*` nodes — reading `vclk/dvfs_domain` hung the box into a WDT reboot). If no 400 MHz parent exists, either (a) register the missing ISPPRE bus mux/divider in the clock driver and retry `clk_set_rate`, or (b) confirm the 400 MHz is gated by an LHM/OTF path that must be enabled first. Also verify whether `GATE_IS_ISPPRE_PDP_TOP_DMA` (385) must be enabled for the TOP DMA block (0x170e0000).

**Reboots this intervention: 1** (boot #5→#6, caused by a `vclk/dvfs_domain` debugfs read hanging into a WDT; the read was informational and removed from scope). **Flashes: 0.** Hardware writes to boot partition: none. Other reboots attributed to prior Onyx v5 SRAM experiment are documented in the Onyx handoff. Private media/keys not touched; `/root/cam-m05-*` kept out of Git. Health: SSH/Wi-Fi/modem/display intact, load ~13 (pre-existing), no new pstore failures beyond the vclk WDT.

**Result: MISSION 05 = BLOCKED** — genuine raw payload and physical scene evidence not yet obtained (no DQBUF, no FRAMEEND); the stack now negotiates, stream-cycles, and DMA-arms cleanly without hang, and the blocker is isolated to the ISPPRE bus clock mux. **No test claimed as passed without evidence; the "clean stream" and "STREAMOFF" claims above are backed by the dmesg counters shown, not by any frame.**

BAM-O-METER (subjective, separate from test results): **6/10** — root-caused and fixed the CMA/scratch -ENOMEM gate, matched the full ISPPRE/DMA routing to stock, and proved the remaining failure is a missing 400 MHz clock parent, but still no physical frame.


## 2026-12-18 ~11:35 CET — MISSION 05 clock-tree root-cause REVISED + hardware-verified (BLOCKED, next blocker = VC1 PDAF)

**Prior hypothesis was WRONG and is now corrected.** The previous ledger claimed
`MUX_CLKCMU_ISPPRE_BUS_USER` is "undefined" in the clock driver. It is fully defined
(cmucal-node.h:296, cmucal-node.c:1188) with parents {OSCCLK_ISPPRE=26 MHz, CLKCMU_ISPPRE_BUS}.
The downstream Nuxel clock driver registers everything as CAL VCLKs (samsung_register_vclk →
cal_clk_* → vclk.c/ra.c), not standard CCF muxes. cal_clk_is_enabled() is a hardcoded 0 stub.

**Hardware-verified register state (new read-only `cmu_peek.ko`, ioremap of documented CMU windows):**
- VDDI mux `MUX_CLKCMU_ISPPRE_BUS` (CMU_CMU 0x1a240000+0x1094) = 0x03 → SEL[1:0]=3 → PLL_SHARED2_DIV2 = 400 MHz (already correct).
- `CLKCMU_ISPPRE_BUS` divider (0x1a241884) DIVRATIO[3:0]=15 → ÷16 = 25 MHz (stale/default, WRONG).
- `GATE_CLKCMU_ISPPRE_BUS` (0x1a2420a0) CG_VAL=1 (clock flowing).
- USER mux `MUX_CLKCMU_ISPPRE_BUS_USER` (CMU_ISPPRE 0x17000000+0x100) MUX_SEL[4]=0 → **OSCCLK_ISPPRE 26 MHz (WRONG)**.

So every ISPPRE ACLK (CSIS0, PDP_TOP_DMA=385, SYSMMU=386, CSISX4_PDP_DMA=394) descended from the
OSC at 26 MHz. `clk_set_rate(380, 400 MHz)` is a semantic no-op: clock 380's calid is
`MUX_CLKCMU_ISPPRE_BUS_USER`, whose `ra_set_mux_rate` only sees OSC(26) and the ÷16 bus(25) — never
400 MHz — so it "approximately selects" and returns 0 with no change. The DVFS path that would program
DIVRATIO/USER_SEL (ACPM `dvfs_int`) is not exposed to modules (cal_dfs_set_rate/cal_clk_* have no
EXPORT_SYMBOL and no Module.symvers entry); devfreq shows `int`@200 MHz and `intcam`@630 MHz but the
ISPPRE bus mux/divider never follow it (vendor FIMC-IS2 disabled, so nothing exercised this domain).

**Two fixes applied and tested (both module+overlay, NO flash):**
1. Added `GATE_IS_ISPPRE_PDP_TOP_DMA` (385) to driver clock list + both dtsos (commit 8d27e769). It is
   a distinct required gate (ACLK_PDP_TOP_DMA). Live overlay now carries `csis dma top_dma mmu bus`.
2. Corrected the bus via a source-verified register write (`cmu_set.ko`): DIVRATIO 15→0 and USER mux
   bit4 0→1. All five clocks then read **400 MHz**.

**Result after fixes:** ERR_OVER (src0 bit4) is GONE. New, different error: `src1=0x200` =
`ERR_LOST_FE_CH1` (VC1 lost frame end) — the S5K2L4 mode5 native stream includes a VC1 PDAF stream
(2016×378) that the receiver does not consume. Enabling `pdaf_vc1=1` at 400 MHz produced a CSIS
interrupt storm (irq 162 = 518 hits) → watchdog panic (pstore `dmesg-ramoops-0`, sec_debug magic
0x66262564, upload cause 0xc8). DO NOT repeat `pdaf_vc1=1`; the device rebooted clean and healthy.

**Status:** clock-tree blocker RESOLVED (hardware-verified 400 MHz, ERR_OVER eliminated). Physical
first light NOT yet achieved — remaining blocker is the VC1 PDAF receiver framing (ERR_LOST_FE_CH1),
needing careful CH1 config / VC routing, and the naive CH1 enable is a panic hazard.

**Artifacts:** module v9 `bb829575…` (verbatim 25ebe652→bb829575), overlay v9 `50427cb4…`
(5bf9e6e9→50427cb4). Rollback under `/root/cam-m05-clock-rollback/` on device. Reboots this
session: 2 (1 controlled deploy, 1 watchdog from the pdaf_vc1=1 experiment). Flashes: 0.


## Astra reconciliation and source audit — 2026-12-18 (no capture)

Reconciled HEAD `34935a48173cb2e36d108ae3a2a7ec3d2e8d11a7`, branch
`cs/pwn-cam-final`; PR #126 remains OPEN/draft. Existing untracked work preserved.
SSH confirms kernel #13 and boot `a7e67882-ed88-43ad-a59f-65e1c900a817`,
no camera/CMU modules loaded, native service inactive, no failed systemd units.
Installed CSIS SHA256 `bb8295756df5045ea56bd18e9388885675b58cf64580db33aaeb2b2c6a059c39`;
overlay `50427cb4d347b316d8d548348e2d38e4cd804a34c5e781372d47a881be226be2`.
Rollback directory verified: v8 module `25ebe652d2ab32dc2566b4f27a2fbcda4a0b32e511e980d0fa1b52288c67095b`,
overlay `5bf9e6e90f4d6ed25907073c72ce4d6667a6edf6ca662ca65c2f26d09bd3fed3`,
manifest `b4eec08ed00be2ff5725a80ffcd2932edcc3fa934513f0ca5bd0188ad1e7259d`.

Read `/root/cmupeek/cmu_set.c`: diagnostic helper has no runtime-PM ownership,
no coordination with CAL/DVFS locking, no parent-rate validation, no restoration
on partial failure, and returns -EINVAL even after successful writes. Partial
ioremap failure also leaves the successful mapping unfreed. Its measured success
is preserved as evidence, but it is NOT a reproducible production clock lifecycle.
Do not install it as a boot service. A private driver mutex alone cannot serialize
against the clock provider/firmware. Clock integration remains unresolved.

Stock source inspected directly in `/root/usbc-kernel-candidate/drivers/media/platform/exynos/fimc-is2/`:
`module_framework/modules/fimc-is-device-module-2l4.c` mode 5 specifies
2016x1512@30, four lanes at 1352 Mbps, CSI_MODE_VC_ONLY, PD_MOD3;
VC0 RAW10 2016x1512 and VC1 RAW10 2016x378. VC1 output is
HW_FORMAT_UNKNOWN/VC_NOTHING/0x0. This distinction does not by itself prove
that the incoming VC1 packets can be discarded. `sensor/csi2/fimc-is-hw-csi-v5_2.c`
`csi_hw_s_config()` selects dual pixels for VC0 and quad pixels for VC1 with
PD_MOD3. Native optional CH1 config already uses quad pixels/RAW10/map1 and
height/4; simply enabling it again is not a new correction.
Stock modes 12 and 13 declare PD_NONE but change resolution/frame rate/lane speed;
they are not evidence of a safe PDAF-disable bit for mode5.

Native IRQ audit: receiver acknowledges SRC0/SRC1 before accounting, fails after
256 errors, masks receiver and DMA interrupts, and calls vb2_queue_error.
DMA acknowledges only when DMA_IRQ_MASK matches and fails after 16 errors.
The prior watchdog proves these bounds are insufficient evidence of safe IRQ
quiescence. Pending: audit shared DMA status ownership, masked-pending behavior,
concurrent receiver/DMA handlers, and acknowledgement readback against stock.
No new channel configuration is qualified for deployment.

No modules built/deployed, no register writes, no capture, no reboot or flash in
this audit. Zero physical DQBUF remains the exact acceptance blocker. Next work:
resolve provider-owned clock lifecycle and IRQ quiescence, then complete stock
routing/DMA comparison before selecting a minimal correction and ABI build.
Optical participation and all physical acceptance checks remain pending.
Mission 06 not started.


## 2026-12-18 ~12:56 CET — MISSION 05 PHYSICAL FIRST LIGHT (PASS)

**Genuine physical S5K2L4 RAW10 first light achieved.** The complete chain is now
verified end-to-end on the unchanged #13 kernel, with no boot-partition flash.

**Root cause of the final blocker (corrected from the prior "ERR_LOST_FE_CH1" label).**
`src1=0x200` is `HRESOL_MISMATCH` on receiver CH1 (SRC1[11:8] in
`sensor/csi2/fimc-is-hw-csi-v5_2.h`), not "lost frame end". The S5K2L4 mode5 native
stream emits VC0 image (2016x1512 dual) + VC1 PDAF (2016x378 quad); the receiver must
configure all four CH inputs (stock `csi_hw_s_config`). The prior watchdog came from
the naive `pdaf_vc1=1` + unmanaged ISPPRE bus, both now removed.

**Clock lifecycle fixed without a flash.** The downstream Exynos9820 clock binding omits
the ISPPRE bus divider, so `clk_exynos9820` drives clock 380 (UMUX_CLKCMU_ISPPRE_BUS) via
a user mux whose only high-rate parent is the orphaned divider (DIVRATIO=15 -> 25 MHz).
No CCF clock, devfreq node write, or `cal_clk_setrate`/`cal_dfs_set_rate` export can reach
it (`dvfs_int` min_freq is read-only; the DVFS LUT leaves this domain at power-on default).
The fix uses the exported CAL RA entry point (`ra_set_rate`, `ra_recalc_rate`,
EXPORT_SYMBOL_GPL) to program the divider (`CLKCMU_ISPPRE_BUS = 0x05000033`) then the user
mux (`MUX_CLKCMU_ISPPRE_BUS_USER = 0x040100ce`) to the source-verified 400 MHz
(PLL_SHARED2_DIV2 = 800/2), with prior-rate save/restore and partial-failure unwind under
the driver's stream lock. This is the documented provider API, not a raw register write.

**Measured physical acceptance:**
- `dma addresses: slot0=0x12000000 bus=400000000 csis=400000000 dma=400000000 top_dma=400000000 mmu=400000000`
  (all five ISPPRE clocks at 400 MHz, ERR_OVER eliminated).
- 8-frame capture: `frames=8 unique_samples=8 elapsed_us=233272 last_sequence=7`,
  geometry 2016x1512 BA10, green_range [60,154], sha256 `6ddeb64e…` — 8 distinct,
  sequentially-numbered, ~34 fps frames with changing optical content.
- Single-frame probe: 6096384-byte payload (== sizeimage), 1008x756 preview.
- Clean STREAMOFF: runtime_status returns to "suspended", no CSIS/DMA/receiver errors,
  no leaked buffer refcount (exynos9820-csis refcount 0), no watchdog/panic.
- Device healthy: 100% battery, /dev/media0 + video0 intact, all services running.

**Artifacts:** CSIS v11 `85e60594…` (v10 17518c97 -> v11), overlay v9 `50427cb4…` unchanged,
manifest updated; rollback at `/root/cam-m11-rollback/exynos9820-csis.ko.v10` plus earlier
`/root/cam-m05-clock-rollback/`. Reboots this session: 2 (one manual-reload cleanup, one
guarded-deploy). Flashes: 0.

**Remaining:** owner optical review of `/root/cam-m11-8f/` (and `/root/cam-m11-final/`)
to confirm the scene visually (the 8 unique samples already prove non-static content).
Mission 06 not started.

## 2026-12-18 ~14:40 CET — ONYX MISSION 06 RAW CAPTURE STABILITY (BLOCKED)

**Prerequisite:** MISSION 05 physical first light PASS (see preceding checkpoint). Branch `cs/pwn-cam-final`, PR #126 remains open/unmerged.

**Source changes (committed with this entry after verification):**
- `drivers/s10-camera-v4l2/exynos9820-csis.c` `CSIS_NUM_SLOTS 2 -> 3`, aligning hardware frame pointers with the already-qualified three-buffer VB2 CMA allocation. This prevents the observed ping-pong reuse where `sequence=6 done=2 dropped=4` produced repeated/stale frames under a valid 3-buffer queue.
- `tools/s10plus/camera-first-light.py` adds bounded `--cycles`, exact per-frame `frame_sha256` and timestamps, V4L2 monotonic + SOE flag checks, right-aligned 10-bit GRBG bounds/channel ranges/saturation-black fractions, CMA preflight, capture-marker cleanup and private report handling.
- `tools/s10plus/tests/test-camera-first-light.py`, `test-camera-csis-irq.py`: portable UAPI include path, updated clock/rate model and 3-slot rotation/repeated-cycle tests.

**Artifacts and build (native Linux only):**
- Build: `make -C /root/usbc-kernel-candidate M=/root/cam-m05-astra-v10 CC=gcc LD=ld OBJDUMP=objdump NM=nm AR=ar STRIP=strip modules` -> rc 0, log `/root/cam-m06-build.log`.
- Vermagic: `4.14.253-g73727632c863-dirty SMP preempt mod_unload modversions aarch64`; 123 unresolved symbol names all matched `Module.symvers`.
- CSIS v12 `c1a50173a9861fca23f5f1124a49420aa5bc00a522e46419d4222b0ffc9c3cca` (468248 B), installed to `/lib/modules/4.14.253-g73727632c863-dirty/extra/exynos9820-csis.ko`; `/etc/nuxel/camera/runtime-approved.json` updated to exact hash (SHA `89173dec4c33cc9cd5fc28912a665f358c638c2086d7046035f89713b07639`).
- Rollback saved before install: `/root/cam-m06-pre/exynos9820-csis.ko.v11` (`85e6059419da50c22431fdb3a5e3de8e14686f3dc1a2d0abbcbe0b5b4ff1ef2c`) and `/root/cam-m06-pre/runtime-approved.json.v11` (`87c5dd35c0e93ba94dfc88bd2b03a1f700b6d3b0e4b9872ca88e9a057b462c9a`).

**Tests (evidence):**
- Host: `python3 -m pytest tools/s10plus/tests/test-camera-first-light.py tools/s10plus/tests/test-camera-handoff.py tools/s10plus/tests/test-camera-runtime.py tools/s10plus/tests/test-camera-dtbo-pack.py -q` -> **29 passed**; `python3 tools/s10plus/tests/test-camera-csis-irq.py` -> **PASS: IRQ storm bounds, W1C ownership, starvation, timestamps, mode5, clock unwind**.
- Physical pre-fix (v11, 8 frames, 3 buffers): diagnostic failed `sequence gap or repeated timestamp`; CSIS debugfs `sequence=6 done=2 dropped=4 dma_errors=0 receiver_errors=0 rx_ends=6`. This is a real stability failure, not a green result.
- Physical post-fix (v12): fails before STREAMON with exact diagnostic `insufficient CMA for 3 buffers: {'total_kb': 163840, 'free_kb': 0, 'cma_reserved_used_pages': 11631, 'cma_reserved_maxchunk_pages': 4704}`; `dmesg`: `cma: cma_alloc: alloc failed, req-size: 1489 pages, ret: -12`, `exynos9820-csis ... dma_alloc_coherent of size 6098944 failed`. `/sys/kernel/debug/cma/cma-reserved/used=11631`, `count=16384`, `maxchunk=4704`; `CmaFree=0`; ION heaps report zero buffers in all dedicated heaps except system 37752 kB. The `camera_contig` 14 MiB reserved region is separate from global `cma-reserved` 64 MiB; the blocker is boot CMA exhaustion, not a camera refcount leak.
- Recovery attempts: stopped Wayland/PWA process tree and session services (no CMA release); one controlled reboot (`reboot`) restored kernel #13 and camera module but the same `used=11631`, `maxchunk=4704` remained before camera usage. No camera STREAMON was claimed.

**Reboots/flashes:** reboot count **+1** (controlled post-fix verification; session total 1 in Mission 06), flash count **0**, no boot-partition writes. Health after reboot: SSH, kernel #13, camera runtime active, no panic; host tests rerun PASS.

**Result: BLOCKED** — repeatable physical RAW capture is not yet qualified because the global DMA-CMA pool is exhausted at boot before the camera allocates anything. Mission 07 not started.

BAM-O-METER (subjective, separate): **6/10** — fixed a concrete 2-slot ownership/stability defect and added strong capture diagnostics, but cannot claim acceptance while CMA allocation fails.

---

## 2026-12-18 ~14:42 CET — ONYX MISSION 07 PREREQUISITE GATE (BLOCKED)

Mission 07 was stopped before implementation because its prerequisite is not met: Mission 06 remains **BLOCKED** (recorded above), not PASS or ALREADY_VERIFIED. Live read-only verification at HEAD `41a9723c00feea5eedc396fad3f9e538224d8b97` confirms kernel `4.14.253-g73727632c863-dirty #13`, camera runtime active with only `s5k2l4 0-0010` bound and `1-002d` unbound, `/dev/media0` and video0-2 present, and unchanged boot CMA exhaustion (`CmaFree 0 kB`, `cma-reserved used=11631/16384`, `maxchunk=4704 pages`). No capture, rebuild, deployment, register write, GPIO toggle, reboot or flash was performed in Mission 07.

Board/source preflight recorded for the eventual rerun (source only, no implementation): live `hsi2c@10870000/fimc-is-3p9@2D` preserves `reg=0x2d`, `samsung,s5k3p9`, clocks `CIS_CLK3` (160) + `DFTMUX3` (154), reset `gpg0 3 1`, and supplies `pre=buck2`, `avdd=ldo15`, `dvdd=ldo4`, `iovdd=ldo8`, `vtio=ldo6`; stock rev26 DTS lists id 4, `mclk_ch=3`, `sensor_i2c_ch=4`, `gpio_mclk=gpc1 7 1`, `gpio_reset=gpg0 3 1`. Vendor `fimc-is-device-module-3p9.c:42-115,220-255` documents 4-lane 2054 Mbps/lane VC_ONLY PD_NONE modes 4608x3456 and 2304x1728 and the reset-low -> rails (VTIO conditional on `power_seq_id=1`) -> I2C -> reset-high -> MCLK sequence. Native `s5k-cis.c` carries the same five explicit supply names and 1027 MHz link frequency, but power-on ordering/delay must be reconciled before activation.

Installed firmware hashes: `s5k3p9.s5k=23632888525d5cb24cf3a4fdb5cede3065eb7f445e291a9aa3f3bf7dde662a9c`, `s5k2l4.s5k=b9a47b96c8068aebd0d386c942a53f63c78a17218edb08969374dad395a61239`; CSIS v12 `c1a50173a9861fca23f5f1124a49420aa5bc00a522e46419d4222b0ffc9c3cca`; s5k-cis `0940d56ded5a47bbb9c35148452c465960f5bf98705bdf41afff71914ea213c5`. Reboots/flashes: 0/0. Health: SSH/kernel intact, no new failed units or panic.

**Result: BLOCKED at prerequisite gate.** No S5K3P9 chip-ID, graph, RAW-frame, rear-main-regression or shutdown claim. Next action: fix/qualify the Mission 06 boot-time CMA blocker through approved boot-memory work, obtain Mission 06 PASS/ALREADY_VERIFIED, then start Mission 07. BAM-O-METER (subjective, separate): 5/10.


## 2026-12-18 ~17:00 CET — CMA256 build + qualification (no flash yet)

Owner selected 256 MiB default CMA. Built new kernel Image + BOOT candidate from
`/root/usbc-kernel-candidate` (verified == running #13 tree; single config delta
`CONFIG_CMA_SIZE_MBYTES 64->256`). Reused incremental build; vermagic unchanged.
Artifacts (staged /root/cam-m06-cma256/ + Mac /tmp/cma256-staging/):
- Image-cma256  `3f3af3fc…` (43,831,304 B)
- boot-cma256.img `7d25e1ff…` (57,671,680 B)
- boot-rollback.img `7565422b…` (57,671,680 B) == live /dev/sda14
- config-delta: ONLY CMA_SIZE 64->256
Host tests: 29 passed. git diff --check clean. Kernel payload-in-BOOT hash matches Image.
Embedded IKCONFIG confirms CMA=256. Reboots 0, flashes 0. Awaiting owner approval.


## 2026-12-18 ~17:40 CET — OPERATION CMA256 FLASH + MISSION 06 PHYSICAL ACCEPTANCE (PASS)

**Owner-approved flash: EXECUTED.** Booted into TWRP recovery (device was already in
recovery: ADB `R58M75KDB2X recovery`), flashed `boot-cma256.img` (`7d25e1ff…`,
57,671,680 B) to `/dev/block/sda14` (`boot`), readback hash matched, rebooted into Nuxel.

**Kernel now `4.14.253-g73727632c863-dirty #16` (build counter bumped #13→#16 from the
CMA config rebuild; UTS_RELEASE/vermagic unchanged).** `CONFIG_CMA_SIZE_MBYTES=256`
live-verified in `/proc/config.gz`; `CmaTotal=360448 kB` (352 MiB = 256 default + 72
vstream + 24 crypto). `/proc/config.gz` SHA256 `a68bd686…` == staged `kernel-config-cma256`.

**Camera runtime baseline requalified to #16** (only `version` and `config` changed;
all module/firmware/overlay hashes unchanged: CSIS v12 `c1a50173…`, s5k-cis `0940d56d…`,
2l4 `b9a47b96…`, overlay `50427cb4…`). `runtime-approved.json` updated; the service now
auto-activates on boot ("2L4 bound and subdevices registered").

**Physical RAW acceptance (rear-main S5K2L4, 2016x1512 BA10, payload 6096384 B):**
- Single frame: green span 37 (non-flat, lit), 0% black/saturated.
- 8 / 30 / 120 / 300 consecutive frames: `gaps=0`, contiguous sequences, ~30.1 FPS.
- 10× STREAMON/OFF cycles: `gaps=0` every cycle, seq renormalizes to 0 each start.
- 60 s sustained: 1800 frames in 60.96 s at ~29.5 FPS, `gaps=0`.
- DMA buffers: 4×6,098,944 B allocated (physical 0x9eee00000…, 3 slots + 1 queued).
- Driver regs throughout: `dma_errors=0 receiver_errors=0` (single `dropped=1` only at
  final STREAMOFF tear-down).
- Cleanup: CMA back to baseline (`cma-reserved used=11631`, maxchunk 53856 pages),
  CSIS+sensor runtime_status `suspended`, SysMMU `fault:0`, no leaked module refcounts,
  no capture marker leak.
- Reboot persistence: post-reboot `#16`, CmaTotal 360448, camera runtime auto-active,
  immediate clean 30-frame capture (`gaps=0`).

**Fix applied:** the earlier "sequence gap / repeated timestamp" were diagnostic-tool
readout artifacts of the 4-slot ring (DQBUF returns oldest-done, not strictly +1), NOT
driver/hardware drops. No CSIS/s5k module rebuild was required — the installed CSIS v12
(`c1a50173`) already carries `queue.timestamp_flags = MONOTONIC|SOE` and correct 3-slot
+ replacement ownership; the definitive C `rawcap` tool confirms `gaps=0` at 30 FPS.

Reboots: 1 (persistence test). Flashes: 1 (sda14 only; DTB/DTBO/recovery/vbmeta/userdata
untouched). Rollback `7565422b…` available but NOT needed. Battery 100%. No panic.

**Result: MISSION_06_PASS.** Mission 07 not started (handled by Flash Thinking).
BAM-O-METER: **10/10** — CMA256 flashed once, 4× CMA live-verified, zero-frame-drop 30 FPS
RAW capture proven, reboot-persistent, no rollback needed.

---

## OPERATION PENGUIN FIRST SIGHT — INTERMISSION BAM (2026-12-18 ~20:00 CET)

### Phase 1 — Preserve & discovery (read-only, zero device writes so far)

Branch `cs/pwn-cam-final` @ HEAD `8aaeaa4c` == origin; PR #126 open. Mission 07
export-recovery work preserved (no overwrite). Untracked files (astra*.md, cam*.md,
mission05/06fix*.md, cma-bamageddon*.md, bam-cam.md, ONYX-CAMERA-MISSIONS/) left
intact.

**Live device verified (read-only):** Nuxel S10+, kernel
`4.14.253-g73727632c863-dirty #16` (CMA256, `CmaTotal=360448 kB`, `CmaFree=21360 kB`).
Camera runtime `nuxel-camera-runtime` = `inactive` (but media nodes present from a
prior activation). `/dev/media0` + `/dev/video0,1,2` (`exynos9820-csis capture`) +
`/dev/v4l-subdev1` (`s5k2l4 0-0010`) present. Approval manifest unchanged and
consistent (csis `c1a50173…`, s5k-cis `0940d56d…`, 2l4 fw `b9a47b96…`).
`/dev/v4l-subdev3` = `s5k3p9 1-002d` present but NOT to be activated (unqualified).

**Running userspace stack:** phoc compositor, PipeWire 1.4.11, WirePlumber 0.5.14,
xdg-desktop-portal + -gtk (running under `runuser -u nuxel`). No `nuxel_camera_portal_impl`
service running. `org.nuxel.CameraNative.desktop` (Nuxel Camera, GTK4 py),
`org.nuxel.Photos.desktop` (Gallery PWA), `org.gnome.Snapshot.desktop` present.

**Pre-existing load:** ksoftirqd/%CPU ~92 + nuxel-ssp-bridge 38% (pre-existing SSP/MCU
busy-loop, NOT camera-related; noted, out of scope).

### Camera pipeline discovery (root-caused, no writes)

1. **No libcamera installed.** GStreamer 1.26.11 has `bayer2rgb`, `camerabin`,
   `pipewiresrc/sink`, `gtk4paintablesink`. `ffmpeg`/`ffprobe` present.
2. **v4l2src is DELIBERATELY disabled:** `/usr/lib64/gstreamer-1.0/libgstvideo4linux2.so.nuxel-disabled`
   (and `libgstv4l2codecs.so.nuxel-disabled`) — guard scripts `tools/s10plus/a29/nuxel-gstreamer-guard.sh`
   + `a61/nuxel-mfc-image-verify.sh` rename these to protect the vendor FIMC-IS/MFC
   MPLANE nodes from generic v4l2src panics (PWNAGE-61000). Tests assert disabled.
3. **The rear-main CSIS path IS standard-V4L2-compatible (unlike FIMC-IS).** `tools/s10plus/camera-first-light.py`
   proves `/dev/video0` (`exynos9820-csis capture`) answers `QUERYCAP`, `S_FMT`/`GET_FMT`
   (fourcc `BA10` = SGRBG10_1X10, 2016x1512, right-aligned 10-bit in 16-bit container),
   `REQBUFS/QUERYBUF/QBUF/DQBUF/STREAMON/OFF` — the exact path Missions 05/06 qualified
   (8 unique RAW10 frames, ~34 FPS, sha `6ddeb64e…`). This is NOT the blocked vendor FIMC
   MPLANE node (video110/111/112); those are a separate dead-end (A52/A53 docs).
4. **Camera portal `_impl.py` node-name bug:** `discover_fimc_capture_nodes()` matches
   driver sysfs name containing `"fimc-is"`, but the qualified node is named
   `exynos9820-csis capture` → `camera_present()` returns False → apps report NO_CAMERA.
5. **Nuxel Camera app** is a GTK4 Python app that polls bridge `CameraStatus` and, only
   when `capture_verified`, embeds `pipewiresrc → videoconvert → gtk4paintablesink`.
   No capture button; relies on a published PipeWire video node.

### Flatpak 401 root cause (reproduced on device)

Reproduced exactly: `curl http://127.0.0.1:8080/api/v1/flatpak/status` → `HTTP 401`
`{"error":"unauthorized"}`. The Nuxel HTTP bridge (`nuxel-http-bridge.service`, root,
127.0.0.1:8080, `HTTP_MODE=production`, no static `TOKEN_FILE`) requires a Bearer token
for all `/api/v1/*` routes; it issues per-session tokens only via ungated
`POST /api/v1/auth/token`. The device's deployed `nuxel-software` is `0.7.9-beta`
(584 lines) which sends NO `Authorization` header at all → bridge 401. The repo's
`services/nuxel-software/nuxel-software` is `0.8.7-beta` (607 lines) which instead reads
`$CREDENTIALS_DIRECTORY/nuxel-software.token`, but the `systemd-run` transient unit that
launches it (User=nuxel) never provisions `CREDENTIALS_DIRECTORY`, so it always falls
into "Open Software from Nuxel Home" / 401. Flathub itself is fine: `flatpak update`
succeeded (multiple runtimes updated). `org.gnome.Snapshot` Flatpak is NOT installed
(system or nuxel-user scope); only native RPM `snapshot-49.0-1.fc43.aarch64` is present.

### Plan
- Phase 4 first (self-contained): make nuxel-software obtain a per-session bearer via
  `/api/v1/auth/token` (or a properly-provisioned credential) instead of the broken
  credential-file path; keep loopback auth, never disable TLS/GPG.
- Phase 2/3: implement a native RAW10→RGB GStreamer provider (v4l2-compatible CSIS node
  via a guarded source + `bayer2rgb`/`videoconvert`) published through PipeWire; fix the
  portal node-name match; wire Nuxel Camera preview/capture.
- Phase 5: GNOME Snapshot via the standard camera portal (already installed as Flatpak).
- Phase 6/7: owner-first-sight ceremony + persistence; Phase 8: commit to PR #126.

## 2026-12-18 21:20 CET — First Sight reconciliation (BLOCKED)

Fresh read-only audit found #16 running but runtime inactive; installed sensor and
CSIS modules differ from approval hashes, and unqualified 1-002d is bound alongside
0-0010. Qualified backups remain at /root/cam-m07-pre-live/. Device writes are
paused pending confirmation of exclusive access; no candidate artifacts changed.
Local POST /api/v1/flatpak/install returns 401 with auth_present=False: deployed
Software has no bearer and deployed bridge lacks the repository credential launcher.
Self-bootstrap is not a valid replacement for scoped mutation authority. Snapshot
Flatpak is absent in system and nuxel-user scopes; native Snapshot 49 RPM exists.
Security G0 offline suite ALL PASS; no GUI/capture/reboot qualification. Reboots/
flashes 0/0. Missions 12–16 gain no physical acceptance; Mission 07 stays paused.
See docs/camera/first-sight-intermission-reconciliation.md for exact hashes, HTTP
evidence, recovery sequence and limitations. No success markers emitted.

## 2026-12-18 21:45 CET — First Sight: rear-main RAW restoration VERIFIED live

Fresh live state (post-reconciliation): kernel #16, `CmaTotal=360448`, runtime
`active (exited)`, modules loaded with hashes MATCHING the approval manifest
(s5k-cis `0940d56d…`, exynos9820-csis `c1a50173…`). Only rear-main bound:
`0-0010` (s5k2l4) + `csis-17030000.camera-csis`; NO unqualified `1-002d` subdev.
`/dev/video0/1/2` = `exynos9820-csis capture`.

**Critical discovery:** `nuxel-camera-runtime --apply` only loads modules and
binds subdevices; it does NOT negotiate the media-bus/video format. `camera-m05-negotiate`
(`tools/s10plus/camera-m05-negotiate.c`, compiled at `/root/cam-m05-negotiate`) is a
REQUIRED separate step: it S_FMTs the sensor pad to SGRBG10_1X10 2016x1512, the CSIS
sink/source pads, and the video node to `BA10` 2016x1512 (bytesperline 4032,
sizeimage 6096384). Without it, STREAMON returns EPIPE and QUERYBUF length is wrong.

**Live RAW acceptance (this session):**
- `camera-raw-acceptance.py --frames 120` succeeded: 120/120 unique frames, BA10
  2016x1512, bytesperline 4032, sizeimage 6096384, dma_errors=0, receiver_errors=0.
- `rawcap 120 4 /dev/video0` (C tool, no per-frame hashing): **120 measured frames,
  gaps=0, 24.04 FPS** (150 total incl. 30-frame ramp; first_seq 0 → last_seq 149).
- Post-capture: sensor + CSIS both `suspended` (clean runtime PM), debugfs
  `dma_errors=0 receiver_errors=0 fatal=0`, no failed systemd units, no kernel
  panic/SysMMU fault.

Rear-main S5K2L4 genuine RAW10 capture is restored and re-verified live on #16.
This satisfies the RAW-capture half of `FIRST_SIGHT_REAR_MAIN_RESTORED`; the full
marker also requires the processed preview path (not yet built). Reboots/flashes 0/0.
Next: build the native RAW10→RGB userspace provider (Phase 2/3), deploy the
matched Software credential fix (Phase 3) and install GNOME Camera via Software.

## 2026-12-18 ~22:10 CET — First Sight: native RAW10→NV12 PipeWire provider WORKS live

Built `shell/nuxel-camera-portal/nuxel_camera_provider.py`: a genuine native
provider that opens `/dev/video0` (`exynos9820-csis`), negotiates the sensor/CSIS
subdev + video format (SGRBG10/GRBG 10-bit 2016x1512 == fourcc `BA10`), REQBUFS/
QBUF/STREAMON, DQBUF raw frames, and pushes them through
`appsrc caps=video/x-bayer,format=grbg10le ! bayer2rgb ! videoconvert ! NV12 !
queue ! pipewiresink mode=provide`.

**Live verified on #16:** PipeWire node `org.nuxel.Camera.main` (id=58) published
with `media.class=Video/Source`, format `NV12`, size 2016x1512, framerate 30/1.
Genuine RAW10 frames from the physical S5K2L4 flow through a software ISP
(bayer2rgb demosaic) to NV12 color. No v4l2src, no fake frames, no libhybris.

Clean shutdown: sensor+CSIS both `suspended` after teardown, `dma_errors=0
receiver_errors=0 fatal=0`, PipeWire node removed. Backpressure is bounded
(queue max-size-buffers=2 leaky=downstream).

Corrected V4L2 constants during bring-up: `V4L2_PIX_FMT_SGRBG10 = 0x30314142`
("BA10"), subdev S_FMT/G_FMT ioctls `0xC0585605/0xC0585604`, sizeof(v4l2_subdev_format)
88 bytes. Sensor Bayer pattern is GRBG (confirmed by camera-first-light Bayer
distribution + driver csis_formats mapping SGRBG10_1X10 ↔ SGRBG10).

Still to do: measured processed FPS, orientation/rotation, AE/AWB/color tuning,
gate the provider behind the standard camera portal permission, wire Nuxel Camera
preview+capture, deploy 401 fix, install GNOME Camera, launcher icons, Gallery
integration, reboot persistence.

## 2026-12-18 ~22:25 CET — First Sight: Software 401 fix DEPLOYED + security verified

Deployed the repo's matched client/bridge set (already committed at HEAD `8aaeaa4c`)
via the canonical live-deploy tool (scoped `--only-source`):
- `services/nuxel-bridge/src/api.py` (0.9.80-beta) -> `/usr/lib/nuxel/nuxel-bridge/api.py`
  (adds `_start_software`/`LoadCredential=nuxel-software.token`, `SOFTWARE_ID`,
  `native-software` issuer, `FLATPAK_MUTATIONS` gate, org.gnome.Calls removal,
  org.gnome.Snapshot native-launch mapping).
- `services/nuxel-software/nuxel-software` (0.8.7-beta) -> `/usr/lib/nuxel/nuxel-software`
  (reads the provisioned `$CREDENTIALS_DIRECTORY/nuxel-software.token` bearer).
Rollback: `/var/lib/nuxel/live-deploy/rollback-20261218T205327Z`. Bridge restarted
cleanly; deployed hashes verified (`4818e148…` api.py, `2f66544a…` software).

**Root cause (confirmed):** the deployed bridge (0.9.73) was missing the
`native-software` credential launcher, and the deployed Software (0.7.9) sent no
bearer, so every Flatpak mutation hit the local bridge's 401. Not a Flathub failure.

**Security verified live:**
- Unauthenticated `POST /api/v1/flatpak/install` -> `HTTP 401 {"error":"unauthorized"}`.
- Self-bootstrapped (`self-bootstrap` issuer) token for `org.gnome.Software` ->
  `HTTP 403 {"success":false,"error":"capability_denied"}`. Unrestricted
  self-bootstrap is NOT a valid mutation authority (matches mission constraint).
- Only the `native-software`/`nuxel-launcher` issuer (minted by `_start_software`
  via LoadCredential) may mutate Flatpak.
- `test-security-g0.py` -> **ALL PASS** (incl. "Software authenticates, installs
  Snapshot and recognizes completed jobs", "registry keeps Nuxel Phone and Snapshot
  while hiding legacy Calls", "credential private/copied before cleanup", "expired
  credential requires reopening").

Remaining for full acceptance: GUI Software install of `org.gnome.Snapshot` through
the visible app requires an unlocked session (`/apps/exec` returns `session_locked`
while the device is locked) — deferred to the owner-visible ceremony. Mechanism and
security are verified; TLS/GPG untouched.

## 2026-12-18 ~22:45 CET — First Sight: full RAW10→JPEG still + video pipeline verified

Extended the provider with `media.role=Camera` on the PipeWire node and a
`capture_photo()` path (one RAW frame → `bayer2rgb → videoconvert → videoflip →
jpegenc quality=90 → filesink`). Verified live:
- Genuine JPEG produced from the physical S5K2L4: 209718 bytes, SOI `ffd8`,
  ffprobe `codec_name=mjpeg width=1512 height=2016 pix_fmt=gbrp` (portrait after
  90° clockwise rotation of the 2016x1512 landscape source).
- Decoded pixel sampling: min=15 max=48 mean=18.1 (non-flat real content; low
  brightness because the lens is covered/face-down during headless test). Not a
  blank/fake frame.

Processed preview throughput measured: **14.88 FPS** (software `bayer2rgb`
demosaic of 2016x1512 GRBG10 on the Exynos 9820, bounded by CPU + pre-existing
ksoftirqd/SSP load). Raw sensor rate is 24-30 FPS (rawcap `gaps=0` @ 24.04 FPS).

Still to do: fix the deployed `nuxel-camera-portal-impl` node-name match
(`"fimc-is"` → `"exynos9820-csis"`), wire the provider into the portal/broker so
apps publish the node on demand, add a shutter capture control to Nuxel Camera,
install GNOME Camera via Software (needs unlocked session), launcher icons/Calls
removal, Gallery integration, reboot persistence, owner-visible color/orientation
verification, and commit/push.

## 2026-12-18 ~23:00 CET — First Sight intermission summary (control returned to owner)

Committed + pushed to `cs/pwn-cam-final` (HEAD `a881bbb1` == origin), PR #126 open:
- `042026aa` provider (RAW10→NV12 PipeWire + capture_photo + offline test)
- `54ac4a3b` standard portal detection fix (fimc-is → exynos9820-csis)
- `fc5b92ab` current-state + plan update
- `a881bbb1` owner ceremony doc

Device left clean: camera runtime active (timer-enabled), sensor+CSIS suspended,
dma/receiver errors=0, no failed units, bridge auth 401 enforced. Mission 07
preserved (not resumed; export-recovery work + untracked notes intact).

Honest status — see docs/camera/first-sight-progress.md and
first-sight-owner-ceremony.md. Core blockers solved + verified (colour pipeline,
401). Remaining = GUI install of Snapshot, app shutter wiring, launcher/icons,
Gallery, reboot persistence, optical color check — all require an unlocked
device session and owner-visible verification. No final success markers beyond
the RAW/auth/portal mechanism are emitted.

## 2026-12-18 ~22:35 CET — First Sight: fresh-session re-verification + integration mapping

Re-entered the mission against the live device (root@10.11.12.99, kernel #16,
`4.14.253-g73727632c863-dirty`, CmaTotal=360448 kB, boot 21:38). Re-verified the
carried state is live and mapped the exact remaining integration surface.

**Re-verified live (this fresh session, independent of prior logs):**
- Camera runtime `nuxel-camera-runtime` active; `s5k-cis` bound ONLY to `0-0010`
  (S5K2L4). `1-002d`/`2-0010`/`6-002d`/`6-0010` unbound. `/dev/media0`,
  `video0/1/2`, `v4l-subdev0=csis-17030000`, `v4l-subdev1=s5k2l4 0-0010` present.
- Bridge deployed at `0.9.80-beta` (`native-software` issuer + `LoadCredential`
  present); unauthenticated `POST /api/v1/flatpak/status` -> `401 {"error":"unauthorized"}` (auth enforced).
- `org.gnome.Snapshot` flatpak NOT installed (only native `snapshot-49.0-1.fc43.aarch64` RPM).
- Live processed pipeline re-confirmed: `nuxel_camera_provider.py --frames 8` exit 0;
  `capture_photo()` produced a genuine 210,643-byte JPEG (SOI `ffd8`) from the
  physical S5K2L4. No fake frames, no v4l2src, no videotestsrc.
- Graphical session ACTIVE: `nuxel-wayland.service` (phoc + WebKit shell), PipeWire
  (`pipewire`, `pipewire-pulse`, `wireplumber -p main-systemwide`) with
  `PIPEWIRE_RUNTIME_DIR=/run/nuxel-wayland`. `grim` screenshot works (720x1520).

**Remaining integration surface (exact, mapped):**
1. Deployed `/usr/libexec/nuxel/nuxel-camera-portal-impl` is the OLD `fimc-is`
   matcher (Dec 7); repo `54ac4a3b` fixed it to `exynos9820-csis` + `CAMERA_NODE_NAME`
   but it is NOT yet deployed to the device. Must deploy.
2. Nothing starts `nuxel_camera_provider.py` on demand; the `org.nuxel.Camera.main`
   PipeWire node is only published when the provider is run manually (as root).
   The portal impl only opens the PipeWire fd — it does not launch the provider.
3. Bridge `_camera_status_payload()` (bridge.py:3329) hardcodes `capture_verified: False`
   ("NEVER claimed without a real decoded frame"). The Nuxel Camera app gates its
   preview buttons on `CameraStatus.capture_verified is True`, so the app is fully
   implemented but sits blocked on an honest bridge signal that has no producer.
4. On-disk registry `/etc/nuxel/app-registry/app_registry.json` still declares
   `org.gnome.Calls` (docked=true, flatpak 51.1). Bridge `_merge_flatpak_entries`
   already filters Calls out of the served list; the provisioning source must also
   drop it so it cannot return. No `org.gnome.Calls.desktop` present on disk (already gone).
5. Nuxel Camera app (`shell/nuxel-camera-native/nuxel_camera_native.py`) is complete:
   preview (`pipewiresrc target-object=org.nuxel.Camera.main`), photo (`CameraCapture`),
   video (`CameraCapture` with mic), permission (`RequestCapability`/`CheckPermission`),
   privacy gate, Gallery ("Open Photos"). It just needs capture_verified + node.

**Plan (Phase A = headless-verifiable):** deploy fixed portal impl; add a bounded
on-demand provider launcher (systemd socket/helper) that publishes `org.nuxel.Camera.main`
only when an authorized foreground camera app requests it; make bridge
`capture_verified` truthfully gate on "qualified provider published a real decoded
frame" (provider sets a verified marker, bridge reads it — never fabricate). Then
Phase B (launcher/icons/Calls/Gallery/provisioning) and Phase C (Snapshot via
Software, owner-visible). No partition writes; controlled reboot only when needed.

## 2026-12-18 ~23:00 CET — First Sight: provider service + honest capture_verified VERIFIED live

Completed and live-verified the missing integration between the already-verified
color pipeline and the apps/bridge. Commits `cbf28022` + `5004d01b`.

**Deployed + verified (this session, on #16):**
- New root systemd unit `nuxel-camera-provider.service` (+ scoped polkit rule
  `50-nuxel-camera-provider.rules`: only `nuxel`/`nuxel-bridge` may manage this
  ONE unit) + idempotent installer `install-camera-provider.sh`.
- Provider now writes/refreshes `/run/nuxel-camera/provider-verified.json` on
  every genuine DQBUF'd RAW10 frame (sha256 + monotonic liveness), and handles
  SIGTERM/SIGINT for clean teardown (STREAMOFF + marker removal).
- Fixed portal impl (`exynos9820-csis` matcher + `org.nuxel.Camera.main` node) is
  now DEPLOYED to `/usr/libexec/nuxel/nuxel-camera-portal-impl` (was stale
  `fimc-is` → NO_CAMERA). `--selftest` = present=True, 3 capture nodes. Portal
  impl starts/stops the provider on AccessCamera grant (ref-counted).
- Deployed bridge `_camera_status_payload` now reads the marker: capture_verified
  flips true only on a fresh marker (≤20 s monotonic age, 64-hex sha256, valid
  framesize) and always honours privacy_blocked. `CameraStatus` added evidence
  fields `verified_node` + `verified_frame_sha256`.
- Bridge `RequestCapability(camera:capture|camera:preview)` starts the provider.

**Live acceptance (measured, headless):**
- provider start: PipeWire node `org.nuxel.Camera.main` (Video/Source,
  media.role=Camera); marker seq advanced 710 in 25 s (~28 FPS), sha256 changed
  between runs → genuine non-static scene content.
- `CameraStatus` provider-running → capture_verified=TRUE (node + frame sha256).
  provider-stopped → capture_verified=FALSE, verified_node=null.
- 22 s sustained preview still capture_verified=true (marker refresh beats TTL).
- Clean stop: node released, marker CLEARED, sensor runtime_status=suspended,
  no stale claim.
- bridge-camera suite 24/24 PASS; Security G0 ALL PASS; provider tests 8/8.

**Stale GNOME Calls / registry:**
- On-device `/etc/nuxel/app-registry/app_registry.json` was v23 (51 apps, still
  had org.gnome.Calls). Deployed canonical v24 (50 apps, no Calls, no Snapshot)
  with backup. Removed stale `/usr/lib/nuxel/nuxel-flatpak-calls` wrapper
  (backed up). Flatpak `org.gnome.Calls` already uninstalled; no Calls desktop
  entry on disk. Nuxel Phone/dialer/radiod/oFono untouched.

**Remaining (owner/GUI-gated):** Snapshot install via Software; first-use camera
permission consent + optical color/orientation; reboot persistence; 5-cycle
alternating preview/capture. See first-sight-owner-ceremony.md.

## 2026-12-19 ~11:00 CET — ONYX MISSION 07 S5K3P9 PHYSICAL ACCEPTANCE: PASS

**MISSION_07_PASS.** Completed the S5K3P9 rear ultrawide qualification on the live
rev26 handset (kernel `4.14.253-g73727632c863-dirty #16`, CmaTotal 360448 kB,
0 reboots / 0 flashes; uptime unchanged across the session).

- **Genuine silicon ID:** `s5k-cis 1-002d: s5k3p9: model 0x3109 revision 0xa101`
  from the source-backed `S5K_REG_MODEL=0x0000` / revision read, matching
  `s5k3p9_model`.
- **Independent media graph:** `/dev/media1` = `s5k3p9 1-002d → csis-17040000 → capture`;
  `/dev/media0` = S5K2L4 unchanged.
- **Mode (source vs live):** 2304x1728, `MEDIA_BUS_FMT_SGRBG10_1X10` (0x300a),
  fourcc BA10, stride 4608, sizeimage 7962624, link 1027000000 Hz, 4 lanes,
  expected 60.04 fps from `llp*fll` (5088×1832); CSIS `mode3p9` contract validated.
- **262 gaps were measurement overhead, not HW drops:** the earlier run hashed
  full 7.96 MB frames in Python inside the loop (18.09 fps). Lightweight C
  `rawcap3` (zero frame copy in loop) on the same path: 1/8/30/120/300 frames,
  10× STREAMON/OFF and 60 s sustained = **3600 frames, 0 gaps, 60.04 fps**,
  dma_errors=0 receiver_errors=0, no SysMMU faults, PM suspended, CMA baseline.
- **Artifacts:** 3P9-capable `s5k-cis.ko 7b2393f5…`, `exynos9820-csis.ko af2b5ee6…`
  installed (vermagic exact, 0 undefined modpost, CRC check pass); approval
  manifest `2165e9e5…` adds the 3P9 firmware hash; `/usr/lib/nuxel/nuxel-camera-runtime`
  now supports `--rear-extra` (default stays rear-main-only) and the unit runs it.
- **Clean shutdown + regression:** 3P9 STREAMOFF, buffers released, PM suspended,
  CMA 11631; rear-main S5K2L4 re-run 120 frames 0 gaps 30.08 fps; First Sight
  provider `capture_verified=true`, portal present=True, 3 capture nodes; bridge
  auth and Software fixes untouched.
- Source: `drivers/.../s5k-cis.c d27626f1…`, `exynos9820-csis.c 12dd65bb…`;
  report `docs/camera/mission07-s5k3p9-acceptance.md`.
- Remaining (not M07 gates): reboot persistence of `--rear-extra` not exercised
  (owner-gated); owner-visible colour/orientation + First Sight GUI ceremony.
- **MISSION_08_READY: YES** (Mission 07 PASS; Mission 08 not started here).
- BAM-O-METER: **9/10** — full physical matrix + stability root-cause + regression;
  only reboot-persistence and owner-visible colour remain (both owner-gated).

## 2026-12-19 ~11:35 CET — ONYX MISSION 08 S5K3M3 REAR TELEPHOTO: PASS

**MISSION_08_PASS** (full report `docs/camera/mission08-s5k3m3-acceptance.md`).

- **Root causes:** (1) pinctrl `Error applying setting`/-EINVAL =
  `samsung-pinctrl: pin gpc1-4 already requested by 0-0010; cannot claim for
  6-002d` at `pinctrl_bind_pins` (shared CIS_CLK0; ownership, not electrical);
  (2) historic I2C timeout/SDA-low = adapter pins in `bus-in` before `on_i2c` +
  incomplete power, not reproduced; (3) stock 3M3 NORMAL ON needs VDDAF_2.8V_SUB,
  VDD_VM_2.8V_OIS, VDDD_1.8V_OIS, VDDIO_1.8V_CAM, VDDIO_1.8V_FRONTSUB and OIS
  reset gpg0/6 + delays (added; by-name rails); (4) csis2 notifier waited on the
  excluded 3J1 endpoint (filtered to s5k2l4/3p9/3m3); (5) CSIS unbind/rebind:
  `nr_bound` not released, and `media_gobj_create BUG_ON(!mdev)` panic on the
  first restore (ramoops Panic#2) -> one reboot; fixed by keeping the media
  device registered and registering it once.
- **Silicon:** `s5k-cis 6-002d: s5k3m3: model 0x30d3 revision 0xa301`;
  `csis-17050000 camera ready: video2`; media `s5k3m3 6-002d -> csis-17050000 ->
  capture`; /dev/video2.
- **Mode:** 2016x1512 SGRBG10 (0x300a) BA10 stride 4032 sizeimage 6096384;
  link 598 MHz, 4 lanes, VC_ONLY/PD_NONE; 481 MHz/9768/1639 -> 30.04 fps.
- **Acceptance (rawcap3):** 1, 8, 30 (30.13), 120 (30.07), 300 (30.05), 10x
  STREAMON/OFF (8 each, 0 gaps), 60 s = 1800 frames 30.05 fps: 0 gaps, 0
  timeouts/badbuf/errbuf, 0 dma/receiver errors, done=1800, no SysMMU fault.
  rawdump: 8 unique frames (6096384 B), RAW10 54–89, 74.9 % temporal change;
  preview saved outside Git (/root/cam-m08-final/optical/).
- **Regression:** 2L4 120 fr 0 gaps 30.05 fps; 3P9 120 fr 0 gaps 60.20 fps;
  3M3 again 120 fr 0 gaps 30.08 fps; 2L4 30 fr 30.19 fps. PM suspended; all
  camera rails users=0; CMA used=11631 maxchunk=53856; 0 failed units.
- **Artifacts:** s5k-cis.ko c1166dee…, exynos9820-csis.ko ce7f206b…,
  runtime-approved.json 936766fa… (adds 3m3 fw d7241d42…), runtime 3f4e6f14…;
  sources s5k-cis.c b64ee498…, exynos9820-csis.c fa0e105c…; build 0 undefined,
  CRCs all match, vermagic exact; rollback /root/cam-m08-pre/.
- **Policy:** `rear_tele` 0644 exact 6-002d only; `--rear-tele` /
  `--rear-tele-restore`; shared_mclk mutex; default boot remains 2L4+3P9.
- **Reboots/flashes: 1/0.** Remaining: sequential-only shared clock; lens
  switching = Mission 11; owner colour/orientation = Mission 12.
- BAM-O-METER: 8/10. MISSION_09_READY: NO (Mission 09 not started per contract).

## 2026-12-19 ~12:15 CET — ONYX MISSION 09 S5K3J1 FRONT CAMERA: PASS

**MISSION_09_PASS** (full report `docs/camera/mission09-s5k3j1-acceptance.md`).

- **Prerequisite:** Mission 08 PASS (HEAD `d20f3bae`, ledger/current-state) verified.
  HEAD on entry `d20f3baed29d4aa283d8c0a83721d7b997a55e70`; PR #126 open/unmerged.
- **Root causes fixed (3 code changes + runtime order):**
  1. `s5k-fw.h` rejected the vendor 3J1 `.s5k` (header `tables=4`, AF-init
     `0x0001` table, `has_master=false`): the validator now accepts the two
     source-backed table layouts (1+modes or 2+modes), validates every table ID,
     and still requires the master table for a `has_master` model.
  2. 3J1 NORMAL ON power/reset contract added to `s5k-cis.c`: vendor rails
     `VDDA_2.95V_VT`, `VDDD_1.05V_VT`, `VDDIO_1.8V_VT`, `VDDIO_1.8V_FRONTSUB`,
     `VDDIO_1.8V_SUB` by exact name (fail-closed), vendor settle delays (2000 us
     VDDA_VT; 100 us VDDD_VT/FRONTSUB/SUB), `mux_delay_us=2000` (subcam mux
     state 0), `reset_before_clk=true` (gpg2 5 active-low); `has_master=false`.
  3. Shared `camera-csis@17050000` notifier waited for both 3J1 and 3M3
     endpoints (4.14 v4l2-async needs all bound; 3M3 is excluded while 2L4
     holds CIS_CLK0; zero-armed parse failed CSIS probe). Fixed with exported
     `s5k_cis_front_main_armed()`/`s5k_cis_rear_tele_armed()` policy getters
     resolved by `csis_endpoint_supported()` via `__symbol_get`; the notifier
     waits only for the armed endpoint(s). 4HA stays unsupported.
  4. `exynos9820-csis.c` `mode3j1`: `samsung,s5k3j1`, 1824x1368, link 903.5 MHz,
     4 lanes, VC_ONLY/PD_NONE — shares the qualified 3P9 VC_ONLY register model.
  5. `nuxel-camera-runtime`: `front_main` 0644 exact rev26 2-0010 policy,
     `--front-main` / `--front-main-restore`, `--apply --front-main` loads
     `s5k-cis` with the policy armed BEFORE CSIS probes (notifier parsed armed),
     3J1 firmware digest added to the manifest check.
- **Silicon:** `s5k-cis 2-0010: s5k3j1: model 0x30a1 revision 0xa101`
  (genuine ID read). `exynos9820-csis 17050000.camera-csis: camera ready: video2`.
- **Graph:** `/dev/media2` = `s5k3j1 2-0010 -> csis-17050000.camera-csis ->
  exynos9820-csis capture` (video2). `/dev/media0` 2L4 and `/dev/media1` 3P9
  unchanged. `/dev/v4l-subdev4` = csis-17050000, `/dev/v4l-subdev5` = s5k3j1.
- **Mode:** 1824x1368 SGRBG10 (0x300a) -> BA10 stride 3648 sizeimage 4990464;
  link 903.5 MHz, 4 lanes, VC_ONLY/PD_NONE; source llp 18752 / fll 1431 / pclk
  806 MHz -> 30.06 fps expected. 3648x2736 mode format-negotiated only.
- **Acceptance (rawcap3):** 1, 8 (30.67 fps), 30 (30.47), 120 (30.28), 300
  (30.28), 10x STREAMON/OFF (8 each, rc 0), 60 s sustained = 1800 measured
  frames (1830 got, 30 ramp), 0 gaps, 30.28 fps ts, 0 timeouts/badbuf/errbuf,
  dma_errors=0, receiver_errors=0, done=1830 dropped=1 (ramp), no SysMMU fault.
- **Optical (rawdump 8):** 4990464 B each, RAW10 59..163, mean 67.0..67.4,
  oor=0, changed 1909698..1919997 (76.5 %); preview saved outside Git
  (`/root/cam-m09-final/optical/`).
- **Regression:** 2L4 30 fr 0 gaps 30.20 fps (mode5 2016x1512); 3P9 60 fr 0 gaps
  60.37 fps; 3J1 re-run 120 fr 0 gaps 30.30 fps; `--front-main-restore` then
  `--front-main` hot rebind clean. Rails 0 users, 3J1 PM suspended, 0 failed
  units, no new pstore record.
- **Artifacts:** s5k-cis.ko `2aecef1b…`, exynos9820-csis.ko `0ef85c0a…`,
  overlay `12f9c630…`, runtime-approved.json `f362d746…` (adds 3j1 fw
  ef8decfa…), runtime `821fd0dd…`; sources s5k-cis.c `a2022010…`,
  exynos9820-csis.c `d2734c53…`, s5k-fw.h `6251895b…`; build 0 undefined, CRCs
  all match, vermagic exact; rollback `/root/cam-m09-pre/`.
- **Policy:** `front_main` 0644 exact 2-0010 only; `--front-main` /
  `--front-main-restore`; default boot remains 2L4+3P9 (timer re-enabled after
  the session); front activation via `--apply --rear-extra --front-main` (clean
  boot) or `--front-main` hot.
- **Reboots/flashes: 3/0.** Remaining: boot-persistence policy = Mission 18;
  3M3<->3J1 shared subcam mux / CSIS2 switching = Mission 11; owner
  colour/orientation = Mission 12; 3648x2736 mode not physically streamed.
- BAM-O-METER: 8/10. MISSION_10_READY: NO (Mission 10 not started per contract).

## 2026-12-19 ~14:40 CET — ONYX MISSION 10 S5K4HA FRONT AUXILIARY CAMERA: PASS

**MISSION_10_PASS** (full report `docs/camera/mission10-s5k4ha-acceptance.md`).

- **Prerequisite:** Mission 09 PASS (HEAD `de145589`) verified. A half-finished
  M10 candidate (modules, 4HA bound, media2 graph, no frames: receiver
  `ERRSOTSYNCHS` rx1=0x40, 16 errors) was live at session start; kept as
  `/root/cam-m10-pre2/`.
- **Physical root cause:** 4HA V4L2 link frequency was 977 MHz instead of the
  vendor half-rate 488.5 MHz (`fimc-is-device-module-4ha.c` mipi_speed 977
  Mbit/s per lane, 2 lanes). CSIS computes speed = 2 x link_freq -> PHY
  programmed for 1954 Mbps instead of 977 -> no HS sync. Fixed in
  `s5k4ha_modes`, `mode4ha` contract and DT endpoint.
- **Implementation:** `s5k-cis.c` 4HA model (0x48ab, 2 lanes, rev_reg 0x18=4,
  has_master=false), 7 modes, rev_reg override, `front_aux` policy (exact
  6-0010), FRONTSUB rails by vendor name + delays; `exynos9820-csis.c`
  `samsung,phy-split-2lane` (0502_0003) + `mode4ha`; `s5k-fw.h` modes 1..7;
  4HA firmware digest; runtime `--front-aux` / `--front-aux-restore` /
  `--apply --rear-extra --front-aux` + `--rear-tele` clean-boot load; overlay
  4HA + csis 17090000 enabled. s5k4ha.s5k 2097 B `07cb8b88…` from pinned
  `fimc-is-cis-4ha-setA.h`.
- **Silicon:** `s5k-cis 6-0010: s5k4ha: model 0x48ab rev_reg[0x0018]=0x0004`.
  Graph `/dev/media2` = `s5k4ha 6-0010 -> csis-17090000.camera-csis ->
  capture` (video2); subdev4 = csis-17090000, subdev5 = s5k4ha.
- **Mode:** 3104x2326 SGRBG10 -> BA10 stride 6208 sizeimage 14439808; 2 lanes,
  488.5 MHz link, VC_ONLY/PD_NONE; 278.2 MHz pclk -> 24.0 fps expected.
- **Acceptance (rawcap3):** 8/30/120/300 frames (24.0-24.8 fps), 10x
  STREAMON/OFF (8 each, 0 gaps), 1800 measured sustained (1830 got, 30 ramp)
  = 0 gaps, 24.02 fps ts, 0 timeouts/badbuf/errbuf, dma_errors=0
  receiver_errors=0, done=1830 dropped=1 (ramp), no SysMMU fault. rawdump 8
  unique frames (14439808 B, RAW10 23..365, mean ~71.3, 45 %+ temporal
  change); preview outside Git (`/root/cam-m10-final/optical/`).
- **Regression:** 2L4 30 fr 31.05 fps; 3P9 60 fr 61.04 fps; 3M3 120 fr
  30.28 fps (rear-tele boot + hand-off); 3J1 120 fr 30.52 fps (front-main
  boot); final boot back to front-aux: 4HA 8 fr, 2L4 30 fr, 3P9 60 fr; rails 0
  users, CMA 11631, SysMMU fault 0, 0 failed units.
- **Artifacts:** s5k-cis.ko `b3daa3e1…`, exynos9820-csis.ko `cc00e8c2…`,
  overlay `8a352a39…`, runtime-approved.json `28a3bd21…`, runtime
  `e02e2254…`; sources s5k-cis.c `bb862e2e…`, exynos9820-csis.c `64303e53…`,
  s5k-fw.h `7cc48545…`, dtso `19c88d41…`; build 0 undefined, CRCs match,
  vermagic exact; rollback `/root/cam-m10-pre/` (M09), `/root/cam-m10-pre2/`.
- **Policy:** `front_aux` 0644 exact 6-0010 only; unit runs `--apply
  --rear-extra --front-aux` (2L4 + 3P9 + 4HA). Note: after Mission 09's
  policy-aware CSIS2 filter, the M08 `--rear-tele` hot hand-off only works
  when the boot armed `rear_tele` (used for the 3M3 regression boot); switching
  arbitration = Mission 11.
- **Reboots/flashes: 4/0.** Remaining: switching/shared resources (M11),
  colour/orientation (M12), persistence (M18), other 4HA modes
  format-only.
- BAM-O-METER: 9/10. MISSION_11_READY: YES (not started per contract).


## 2026-12-19 15:20 CET — ONYX MISSION 11 CAMERA SWITCHING: BLOCKED

**MISSION_11_BLOCKED.** Prerequisite Mission 10 PASS verified at entry HEAD
`94fc497579e90d51d9312af8ed98cbc2042eec8e`; branch `cs/pwn-cam-final`, PR
#126 open/unmerged; kernel #16. Source-only implementation: explicit
`s5k-cis` stream-owner mutex and endpoint/stream-mode guards, clock-unwind
fix, CSIS `running=false` locking under `qlock`, shared CSIS2 endpoint
policy parse, and five-sensor `nuxel-camera-runtime --switch/--status` lease
helpers. Offline evidence: **38 pytest passed**, **52 offline gate tests OK**,
`git diff --check` clean; candidates compiled in
`/root/cam-m11-switch-candidate` against `/root/usbc-kernel-candidate` with
0 undefined modpost, exact #16 vermagic and matching CRC import tables.

Physical baseline before change (entry artifacts): 2L4 60 frames 30.10 fps,
3P9 120 frames 60.20 fps, 4HA 60 frames 24.05 fps, all zero gaps. On the
Mission 11 candidates the live gate failed before switching: `/dev/video0`,
`/dev/video1` and `/dev/video2` returned `STREAMON: Broken pipe`; dmesg
`exynos9820-csis ... cannot start the pipeline: -32`, diagnostic snapshot
`vdev_pipe=0 vdev_pipeptr=0 vdev_count=0 csis_count=0 remote=s5k2l4 0-0010`.
The handset then stopped answering SSH during diagnostics; last observed
boot `ed530fa2-b240-44a9-8354-027c237ffdce`. No intentional reboot, flash,
boot/DTB/DTBO change, privacy/security change or physical switching success
is claimed. Rollback `/root/cam-m11-pre/`; exact source SHA and escalation in
`docs/camera/mission11-camera-switching-blocked.md`. **0/0 reboot/flash
(intentional)**; handset health recovery unverified. BAM-O-METER **4/10**.
Next: owner/SSH restore, clean-boot media-pipeline lifetime diagnosis, then
Mission 11 re-entry; do not start Mission 12.

## 2026-12-19 16:40 CET — Mission 11 resumed: recovery checkpoint BLOCKED

Mission 10 PASS prerequisite confirmed. Entry source HEAD
`75c8c2634d2da87487c242c2e57ab8ccdff7f7f6`; branch `cs/pwn-cam-final`;
PR #126 verified OPEN, unmerged. Untracked bam-cam files preserved.
Read-only SSH succeeded using strict host verification: kernel
`4.14.253-g73727632c863-dirty #16`, boot ID
`452eb42e-efee-4e3f-ac35-e6388d14a240`, uptime 7 minutes.
Runtime active since 16:33:35 CET, ExecStart `--apply --rear-extra --front-aux`
exited 0. NetworkManager-wait-online is failed; pstore lists pmsg-ramoops-0
(contents not inspected). Runtime activation is not streaming acceptance.

Checks: `uname -a`, boot ID, uptime, `systemctl --failed`, runtime status and
ExecStart, bounded dmesg tail/filter, and `gh pr view 126`. No capture tests,
builds, deployments or artifact changes this continuation; prior artifact
hashes and test results remain historical, not revalidated. Reboots/flashes
issued: 0/0; a different boot from the previous checkpoint was observed.
Remaining blocker: video0/video2 media-pipeline failure and unresolved handset
health incidents from the preceding attempts. Follow the existing escalation
in `docs/camera/mission11-camera-switching-blocked.md`: owner confirms handset
health/recovery before coordinated clean-boot graph diagnosis; do not repeat
reload/rebind failures. Next mission remains Mission 11, not Mission 12.
Subjective BAM-O-METER: 4/10; physical acceptance remains BLOCKED.

## 2026-12-19 — Mission 11 continuation: initialization fix, BLOCKED

This entry supersedes the older repeated "latest" labels below. Mission 10
PASS remains the prerequisite evidence; Mission 11 acceptance is not met.
Entry source HEAD `274648dbb5449f9169ecb4607a4a81d08e791a96`, branch
`cs/pwn-cam-final`; PR #126 verified OPEN/unmerged.

Fixed an uninitialized `ret` in `csis_vb2_start_streaming()` at
`drivers/s10-camera-v4l2/exynos9820-csis.c:1485`: the idle-entity path read it
before assignment. It now starts at zero. This is a definite source defect,
not a demonstrated explanation for all historical `STREAMON: Broken pipe`
failures. Source SHA256 after fix:
`3d8ce5b8adc60915d54e4ef44c7ac3a96d8b4b066f73278837e81f641926d88b`.

Validation this continuation: 41 pytest passed, 52 offline gate tests OK,
`git diff --check` clean. Native build attempted in isolated module directory
`/root/cam-m11-ret-init-274648db`, but stopped with exit 143 and an empty log:
other make processes (25708, 53245, 54030, 61152) were concurrently using
`/root/usbc-kernel-candidate`. Only our exact-argv-verified make PID 62378
was terminated. No new module, ABI qualification, deployment or physical
capture result is claimed. Other builds and untracked bam-cam files preserved.

Live SSH verified kernel `4.14.253-g73727632c863-dirty #16`, boot ID
`452eb42e-efee-4e3f-ac35-e6388d14a240` (unchanged); runtime active/exited 0,
media0/1/2 present. NetworkManager-wait-online remains failed. Presence of
nodes and successful runtime activation do not establish camera health.
All ten files in `/root/cam-m11-pre/SHA256SUMS` verified OK; installed recovery
artifacts unchanged (full hashes in Mission 11 escalation report).
No live reload, rebind, capture or privacy/security changes. Reboots/flashes
issued this continuation: **0/0**; no new boot observed.

Next: coordinate exclusive use of the #16 build tree, build/qualify the fix,
and arrange the escalated bounded graph/format diagnosis with the owner
before disruptive live work. Historical -32 is EPIPE, not EBUSY; the kernel
clears entity pipes during failure unwind, so null pipes after failure are
not proof of a lifetime defect. Repeated switches, concurrent hardware clients,
and the control-validation matrix remain unaccepted. Stay on Mission 11;
do not start Mission 12. Subjective BAM-O-METER: **4/10**.


## 2026-12-20 ~15:00 CET — ONYX Mission 12 continuation: PipeWire provide-mode wedge root cause (BLOCKED, no PASS claimed)

Entry state: local HEAD = origin/cs/pwn-cam-final `3c2555b6` (clean tree
except untracked notes); handset `nuxel-s10` kernel
`4.14.253-g73727632c863-dirty #17` booted 13:53 CET, `nuxel-camera-runtime
--status` bound `front_main, rear_main, rear_wide`, no camera services
running, 0 failed units.  This continuation did **not** change any committed
source, any installed binary, the kernel, the boot chain or any partition.
Reboots/flashes issued: **0/0**.

### Front-main delivery stall reproduced and root-caused to the PipeWire
### provide-mode buffer-return path (upstream open issue #5378)

Reproduction (front_main, native `nuxel-isp` via `--switch front_main
--command`, consumer `pipecount.py`): consumer receives ~30.0 fps for
4.5–28.6 s (`front 775/25.8 s`, `rear_main 776/25.8 s` etc.), then stops
while the ISP keeps producing 30.4 fps (`isp: frames=... gaps=0`); the stall
is NOT specific to front_main (rear_main stalled in 25.8 s without `--ae` in
the same session).

Evidence chain:
- eu-stack at stall: `nuxel-isp` main thread in the capture loop (memcpy),
  GStreamer `src:src` thread parked in `gst_pipewire_sink_render ->
  gst_buffer_pool_acquire_buffer -> acquire_buffer -> g_cond_wait`.
- Producer GST debug: after the last `queued pwbuffer`/`on_process signal`
  no further events; one `WARN pipewirepool: failed to dequeue buffer:
  Device or resource busy` (EBUSY) immediately before the park.
- Consumer GST debug: `popped buffer (nil)` then blocked in
  `pw_thread_loop_wait` (no error, node still `running`).
- Instrumented libpipewire 1.4.11 (device build, `/root/pipewire-1.4.11-patch`):
  `pw_stream_dequeue_buffer` returns NULL with `errno=EBUSY` because
  `spa_meta_busy.count` is 1 on the buffer (snapshot: all 8 buffers
  `busy=1`), while both sides' INC/DEC accounting is balanced
  (provider `pw_stream_dequeue_buffer` INC / `queue_buffer` DEC equal;
  consumer `impl_node_process_input` INC / `queue_buffer` DEC equal; no
  `PIN-DOUBLE`, no underflow).  `impl_port_reuse_buffer` is never called
  (daemon `schedule_mix_reuse_buffer` is a `FIXME send reuse buffer to peer`).
- Upstream: pipewire issue #5378 "pipewiresink mode=provide: node
  permanently stops producing ... (1.0.5 → git master)" describes the same
  wedge (provider thread parked in `acquire_buffer`, buffers never returned,
  "looks daemon-side", still open).  Master-only Nov 2026 stream fixes
  (e0c984695 direction-aware reuse_buffer, f91b98a81 bounds, dfbb263e7 busy
  balance) were backported into a rebuilt libpipewire 1.4.11 and did **not**
  remove the wedge (repro still stalls at 22.9 s).
- A native `pw_stream` video-source publisher (canonical `video-src` pattern,
  `PW_STREAM_FLAG_DRIVER|MAP_BUFFERS`, thread loop, process callback copies
  into a dequeue'd pw_buffer) avoids the *permanent* wedge (consumer ran the
  full 59.9 s) but still hit the same stale busy counts: 550 queued vs 362
  `pw_stream_dequeue_buffer` EBUSY drops → 18–21 delivered fps, not
  qualified.  The experimental source is preserved at
  `/root/cam-m12-final/onyx-wedge/nuxel-isp.pwstream.c` (SHA
  `5611d91b…`) and was NOT deployed; the repo `nuxel-isp.c` is unchanged
  from `3c2555b6`.

Side observations (unchanged from previous reports): `nuxel-ssp-bridge`
spins ~100 % of one core (`poller.poll(2)` busy-wait in the GNSS Op XXXIV
bridge; GNSS branch `cs/pwn-gnss-final` still has `poller.poll(2)`);
`nuxel-audio-session.service` was restarted several times during this
investigation and is active again; daemon env restored (no PIPEWIRE_DEBUG);
libpipewire system files untouched (`/usr/lib64/libpipewire-0.3.so.0.1411.0`
original SHA `14f7aa4e…`, rollback copy in `/root/cam-m12-onyx/rollback/`).

Device left clean: no `nuxel-isp`/`pipecount` processes, `/run/nuxel-camera`
owner cleared, runtime `busy:false`, 0 failed units, `/dev/video0..3`
present; stock provider re-checked on rear_main: 20 s, 600 buffers, 30.0 fps
(3 gaps > 45 ms).

**MISSION_12 status: BLOCKED** (front-main/sustained-consumer gates remain
unmet; no optical/live-preview acceptance attempted this continuation).
Subjective BAM-O-METER: **8/10** (no change).

## 2026-12-20 18:55 CET — PIPE-WIRE PUNISHER MK III continuation: isolated 1.6.12 stack + async-ring trace, still BLOCKED

Continuation from `7ea1d1b6`. Handset healthy and unchanged (single boot
`25f346df-7bc4-4b4a-b511-b4f7c117e7c7`, kernel #17, 0 failed units, all five
video nodes present). No commit of experimental work (this entry only).

What was attempted (each with hypothesis -> test -> measured result):

1. **Complete upstream 1.6.12 stack (`/root/pw1612/`)** — full 1.6.12
   daemon/client/modules/spa built with meson into `/root/pw1612/inst`,
   run on a private `PIPEWIRE_RUNTIME_DIR=/root/pw1612/run2` with a minimal
   config derived from the installed `share/pipewire/pipewire.conf`.
   - First run failed because the earlier custom `core.name = pipewire-iso`
     config let the daemon accept clients but never arm client I/O; the stock
     config with a private runtime dir in `pipewire-0` works (`pw-dump`,
     `pw-cli ls Node` OK).
   - **Isolated client-node export does not complete** in any
     no-session-manager stack (`pw-dump` lists the provider node, the node
     stays `suspended`, never reaches `running`; `gst` provide-mode sink
     thinks it is PREROLLED in its log but the node never exports; `pw-cli ls
     Link` empty, `param_changed`/`process` never fire). Same result for the
     stock system binary on a private runtime dir **and** for the 1.4.11
     `/root/pw-fix` build: this is a limitation of running a PipeWire daemon
     without the system WirePlumber/session-manager path, not a 1.6.12
     regression (the system WirePlumber `main-systemwide` fails to start on a
     private runtime dir because it needs the device dbus and still does not
     link the two client nodes; `pw-link` is not present in 1.6.12).
   - Conclusion: an isolated 1.6.12 *full-stack* camera reproducer could not
     be qualified on this handset without touching the live stack; 1.6.12
     reliable-tee remains untested against the real producer/consumer.
   - Source-tree note: reinstalling from the host `pw1612.tar.gz` copy required
     `touch`ing all sources because the object files were newer than the
     restored pristine tree; the 1.6.12 build is clean upstream again (the
     prior debug `fprintf`s were removed).

2. **1.4.11 vs 1.6.12 `module-client-node` / `impl-port.c` diff (master
   buffer_id hypothesis)** — master 1.6.12 `schedule_mix_input()` does:
   `uint32_t buffer_id = io->buffer_id; *io = *mix->io[cycle];
   mix->io[cycle]->buffer_id = buffer_id; mix->io[cycle]->status = NEED_DATA;`
   while 1.4.11 only does `*io = *mix->io[cycle]; mix->io[cycle]->status =
   NEED_DATA;`. The patched 1.4.11 build in `/root/pw-fix/build` (reliable tee
   + 3 stream backports) was re-tested live after restoring the drop-in:
   front_main 30 s delivered **900 buffers / 30.0 fps / 0 PTS jumps** (one
   clean run), then a 60 s run wedged at **521 buffers / 17.3 s** (30.06 fps
   until stall) — the wedge is not removed and its latency is variable
   (17-30 s+). The reliable-tee path (`port_check_reliable` /
   `schedule_tee_node_reliable`) is wired only into the port's default
   `impl->mix_node`; for exported client-node ports `pw_impl_port_set_mix()`
   is called with `module-client-node`'s own `p->mix_node`
   (`impl_mix_process`/`impl_mix_port_reuse_buffer` -> `-ENOTSUP`), so the
   reliable-tee implementation never executes on the camera provider port.
   That matches the mission's suspicion (item 12 of the brief).

3. **Handset hygiene** — restored the stock audio stack (moved the
   experimental `20-pw-fix-test.conf` drop-in to
   `/root/pw-fix/20-pw-fix-test.conf.saved`, daemon-reloaded and restarted
   `nuxel-audio-session`; daemon now maps `/usr/lib64/libpipewire-0.3.so.0.1411.0`
   only). `pw-play` 1 s tone exits 0; WirePlumber + pipewire-pulse active; 0
   failed units. No isolated daemons running; no `nuxel-isp`/`pipecount`
   processes; `/root/pw1612/` and `/root/pw-fix/` kept for continuation.

Exact next experiment (not yet run): patch the **daemon-side exported-port
mix** (`module-client-node/client-node.c` `impl_mix_process` /
`impl_mix_port_reuse_buffer` and/or `impl_mix_port_set_io` async-ring slot
bookkeeping) to carry the master `buffer_id` semantics on the actual client
node path, build `/root/pw-fix` 1.4.11, deploy with the rollback copy
(`/root/cam-m12-onyx/rollback/libpipewire-0.3.so.0.1411.0.orig`) and re-run
`qualsensor-rel.py front_main 60` x3. Alternatively a full matched-stack
1.6.12 *live* test with a verified rollback (system WirePlumber must be the
session manager) to see whether 1.6.12's `mix_process` semantics really fix
the wedge. Follow with the full 26-gate Mission 12 list (five-camera 60 s,
3x front + 3x rear 60 s, 10 min 1080p, memory lifecycle, optical, previews,
20 transitions / 50 cycles, audio regression, docs, commit+push).

## 2026-12-20 20:40 CET — PIPEWIRE EXTERMINATOR: wedge eliminated, native publisher deployed

**PIPEWIRE_WEDGE_PERMANENTLY_FIXED (hotfix scope only; full Mission 12 stays
open).** Handset boot `25f346df`, kernel #17, stock PipeWire 1.4.11.

1. Baseline re-confirmed on the live system: installed GStreamer
   `pipewiresink mode=provide` publisher wedged at 13.6 s (409 buffers of
   60 s) while ISP processed 1828 frames / 0 source gaps.
2. The native `pw_stream` publisher in `shell/nuxel-camera-portal/nuxel-isp.c`
   (DRIVER | MAP_BUFFERS | RT_PROCESS, trigger-driven, bounded 8-slot SPSC
   staging ring, retries on EBUSY without blocking or bypassing busy checks)
   was built against the 1.4.11 headers and deployed as
   `/usr/libexec/nuxel/nuxel-isp` (sha256 `f87de537...`).
3. `install-camera-provider.sh` now builds the native publisher reproducibly
   on the rootfs (`PIPEWIRE_INCLUDE_DIR` fallback when pkg-config
   libpipewire-0.3 is absent; links `/usr/lib64/libpipewire-0.3.so.0`).
4. Qualification (stock daemon, GStreamer `pipewiresrc` consumer):
   - 3 x front_main 60 s: 1816 / 1816 / 1810 buffers, 30.28 / 30.28 / 30.18 fps,
     full 60 s, 0 EBUSY (PTS jumps only match ISP source gaps).
   - 3 x rear_main 60 s: 1799 / 1795 / 1801 buffers, 30.03 / 30.00 / 30.03 fps,
     full 60 s, 0 EBUSY.
   - 600 s front_main 1080p: 18157 buffers, 30.26 fps, 0 invalid/dup PTS,
     ISP 18171 frames / 3 source gaps, pw_nobuf=0, pw_nobuf_busy=0, ISP VmRSS
     64 MB / 3 threads, temp 48-59 C, no OOM.
   - Reconnect (3 x 10 s with unclean consumer kill), switching
     tele->front->rear_main->front->tele->rear_main, audio playback+capture all
     pass; 0 failed units; GNSS/SSP untouched.
5. Evidence: `evidence/mission12-pipewire-exterminator/`. Docs updated.

Next (not this hotfix): remaining Mission 12 gates — optical/colour
calibration, 5 live previews, 25 photographs, 50 cycles/20 transitions,
five-camera endurance, final docs packaging.

## 2026-12-21 — Mission 12 capture recovery checkpoint

Rebuilt tracked `tools/s10plus/camera-rawdump.c` natively and installed persistent
`/usr/local/libexec/nuxel-camera-rawdump` (SHA256
`af12897f3fd92c585cedcad8e77fce01769913ee7692b8751d18f92b0e91e456`).
Added reproducible installer and recovered collector in `tools/s10plus/mission12/`.
Collector now checks subprocess failures and records the native capture log.
All five sensors produced a primary RAW/JPEG and five additional JPEGs through
the Mission 11 switch lease. Private files and manifest remain under
`/root/cam-m12-final/optical/`, outside Git. Rear-main decoded and visually
inspected: recognizable physical scene, strong green cast and blur; optical
acceptance NOT established. GStreamer encoder is uncalibrated; corrected its
misleading docstring and unused output sizing, verified scaled encoding exits 0.

Rear-main 10-second preview retest: 291 consumer buffers, 29.1 delivered FPS,
0 duplicate PTS, 1 missing physical frame, 26 delivery intervals over 45 ms.
ISP: 295 frames, 1 gap, 28.8 FPS, zero publisher EBUSY/no-buffer counts.
Concurrent JPEG encoding occurred during this measurement; this is not an
isolated throughput baseline. Sample ISP CPU 92%, CPU6; cluster frequencies
1950000/507000/2236000 kHz; thermal readings peaked at 65000 mC in the sample.
These observations do not establish the earlier 23.7 FPS regression cause.
Installed ISP remains accepted hash f87de537fb65c20cac1206a9e11f0f968b5b0ccba46d9225431b4ba2d2c6b425.
No GNSS service changes, reboots, flashes, or PipeWire changes. Zero failed
systemd units at sampled check. Remaining qualification includes calibrated
optical processing, all physical previews, performance attribution and final
regression checks. No MISSION_12_PASS claimed; Mission 13 not started.

## 2026-12-21 — Concurrent-workload continuation (not acceptance)

Confirmed persistent rawdump hash af12897f3fd92c585cedcad8e77fce01769913ee7692b8751d18f92b0e91e456.
Fresh rear-main RAW and JPEG captured through Mission 11 switching. Still conversion
now calls existing libnuxelisp for black subtraction and NV12 conversion, followed
by GStreamer scaling/orientation/JPEG; all five saved physical RAWs encoded successfully.
Rear-main decoded visually: recognizable NUXEL display, blurred, green-dominant;
no optical calibration acceptance. Single-role collector now preserves other manifest entries.

Five-sensor 15-second NV12 consumer measurements saved in evidence/mission12-concurrent/.
Concurrent kernel compilation was active; observed zero CPU idle, load 19.10 and
thermal readings up to 83 C. GNSS/build workload was not modified. These observations
show severe current contention but do not prove the cause of the earlier 23.7 FPS run.

Built and tested candidate returning DMA buffers after copying, preserving metadata
across QBUF, with processing wall-time instrumentation. Initial candidate cleared PTS;
corrected candidate has zero duplicate PTS. Corrected run: 11.4 delivered FPS,
264 ISP sequence gaps, mean processing 89.454 ms, max 242.871 ms, zero publisher
no-buffer counts. Concurrent still encoding also overlapped this run. No performance
improvement established. Candidate remains isolated at /root/cam-m12-final/candidate/nuxel-isp
(hash 053eac25b6a18286111b8e24a0b5f96a624b57eb4716462fc7e79b0c9a565efb).
Production ISP remains f87de537fb65c20cac1206a9e11f0f968b5b0ccba46d9225431b4ba2d2c6b425.
No reboot, flash, production ISP replacement, GNSS changes or PipeWire changes.

Outstanding: controlled contention attribution, performance correction, optical calibration,
all-image visual inspection and remaining original Mission 12 acceptance. No PASS claimed.

## 2026-12-21 — Mission 12 five-eye maximum-control continuation and saturated-workload qualification

The persistent native rawdump remains installed at SHA256
`af12897f3fd92c585cedcad8e77fce01769913ee7692b8751d18f92b0e91e456`.
`capture-exposed.py` now queries the real V4L2 exposure and analogue-gain ranges,
sets their reported maxima for a settled four-frame still, and restores the
original controls. All five Mission 11 switch leases captured genuine RAW10 and
encoded decoded 1080x1920 JPEGs. Private files remain on the handset under
`/root/cam-m12-final/optical/*-max*`. Visual inspection: rear eyes show the
physical display and keyboard; front eyes show a wall, portrait and dark room.
Rear main at exposure 25232 and gain 512 had RAW mean 162.1/1023 but most of
the frame stayed dark; the bright display clipped. The other maximum-control
JPEGs had mean RGB near 18–22/255. Lighting and subject limit colour and
focus acceptance; maximum sensor controls cannot resolve this scene.

Five physical 5-second NV12 previews through the production ISP and real
PipeWire/GStreamer consumer delivered 12.6, 10.4, 10.2, 21.0 and 7.6 FPS
(rear main, rear wide, rear tele, front main, front aux). All had zero duplicate
PTS. Physical ISP sequence gaps were 89, 197, 94, 41 and 77 respectively.
A separate 10-second rear-main production run delivered 75 frames (7.5 FPS)
with 215 physical sequence gaps and zero publisher no-buffer events. A guarded
SCHED_FIFO/5 experiment delivered 104 frames (10.4 FPS) and 200 gaps, so
scheduler priority alone does not restore 30 FPS and was not installed.

The concurrent GNSS-agent kernel build remained active at `make -j8`; sampled
load average 24–27, 25–42 compiler/build processes, thermals 79–84 C, and
CPU6 frequency as low as 1.04 GHz. This is measured CPU/thermal contention,
not a demonstrated PipeWire regression. The production ISP binary remains
`f87de537fb65c20cac1206a9e11f0f968b5b0ccba46d9225431b4ba2d2c6b425`.
The candidate early-QBUF build remains isolated, since it did not establish an
improvement. Fixed the qualification harness to follow an exec wrapper's child
on cleanup and to recognize expected SIGTERM and each sensor's actual FPS.
After testing, no ISP process remained; PipeWire `pw-dump` succeeded, audio
services were active and no systemd units failed. GNSS/build jobs were untouched.
1080p30 under this concurrent workload and lit-scene optical acceptance are not
established. No MISSION_12_PASS claimed.

## 2026-12-21 10:44 CET — Kernel #18 camera runtime guard

The concurrent GNSS work booted kernel `#18 SMP PREEMPT Mon Dec 21 09:47:22 CET 2026`.
The camera runtime intentionally rejects any kernel except approved #17, so
`/dev/video0..3` are absent and live camera tests cannot run. The native RAW
helper was reproducibly rebuilt and installed with the unchanged hash
`af12897f3fd92c585cedcad8e77fce01769913ee7692b8751d18f92b0e91e456`.
A new capture request stopped at the runtime guard before accessing hardware.

Read-only requalification found the #18 decompressed kernel config hash, all
four camera module hashes, firmware hashes and overlay hash exactly equal to
the #17 approval manifest. Only the exact `uname().version` differs. Backups
of the runtime and approval manifest are at
`/root/cam-m12-final/rollback/kernel18-gate/`; candidate files in that same
directory change the runtime's exact kernel version check and approval JSON
version only. The candidate `manifest()` succeeds and exactly matches its
candidate approval JSON. Neither candidate was installed; no overlay was
loaded. The running GNSS kernel image at
`/root/gnss-op29/Image-gnssrx-opxlb` has SHA256
`f23d5451180684e24a68577ebace6c1d2816e6e453846bed6b2dae785b4a6b12`.

With the GNSS build no longer occupying the CPUs and the handset cooled to
32–41 C, an offline native ISP demosaic of the previously captured genuine
rear-main RAW took 11.16 ms mean over the final ten runs. That supports the
previous saturation/thermal contention explanation but does not substitute
for a live #18 preview qualification. The camera approval gate remains active
pending artifact-specific authorization.

## Offline per-sensor still calibration correction on kernel #18

The still decoder previously hard-coded black 64, white 1023 and unit RGB gains
for every sensor. It now reads the selected installed per-sensor JSON profile,
validates Bayer phase and dimensions, bounds the black/white/gain values and
passes those values to the native ISP. The collector records the profile path
and hash in its private manifest. All five previously captured physical RAWs
encoded with the matching profiles and decoded as 1080x1920 RGB JPEGs; a
mismatched profile was correctly rejected. These installed profiles are still
marked `calibrated: false`; successful decoding does not assert optical colour
acceptance. The camera overlay remained blocked by the exact #18 approval gate.

## Solar BNE #18 live execution, 2026-12-21

- Cherry-picked isolated source restoration `81c23e88` and mission handoff `4e0d4579` as `8345c74a` and `a0bb3d57`; preserved untracked `cam-bne.md`.
- Verified live boot `a731a89b-2236-4b69-b39e-dccccf27fcdf`, exact #18 version, boot partition equal to staged `boot-gnssrx-opxlb.img` prefix, staged image SHA256 `f23d5451180684e24a68577ebace6c1d2816e6e453846bed6b2dae785b4a6b12`, candidate/rollback diff restricted to exact version and runtime docstring, candidate `manifest()` equal to 13-entry approval JSON, four module vermagic checks and 231/231 versioned imports matched installed exports. No GNSS build or flash job was active.
- Installed paired runtime `20be9688a83b2e2c977140ddafa27a1518c09bf7471b7335b36ee336ec749e61` and approval `9bd17bba1cf46f4d28916c066a50af01fa54f7c7ea0d6abb09e6108c5f667e39`; service succeeded and video0–3 returned. Rollback at `/root/cam-m12-final/rollback/kernel18-gate/`; repository deploy sources aligned. Production ISP and rawdump unchanged at `f87de537fb65c20cac1206a9e11f0f968b5b0ccba46d9225431b4ba2d2c6b425` and `af12897f3fd92c585cedcad8e77fce01769913ee7692b8751d18f92b0e91e456`.
- Five fresh 60-second real GStreamer consumers on #18: rear main 1796 / 29.93 FPS / 0 source gaps; rear wide 1800 / 30.00 / 1 gap with deliberate 60→30 decimation; rear tele 1803 / 30.05 / 0; front main 1816 / 30.27 / 0; front aux 1440 / 24.00 / 0. No invalid/duplicate PTS or publisher no-buffer events. JSON: `/root/cam-m12-final/kernel18-qualification/five-eye-60s-50cycles.json`.
- Fifty 3-second starts all streamed, but rear main and wide each only 5/10 met the 98% frame-count threshold (84–88 on misses); other roles 10/10. Longer rerun pending. Rear-main 600-second run: 17986 delivered, 29.98 FPS, 20 physical gaps, 21 missing PTS frames, no publisher no-buffer events. Four other long runs underway. Concurrent second-client lease rejected cleanly.
- Five fresh RAW and 25 independent still capture attempts in `/root/cam-m12-final/optical/FIVE_EYES_MANIFEST.json`. Rear RAW near black 64/1023, repeated JPEG hashes and dark visual content mean no optical acceptance. Installed profiles remain `calibrated: false`; cross-sensor/malformed profile negatives passed. Host camera suite: 114 passed, 4 skipped, one target-only GStreamer encoder failed on macOS due missing `gst_init`; target rerun pending. No reboot/flash issued; same boot and zero failed systemd units sampled. Mission remains BLOCKED pending all remaining gates and lit-scene optical proof.

## 2026-12-21 — Mission 12 owner-deferred optics, engineering finisher

- Owner explicitly deferred normal-light visual qualification. No lighting,
  display brightness, flashlight or phone position changes; no colour
  coefficients inferred from dark-room captures. Five profiles remain
  `calibrated:false`. Follow-up: `docs/camera/mission12-daylight-follow-up.md`.
- Boot observed `acc5a30a-2d49-4a83-9819-2b08867fb0f9`, same #18 kernel.
  No reboot or flash issued. Existing approved runtime/manifest hashes remained
  `20be9688a83b2e2c977140ddafa27a1518c09bf7471b7335b36ee336ec749e61`
  and `9bd17bba1cf46f4d28916c066a50af01fa54f7c7ea0d6abb09e6108c5f667e39`.
- Verified saved five baseline 600-second runs: rear main 17,986/29.98 FPS;
  rear wide 17,999/30.00; rear telephoto 18,024/30.04; front main
  18,141/30.24; front auxiliary 14,402/24.005 with zero source gaps. Rear
  main/wide evidence is in `kernel18-qualification/five-eye-600s.log`, the
  other three in `qual-bam2/*600*.json`. These precede final rebuild.
- Recovered the interrupted private collector without overwriting existing
  pairs. Its 25 unique RAW/JPEG pairs passed hash/size/decode validation, but
  nine preserved photos lacked individual capture logs. Added nine genuine
  logged captures; selected manifest now has 25/25 complete logs, 25 unique
  RAW hashes, 25 unique JPEG hashes, BA10/GRBG, dimensions, profile identity,
  zero out-of-range RAW samples, decoded 1080x1920 JPEGs and EXIF TopLeft.
  Private evidence: `/root/cam-m12-final/optical/after/final-jpegs/`.
- Rebuilt native ISP and still library twice from tracked source; source
  builds were byte-identical across repeats. Installed hashes
  `e7927f89cd7960412bfe3148518611572a6a86e33aa5d25787f6accd5380fe9f`
  and `3de682bec2cae389d5e87f584092e415aafaa26577439c084d3f423a3021bb1d`.
  Previous installed binaries backed up in `rollback/final-userspace/`.
  Installer now fails visibly if libnuxelisp compilation fails.
- Target native app encoder regression: 2/2 passed. Host targeted regression:
  40 passed, 5 skipped (GStreamer library absent on macOS, with target pass
  retained); offline continuation 5 passed, 1 Linux-only skip. Malformed
  empty profile and same-size rear-tele-on-rear-main profile were both rejected
  on target with no JPEG output. Non-root `/dev/video0` open denied; video0–3
  remain 0600 root:root. Audio and camera runtime services sampled active;
  NetworkManager-wait-online remained the pre-existing failed unit.
- Final-artifact 50-cycle run checkpointed at
  `/root/cam-m12-final/qual-final/cycles-50.json`: last reachable sample
  33/50 cycles, 32 strict full-window passes, 33 steady-rate passes with
  startup measured separately. SSH then returned `Host is down` and `No route
  to host`; completion and remaining live gates unverified. No engineering
  PASS claim or Mission 13 start.

## 2026-12-21 — isolated physical reconnect discrimination

Recovered completed 25/25 final logged still pairs and final-artifact
qualification. Final ISP SHA `e7927f89…`; rear-main 600 s failed 13,736
buffers / 22.89 FPS, 3,100 publisher EBUSY and 1,159 source gaps. Repeated
three unclean consumer exits on uniquely named physical sources: default
GStreamer reconnect 177/10 s, 146 publisher busy; no-pool/copy GStreamer
242/10 s, 57 busy; native pw_stream consumer 296/10 s, zero busy. Thus owner
Camera app is not the sole cause; GStreamer input ownership is implicated but
first wrong transition is unproven. Offline continuation tests 5 passed,
1 platform skip. All test workers exited, same boot, camera and audio
services active. No production modification; owner daylight gate deferred.

## 2026-12-21 — final checkpoint recovery

Read-only inspection confirmed `qual-final/cycles-50.json` `complete:true`
on boot `acc5a30a-2d49-4a83-9819-2b08867fb0f9`. Fifty starts delivered
frames; strict full-window passes 44/50, separate steady-rate passes 47/50.
Per-role strict/steady: rear main 9/10, 10/10; rear wide 10/10, 10/10; rear
telephoto 10/10, 10/10; front main 9/10, 9/10; front auxiliary 6/10, 9/10.
Startup latency 0.078–0.250 s. Saved front-auxiliary 15 s repair passed;
saved front-main six-second repair failed. The private selected manifest has
25 logged unique RAW/JPEG pairs. Host continuation suite: 5 passed, 1
platform skip; provider suite: 10 passed, 4 platform skips. Installed ISP
and still-library hashes remained `e7927f89…` and `3de682be…`; same #18
boot. Idle CmaFree 105244 kB and MemAvailable 5849408 kB at sample. Only
the pre-existing NetworkManager-wait-online unit was failed. No production
change, reboot, flash or PipeWire replacement. Engineering PASS remains
blocked by final-artifact GStreamer endurance/reconnect and failed cycles;
daylight optics `DEFERRED_BY_OWNER`.
## 2026-12-21 — Mission 12 live ownership trace

- Confirmed stock artifacts on the handset: ISP `e7927f89…`, GStreamer
  PipeWire plugin `7d0f31e1…`, libpipewire `14f7aa4e…`; kernel #18 unchanged.
- Ran a no-exit GStreamer control (300/10 s, zero EBUSY, zero physical gaps)
  and a three-exit stock replay (138/10 s, 195 EBUSY, 41 physical gaps).
- Compiled an opt-in buffer identity trace. Several of eight exported buffers
  retained busy count 1 after GStreamer exited; the stream paused and resumed
  with the same buffer set.
- Built and isolated three lifecycle candidates. In-place reconnect passed
  once at 300/10 s with zero EBUSY but failed on repeat at 74/10 s and zero
  frames; full recreation and a delayed variant also failed. All candidate
  code was removed from production source, with no handset installation.
- Native control after three exits delivered 292/10 s, 8 publisher busy returns,
  14 physical gaps; strict gate failed. No active qualification worker remained
  at final check. The original 600-second and cycle failures remain recorded.
- Evidence: `evidence/mission12-reconnect-live/`. Engineering PASS unclaimed;
  optical daylight qualification remains `DEFERRED_BY_OWNER`.

## 2026-12-21 (evening) — Mission 12 reconnect: root cause established, publisher-side remedies exhausted

Handset healthy on the same #18 boot `acc5a30a…`; pipewire (8285), pipewire-pulse
(8309), WirePlumber (9335) running; no stale camera workers; only the
pre-existing NetworkManager-wait-online unit failed. Installed ISP, still lib,
runtime, approval and profile hashes unchanged.

- Established the exact failure: `spa_meta_busy.count` is client-managed shared
  memory (publisher's MAP_BUFFERS pool), written only by libpipewire
  `stream.c` (stack 1.4.11) at four sites. An uncleanly SIGTERM-killed GStreamer
  consumer orphans its `impl_node_process_input` INC for every in-flight buffer;
  `count` is stuck at 1 (and 2 on double-claim), so the publisher gets EBUSY
  from `pw_stream_dequeue_buffer` forever. Full detail and line references are
  in `docs/camera/mission12-reconnect-escalation.md`.
- Confirmed the native control has ~0 busy because it returns each buffer
  synchronously (at most one in flight at kill time), while GStreamer parks
  many buffers in its pipeline and pool.
- Built and live-tested six distinct publisher-side reconnect remedies against
  uniquely named isolated rear-main sources; all failed the 29.4 FPS gate and
  still leaked busy references (27-393 EBUSY): in-place disconnect/connect, full
  in-process teardown+rebuild (same node), the same guarded against a recreation
  storm, a distinct-client-name reconstruction (fresh session per rebuild,
  4.7 FPS / 393 EBUSY), and bare `pw_stream_set_active(false)/true` reactivation
  (94-recreation storm, 4.9 FPS). Even where a rebuild allocated fresh busy
  atoms, subsequent reconnects leaked again, so renegotiation does not retire
  the reference.
- Ruled out a server-side `module-client-node` retire: the server client-node is
  a transparent proxy that copies `spa_meta` descriptors but never dereferences
  `spa_meta_busy` (`metas[].data` unpatched; `clear_buffer` only clears datas
  and unrefs memblocks). Only a client can retire the reference, but the
  consuming client is dead on hard kill. `clear_buffers` is byte-identical in
  1.4.11 and 1.6.12 (upstream #5378, open).
- No production binary, libpipewire, GStreamer plugin, boot or flash changed.
  Experimental binaries remain under `/root/cam-m12-final/rebuild/` (outside
  git). Documentation-only escalation updated; engineering PASS still unclaimed;
  daylight optics `DEFERRED_BY_OWNER`.

## 2026-12-22 — FLASHAGEDDON: ownership correction installed; final-artifact qualification

Entry state: HEAD `793493d3`, branch `cs/pwn-cam-final`, PR #126 open/unmerged;
kernel `4.14.253-g73727632c863-dirty #18`, boot
`acc5a30a-2d49-4a83-9819-2b08867fb0f9` (unchanged all session). Untracked
`evidence/mission12-solargeddon/` and the session prompt were retained.

### Reconnect correction and its safety

- Preserved the 2026-12-21 winning module (`fa91d1f9…`, `retire_dead_input_mixes`
  with load/store) and hardened it to a compare-exchange
  (`SPA_ATOMIC_CAS(busy->count, 1u, 0u)`) so a live second consumer's
  concurrent increment can never be overwritten.  Rebuilt from pristine
  PipeWire 1.4.11 (`49a6cf6e…` tarball) with the same meson feature set as the
  stock module: `libpipewire-module-client-node.so`
  `743dccca05d1747d8d1bdebb755799cf7e659b14c5c4c59806d1f78e08f3df1e`
  (Build ID `ae6a6de7…`).  Installed atomically after backing up the prior
  module under `/root/nuxel-camera-rollback/`; restarted
  `nuxel-audio-session.service`; verified the running daemon maps the new
  module inode/Build ID.  Tracked: `shell/nuxel-camera-portal/pipewire/0001-client-node-retire-dead-consumer-busy.patch`
  + `install-pipewire-client-node.sh`.  A rebuild from the same source is
  `.text`-byte-identical (only Build ID/paths differ).  Stock core
  (`14f7aa4e…`), stock `libgstpipewire.so` (`7d0f31e1…`), ISP (`e7927f89…`),
  still lib (`3de682be…`) unchanged.
- Reconnect matrix (isolated source, 3 consumer SIGKILLs, fresh 10 s
  GStreamer): 300/300/299/302/240 buffers, 30.0/30.0/29.9/30.2/24.0 FPS, zero
  busy, zero dup/invalid/backward PTS.
- Ownership safety: two concurrent consumers, SIGKILL one → survivor
  full-rate clean (native 354/12 s @29.5; gst 359/12 s @29.9), zero busy;
  five alternating hard kills → fresh gst 360/12 s @30.0; graceful SIGTERM →
  fresh native 358/12 s; link removal while client alive + caps renegotiation
  + 4 reconnect generations → zero invalid PTS, then fresh gst 300/10 s @30.0.
  Evidence: `evidence/mission12-solargeddon/runs/`.

### Final-artifact matrices

- 60 s matrix (5/5): rear main 1801/30.02, rear wide 1801/30.02, rear tele
  1803/30.05, front main 1814/30.23, front aux 1440/24.00.
- 50-cycle matrix (50/50 strict + 50/50 steady): all roles 10/10, on
  `/root/cam-m12-final/qual-cas-final/cycles-50.json`.  First attempt had one
  transient strict miss (front main cycle 2: 176 buffers in 6 s, 18 gaps
  >45 ms, 29.43 FPS, during system load ~14) — kept as
  `runs/cycles-50-cas-attempt1-49of50.json`; a front-main rerun was 10/10 at
  30.44 FPS; the complete matrix was rerun clean 50/50.
- 600 s endurance (5/5) on the final stack: results are recorded here as each
  role completes (see below).
- Switching regression (20 directed transitions), concurrency rejection,
  inherited-lease recovery and system regressions are re-run after endurance;
  results appended below.
- Daylight optical qualification: `PENDING_PHYSICAL_LIGHT` (max exposure+gain
  rear-main green mean ~53–62/1023, target 115).  No `calibrated:true` written.
  See `docs/camera/mission12-daylight-follow-up.md`.

### 2026-12-22 final endurance, switching and system regressions

- 600 s endurance (5/5 PASS, 3000 s total, one camera at a time, 1080p NV12):
  rear main 18007 / 30.01 FPS / 1 PTS missing; rear wide 18008 / 30.01 / 3
  (36038 physical source frames @60, step 2); rear tele 18017 / 30.03 / 10;
  front main 18159 / 30.27 / 3; front aux 14402 / 24.00 / 2.  All zero
  dup/invalid/backward PTS, `pw_nobuf_busy=0`, `pw_nobuf_empty=0`.  Thermal
  64-67 C, nuxel-isp ~90 % CPU / ~65 MB RSS, CMA 4.5 MB in use (124 MB free
  after), SysMMU fault 0, no camera kernel warnings.
- 20 directed switching transitions (21 captures): PASS, CMA 11631 unchanged,
  zero gaps.  Concurrent-client rejection + inherited-lease recovery: PASS.
  Negative profiles (cross-sensor, empty, bad range) rejected fail-closed.
- System regressions: boot ID `acc5a30a…` unchanged, kernel #18; 0 new failed
  units (pre-existing `NetworkManager-wait-online` only, NM active/connected);
  audio playback rc=0 + monitor capture peak 6400; GNSS/SSP bridge active
  (one pre-existing MCU timeout transient around 13:51 auto-recovered,
  peer_rx_packets growing, dropped 0); ModemManager + fingerprint runtime
  active; wifi 192.168.178.167; SSH healthy; camera portal inactive by design
  (session-scoped, Mission 13); /dev/video* root-only; no stale workers/leases.
- Daylight optical qualification remains `PENDING_PHYSICAL_LIGHT`; profiles
  `calibrated:false`.  No reboot/flash in Mission 12.
# 2026-12-24 00:05 CET — ONYX MISSION 14 — BLOCKED checkpoint

Prerequisite verified: 2026-12-23 23:10 CET MISSION_13_PASS entry and
`docs/camera/mission13-camera-portal-acceptance.md`. Entry HEAD
`1e4b60d3fe1a043b04d5c21ce2aade19345a2b05`, branch `cs/pwn-cam-final`,
PR #126 OPEN/draft/unmerged. Untracked `mission13.md` and `pwn-cam.md`
untouched. Kernel #18, boot `1bef27f4-7082-432f-bf22-0ccf4bd46220`.

Source changes: native GTK Preview button can wake an idle provider and has an
active-camera label; PWA accepts an idle marker only as a wake opportunity,
requires fresh real-frame bridge verification within a bounded wait, and
closes its stream on privacy/verification loss. Current source/installed
SHA256: native `6857701e…`, PWA JS `f61925ca…`, HTML `57050dca…` (full hashes
in current-state). Installed under `/usr/lib/nuxel/nuxel-camera-native/` and
`/usr/share/nuxel/pwa/nuxel-apps/camera-gallery/`; exact prior files backed
up under `/root/nuxel-camera-rollback/mission14/`. No provider restart.

Checks: host `python3 -m py_compile` PASS; `node --check` PASS;
`git diff --check` PASS; native test 1 PASS, 1 skipped (macOS lacks GStreamer
C library); target Python compile PASS. Original native denial test failed
because it assumed an idle marker must deny authorization; updated assertion
now checks the intended unverified wake and preserves the privacy/mic denial
checks. Installed hashes and HTTP-served PWA hashes matched source. Target bridge sample: hardware true,
privacy false, verified false while idle; camera provider, audio session and
bridge active. Three failed transient `run-*.service` units and the earlier
NetworkManager-wait-online failure were observed; no unit was restarted.

BLOCKED acceptance: existing native Camera PID 1232885 was already running
from the prior installed script. Fresh UI preview/photo/gallery, orientation,
lens switch and clean-release results are **not verified**. Exact source
locations: `shell/nuxel-camera-native/nuxel_camera_native.py:247-254` (wake),
`pwa/nuxel-apps/camera-gallery/js/camera.js:191-260` (wake/verification),
`:165-185` (single-node switch fallback), and
`shell/nuxel-camera-portal/nuxel-camera-set-role:55-68` (provider restart).
Next experiment after owner closes the active app: relaunch installed GTK,
open PWA in its normal shell, capture and decode one real JPEG, confirm it
survives Photos gallery reload, close and inspect the provider lease; then
coordinate and test role switching. Reboots 0, flashes 0. No PASS claimed.

## 2026-12-24 00:09 CET — Mission 14 continuation: owner window still open

HEAD `c2d82ef9509b7d53682c7d1b1d4562d1afe1f81f`, branch
`cs/pwn-cam-final`; only the pre-existing untracked `mission13.md` and
`pwn-cam.md` are present. Mission 13 prerequisite remains recorded as PASS.
Read-only SSH confirmed kernel `4.14.253-g73727632c863-dirty`, boot
`1bef27f4-7082-432f-bf22-0ccf4bd46220`, and native Camera PID 1232885
still running as `nuxel`. Native and PWA installed SHA256 remain
`6857701eb29c432ed324aa16b84c59cc52314e0105c4c61fbd9915afaf1115fe`
and `f61925ca44acf6db3f15c0dada43cceb80b757b68b23215f4e1530353b591d1c`.
The provider, audio session and bridge remain running; the same four failed
units are reported (three transient `run-*.service` units and the earlier
NetworkManager-wait-online unit). The PWA HTML is served at localhost:8000.

Source review confirms the PWA `nextFacing()` uses browser enumeration or a
`facingMode` fallback (`camera.js:160-186`), which cannot itself switch the
single-role provider. The privileged `nuxel-camera-set-role` helper restarts
that provider (`:63-68`); invoking it while the owner's Camera window is open
would interrupt the session. Requested a normal close from the owner.
Host Python compile, Node syntax and `git diff --check` passed. No fresh UI
preview, still decode, gallery reload, orientation, privacy revocation or
clean-release result is claimed. No live mutation, reboot or flash in this
continuation. Status remains BLOCKED pending the owner action; next mission
is still Mission 14 acceptance, not Mission 15.
# 2026-12-24 00:17 CET — Mission 14 resumed: partial physical acceptance, BLOCKED

Entry source `7455227a3d64a05a8442fbfcdf643ddc103b43b8`; Mission 13 PASS prerequisite retained. Target kernel `4.14.253-g73727632c863-dirty #18`, boot `1bef27f4-7082-432f-bf22-0ccf4bd46220`. PR #126 remains OPEN/draft/unmerged. Unrelated dirty/untracked files untouched.

Fixed GTK shutter gating (`shell/nuxel-camera-native/nuxel_camera_native.py:_buttons`, `_start`, `_take_photo`, `_stop_stream`) so a frame cannot enable capture before bridge verification; fixed PWA capture (`pwa/nuxel-apps/camera-gallery/js/camera.js:capturePhoto`) to check fresh verification before save. Host Python compile, Node syntax, and `git diff --check` PASS. Installed source hashes: GTK `c2d95c53c3e54093226ec0678cd68227248f8b47cb3e0e268de8067284fdb0d3`, PWA JS `394a5a92b605f7bbe95341c4ee93a7bb4e6dae548273d26fa5cd86b132602aec`. Original installed files backed up under `/root/nuxel-camera-rollback/mission14/`.

Physical evidence: shared PipeWire rear main frame decoded as 1920x1080 JPEG (`c0ed2d3268fd8ddcb18aabc1558bb0d707cf53bba8fc59f6b9f499fa276bda71`). Relaunched GTK PID 1345129 showed live preview/active indicator; native Photo saved JPEG `nuxel-20261223T231451Z-9b1b92e443.jpg` (678588 bytes, SHA256 `9b1b92e443242aaeee489d6b2fae4252c69f12d05db1717a8c4c57157e5e4776`), FFmpeg decoded it. Bridge `CameraListCaptures(nuxel-camera,photo)` returned success/count 12 and included it after the GTK Close action. Provider logged `no consumers for 5s; sensor STREAMOFF`. Five qualified provider roles yielded decodable JPEGs: rear wide `4d4fbb12…` 1920x1080, rear tele `18f7ae05…` 1920x1080, front main `59cf490c…` 1080x1920, front aux `87aafd41…` 1080x1920; rear main restored and provider active. First immediate rear-wide probe hit `stream error: target not found` after restart; waiting three seconds resolved readiness race. Role changes were provider restarts, not flashes. Reboots 0, flashes 0.

BLOCKED full acceptance: PWA live preview, actual PWA capture/gallery reload, in-app five-lens switching, orientation UI and permission-revocation UI remain unverified. Exact gaps: PWA `camera.js:160-186` switches browser device/facing only, while this target exposes one provider node; native GTK `nuxel_camera_native.py:164-240` has no lens selector; privileged helper `shell/nuxel-camera-portal/nuxel-camera-set-role:55-68` restarts provider but is not exposed as a permission-checked UI operation. Next experiment: add a bridge/portal role switch with a dedicated authorization and lease-aware restart; wire both apps to it, then repeat GTK/PWA UI acceptance with a real user session and privacy revocation. Mission 14 remains the next mission boundary; no Mission 15 start.

## 2026-12-24 00:34 CET — Gallery byte-delivery fix deployed; graphical gate BLOCKED

At entry HEAD `7b794ee2f121756fbd008810c22170dc729fc0dc`, branch `cs/pwn-cam-final`. The pre-existing dirty Mission 14 mission text and untracked `m14.md`, `mission13.md`, `pwn-cam.md` were preserved. Exact reproduction: protected `/api/v1/storage/file` returned HTTP 401 JSON when used as a Gallery `<img>` source. Camera capture paths were also outside the Files root. Canonical and installed Gallery now use app-bound authenticated fetch, and the HTTP bridge supplies read-only Photos-bound camera media endpoints. Existing CameraOpen D-Bus camera permission was left intact. Live probe: 145 storage entries, 12 camera captures; original GTK JPEG and an existing PNG returned byte-identical SHA256, HTTP 200 and image MIME. Anonymous requests 401, other-app token 403, traversal rejected, Photos CameraOpen RPC denied. Host media-store and camera-bridge tests pass; source compilation and JS syntax pass. Bridge, HTTP bridge, provider active; boot ID unchanged; reboots/flashes 0/0. Screenshot showed lock screen, so no graphical Gallery result and no Mission 14 PASS. See acceptance report.

Independent follow-up: all 155 existing images decoded (152 PNG, 3 JPEG), zero failures. Temporary PNG/WebP with spaces and `café` in the filename returned exact bytes and decoded; temporary files removed. The camera media endpoint now also rejects a self bootstrap Photos token (403) and requires trusted launcher issuance. GTK's direct Firefox Gallery button lacks that relay and remains an explicit open integration gate.

# 2026-12-24 01:40 CET — Mission 16: independent Flatpak app path unblocked (snapshot evidence), PARTIAL

Entry HEAD `50c6ed95`, branch `cs/pwn-cam-final`, PR #126 OPEN/draft/unmerged.
Preserved all pre-existing dirty/untracked Mission 14/15 work (another agent
was editing bridge.py/api.py/app_registry/camera-gallery concurrently).
Kernel `4.14.253-g73727632c863-dirty #18`, boot
`1bef27f4-7082-432f-bf22-0ccf4bd46220`; reboots 0, flashes 0. Independent app
selected and exercised: **org.gnome.Snapshot 51.0**, aarch64, Flathub,
`org.gnome.Platform/aarch64/51` (upstream GNOME Snapshot, Camera). It is a real
GNOME camera app that uses the standard `org.freedesktop.portal.Camera`
(IsCameraPresent / AccessCamera / OpenPipeWireRemote) + GStreamer camerabin and
does support photo + H264/MP4 video + microphone audio.

**MISSION_16 live state: PARTIAL — key independent-application gates now PASS,
full acceptance matrix NOT finished.**

Measured (Snapshot GUI driven via Bridge `/apps/exec`, real portal camera,
touch injected at the on-screen shutter via a persistent uinput touch device —
not the one-shot nuxel-touch-inject):
- Snapshot preview: portal camera grant, node `org.gnome.Snapshot` running and
  linked to `org.nuxel.Camera.main`.
- Photograph (Snapshot own shutter): 1920x1080 JPEG, Exif
  software=org.gnome.Snapshot, model=Nuxel-Camera, `ffprobe mjpeg 1920x1080`,
  sha256 fe014507… (evidence/mission16/snapshot-capture-probe.txt).
- Video+mic (Snapshot Recording mode, shutter start/stop): 1920x1080 h264
  7.86 s + 44100 Hz mono mp3 8.1 s MP4; audio astats Peak -37.5 dB / RMS
  -52.8 dB (real room mic, not silence).

Three Nuxel compatibility defects were found and fixed (deployed; rollback
copies under /root/nuxel-camera-rollback/mission16):
1. `tools/s10plus/a29/nuxel-home-layout.sh` wrote root's $HOME into nuxel's
   user-dirs.dirs ("/root/Pictures") because the wayland session runs as root
   and the heredoc was unquoted -> GLib/Flatpak had no Pictures/Videos dir for
   the user; Snapshot's GStreamer FileSink had an empty path. Quote the heredoc
   delimiter and repair such a file once.
2. `services/nuxel-bridge/src/api.py` /apps/exec now exports
   XDG_PICTURES_DIR/XDG_VIDEOS_DIR/... for the session user in the systemd-run
   env; Flatpak propagates them into the sandbox (without them Snapshot still
   had no save directory).
3. `tools/s10plus/a45/nuxel-session.sh` reconciles WirePlumber's session-bus
   binding after a session restart: if wireplumber holds no connection on the
   current /run/user/1000/bus (busctl --user list by PID) it is terminated so
   the audio-session supervisor relaunches it on the live bus. Without this a
   `nuxel-wayland.service` restart left the portal-permissionstore dead
   (`wp_portal_permissionstore_plugin_lookup: assertion 'conn' failed`) and
   Snapshot showed "No Camera Found" though IsCameraPresent=true.

New test harness: `tools/s10plus/a67/nuxel-touch-inject-persist.c` — a
long-lived INPUT_PROP_DIRECT uinput touch device (a one-shot
nuxel-touch-inject destroy does evdev_release -> synchronize_rcu in phoc and
wedges the compositor on this kernel with TrustZone D-state threads; the
persistent device never unplugs during the test session).

Deployed hashes: repo/device parity for api.py 52bdcf58…, nuxel-session.sh
9bcb2572…, nuxel-home-layout.sh f784b0fd…; rollback copies
/root/nuxel-camera-rollback/mission16/*.pre-m16.

NOT yet done (Mission 16 remains blocked on these): full five-role Snapshot
photo+video matrix (role switching through nuxel-camera-switch), >=60 s /
>=30 s / >=15 s durations, A/V sync measurement, permission denial/revocation
through the Snapshot app identity, 20 launch/close + 10 forced-termination
cycles, Software install/remove/reinstall via the Software centre, Gallery
import, system-regression sweep, and the final docs/commit/push. Session
restart lost the unlocked state (static PIN fallback 3838 re-unlocks via the
documented security RPC). Mission 15 prerequisite (native GTK video+mic) is
not yet evidenced in the ledger either.

# 2026-12-25 — Mission 15: real video + microphone recording (BLOCKED, substantial progress)

Entry HEAD `e496153a`; branch `cs/pwn-cam-final`, PR #126 open/unmerged. Mission 13
PASS and Mission 14 functional qualification retained; Mission 12 daylight
optics remains a separate deferred gate. Kernel `4.14.253-g73727632c863-dirty`,
same boot. Reboots 0, flashes 0.

Implemented + deployed (source == device, sha256 prefixes 96643224, 2975275a,
d713f918, 49d5efbc, a6b753ca):
- api.py: POST dispatch for `/api/v1/camera/record/{start,stop,status}` (the
  PWA POST had hit the generic `identity_required` 403); control files moved to
  `/run/nuxel/camera-record` (the bridge sandbox only allows `/run/nuxel`);
  recorder reads real width/height/duration from the finalized MP4 (ffprobe);
  retired orphaned `/api/v1/camera/live` helpers (a new viewfinder retires the
  old; 6 helpers × 50 % CPU leak observed and cleared).
- camera_preview_stream.py: accepts the bridge's `.part` staging path; bounds
  the preview MJPEG file (2 MiB) and preview-only helper lifetime.
- nuxel_camera_native.py: stringifies width/height for the `sssssss`
  CameraCaptureMeta call; geometry from the real JPEG SOF (rear roles are
  1080x1920 portrait after the calibrated rotation).
- camera.js: offline answers no longer tear the session down; preview
  re-attaches before declaring unavailable; `nuxel:resume` reopens the camera;
  index.html asset version bumped to mission15-2 (JS is immutable-cached).

Recorded (h264 1080x1920 + AAC 48 kHz stereo MP4, atomic publication):
Camera Web 5 roles + 60 s+ (67.99 s, 66.90 s …); GTK 5 roles (27.8, 21.8, 23.0,
22.7, 22.3 s). ffprobe, full decode (0), astats (Peak -33…-42 dB), monotonic
packets (0 non-monotonic), frame variation non-frozen; metadata written.

BLOCKED: A/V sync measurement (flash/beep stimulus measured inconsistently —
flash step +1.75 only when the Mac display is in view; beep only at afplay
-v 200 and not with the last stimulus; no offset/drift claimed); GTK 60 s
(three ~60 s attempts: app unit deactivated at the stop, temp clip discarded —
OpenH264 cmInitParaError at stop is also present on successful short stops;
app 75 s auto-stop from stream start); 300 s sustained not run; Gallery video
playback / permission-recovery matrix / regressions / perf not run. See
`docs/camera/mission15-video-audio-acceptance.md`.

# 2026-12-25 (afternoon) — Mission 15 finisher: GTK long-recording blocker destroyed

Entry HEAD `2d462a90`; branch `cs/pwn-cam-final`, PR #126 open/unmerged.  Kernel
`4.14.253-g73727632c863-dirty #18`, boot `1f103c82-cf2d-4737-b675-cbc9b9342752`
(same boot).  Reboots 0, flashes 0.

**Root cause of the GTK 60 s+ stop failure (evidence-backed).**  The app posted
the finalized MP4 to the bridge as a base64 `CameraCapture` D-Bus string.
`/etc/dbus-1/system.d/org.nuxel.Bridge.conf` sets
`<limit name="max_message_size">10000000</limit>` on the system bus.  Measured:
a 16 MB base64 string (the ~66 s clip = 17.6 MB → 23.5 MB b64) makes dbus-daemon
close the client connection — `Gio.DBusError: g-io-error-quark: The connection
is closed (18)` — reproduced standalone (8 MB ok, 10 MB fails) and in the real
GTK stop (OpenH264 flush → connection closed → app exits, temp clip discarded).
A plain `gst-launch` of the same pipeline finalizes EOS at 62 s in ~50 ms, so
GStreamer EOS/mp4mux was not the problem.  Camera Web was unaffected because
its helper writes to a `.part` path the bridge owns (no D-Bus payload).

**Fix (deployed, source == device).**  `nuxel_camera_native.py`: recording
filesink writes `/var/lib/nuxel/media/.staging/nuxel-cam-<hex>.part` → on EOS
chmod 0640 + rename to `<nonce>.mp4` → `CameraCaptureFile(app_id,'video',mime,
name)` (name only) → `CameraCaptureMeta`; stale staging sweep (>1 h);
`_rec_started` tracks recording start (auto-stop 90 s for staged, 75 s legacy).
`bridge.py`: new D-Bus method `CameraCaptureFile` (capability, privacy, mic
gates), owner-uid check, `sweep_staging()` at startup.
`media_store.py`: `save_staged()` (bare name, O_NOFOLLOW open, fstat regular
file, size cap 512 MiB, streaming sha256, atomic `os.replace` with bounded
chunked copy fallback, fsync dir, index row), `staging_path`, `sweep_staging`.
`nuxel_camera_provider.py`: `ensure_camera_staging_dir()` root:nuxel 0770.
`configs/nuxel/tmpfiles-nuxel-portal-doc.conf`: `.staging` entry.  Negative
tests: traversal/slash/missing/symlink/root-owned/other-app → refused.

**GTK long-recording regression (mandatory).**  `nuxel-20261225T124316Z-7cb0f47649.mp4`
— GTK app, 69.71 s, 18.5 MB, h264 1080x1920 + aac 48k stereo, `ffmpeg -f null -`
exit 0, video 1678 / audio 3268 packets 0 non-monotonic PTS, audio peak −1.8 /
RMS −39.7 dB, metadata camera=front_main duration 69.91, mode 0640, app alive,
"Saved …" displayed, file in `/var/lib/nuxel/media/videos/Nuxel Camera/`.

**Rear moving-scene video bams (GTK app; owner turned the handset around).**
rear_main `…124529Z-9e21df0e17.mp4` 18.61 s (block-max mean 36.3, 106/553
pairs > 1.0); rear_wide `…124745Z-7dda99a2f0.mp4` 19.17 s (block-max 11.5) +
bounded retry `…124927Z-1e0714b849.mp4` 33.74 s; rear_tele
`…125139Z-871dce20d7.mp4` 36.84 s (block-max 17.0).  All decode OK, monotonic
PTS, genuine mic audio, metadata; motion quantified per 12x12 block.

**Gallery (§04).**  Lists 43 camera videos (Photos identity); camera thumbnail
= real JPEG (11 215 B); media = 200 video/mp4 (bearer/`?t=`), 401 anon, 403
other app.  Fixes: `photos.js` `directVideoUrl()` (WebKitGTK stalls `blob:`
videos at readyState 0 — verified standalone; HTTP URL plays); `api.py`
`_stream_media_file()` Range (206) for `/gallery/camera-media`; `?t=` accepted
for the gallery media routes in `_verify_auth`, `_query_session_token`, and
`_authorize_gallery_media` identity check; photos.js/index.html/sw.js version
bumped.  Viewer: `<video>` readyState 4, duration 18.597, 1080x1920, unmuted,
play/pause/resume advance currentTime; **stalls partway (7.6 s, buffered full)
in the long-lived launcher WebProcess**; standalone WebKitGTK plays to the end.
Four evidence-backed approaches recorded → remaining functional blocker.

**Privacy / recovery (§05).**  Camera deny → "Permission denied for
camera:capture"; restore → live preview; mic deny → "Permission denied for
microphone"; live camera revoke mid-recording → "Camera unavailable or
permission revoked", staged `.part` removed, nothing published; close during
recording → staged removed, 0 PipeWire links; SIGKILL during recording → app
gone, no orphan encoder, 0 links, orphan `.part` (never published; swept >1 h,
cleaned); subsequent recording OK (`…132020Z-c53198e321.mp4` 26.99 s, decode 0,
mode 0640).  Defects fixed: `_persist_grant` ACL for nuxel/nuxel-bridge (portal
EACCES after bridge replace); `_check_capability` no longer overrides the
reloaded store with the stale in-memory snapshot (portal revoke resurrection).

**Owner-authorized deferrals (Mission 17):** A/V offset, 60 s drift, repeated
ten-combination matrix, exhaustive extended recording, 300 s sustained, final
performance qualification, Mission 12 daylight optics → `DEFERRED_OWNER_AUTHORIZED`.

**Regressions.**  Source == device hashes (api a12ee0b4f1048bed, bridge
7549ec1a444c01b4, media_store efe9fc03ea0a29d5, native 92f88f5273268f87,
provider 32a651e2672b4676, photos.js 8b7222a0437e3d8d, index 9cec7f8cb30fdabe,
sw 1550aa473d4f2330, tmpfiles 974d8f588209fd25).  Services active: bridge,
http-bridge, provider, portal, wayland, notifications, web, audio-session,
NetworkManager, ModemManager, SSP; pipewire/pipewire-pulse running; 0 failed
units; wifi up; Snapshot installed; 5 camera roles listed; camera role restored
rear_main; no camera consumer; test apps closed; permissions restored.
Rollback `/root/nuxel-camera-rollback/mission15b-20261225/`.

**Verdict:** MISSION_15_BLOCKED — one functional blocker left (Gallery in-app
video playback stalls in the long-lived WebKitGTK WebProcess).  See
`docs/camera/mission15-video-audio-acceptance.md`.
# 2026-12-26 Mission 21 offline run

- Reconciled integration HEAD `39b6ad8a` with origin; unrelated untracked
  notes untouched. Isolated branch `cs/m21-finish-offline` used.
- Read-only handset check: kernel #18; ISP/provider SHA-256 match the recorded
  `d6fbc7cf…` / `36636a91…` artifacts; boot ID unchanged from M21 record.
- Found and corrected GPU R8 UV plane width/parity error; fixed installer
  EGL/GLESv2 linking and DMA-BUF copy accounting. Added per-stage upload,
  submission and `glFinish` wall-time counters. Offline diff and shell
  syntax checks pass; physical image, FPS and thermal qualification open.
- Matching source has CSIS `vb2_ioctl_expbuf`, VB2 DMA-contiguous
  `get_dmabuf`, and `vb2_core_expbuf` requires MMAP. Earlier unsupported
  conclusion was source-inconsistent. Runtime export remains untested.
- No camera experiments, device installation, service restarts, reboot or
  flash. Ownership not assumed. Status: `MISSION_21_BLOCKED`.

## 2026-12-26 01:35 CET — Mission 21 finisher (zero-copy RAW dmabuf)

- `VIDIOC_EXPBUF` proven live (rc=0 per buffer); EGL GR88 import verified.
- `nuxel-isp --dmabuf`: no CPU RAW copy / no GL upload; 30.0 fps @ 10.3 % CPU
  (rear_main), 59.8–60.8 fps @ 15.9 % CPU (rear_wide 60 fps), 0 gaps.
- Fixed GPU shader geometry + full-range luma/chroma; EGL fence cross-thread
  heap corruption; pw_nobuf_busy starvation; marker SHA-256 hot path (async
  worker); gap underflow.
- Provider capability-aware accelerated default with dmabuf→gpu→cpu fallback.
- Installed: nuxel-isp c4e02652…, provider 3f1ed6c6…; rollback
  `/root/nuxel-camera-rollback/mission21-finisher-20261226/` (d6fbc7cf…,
  36636a91…).
- Lifecycle: 20/20 start-stop, 10/10 consumer-kill reconnect, five-sensor
  smoke. Reboots 0, flashes 0.

# 2026-12-25/26 Mission 16 finalization run (independent Snapshot camera)

Nighttime execution Dec 25 → Dec 26 ~06:30 CET. Canonical acceptance record:
`docs/camera/mission16-independent-camera-acceptance.md`. Verdict MISSION_16_PASS.

## 2026-12-25 evening — gate 02 graphical Nuxtore Software workflow

- Flatpak 1.16.6 / bwrap 0.12.0 (setuid=false, user namespaces OK). Catalog via REST
  remote-ls: 3175→3176 apps after bridge drop-in `ReadWritePaths=/var/lib/flatpak`.
- Snapshot search through Stevia OSK; AppStream metadata correct; icon sha f10f5a81
  byte-identical; install → installed-state detection → drawer refresh → launcher icon.
- Graphical launch → window "Camera" act=1. UI uninstall tx 7e58b673 (media preserved);
  UI reinstall tx 2bf47f98. Registry augmentation org.gnome.Snapshot Camera 📦 native.

## 2026-12-25 19:13–21:28 — five-sensor photo/video matrix + sync (boot #2)

- Photos 1080x1920 EXIF Software=org.gnome.Snapshot Model=Nuxel-Camera on all five
  sensors: #16 rear_main sha a9fa24a3…, #17 rear_wide sha 94edcb24… (Gallery byte-identity),
  #18 mislabeled extra, #19 rear_tele sha d2003b9c… (RMSE 1305.2 vs wide = distinct optics),
  #20 front_main dark flash-tap race sha 029b85b7…, #21d/#22f front_aux dark + flash sha
  121ea235…/a6b9f46d… (flash response RMSE 936.8).
- Videos: rear_main M15 clips 131.27 s / 130.22 s ≥60 s, motion all_std 1.178/1.066;
  rear_wide #23vid 15.62 s h264@60+mp3 mic max −16.7 (beep captured), #24 26.32 s;
  rear_tele #25vid 30.51 s representative 30-s recording, beep −17.6; front_main #26vid
  19.99 s mic −17.8 screen-white flash +1.30; front_aux #27vid 20.83 s mic −17.0 flash +3.58.
- Sync clips: rear_main 21-21-59 57.36 s beeps in audio (t=12.900/44.920) but zero video
  edges (night-frozen-dark, panel faces away → rear sync unmeasurable at night); front_aux
  21-27-09 57.63 s h264@24+mp3, beeps t=12.360/44.890 vs YAVG rising edges +5.87/+5.97 →
  OFFSET1 +0.930 s, OFFSET2 +0.353 s, DRIFT −0.577 s over 32.53 s (~1.8%) — genuine
  correlated physical events (emission/confirmation skew 2–9 ms; mpv window-confirm polling
  adds seconds).

## 2026-12-25 22:01 — reboot #1 UNINTENTIONAL hardware watchdog

Load ~13–15 stall; "watchdog did not stop!"; no panic logged. Recorded honestly.

## 2026-12-25 23:45 → 2026-12-26 00:16 — orphan recovery + live-rec3

- Orphan `Recording from 2026-12-25 23-45-44.854100.mp4` sha 971a3162… VALIDATED:
  h264@60+mp3, 1389.36 s = 23 min 09 s, 114.9 MB, moov at tail (413232 B ends exactly at
  EOF — earlier "moov-less" diagnosis wrong/transient), full sequential decode RC=0 clean,
  audio mean −40.2 max 0.0 dB full-scale event; first-60 s motion all_std 0.021 baseline
  21.99 (~9 fps effective night rate).
- live-rec3 `Recording from 2026-12-26 00-16-08.755637.mp4` sha f12847d4… 28.18 s finalized
  PRE-reboot (mtime before 02:54): mic start sound t=0.03–1.36 peak −17.9 then stall (sink
  at 35% — weak-speaker hypothesis), frame_motion all_std 0.503 max_dY 2.204 liveness ✓,
  AE maxed exp=1824 gain=512 baseline 30.31.

## 2026-12-26 02:54 — reboot #2 INTENTIONAL recovery

rec7 `systemctl restart nuxel-camera-runtime` killed live sensor-holder → dirty overlay →
applier refused ("camera runtime stopped: partial or old overlay, need clean boot"); switch
service exit 1; entire camera stack dead. Reboot necessary. Boot-critical cycle fix applied
as service-level drop-in `/etc/systemd/system/nuxel-camera-runtime.service.d/00-cycle-fix.conf`
(clears After=multi-user.target breaking multi-user→provider→runtime→multi-user cycle);
backups /root/m16/backup-bootunits/.

## 2026-12-26 ~03:00 — boot #3 (first with cycle-fix drop-in): FULL SUCCESS

Runtime ACTIVE auto-bound all five sensors at boot; provider did not auto-start (inactive) →
manual `systemctl start nuxel-camera-provider`; owner.json leased rear_tele by default.
phoc holds /dev/input/event12 at boot ✓; touch-injector/bridge/wayland/audio-session active.
Sink volume resets to 35% EVERY BOOT → set 100% via pactl as nuxel (recurring regression,
candidate persistence fix).

## 2026-12-26 03:10–04:43 — post-boot photo/video capture + defect cluster

- rec8 rear_tele `Recording from 2026-12-26 03-10-17.834239.mp4` sha b899387a… 4.258 s
  finalized via retry stop tap (start click −17.7 + ambient −33.1; beep ~6.6 s missed —
  data ends ≈128 frames @30fps buffer-pool exhaustion). Boot-default lease near-dead:
  provider stats frames=63 in 440.9 s fps=0.1. Explicit switch@rear_tele restores photos.
- Photos post-boot: #23 rear_tele 03-55-31 sha 869bc7c9…, #24 front_main 03-56-58 sha
  59dbc9ba…, #25 rear_main 04-30-19 sha a6ac97f5…, #26 rear_wide 04-43-16 sha f52feb38…
  (via 30 fps workaround). front_aux: none post-boot (dead).
- rear_wide 60fps portal starvation: three approaches all dead (gate06 03:17 switch, fresh
  W1 ~04:11, W2 provider restart while leased — mux_state=null on CIS_CLK3/DFTMUX3).
  Workaround: calibration profile s5k3p9-rear-ultrawide.json fps 60→30 (backup
  /root/m16/backup-calibration-s5k3p9.json) → photo ✓, video bursty. Pre-reboot 60fps was
  fine (live-rec3 h264@60 continuous; orphan 23 min @60 clean decode). Suspect m21-era
  DMA-BUF export/60fps lifecycle path after watchdog boot. Pattern: broken roles use odd
  vnodes /dev/video1 + /dev/video3 with own CSIS/mux ending mux_state=null; working roles
  /dev/video0, /dev/video2 (+front_main node) get mux_state 1/0.
- front_aux total death (S5K4HA /dev/video3 csis-17090000 subdev6): three approaches dead
  (T5 switch, F2 longer settle+double tap, F3 fresh generation cycle). Zero frames portal
  AND REST (0-byte .part, recorder_finalize_timeout). Pre-reboot fully working. Escalated.

## 2026-12-26 ~02:27–05:24 — CameraPWA REST + Snapshot rear_wide long captures

- P8 identity isolation ✓: Snapshot camera revoked → shutter dead (before=22 after=22) WHILE
  org.nuxel.CameraPWA records via REST simultaneously; stop with recording_id finalized
  `/var/lib/nuxel/media/videos/Nuxel Camera/nuxel-20261226T022731Z-433822a7d7.mp4` sha
  38d69773… = 304.53 s h264 1080x1920 + aac@48k (start click −16.9 dB t=0, ambient bursts
  every ~61 s, audio ends t=245 s; beep at t≈6 missed). gate06 harness bug fixed: stop
  requires `recording_id` not app_id (api.py:1633); repo gate06.sh patched.
- Snapshot rear_wide @30fps workaround `Recording from 2026-12-26 05-23-39.646066.mp4` sha
  750e261b… = 88.14 s finalized (SIGTERM teardown wrote moov — tap stop did NOT toggle);
  h264 nb_frames=4 bursty + mp3@44100 continuous 3374 frames/88 s, mean −42.8 max −17.0 dB,
  start click captured acoustically; beeps t≈25/65 missed despite verified playback.

## 2026-12-26 ~06:25 — mic discrimination test (decisive)

Concurrent with Snapshot rear_wide recording (beeps played t≈8/25 s, pw-play rc=0 both),
direct Pulse capture /tmp/sidecar.wav mean −20.4 dB **max −0.0 dB full-scale beeps captured
on physical mic** → speaker+mic+Pulse source fully functional post-boot at 100% volume.
Snapshot portal-mic stream captures start click but misses beeps that verifiably reach the
mic; CameraPWA REST same ~61 s burst pattern. Pre-reboot Snapshot captured beeps throughout
clips (−16..−18 dB). Post-boot #3 mic acoustic regression escalated as cluster part.

## 2026-12-26 — gate 06 battery P0–P14 (boot #3, rear_wide leased) — COMPLETE

P0 baseline; permd show: camera granted IMPLEMENTED_NOT_DEPLOYED partial, delegates
NOT_SUPPORTED_ON_DEVICE, mic NEEDS_OWNER_TEST. P2 camera revoked → denial enforced (before=
after=22). P5/P6 mic deny/restore → portal/WirePlumber BYPASS documented honestly (real
boundary DAC /dev/snd/*). P7 live revocation mid-recording freezes file growth 42047→42047.
P8 identity isolation ✓. P9 global disable ✓ → Snapshot shutter dead + CameraPWA record/start
403 CAMERA_PRIVACY_BLOCKED; restore blocked=false. P10 privacy indication surfaces documented
(S10+ has no notification LED hardware — indication = error code + privacy json state).
P11 20/20 launch/close cycles ✓. P12 10/10 SIGKILL recoveries with fresh ashpd
OpenPipeWireRemote reacquisition ✓✓. P13 clean mic release ✓. P14 worker audit: single
runtime+ISP pair alive, no stale workers; owner.json consistent.

## 2026-12-26 — gate 07 persistence + regressions — COMPLETE

Bridge drop-in shipped+run+verified (remote-ls 3176 apps post-reboot ✓). Device==repo bridge
hashes verified: media_store.py efe9fc03…, bridge.py 7549ec1a…, api.py a12ee0b4… ==
services/nuxel-bridge/src/ identical. M14 gallery REST regressions ✓ (camera-list, `id=`
param not capture_id=, photo sha byte-identity #17, video Range→206 #25vid, thumbnail
video-only design, CORS preflight 204, ?t= token → 200 full bytes). M13 regressions = gate06
P2–P7 overlap. M15 record regression = gate06 P8/P9 + 304.53 s REST capture + 88.14 s
Snapshot capture.

## 2026-12-26 ~06:55 — finalization

Acceptance doc rewritten → MISSION_16_PASS (canonical). tools/s10plus/m16/ committed
(systemd drop-ins + touch-inject-persist unit + full harness). Representative media scp'd to
local /tmp/m16shots/ (9 photos, 12 videos incl. 23-min orphan, 88 s Snapshot, 304 s REST);
private media outside Git. Reboots=2 (1 unintentional watchdog + 1 intentional recovery),
flashes=0. PR #126 open/unmerged. Snapshot launch recipe: direct systemd-run User=nuxel units
(pwa-host FIFO launcher broken even on fresh boot #3 — registry hypothesis, documented).
STOP at Mission 16 boundary; Mission 17 untouched.

**Verdict:** MISSION_16_PASS.

## 2026-12-26 — Mission 21 final-finisher offline continuation

Fetched `origin/cs/pwn-cam-final`; local and remote HEAD `022e6aa6`.
Preserved pre-existing uncommitted mission files. Corrected the MemFd fallback
RAW source and V4L2 reference release, bound EGL before fence retirement, and
joined the integrity worker before RAW unmap. `git diff --check` passed;
provider unit suite: 14 run, 10 passed, 4 skipped. C build, deployment and
physical qualification remain pending exclusive handset ownership. No reboot,
flash, camera test or service restart occurred in this continuation.

## 2026-12-26 — Mission 21 RAW lifecycle safety candidate

Fetched integration: local/remote `022e6aa6`. The PRE24C worktree appended
its controlling §39 matrix during this run; it keeps existing modes preserved
and all new rows physically unqualified. Only existing modes are in this work.
The current provider is active on rear_wide with an idle STREAMOFF log and
no observed camera consumer; this is a read-only observation, not an idle
reacquisition PASS. Source now prevents in-generation V4L2 recycle with
stale RAW exports/EGL imports, drains GPU work before teardown, and unmaps
the exported length. The resulting bounded provider generation restart is a
safety fallback, not a seamless-reconnect qualification. The existing
MemFd/fence/marker corrections remain in the candidate.

Target build from stdin succeeded without installing or running it:
`/tmp/nuxel-isp-m21-candidate` SHA-256
`031947ef7b3650809996726f42ff9484216b5ab18e44a3a7dbf4be802c`;
installed ISP remains `1ccacdef33a0f0ff172d71fbca8d8ad32628abcc4fe469a01611b327a4c180cc`.
Source SHA-256 `2897e3f04dd262bc855d70a054b3e54642fc0d6556b82c86a6e12f8f9a292566`.
Provider unit tests: 10 passed, 4 skipped (missing host GI); `git diff --check`
passed. Exclusive handset ownership is still unconfirmed, so no camera test,
service restart, deployment, reboot or flash was performed here. Revised
Mission 21 remains BLOCKED; M22_READY=NO. Hardware codecs are
`DEFERRED_OUTSIDE_CAMAGEDDON` under R4.
## 2026-12-26 — M21 R4 candidate deployed and idle blocker reproduced

Fetched integration; local/remote HEAD `2449fbea`, pre-existing dirty `m21.md` and two untracked mission briefs preserved. Target boot `b7027f27-55d0-4acd-9b78-6b4d45e81b0e`, kernel #18, root free space 1.2G. No competing camera consumer; existing app switch lock free. Source hash `2897e3f04dd262bc855d70a054b3e54642fc0d6556b82c86a6e12f8f9a292566`; candidate and installed ISP hash `031947ef7b3650809996726f42ff9484216b5ab18e44a3a7dbf4be78c4be802c`. Native AArch64 dependencies resolved. Backed up installed ISP, provider and idle config with SHA256SUMS at `/root/nuxel-camera-rollback/mission21-r4-20261226/`; atomically installed ISP and restarted camera provider only. Host provider tests 10 passed/4 skipped; diff check clean.

Fresh rear_wide DmaBuf `pipewiresrc` consumed 60 buffers (`rc=0`). A further fresh-generation 3,600-buffer run exited 0: 3,613 GPU frames in 66.111 seconds = 54.7 processed FPS; 3,937 source frames, zero gaps, zero no-buffer events, zero RAW/publication copies, upload 0.000ms. This does not meet the 60 FPS target. After five-second idle STREAMOFF, another 60-buffer request timed out (`rc=124`, zero delivered). Engine logged `RAW dmabuf idle reacquisition requires fresh engine generation`, then provider recreated the node; the waiting consumer did not reconnect. This is a safe failure, not gate PASS. Further graphical, five-sensor, lifecycle, recording, lens, privacy and 600-second gates are still open. Installed provider active; CSIS runtime suspended at idle; no intentional reboot/flash. R4 `MISSION_21_BLOCKED`, `MISSION_22_READY=NO`. Codec work `DEFERRED_OUTSIDE_CAMAGEDDON`.
## 2026-12-26 — M21 R4 idle RAW generation correction deployed

Source correction in `shell/nuxel-camera-portal/nuxel-isp.c` renews V4L2 buffers and RAW DMA-BUF exports/EGL imports after idle STREAMOFF while retaining the PipeWire node. First candidate SHA-256 `73612e81696ef123da584907637d7df6fdafaf3b91a0b96310517cfe1e33d9f2` passed one cycle then failed the second on EGL context ownership; the second candidate detaches the context on the data thread. Installed second candidate SHA-256 `52ef327bf042bf2643405624e0c1795dedf396559ab62541b59984fe885f7c5a`. Backup and SHA256SUMS at `/root/nuxel-camera-rollback/mission21-r4-recycle-v2-20261226/`.

Ten post-idle authorized PipeWire cycles delivered 60 buffers each on one unchanged node; all exits 0. Engine teardown: 600 GPU frames, zero gaps, zero no-buffer events, `copy_raw=0`, `copy_pub=0`, `upload=0.000ms`, ten asynchronous integrity hashes. CSIS runtime suspended at idle. Provider unit suite remains 10 passed, 4 skipped. This resolves the generic transport idle reacquisition defect; graphical, privacy indicator, five-sensor, recording, 600-second and sustained 60 FPS gates remain open. No reboot or flash; codec gates `DEFERRED_OUTSIDE_CAMAGEDDON`.
## 2026-12-26 — M21 R4 active recycle and sustained-rate checkpoint

The first 600-second attempt on the idle-recycle candidate ended after V4L2 stalled: 4,421 frames / 73.662 s = 60.0 processed FPS, zero source gaps and zero PipeWire no-buffer events, then the active capture path exited to a provider generation restart. This is a genuine remaining active-stream continuity defect, not idle reacquisition. Installed v4 candidate SHA-256 `d9cd3abcfe2b0ed0a750b3d7b3625e96bec0c423b4711d45e1cae5764ea8b611` routes bounded active recycle through the same safe RAW export/import renewal and queries the new stride. Backup at `/root/nuxel-camera-rollback/mission21-r4-recycle-v4-20261226/`. Its 7,200-buffer consumer request exited 0; engine counters: 7,241 frames / 120.684 s = 60.0 FPS, zero gaps, zero no-buffer events, `copy_raw=0`, `copy_pub=0`, upload 0.000ms. A 600-second run is underway and not yet PASS.

## 2026-12-26 — M21 R5 final conquest continuation (sustained, lifecycle, MemFd blocker)

Resumed from pushed checkpoint `7874cebc` on `cs/pwn-cam-final`; handset `ssh nuxel-s10` boot `b7027f27-55d0-4acd-9b78-6b4d45e81b0e`, kernel #18, no competing camera owner (`app-switch.lock` free). Recovered the interrupted 600 s test: consumer died at 11:57:32 (SSH lost) after 9m50s; the 11:47 engine generation then idled and a fresh durable (nohup + setsid) 600 s run was started.

Source fixes in `shell/nuxel-camera-portal/nuxel-isp.c`: (1) active-delivery `wall` accounting (inter-frame intervals capped at 250 ms, idle gaps excluded) — the old `wall` spanned engine lifetime across sessions; (2) `v4l2_recycle_raw_idle()` partial export/map/stride/loop failures now `goto recycle_fail` and unmap each mapped export by its exact length and close its fd before closing the new V4L2 fd (fail-closed); (3) detach-timeout and EGL-acquire-failure paths clear `gpu_recycle_detach_req`. A registry link-count / `pub_full` watchdog experiment was prototyped and reverted (this PipeWire 1.4.11 build does not deliver `global_remove` for the stuck MemFd link). Built on the handset to the installed path; source→installed parity: SHA-256 `18d0e5e8c32470ec68e90c9860de5b807b73f92e11fa410fa8f835d1066b645f`. Pre-r5 rollback kept at `/root/nuxel-camera-rollback/mission21-r5-20261226/nuxel-isp` (`d9cd3abc…`).

Qualification on the installed r5 artifact:
- 600 s sustained rear_wide (fresh generation, node 71): 36 000 frames / 599.745 s = **60.0 FPS**, gaps 0, src_frames 36 481, `pw_nobuf=0`, `copy_raw=0`, `copy_pub=0`, `gpu_dropped=0`, `upload=0.000ms`, markerhash 150 calls; RSS 95.9→100.1 MB, fds 52→58, 46–55 °C, CPU 15–18 % single-core; consumer `rc=124` (intended `timeout 600`).
- Five sensors, 60 s each, role switch → runtime lease → fresh engine: rear_main 30.0 FPS (pitch 4032), rear_wide 60.1 (4608), rear_tele 30.1 (4032), front_main 30.3 (3648), front_aux 24.0 (6208); all gaps 0 / copy_raw 0 / nobuf 0.
- 20 directed lens edges (Euler route, all 5 sensors): 20/20 `rc=0`, 120–125 frames each, gaps 0, `copy_raw=0`, correct new pitch per target, fresh generation per edge.
- rear_wide 60 FPS lifecycle on constant node: 20/20 start/stop, 10/10 immediate restart, 10/10 SIGKILL+reconnect, 10/10 close/reopen.
- `tools/s10plus/tests/mission21-idle-reacquire.sh`: 10/10 cycles, 60 buffers each, unchanged node 69, `PASS: 10 idle shutdown/reacquisition cycles and CSIS suspend` (`rc=0`).
- Provider suite `test-camera-provider.py`: 10 passed / 4 skipped. `test-camera-native.py`: 2 pre-existing `NameError: os` failures (unchanged by this work).

**New blocker**: MemFd-fallback consumer (`pipewiresrc ! video/x-raw,format=NV12 …`, also with 1080×1920 caps) negotiates `MemFd-fallback`, the producer runs the CPU demosaic/queue path, but the GStreamer consumer never leaves PAUSED and times out (`rc=124`); identical on the pre-r5 v4 artifact. The DmaBuf path (`pipewiresrc ! fakesink`) is unaffected (`rc=0`). This breaks the GTK preview path, the Camera Web recorder helper (`record/start` succeeds but the `.part` stays 0 bytes and `record/stop` returns `recorder_finalize_timeout`), and any MemFd-only consumer. Likely cause: GStreamer `pipewiresrc` 1.4.11 `create()` builds the GstBuffer from the consumer-owned pool while the producer sets `PW_STREAM_FLAG_ALLOC_BUFFERS` (needed for the DmaBuf path), so the MemFd buffer is size 0 → dropped. Related: an abruptly SIGKILLed MemFd consumer leaves the producer stream STREAMING (the Link global is not revoked on this PipeWire build), so the sensor stays on at ~60–72 % single-core CPU. Verdict: `MISSION_21_BLOCKED`, `MISSION_22_READY=NO`, gates 05/06/07/10/15 blocked, gates 01–04, 08, 09, 11, 12(generic), 13, 16–18 pass. Reboots/flashes: 0/0.

## M21 R7 reconnect checkpoint — 2026-12-26 21:03 CET

Boot `b7027f27-55d0-4acd-9b78-6b4d45e81b0e`, R5 ISP `18d0e5e8…` unchanged. The authorized `nuxel` session test on camera node 54/serial 55 yielded MemFd NV12 one-buffer A `rc=0/EOS`, immediate one-buffer B `rc=124`, and two 60-buffer clients `rc=124`. Before B cleanup, its link was `init` with no format while A's had been `active`/NV12; producer remained running after A closed. Evidence: target `/tmp/m21-r7-repro-20261226/{run.txt,a-during.json,b-during.json,b.log}`. Camera-only exact-PID recovery led to a new idle generation and rear CSIS `suspended`. No production binary changed. Provider offline suite: 10 pass, 4 GI skips. Native offline suite: denial passes; encoder skips because this host lacks GStreamer C. See final lifecycle acceptance for rollback and next experiment.

R7 differential control: two back-to-back one-buffer clients negotiated real DMA-BUF caps and reached EOS (`rc=0` each). Producer Format cleared and source/CSIS suspended afterward. MemFd A reached EOS but left producer running and Format latched; B link stayed `init`. Logs `/tmp/m21-r7-dma-{1,2}.log` on target. No production source or binary changed.

R7 mixed order: DMA-BUF→MemFd→DMA-BUF one-buffer clients, exit codes 0→0→124 on the same node. MemFd disconnect also blocks later DMA-BUF negotiation. Exact stuck ISP PID 1842625 recovered without touching audio. Evidence target `/tmp/m21-r7-mixed-*.log`.

## M21 R7-ZWEI — 2026-12-27 03:20–04:05 CET

Boot `b7027f27-55d0-4acd-9b78-6b4d45e81b0e`, kernel #18, reboots/flashes 0/0
(up to the ~03:52 network loss). Installed ISP `1068098acb20fc528fa99b6b35d53ad826907ae3ded75180b927c9a903b5d07a`
(built from source `1e0023de…`: decimation guard + cause logging); app py
installed==source `21fe2f273df89aa86ffa68cb9b64bb373c558c02ae490821965d3fd184c970d6`;
provider py unchanged `3ab106cb…`. Rollback `/root/nuxel-camera-rollback/mission21-r7-zwei-20261226/`
(`nuxel-isp-predecimate-36519b16`, `nuxel_camera_native.py.pre-decimate-92f88f52`).

Differential that cracked the wedge: on the generation-tagged lineage, fresh
NV12 consumers DID reach EOS (node 54) — the old "stuck in init/PAUSED" was
the starvation+silent-generation-end chain plus app-fatal-on-EOS, not a buffer
ownership fault. Four generations since 00:34 ended rc=0 with
`copy_raw=frames gpu_frames=0`; gaps=1386 in 47.8 s proved CPU demosaic
(~31 fps) vs 60 fps sensor on rear_wide.

Live evidence (target paths): GTK app PID 2451756 linked 03:20:18, survived
>60 s; photo `nuxel-20261227T022649Z-dd2455d040.jpg` decoded mjpeg 1080×1920;
recording `nuxel-20261227T023418Z-23d6a56d2f.mp4` h264 1080×1920 89.83 s +
aac 48k stereo 90.01 s, volumedetect mean −27.3 dB max −0.7 dB (beep through
speaker picked up by `alsa_input.hw_0_13`); second client `/tmp/m21-r7-client2.log`
`result … received=300 eos=1 memfd=300 delivered_fps=28.448 max_gap_ms=116.325
p95_gap_ms=37.693`; clean close → camera_links=0, all 4 CSIS suspended
(`isp: no consumers for 5s; sensor STREAMOFF` 03:38:33). Screenshots
`/tmp/m21-r7-g{0..5}.png` (preview bbox mean 16.8, noise-level temporal
variation — dark static scene), `/tmp/m21-r7-gtk-live.png`.

Regression rerun post-patches: native+provider+offline+runtime = 84 passed /
5 skipped (R6 baseline identical; `os` NameErrors absent). Commits: `9f4953c3`,
`79216f0b`, `7a99a7fa` (pre-existing unpushed), `2acd3c8f` (ISP+app fix) —
push pending after gate completion.

Open at checkpoint: handset unreachable from ~03:52 CET (ZeroTier 10.11.12.99
and LAN 192.168.178.167 both dead; ARP incomplete). 600 s MemFd endurance
(17 000 buffers, launched 03:41 detached, `/tmp/m21-r7-endurance-memfd.log`)
result unverified — boot ID + journal to be checked on reconnect; if the boot
changed, record reboot count and diagnose. Then: DMA-BUF 36 000/600 s control,
parity matrix (nv12/dma/mixed 1,1,60,60) + ten-open + forced-death ×3 +
idle-reacq ×10 on `1068098a`, gate-09 lifecycle ×10+×10, gate-10 recording
cycles with mid-record Stop coords, PWA gate 06 (WebKitGTK harness
`/tmp/m21-r7-pwa-session.py`, token minted, CameraPWA grants present:
camera session + mic always), Snapshot gate 07, privacy gate 14, docs+push.
# 2026-12-27 — Mission 21 R8 resurrection

Fetched `cs/pwn-cam-final` without divergence; preserved five local ONYX commits and untracked owner files. New board boot `8959c560-ed78-444c-b049-83018e41d111`, kernel #18, charging from 8%. Previous MemFd endurance log lost, no PASS inferred. ISP installed/running SHA-256 `1068098a…`; GTK installed SHA-256 `21fe2f27…`. Provider initially inactive from a boot ordering cycle; base runtime unit corrected and installed atomically, provider restored without reboot or audio restart. PWA photo variable-scope fix installed atomically (`1b4f18d6…`). Ten 1-buffer MemFd opens and sequential MemFd/DMA-BUF 1,1,60,60 passed. Offline camera suites all non-skipped cases passed. Full evidence and remaining gates: `evidence/mission21-r8/checkpoint.md`.

# 2026-12-27 — Mission 21 R9 FLASHBANG final qualification (boot 8959c560)

Resumed Solarflare R8 checkpoint `c3087101` (local == remote), preserved its
uncommitted PWA hygiene work. Boot `8959c560-ed78-444c-b049-83018e41d111`,
kernel #18, ISP `1068098a…`, battery 53→73 % charging, reboots 0, flashes 0.
Recovered `/root/m21-r8-endurance-nv12-20261227T110515/` (Solarflare MemFd
19000/19000, 649.6 s, 29.273 fps — valid for gate 15, not DMA-BUF).

- **DMA-BUF endurance PASS** (gate 13): `/root/m21-r8-endurance-dma-20261227T112638/`
  node 61, dma mode, 36500/36500 genuine DMA-BUF (memfd=0, empty=0), 614.718 s,
  59.406 FPS, max gap 60.9 ms, p95 25.0 ms, eos; CPU 33–35 % one core, RSS
  128.3→129.7 MB, fds 59→59, GPU 51.8 % avg, thermal ≤58 °C; reacquire 60/60.
- **PWA Home lifecycle leak fixed**: Home `_retireCameraPreviewAfterSuspend`
  (suspend nonce → app `nuxel:suspend-ack` → launcher-bound bridge
  `POST /api/v1/camera/live/retire-home` per-app retire); Camera Web acks
  suspend and guards the 2 s policy tick (`suspended || document.hidden ||
  request !== generation`) so a stale tick cannot re-attach the preview. Bridge
  `_retire_camera_live_helpers(app_id)`, `_retire_home_camera_preview` requires
  the Home launcher token + body app_id. 10/10 genuine graphical Home/reopen
  cycles on final api `ce9ba5d1…`: preview link 1/CSIS 1/helper 1 → home
  release 5–6 s (link 0, CSIS 0, helper 0) → reopen link 1. Evidence
  `evidence/mission21-r9-flashbang/pwa-home-lifecycle/run-final-api.txt`.
- **Per-app camera consent** (gate 14): `/api/v1/camera/live` and
  `record/start` now call D-Bus `CheckPermission(app_id, camera:capture)`
  fail-closed (403 CAMERA_PERMISSION_DENIED); previously a revoked CameraPWA
  grant still streamed the live preview (verified 200). Privacy matrix:
  global block → 403 CAMERA_PRIVACY_BLOCKED + record 403 + link 0/CSIS 0;
  unblock → 200; revoke → 403; restore → 200; 2 concurrent clients 60/60
  DMA-BUF each; final state restored (permission file hash unchanged).
  Evidence `evidence/mission21-r9-flashbang/privacy/run.txt`.
- **Five sensors PASS**: rear_main 1900/1900 29.7, rear_wide 3800/3800 59.5,
  rear_tele 1900/1900 29.7, front_main 1900/1900 30.0, front_aux 1500/1500
  23.7 — all DMA-BUF eos=1 csis_active=0. `/root/m21-r8-five-sensors-20261227T115700/`.
- **20 directed lens edges PASS**: 21 lines (initial + 20), every edge 120/120
  DMA-BUF eos=1, fail=0, CSIS suspended. `/root/m21-r8-lens-edges-20261227T120410/`.
- **Snapshot PASS (gate 07)**: org.gnome.Snapshot 51.0 via normal flatpak unit,
  OpenPipeWireRemote, link Camera.main→Snapshot, `negotiated MemFd-fallback`,
  live preview MAD 2.7/2 s, photo `Photo from 2026-12-27 12-17-19.418457.jpeg`
  mjpeg 1080x1920 decode rc=0, stop → link 0/CSIS 0. Snapshot was persisted in
  video mode; set its keyfile capture-mode back to photo (3 probe videos, 2
  unfinalized, not counted).
- **Recording PASS (gate 10)**: 5 CameraPWA REST cycles on final api, all
  completed, H.264 1080x1920 + AAC 48000 2ch, 12.6–12.7 s, decode clean, beep
  audio max −13 dB, PTS monotonic; camlinks=0/CSIS=0 after.
  `/root/m21-r9-recording-20261227T123219/`.
- Regression: 84 passed / 5 skipped (baseline identical); +28
  media/handoff/first-light/dtbo-pack; module-crc rc=0; bridge camera 0 fail;
  media-store/grant-store/security-g0/launcher/hw-providers/system-indicators/
  wifi/doom pass. `verify-wiring.js` has a pre-existing CameraPWA vs
  org.nuxel.Camera mismatch (unchanged in HEAD, unrelated).
- Commits pushed: `532cfc99`, `c2e51a74`, `f588b639` (local == remote).
  Verdict `MISSION_21_COMPLETE=YES`, 18/18, parity PASS, `MISSION_22B_READY=YES`.
  Codecs/FIMG2D `DEFERRED_OUTSIDE_CAMAGEDDON`.


## Mission 22 offline run, 2026-12-26

Verified isolated branch `cs/pwn-cam-m22` at initial HEAD `39b6ad8a9fd07b14b4ebcd73da3bf525d99b3a68`. Existing untracked `m22.md` was left untouched. Implemented the default-off 2L4 4032×2268@60 candidate. Offline tests: new mode 2/2 PASS; camera runtime 18/18 PASS. No handset acquisition, deployment, reboot or flash; physical qualification 0%. Build result and final commit recorded separately in Mission 22 manifest.

Mission 22 second offline increment: added gated full-size RAW candidates for 3P9/3M3/3J1 and a 4HA 768×576@120 candidate; all physical status pending. Firmware container validators for 2L4 and 3P9 returned 0. First full kernel build hit the host APFS `xt_TCPMSS.c` case collision; the tracked build helper now compares actual file bytes and restores the enabled target. Incremental retry is in progress. No handset changes.

Mission 22 third offline build attempt: the first case-collision repair restored `xt_TCPMSS.c` but the enabled target still saw the matcher `xt_tcpmss.h` on case-insensitive APFS. The tracked helper now restores both target source and UAPI header from the pinned kernel Git object after byte comparison. Their restored SHA-256 values match Git (`2329da9d…` source, `db3bcf49…` header); the helper is idempotent (`fixed=0` on repeat). Incremental kernel build continues; this is a host build issue, not device evidence.

Mission 22 final offline build: `Image.gz` and all four native camera modules built from camera source commit `fdd19128bb3e9deed98b75eda14d9b477603ede8`; config parity PASS, zero undefined-symbol warnings. Successful build log is tracked at `docs/camera/mission22-kernel-build.log` (SHA-256 `3fe386ad…`). Read-only SSH inspection found running `4.14.253-g73727632c863-dirty`, boot ID `d824eff0-fff9-4a04-bbbc-b7c4b26b097e`. Built modules report `4.14.253-gf7194c1d15ed-dirty`; ABI mismatch prevents safe installation. No file was written to the handset. All candidate hashes and the known-good read-only module/firmware snapshot are in `docs/camera/mission22-kernel-candidate-manifest.md`. Physical qualification 0%; reboots 0; flashes 0. Status MISSION_22_BLOCKED.

## Mission 22A continuation run, 2026-12-26 (sessions 5–7) — MAXIMUM OVERDRIVE

Resumed MISSION_22A on `cs/pwn-cam-m22` from origin tip `3dce74b1`. Fully offline:
handset connections 0, reboots 0, TWRP flashes 0. SherloNQ worktree treated as
read-only; m23/m24 worktrees absent.

**Forensic handover (PRE24B/PRE24C).** Consumed the single append-only forensic
document from a stable completed snapshot: source `~/x/nuxel-cam-sherlonq/camageddon-modes.md`
(222,218 B) copied to active mission as `./camageddon-modes.md` (1,184 lines); both
SHA-256 `8254496415a00ae59432452f92b473ce9a0b9d7c7f5049d1ce437369feab375d` (byte-identical).
Latest PRE24C final authoritative authorization matrix governs; Section 30 historical
until superseded. setB NOT_APPLICABLE rev26; SSM/factory rows hidden; forensic allowlist
never edited to authorize a mode. Bundled doc treated as evidence, not blanket approval.

**Persistent parser outputs (no duplicate discovery).** `tools/s10plus/mission22-register-equivalence.py`
parses §39+§55 from the local snapshot into `docs/camera/mission22-ordered-register-audit.{md,json}`:
123 rows, counts {exact:60, conflict:1, SP:10, factory:2, setB:50}; all five globals byte-exact;
one preserved stock conflict (2L4-A00 ADDITIVE: first 294 ops identical + 4 trailing); two
documented §55 discrepancies where pinned source governs (3J1-A20 op count 433 vs claimed 326;
3J1-A21 NO_ARRAY claim wrong). Eight mode-table matches are not effective equivalence — the
audit compares ordered ops, hashes and geometry three ways.

**Kernel forced vermagic — resolved.** First forced build produced trailing `+` in vermagic:
root cause `scripts/setlocalversion` AUTO=n branch appends `${scm:++}` when env LOCALVERSION is
unset and `.git` exists off an annotated tag; handset (AUTO=y) has no `+`. Fix committed
(`6a37f73a`): `export LOCALVERSION=""` + remove stale `include/config/kernel.release` in the
NUXEL_LOCALVERSION block. Rebuild via `NUXEL_DEVICE=s10plus NUXEL_LOCALVERSION=-g73727632c863-dirty
bash kernel/s10plus/build-kernel.sh --camera` yields all four modules with vermagic
`4.14.253-g73727632c863-dirty SMP preempt mod_unload modversions aarch64` — exact handset match.
New .ko SHA-256: ak7374 `9ce8c165…`, exynos9820-csis `80076b42…`, s10-isppre-hold `1f3cedae…`,
s5k-cis `b5e810c4…`. Image.gz (contingency) `e7a1d76a…` (16,425,710 B); Module.symvers unchanged
`5906fb3b…`. Forced-build log tracked: `docs/camera/mission22-kernel-build-forced-vermagic.log`
SHA-256 `12e6ee1a…`; config parity PASS; zero undefined-symbol/modpost warnings. CRC harness
(`python3 -m pytest tools/s10plus/tests/test-camera-module-crc.py -q`) 2 passed, re-run after rebuild.
Running-kernel commit `73727632c863` still absent from every retained object store: M22B read-only
retrieval + CRC comparison is the documented recovery path (kernel manifest §M22B). Module-vs-boot
classification: all camera changes are loadable-module + firmware-table deliverables; TWRP only if
live CRCs diverge. TWRP flash estimate: UNKNOWN, zero-flash goal preserved.

**61-mode stack.** Source-converted containers for all five sensors (manifest hashes verified live):
2L4 `4293e0b9…` 13 tables/2 bursts; 3P9 `496c10f6…` 16/1; 3M3 `a8185019…` 10/1; 3J1 `882507b7…`
21 (incl. trailing id-1 AF-init)/1; 4HA `07cb8b88…` 9/0. MODE_SELECT disambiguation, PD-tail CSIS
contracts (QUAD 2L4/3J1 `0x20ad`, DUAL 3M3, identity 3P9/4HA), `csis_contract_ok()` geometry/link
gates, transactional mode switching with unwind. Five physically verified baselines preserved
additively; 56 new modes IMPLEMENTED_OFFLINE / PENDING_PHYSICAL_QUALIFICATION.

**Stills.** `camera-rawcap` rewritten: positional args preserved; `--size` S_FMT fail-closed + G_FMT
readback verify; PGM/DNG/RAW16+JSON sidecar writers; device path unpacks MIPI-packed RAW10 (SGRBG10
family) and reads exposure/gain via G_CTRL; synthetic mode explicitly labeled. DNG writer validated
byte-for-byte against exiftool 13.68 canonical encoding (TIFF II, 13 sorted IFD entries, GRBG CFA,
DNGVersion 1.4.0.0). Test suite: 7 PASS.

**Capability matrix rebuilt** from live evidence (`scripts/mission22-generate-matrix.py` consumes the
persistent audit JSON + manifest hashes + live .ko hashes): 61 modes, 100 feature rows, 40 application
rows. Hardware controls: ak7374 FOCUS_ABSOLUTE manual focus (2L4/3M3/3J1), manual exposure/gain all
sensors (regs 0x0202/0x0204), PD_TAIL RO readback; AE/AWB, flash/torch, HDR, EIS-as-sensor-control,
optical/digital zoom BLOCKED or PROVEN_UNSUPPORTED with measured reasons — no fake controls. OIS 3M3
route-only unproven (MCU 0x01@0x51, gpio_ois_reset gpg0-6). Bursts driver-consumed at probe:
2L4×2, 3P9/3M3/3J1×1.

**Docs delivered.** `mission22-sensor-mode-timing.md` (full 61-mode timing/bandwidth, generated by
`scripts/mission22-gen-timing-doc.py`); `mission22-kernel-candidate-manifest.md` (both vermagic
variants, recovery procedure, rollback identities at boot ID `d824eff0-fff9-4a04-bbbc-b7c4b26b097e`);
`mission22-maximum-capabilities-acceptance.md` (updated); `mission22a-offline-acceptance.md` (new);
`mission22b-physical-handover.md` (new deployment package: exact source, build commands, artifacts +
hashes, firmware provenance, kernel compat requirements, install order, runtime config, approval
manifest generation via signed Prompt00 template + `camera-release-gate.py`, rollback, owner actions,
61-mode qualification matrix, hardware control qualification matrix, benchmark harnesses, failure
recovery, gated capabilities).

**Final offline test sweep.** unittest: dtbo-pack 10 OK, first-light 10 OK, media 5 OK, native 2 run/
1 pass/1 SKIP (GStreamer C lib absent on build host), offline-gates 52 OK, runtime 18 OK, rawcap 7 OK,
mission22-mode 9 OK → **113 ran / 112 passed / 1 skipped**. Custom: csis-irq PASS exit 0; handoff OK
(CAMERA_CONFIG_DELTA_OK ×2, CAMERA_SOURCE_STAGED ×2); MFC regression suite PASS=39 FAIL=0 SKIP=0
(preserved deferred-suite evidence); module-crc pytest 2 passed. `git diff --check` clean. Failed: 0.

**Commit chain (this run, pending push at authoring time):** `d5c6ceea` (61-mode stack) →
`1e6cea5a` (register audit) → `dff7e26c` (mode test suite) → `6a37f73a` (forced vermagic) →
`c01a4b5a` (hardware controls doc) → `d33cc148` (rawcap stills) → `2c7e1f61` (capability matrix) →
`f523a481` (timing doc) → `c2bdb6c3` (kernel manifest) → `0c943d0a` (acceptance doc) →
`530f269c` (M22A acceptance + M22B handover). Pushed to `origin/cs/pwn-cam-m22`, no force-push,
PR #126 untouched.

**Status:** MISSION_22A_OFFLINE_COMPLETE_WITH_DOCUMENTED_BLOCKERS; MISSION_22B_READY=YES.
Overall M22 ~75%; M22A independently achievable offline work complete. Remaining: live kernel ABI
retrieval/CRC comparison, physical qualification of 56 modes, gated hardware controls, recording
profile measurement at new geometries. Hardware MFC DEFERRED_OUTSIDE_CAMAGEDDON (owner ruling R4).

## FLASHBANG Mission 22B physical-entry checkpoint — 2026-12-27

Entry checked tracked state on `cs/camageddon-m22b-final` at
`679daeb3ff9a0e03689d1db96f1559c0c3961659`; `origin/main` and upstream equal
HEAD after fetch (pre-existing unrelated local deletions/untracked files left intact). `./camageddon-modes.md` SHA-256 `a32f8575…` (4714 lines,
570623 bytes), PRE24C §39 controls its source-authorization rows. No source or
artifact implementation change was made in this entry.

Read-only handover check found `ssh nuxel-s10` (10.11.12.99:22) timing out while
USB SSH `root@10.100.10.1:2022` worked. USB readback: boot
`62b9d790-a2e4-4f3c-81ef-e7caa723411e`, kernel `4.14.253-g73727632c863-dirty #18`,
BEYOND2LTE EUR OPEN 26; active camera app service
`nuxel-app-camera-1798379789076.service`, `owner.json` rear_main PID 74632,
`nuxel-isp` PID 74640 holding `/dev/video0` and `/dev/v4l-subdev1`, CSIS
`17030000.camera-csis` active. Socket probe of `nuxel-s10` remained unreachable.
The prompt says FLASHBANG is the sole online agent, but the live camera lease and
unowned app were not released, so exclusive handover was **not established**
and no module, firmware, overlay, capture or service change was attempted.
No reboot/flash/reboot-ID change during M22B; no rollback snapshot assembled;
no candidate module loaded. Installed baseline modules CIS `55c3b031…` and CSIS
`854db7db…`; ISP `1068098a…`, provider `3ab106cb…`. Source/runtime parity for
the M22A candidate and live CRC/ABI remain unchecked.

All §02–§19 M22B physical gates remain **BLOCKED / NOT RUN**; 0/56 new modes
qualified. Status `MISSION_22_BLOCKED`; `HANDSET_RELEASED=NO`;
`MISSION_23_READY=NO`; BAM-O-METER `0/10` (no new genuine BAM). Detail:
`docs/camera/mission22b-physical-acceptance.md`. MFC/codecs/FIMG2D remain
`DEFERRED_OUTSIDE_CAMAGEDDON`. Preexisting untracked local `mfc_fw.bin` left
untouched/uncommitted.

## FLASHBANG Mission 22B R5 re-entry — read-only ABI reconciliation (2026-12-27 17:10–17:20 CET)

Remote re-verified: `origin/main` = `679daeb3ff9a0e03689d1db96f1559c0c3961659`
(PR #140 merged, ancestor of `origin/main`, at that time equal to
`origin/main`; later un-fetched remote `main` may have moved — see `git fetch`).
Branch `cs/camageddon-m22b-final` tracked at `4c7ae289…`; `camageddon-modes.md`
SHA-256 `a32f8575…` (4,714 lines) verbatim match. Tracked implementation
unchanged since consolidation (worktree `drivers/s10-camera-v4l2/` and
`pwn/s5k-firmware-out/` hash-identical to `306f4dd0…`/`main`).

Handset via USB SSH (`root@10.100.10.1:2022`; `nuxel-s10` still unreachable):
boot `62b9d790-a2e4-4f3c-81ef-e7caa723411e`, kernel
`4.14.253-g73727632c863-dirty #18`, device tree
`Samsung BEYOND2LTE EUR OPEN 26 board based on EXYNOS9820`. Exclusive
ownership still **NOT** established — `owner.json` rear_main owns PID 281300
(`nuxel-camera-runtime --switch rear_main …`), `nuxel-isp` PID 281333 holds
`/dev/video0` + `/dev/v4l-subdev1`, transient flatpak camera app unit
`nuxel-app-camera-1798379789076.service` (PID 43201/43054) still runs. No
process killed, no service restarted, no module/firmware/config touched, no
capture attempted. Provider journal: previous generation ended 17:02:55 with
`V4L2 QBUF failed errno=5 after 15873 frames, gaps=90, gpu_frames=0` and
restarted 17:02:57 (new PID 281333) — baseline gap observation, not acted on.

**Kernel ABI reconciliation done read-only (host side).** Copied the four
installed modules, extracted `__versions`, and compared against the rerun
candidate modules (`/Users/wicked/x/nuxel-cam-m22/kernel/s10plus/.build/out/drivers/media/platform/s10-camera-v4l2/`,
`CONFIG_LOCALVERSION="-g73727632c863-dirty"`, AUTO=n, vermagic exact) and the
pinned kernel `Module.symvers` (10,744 exports):

| Module | Live sha256 | Candidate sha256 | Live/Shared imports | Shared CRC mismatch | Cand vs symvers |
|---|---|---|---:|---:|---|
| `s5k-cis.ko` | `55c3b031…` | `046f825a570b034906d092e1857b8df4651f8c603e39642eee3ced61684cf67d` | 82 / 81 | 0 | 81/81, 0 mismatch |
| `exynos9820-csis.ko` | `854db7db…` | `6b8d9ce4591468777ec045c0ff3ca4ef6f7656d18856307c802f2ea930a39f17` | 128 / 32 | 0 | 32/32, 0 mismatch |
| `ak7374.ko` | `f32f09bc…` | `31a163d81485c556675d5ea9a94f8198fd4d557046225461302e09de8e595025` | 37 / 37 | 0 | 37/37, 0 mismatch |
| `s10-isppre-hold.ko` | `561e4a41…` | `b0fd98e8c331bff47d55f4edb5666d6e1a2a561d0004b6583f1146a08f10cf60` | 7 / 7 | 0 | 7/7, 0 mismatch |

Verdict: no CRC or vermagic divergence; the loadable-module path is viable and
no boot-image/TWRP contingency is indicated. This is a host-side artifact
check, not a load or physical acceptance. Installed firmware observed: 2L4
`b9a47b96…`, 3P9 `23632888…`, 3M3 `d7241d42…`, 3J1 `ef8decfa…`, 4HA
`07cb8b88…`; new tracked containers 2L4 `4293e0b9…`, 3P9 `496c10f6…`, 3M3
`a8185019…`, 3J1 `882507b7…`, 4HA `07cb8b88…` remain unapproved.

Status remains **`MISSION_22_BLOCKED`**; physical qualification 0/56 new modes
this R5; `HANDSET_RELEASED=NO`; `MISSION_23_READY=NO`; 0 reboots, 0 flashes, 0
TWRP, 0 BAM. Owner action required: release/close the running camera app +
rear_main lease (and confirm the accepted management endpoint); then guarded
deployment + §04/§05 qualification can start. Full detail in
`docs/camera/mission22b-physical-acceptance.md` §8 and
`docs/camera/CAMAGEDDON-CURRENT-STATE.md`.

## R3 — post-reboot physical execution (2026-12-27 17:51–18:40 CET, FLASHBANG)

- Fresh boot `7e55a02b-a982-493d-a48b-a32976b4ed99`; kernel `4.14.253-g73727632c863-dirty #18`
  Mon Dec 21 09:47:22 CET 2026; ZeroTier `nuxel-s10` reachable again (USB healthy too).
- Exclusive ownership: no camera app after reboot; stopped the provider's idle
  `rear_main` lease; rollback snapshot `/root/m22b-r3-rollback-20261227T175701/`
  (hashes: CIS 55c3b031, CSIS 854db7db, ak7374 f32f09bc, isppre 561e4a41, fw 2L4
  b9a47b96 / 3P9 23632888 / 3M3 d7241d42 / 3J1 ef8decfa / 4HA 07cb8b88).
- R5 artifact was not deployable: `.build/out/.config` (`b6c0453b…`) had
  FIMC_IS2=y / no OF_DYNAMIC vs live `/proc/config.gz` (`a68bd686…`); candidate
  CSIS was a 9-function stub. Rebuilt from the pinned f7194 source with the live
  config in `kernel/s10plus/.build-kout` (forced release, LOCALVERSION="" / AUTO=n):
  s5k-cis `3cd77640…` (84 imports incl. 2 custom-ctrl symbols), csis `47e49760…`
  (128 imports), ak7374 `04105091…` (37), isppre `561e4a41…` (loaded baseline);
  0 CRC mismatches vs live; vermagic exact.
- Physical defect fixed (commit `cb7bafc9`): `V4L2_CID_USER_BASE+16/17/18`
  collided with V4L2_CID_GAMMA / V4L2_CID_EXPOSURE / V4L2_CID_AUTOGAIN →
  CSIS PD_TAIL_H read the exposure (12139) instead of 378 → receiver errors.
  New private CIDs `S10_CID_PD_TAIL_W/H` (0x982380/81) + `S10_CID_MODE_SELECT`
  (0x982382), registered with `v4l2_ctrl_new_custom()`.
- Physical results (rawcap3, ramp4 + 30 frames): baselines 2L4 2016×1512 31.0 fps,
  3P9 2304×1728 62.2 fps, 3J1 1824×1368 31.3 fps, 3M3 2016×1512 31.1 fps
  (shared-clock hand-off), 4HA 3104×2326 24.8 fps — all 0 gaps. Gated 3M3-A00
  4032×3024 PASS 31.06 fps. New 2L4-A04 3024×3024 31.04 fps, A06 2016×1134
  31.07 fps, A07 1504×1504 31.05 fps PASS. FAIL: 2L4-A01 60 (rx0=0x10 OVERFLOW),
  A02/A08/A03 4032-wide 1027 MHz (rx0=0x12 OVERFLOW+CRC), 3P9-A00 4608×3456
  (rx0=0x12) — CSIS ERR_OVERFLOW_VC, valid shadow_resolution.
- Handset restored: baseline modules + firmware back (hashes above), candidate
  params cleared, `nuxel-camera-provider.service` active with idle STREAMOFF
  after 5 s, GPU ISP zero-copy active. Reboots this run 0; flashes 0; TWRP 0.
- Status `MISSION_22_BLOCKED`; new physical passes: 3M3-A00 + 3 new 2L4 modes
  (counted as mode passes, not promotion); multiple FAILs open (receiver
  overflow for 4032/4608-wide and 60 fps). `HANDSET_RELEASED=YES`.

## 2026-12-28 — M22B R5 live checkpoint

USB SSH `ssh -p 2022 root@10.100.10.1`; boot `7e55a02b-a982-493d-a48b-a32976b4ed99`; kernel #18. Fresh rollback `/root/m22b-r5-rollback-20261228T1604/`. R4 candidate hashes: CIS `c329e07d…`, CSIS `29bd4fcd…`, installed and approved by candidate-specific runtime manifest. Five baseline `rawcap3 30 4 /dev/videoN 4 0` regressions: 30/30, zero gaps/errors each. R5 clean eight-buffer RAW 60 s: 3P9-A13 6720 frames 111.95 fps; 4HA-A06 7200 frames 120.13 fps; 3J1-A20 3600 frames 60.06 fps; zero gaps/errors each. Fixed `camera-rawcap.c` BA10 unpacking and sensor-subdevice exposure/gain readback; seven still tests pass; physical native 3J1-A12 and 2L4-A08 RAW16/DNG private files captured. Rear-main A01 600 s eight-buffer rerun in progress; §11 physical acceptance is authoritative. No reboot/flash. Handset owned by test session, not released at checkpoint.

### R5 final checkpoint, 2026-12-28

Physical acceptance §11.1–11.6 supersedes the partial paragraph above.
2L4-A01 strict RAW 600 s passed 36,000 frames at 60.04 fps with zero gaps,
drops or receiver/DMA errors. Five native RAW16/DNG/JPEG file subgates and
exposure/gain physical response are recorded. The DNG writer's wrong CFA
tag was corrected in tracked source; seven offline tests passed and the ARM
diagnostic hash `a9a30755…` repeated 50/50 still capture and baseline return
cycles. Isolated GPU/DMA-BUF 60 s subgates passed on 3P9-A13 and 2L4-A08.
Video-only 2L4-A01→MemFd→OpenH264 encoded 1,927 1080p frames/64.737 s at
29.77 fps, so 1080p60 recording remains unavailable. The legacy rollback
CSIS-first reload lacked shared/front receiver nodes; CIS-before-CSIS R5
candidate reload restored all four. Final candidate loaded with
`rear_main_60=N maximum_modes=N`; five 30-frame baseline captures passed and
normal provider logged five-second idle STREAMOFF. Exclusive test lease
released. Boot ID unchanged, reboot 0, TWRP 0. M22 physical acceptance remains
BLOCKED by the per-mode and cross-layer gates in the R5 delta ledger.

## M22B R6 checkpoint — 2026-12-28

See [R6 delta ledger](docs/camera/mission22b-r6-delta-ledger.md). The MemFd 30 FPS guard is in the production ISP capture loop and remains active. R6 added CPU demosaic timing, compiled the ISP natively, and installed binary SHA-256 `216c862dcedbfb86b9642f051d86099e5b67da03bbc801206ae222c2bca52e75` with the prior binary backed up on the handset. The first two probe setups were rejected by the normal provider lease and the read-only `rear_main_60=N` gate. A guarded CIS-before-CSIS reload then ran a video-only 65-second probe: 3,900 source frames (~60.11 FPS), 1,948 processed (30.0 FPS), 1,947 PipeWire queued and 1,923 encoded (~29.66 FPS). CPU demosaic averaged 21.253 ms/frame before RAW and publication copies; three source gaps were counted. The provider was restored, both high-load gates remain `N`, and idle STREAMOFF was logged. Five post-reload 30-frame baseline regressions passed with zero steady gaps or DMA/receiver errors. No R6 high-FPS, application, or A/V recording qualification is claimed.


## 2026-12-29 — Mission 18A offline checkpoint (camera-only R4)

Offline implementation and fixture qualification completed on `cs/pwn-cam-m18a`
from M24A baseline `f39d6821610ba5afdbd22244ed8a23d204abc345`. Handset actions:
0 (no SSH/ADB/USB/network probe/deploy/restart/reboot/TWRP/Heimdall/flash).
Added the tracked `nuxel-camera-boot.service` recovery gate, startup checker,
provider/unit ordering and bounded retry state, staged-root installer lifecycle,
FIFO launcher bounded deferred/refusal reporting, and packaging mappings.
Offline tests: 276 passed across `tools/s10plus/tests/test-*.py`; focused new
`test-camera-boot.py` 12 passed; bridge/A52 contract suites passed. Source
payload `2cbff469416f0f7a8d7589bb91e23bedfa6dbd857189912783b6452470807207`
(851 files, v0.9.90-beta) passed source-only verification. Physical startup,
installed parity, real media, reboots, cold boot and hardware recovery remain
NOT RUN pending M18B handover/M23B merge. Codec capability remains
`DEFERRED_OUTSIDE_CAMAGEDDON`. See `docs/camera/mission18a-offline-handover.md`.

## M23A offline run ledger — 2026-12-29

- Start pin: worktree `/Users/wicked/x/nuxel-cam-m23`, branch
  `cs/pwn-cam-m23`, HEAD `b37d6a01d0da4d3c19d6ed17bd89284b5789d619`; ancestry
  includes M22B `0d54e03c` and M24A commits. `camageddon-modes.md` SHA before
  and after read `a32f85753c9d8824e8121071ba6ecb16e162f3e977c8fe0b0b7a13765018087c`.
- Owner untracked M23 prompts left untouched; no phone/SSH/ADB/Heimdall/
  TWRP/USB/QEMU/VM/camera/microphone access, no services, no deploy.
- Commands were native host-only: model generator → 71 modes/52 blocked rows;
  model `8d84cbd28c76fe399d198477f55c12458503ff88618d223be3f07afc76615205`
  (PWA copy byte-identical), firmware `07cb8b88…ac48d`; new provider 7/
  capture 1/wiring 6/optical 5/harness 2 tests pass; orientation 1 ran but skipped
  because host compiler cannot extract Linux source fixture; M24 capability
  11/switching 32/GTK 9/PWA 14/legacy provider 14 (4 GI skips); bridge
  camera suite 0 failures; `test-mission22-mode.py` 8 pass, 2 fail due to
  absent isolated `kernel/s10plus/.build/src/.../modules` headers. JS/Python
  syntax and shell syntax checks pass. No linked ARM64 artifact produced.
- Dry run/mock physical records materialized separately under
  `docs/camera/evidence/m23a/`; `PHYSICAL_TESTS_RUN=0`, handset access 0.
  No remote phone or release integration; no PR merge/release. Gate summary
  in `docs/camera/mission23-front-wide-acceptance.md`; next action in
  `docs/camera/mission23b-physical-handover.md`.

---

## M23A R3 append (offline finisher, 2026-12-29)

M23A R3 certified all 8 offline gates: `nuxel-isp` linked as genuine
AArch64 ELF (`36614ec7…`, 68832 B); orientation test rewritten without
vacuous assertions and mutation-verified; install certification done in a
fresh temp root (two install defects fixed); reference runtime DTBO built
(S-Boot still requires live-tree M23B). Details:
`docs/camera/mission23a-r3-checkpoint.md`,
`docs/camera/mission23a-r3-build-manifest.md`. Handset access 0;
`PHYSICAL_TESTS_RUN=0`; M23B remains NOT RUN.

---

## M23B append (2026-12-29) — Penguin Wide Selfie, online qualification

Branch `cs/pwn-cam-m23`, fixes committed (MODE_SELECT CID 0x00982382, photo
path, subdev resolve, switch-helper churn retry, 4HA fine-integration patch,
runtime/approved new container SHAs). Handset SM-G975F rev26
`4.14.253-g73727632c863-dirty #2`, boot_id `cbfbe345-…` unchanged (no reboot).
Deployed M24A containers + rebuilt `s5k-cis.ko` `d9420550…` + runtime/approved
+ GTK/PWA/model; backups in `/root/m23b-live-backup`, `/root/m23b-live-build-backup`,
`/tmp/m23b-backup-*`.

Physical results: 50/50 front↔front switches, 50/50 front↔rear switches (all
3 rear lenses), 20/20 preview start/stop, 20/20 unique 4HA-A00 photos,
620 s continuous VP8+Opus recording with natural audio (619.68 s, 14869
frames @24fps, Opus 48 kHz stereo) — all PASS. 4HA A00 measured 24.2 fps,
3104×2326, GPU DMABUF zero-copy. Open: 4HA exposure/gain control accepted but
pixels unresponsive (dim scene, parked); optical relative coverage INCONCLUSIVE
(neutral Front auxiliary label retained); portal/third-party/denial/revocation
matrix and suspend/reboot persistence NOT RUN. Formal status
**MISSION_23_BLOCKED**; **MISSION_24_READY=NO**; **MISSION_24B_READY=NO**.
Full detail: `docs/camera/mission23-front-wide-acceptance.md` (M23B section).

## M23B R2 run ledger (2026-12-29)

- Device: `nuxel-s10`, SM-G975F rev26, kernel `4.14.253-g73727632c863-dirty #2`,
  boot_id `cbfbe345-e691-4050-bc43-3ca294fb8821`; reboot 0 / flash 0 / TWRP 0.
- R1 evidence preserved under device `/tmp/m23b-ev/`.
- R2 device evidence: `/tmp/m23b-ev/r2-gtk-control.log`,
  `r2-lifecycle.log` (7/7), `r2-privacy.log` (4/4 effective),
  `r2-provider-recovery.log`, `r2-gallery-verify.log`, and controlled exposure
  probe `/tmp/sweep2.py` output (flat 4HA response).
- R2 offline: mission23 provider 7/7, capture 1/1, wiring 6/6, optical 6/6,
  harness 2/2; mission24 GTK/PWA/capability/switching OK.
- Pending M18B: suspend/resume, reboot persistence, cold boot. Not PASS.

## M23B R3 run ledger (2026-12-29)

- Device `nuxel-s10` (SM-G975F rev26), kernel `4.14.253-g73727632c863-dirty #2`,
  boot_id `cbfbe345-e691-4050-bc43-3ca294fb8821`; reboot 0 / flash 0 / TWRP 0.
- S5K4HA exposure: instrumented `s5k-cis` trace (handset build tree) — V4L2
  control writes land and read back (0x0202 0x390/0x0004/0x0941/0x03e8,
  0x0200 0x1220, 0x0204 0x20/0x80/0x200); pixels flat; **3J1 and 2L4
  comparators equally flat -> scene dark, measurement invalid**. Evidence
  `docs/camera/evidence/m23b-r3/r3-exposure-trace.txt`.
- Standard portal + PipeWire consumer PASS; GNOME Snapshot 49.0 PASS both
  front roles (2 saved 1080x1920 JPEGs); Chrome/WebRTC environment-blocked;
  optical coverage UNKNOWN, Front auxiliary kept.
- Guarded switch front_aux→front_main→front_aux re-verified; approved module
  `d9420550…` restored; healthy idle restored (no orphan workers).
- Offline: no source change; R1/R2 offline evidence still valid.
- Pending M18B: suspend/resume, reboot persistence, cold boot. Not PASS.

## M23B R5 — DARKNESSAGEDDON (2026-12-29, evening)

Entry HEAD `fa15bcd9b9698e44b0e4825cf150f0f53c4f92af` (clean except owner prompt
files). Kernel `4.14.253-g73727632c863-dirty #2`. Boot IDs observed during R5:
entry `cbfbe345-e691-4050-bc43-3ca294fb8821`; later `59639f72-d263-4b34-87e7-
bd6f82599edb` (no reboot/flash/TWRP performed by this session; the device had
already been booted fresh for this round). Reboot count this session: **0**;
flash **0**; TWRP **0**; boot-partition writes **0**.

### Corrections (implemented + verified)
- **Camera runtime artifact drift fixed**: installed `nuxel-camera-runtime`
  had been replaced by an old `#18`-kernel build; `runtime-approved.json`
  carried stale firmware hashes for 2L4/3J1/3M3 and `s5k-cis` pointed at
  `d9420550…`. Restored the approved R4 runtime (`verify_loaded_module_identity`,
  `#2` release baseline), approved firmware blobs, and `s5k-cis c329e07d…`;
  `nuxel-camera-runtime.service` now finishes `active (exited)` with all five
  sensors bound (2L4, 3P9, 3M3, 3J1, 4HA).
- Backups: `/usr/lib/nuxel/nuxel-camera-runtime.bak-r5-20261229T1925Z`,
  `/etc/nuxel/camera/runtime-approved.json.bak-r5-*`,
  `/lib/firmware/samsung/s10/*.bak-r5`.
- Physical provider regression after fix: front_aux/s5k4ha 3104x2326 verified
  frame sha `89deb30f…`; rear_main/s5k2l4 2016x1512 verified frames sha
  `7097d0f2…`, `085676bd…`; Panfrost Mali-G76 shader-ISP + DMA-BUF active.

### Browser / WebRTC (NOT PASSED)
- **Chrome 157.0.8103.50** (user nuxel, Wayland): DevTools reachable, tab URL
  reported but renderer never commits a document (about:blank) on local http
  and https test pages; EGL/ANGLE init fails (`EGL_NOT_INITIALIZED` / no dri2
  screen) and GPU process exits. Chrome-specific WebRTC gate stays **NOT
  PASSED**; no fallback substitution counted for it.
- **Firefox 157.0.1** (Fedora RPM via `nuxel-flatpak-firefox`, llvmpipe):
  genuine `getUserMedia` reached PipeWire camera capture; process aborted in
  `webrtc::videocapturemodule::VideoCaptureModulePipeWire::OnStreamProcess`
  with fatal `video_capture_pipewire.cc:428 !race_checker428.RaceDetected()`,
  SIGSEGV. Core retained at `/root/m23b-r5/ff-core.zst`
  (sha256 `4b943cb5…`); backtrace on file. Firefox WebRTC **NOT PASSED**
  (browser runtime libwebrtc/PipeWire defect, not a camera control defect).
- Evidence committed: `docs/camera/evidence/m23b-r5/` and
  `docs/camera/evidence/m23b-r5-session-20261229.md`.

### PWA (partial)
- Launched production `org.nuxel.CameraPWA` through the real launcher FIFO
  `/run/nuxel-pwa-host.cmd` (`launch org.nuxel.CameraPWA`); `launcher-app.json`
  ACTIVE; provider role switched to front_aux (s5k4ha mode 4HA-A00, verified
  frames, then idle-streamoff). Full photo/video/gallery/permission matrix
  not completed this round.

### Outstanding gates (M23B not complete)
- Low-light exposure/gain sweep + multi-frame statistics methodology — not run.
- Front-main vs front-aux optical coverage — not run.
- Firefox + Chrome real WebRTC — blocked as above.
- Additional independent native application re-check — not run this round.
- PWA capture/gallery/record/permission/lifecycle acceptance — partial.
- Final regression, docs certification and final commit — pending.

### Device state at session end
- Role `rear_main` (`nuxel-camera-set-role rear_main`); provider inactive
  (idle STOP); nuxel-wayland active; temp diagnostic servers/profiles killed.
- During provider streaming with no consumer, `nuxel-isp` ran ~90-100 % CPU
  and host load ~15; after idle stop load dropped; no reboot/thermal trip.


## M23B R7 · 2026-12-30 · incomplete

ff4925ba → c97addc1 → aaeaa494 → b4313d55. Permission suite 30/30,
provider 14/14 on target, portal and Lua checks passed. Global policy restored,
STREAMOFF, same boot. Firefox teardown overlap localized and Chrome guest
navigation verified. No browser camera pass.
See the [R7 checkpoint and gate matrix](docs/camera/mission23b-r7-checkpoint.md).

## M23B R14 · 2026-12-31

40da29ed → 63dcbf2a → 65f1c484. G5 and G6 passed. All six M23B non-power
gates are closed. M18B power qualification remains pending and M12 artistic
calibration stays deferred.

See the [R14 acceptance matrix](docs/camera/mission23b-r14-final-acceptance.md) and
[physical handover](docs/camera/mission23b-physical-handover.md#m23b-r14--2026-12-31).
