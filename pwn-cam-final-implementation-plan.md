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

## 2026-12-23 — Mission 13 completion plan (executed)

- [x] Establish installed xdg-desktop-portal 1.20.4 architecture from source:
      native public Camera, `IsCameraPresent` from the frontend PipeWire monitor,
      Access backend for consent, restricted `OpenPipeWireRemote`, no
      `impl.portal.Camera`.
- [x] Discovery publisher: provider kept up (idle-streamoff) so the frontend
      sees `Video/Source` + `media.role=Camera`; impl starts it, session-start
      also starts it; sensor stays cold when no consumer links.
- [x] WirePlumber portal-permissionstore: wait for the user session bus at
      boot; give WirePlumber/PipeWire the user bus.
- [x] Ownership: camera impl -> `...desktop.nuxel.camera`; FileChooser restored
      to `...desktop.nuxel`; `portals.conf` = `configs/nuxel/portals.conf`.
- [x] `access-portal.lua`: honour the store for host app_id ""; fix
      `destroyClientStreams` node-proxy access; change handler iterates clients.
- [x] `nuxel_consentd.py` deny verification; role `--show`; portal unit
      StartLimit keys.
- [x] Qualification: restart 10/10, frontend 10/10, consumer crash 10/10,
      provider crash 5/5, five sensors 5/5 x 60 s, 3 apps 21/21, mic + simul,
      security/revocation, FileChooser, system regressions, parity 15/15.
- [ ] Mission 12 optical daylight calibration (separate, deferred).

## 2026-12-19 18:42 CET — Mission 12 status: PARTIAL

- [x] Evaluate paths: native V4L2/CSIS + GStreamer software ISP selected;
      no libcamera installed, no Android HAL/vendor FIMC/MFC path used.
- [x] Calibrated native Bayer demosaic (`nuxelnv12`, `nuxelbayer2rgb`),
      black level/RGB gain, exposure/gain wiring, orientation/scale/RGB-YUV/
      JPEG still, bounds, fail-closed privacy marker.
- [x] Real decoded JPEG (1512x2016, changing hash); live PipeWire node and
      verified marker refreshed.
- [x] Tests: 53 passed/4 skipped; 52 offline gate tests; CSIS IRQ PASS.
- [ ] 1080p30 sustained: BLOCKED (12.95 processed callback fps, sequence
      gaps); next experiment is lighter native/GPU NV12/DMA-BUF path.
- [ ] Owner-visible preview + all-sensor color/orientation/AF/A-V matrix.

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

## 2026-12-19 16:35 CET — MISSION 11 recovery attempt: BLOCKED (latest)

- [x] Reaped the interrupted Mission 11 state; verified Mission 10 PASS
  prerequisite, branch/HEAD, PR #126, kernel #16, live recovery and exact
  recovery build artifacts.
- [x] Fixed local endpoint/link-frequency probe validation, shared-link enable,
  canonical 4.14 `video_device.pipe` handling, per-entity pipeline allocation,
  idle stale-pipe cleanup, transactional mode ranges, and runtime lease fencing
  / failed-bind rollback; added offline regression tests.
- [x] Native Linux candidate build (`/root/cam-m11-recovery-build`): both
  modules 0 undefined modpost, exact #16 vermagic, CRC imports pass, deployed
  candidate hashes recorded; `41 pytest passed`, `52 offline gate tests OK`.
- [x] Bounded physical recovery checks: genuine 2L4/3P9/4HA IDs and media
  nodes; 3P9 30-frame run 0 gaps 62 fps; 2L4 and 4HA still fail `STREAMON`
  before sensor start (`vdev_pipe`/entity pipes null). SSH then dropped again;
  final handset state unverified.
- [ ] Mission 11 switching matrix / repeated switches / concurrent clients:
  blocked on media graph lifetime (`video0/video2`), not passed.
- Next: owner/SSH restore and clean-boot pipeline diagnosis; do not start
  Mission 12. Reboots/flashes **0/0 intentional** for this recovery attempt;
  uncontrolled recovery boots observed separately.

## 2026-12-19 15:20 CET — MISSION 11 switching: BLOCKED (latest)

- [x] Read Mission 10 PASS checkpoint and verify entry HEAD/kernel/runtime.
- [x] Implemented source-level stream ownership arbitration, exact endpoint
  checks, stream-mode allowlist, clock unwind fix, CSIS `running=false`
  locking, policy-aware shared CSIS2 endpoint parse, and runtime five-sensor
  switch lease/status helpers.
- [x] Offline tests: 38 pytest pass; 52 offline gate tests OK; native Linux
  candidate build qualified (0 undefined modposts, exact vermagic, CRC match).
- [x] Baseline before change: 2L4 60 fr, 3P9 120 fr, 4HA 60 fr all with zero
  gaps and entry artifact hashes.
- [ ] Physical switching acceptance: blocked. Mission 11 candidate returned
  `STREAMON: Broken pipe` / `cannot start the pipeline: -32` on
  video0/video1/video2 before any switch; status snapshot had no V4L2 stream
  counts and remote `s5k2l4 0-0010`. SSH/host health then dropped during
  diagnostics (last boot `ed530fa2-b240-44a9-8354-027c237ffdce`); owner
  recovery/health check and clean-boot pipeline diagnosis required.
- [x] Escalation written to `docs/camera/mission11-camera-switching-blocked.md`;
  rollback `/root/cam-m11-pre/`, source hashes recorded there.
- Next: do not begin Mission 12 until Mission 11 acceptance is revisited. PR
  #126 remains open/unmerged. Reboots/flashes **0/0 intentional**.

## 2026-12-19 ~14:40 CET — MISSION 10 S5K4HA front auxiliary — PASS

- [x] Prerequisite: Mission 09 PASS verified (HEAD de145589).
- [x] 4HA source contract: `hsi2c_19@10` adapter 6 addr 0x10 (6-0010),
  CIS_CLK1/DFTMUX1 (158/152, shared with 3J1), reset gpg2 3, no subcam mux,
  rails pre/avdd/dvdd/iovdd + VDDA_2.8V/VDDD_1.2V/VDDIO_1.8V_FRONTSUB
  (vendor-name, fail-closed); model 0x48ab, rev_reg 0x18=0x04.
- [x] Add 4HA model + 7 source-backed modes to `s5k-cis.c`; rev_reg override;
  2-lane contract; `front_aux` 0644 policy (6-0010 only); exported
  `s5k_cis_front_aux_armed()`.
- [x] Add `samsung,phy-split-2lane` split-2-lane D-PHY (0502_0003) and
  `mode4ha` (3104x2326, 488.5 MHz link, 2 lanes, VC_ONLY/PD_NONE) to
  `exynos9820-csis.c`; policy-aware endpoint filter includes 4HA.
- [x] Fix link frequency: 977 MHz -> 488.5 MHz (vendor mipi_speed 977 Mbit/s
  per lane); this was the physical ERRSOTSYNCHS root cause.
- [x] `s5k-fw.h` modes 1..7; `s5k-fw-manifest.h` 4HA digest; runtime
  `--front-aux` / `--front-aux-restore` / `--apply --rear-extra --front-aux`
  + `--rear-tele` clean boot; overlay 4HA + csis 17090000 enabled.
- [x] Build/qualify both modules (0 undefined, CRC match, vermagic exact),
  refresh overlay + manifest; backups `/root/cam-m10-pre/`, `/root/cam-m10-pre2/`.
- [x] Live: chip ID 0x48ab/rev_reg 0x04, media2 graph, 8/30/120/300, 10x
  cycles, 1800 frames sustained 24.02 fps 0 gaps, 0 errors, rawdump optical.
- [x] Regression: 2L4 31.05 fps, 3P9 61.04 fps, 3M3 30.28 fps, 3J1 30.52 fps;
  final boot front-aux; rails 0 users, CMA 11631, SysMMU fault 0, 0 failed.
- [x] Docs: mission10 acceptance report + ledger/state/plan.
- [ ] Mission 11 (switching/shared resources) — not started; next boundary.
- Next: Mission 11 camera switching and shared resources (MCLK/I2C/mux/PHY/
  regulators/receivers arbitration), Mission 12 native image processing,
  Mission 18 persistence. PR #126 open/unmerged.

## 2026-12-19 ~12:15 CET — MISSION 09 S5K3J1 front main — PASS

- [x] Prerequisite: Mission 08 PASS verified (HEAD d20f3bae).
- [x] 3J1 source contract: `hsi2c_2@10` adapter 2 addr 0x10, CIS_CLK1/DFTMUX1
  (158/152, exclusive), reset gpg2 5, shared subcam mux gpg4 3 (state 0),
  rails pre/avdd/iovdd/dvdd + vendor VT/FRONTSUB/SUB rails.
- [x] Fix .s5k container validator (tables=4 3J1 layout) in `s5k-fw.h`.
- [x] Fix 3J1 NORMAL ON supplies/delays/mux delay; has_master=false.
- [x] Policy-aware CSIS2 endpoint filter via exported s5k_cis_*_armed getters.
- [x] Add `mode3j1` (1824x1368, 903.5 MHz, VC_ONLY/PD_NONE).
- [x] Runtime: `front_main` policy, `--front-main` / `--front-main-restore`,
  `--apply --front-main` load order (s5k-cis with policy before CSIS probe).
- [x] Build/qualify both modules (0 undefined, CRC match, vermagic exact) and
  refresh overlay + manifest; backups in `/root/cam-m09-pre/`.
- [x] Live: chip ID 0x30a1/0xa101, media2 graph, 1/8/30/120/300, 10x cycles,
  60 s = 1800 frames 0 gaps 30.28 fps, rawdump optical 8 frames.
- [x] Regression: 2L4 30.20 fps, 3P9 60.37 fps, 3J1 30.30 fps; front restore/rearm.
- [x] Docs: mission09 acceptance report + ledger/state/plan.
- [ ] Mission 10 (4HA) — not started; next mission beyond this boundary.
- Next: Mission 10 remaining S5K4HA (owner/next-run gated), Mission 11
  switching/shared resources (3M3<->3J1 subcam mux + CSIS2), Mission 12
  colour/orientation, Mission 18 persistence. PR #126 open/unmerged.


## 2026-12-19 ~11:35 CET — ONYX MISSION 08 S5K3M3 REAR TELEPHOTO: PASS

- Resolved the three separate telephoto blockers: pinctrl claim on shared
  CIS_CLK0 (gpc1-4) at bind time (ownership, serialized hand-off), the missing
  vendor NORMAL ON rails/OIS reset (by-name vendor rails, mux/OIS timings),
  and the shared csis2 async notifier waiting on the excluded 3J1 endpoint.
- Implemented `s5k-cis rear_tele` (exact 6-002d only) + runtime `--rear-tele` /
  `--rear-tele-restore` hand-off (verify loaded manifest, unbind 2L4, bind 3M3);
  CSIS `mode3m3` (2016x1512, link 598 MHz, 4 lanes, VC_ONLY/PD_NONE, CH1 PDAF
  tail 128x736); CSIS unbind/rebind media-core fixes (`nr_bound` compaction,
  keep media device registered — fixes the `media_gobj_create` panic).
- Built natively (0 undefined modpost, CRCs match, vermagic exact), deployed
  via the guarded manifest (`runtime-approved.json` adds `3m3`).
- Physical: chip ID 0x30d3/0xa301, CSIS 17050000 / video2; 1/8/30/120/300 +
  10 cycles + 60 s (1800 frames, 0 gaps, 30.05 fps), 0 dma/receiver errors;
  8 unique raw frames; 2L4 30.05 fps / 3P9 60.20 fps / 3M3 30.08 fps
  regression all 0 gaps; PM suspended, CMA 11631.
- Reboots/flashes: 1/0 (one accidental panic during development, fixed).
- Next: Mission 09 not started (per contract); Mission 11 lens switching.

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

## 2026-12-18 22:50 CET — FIRST SIGHT: verified progress + remaining plan

DONE (live-verified this mission):
- [x] Rear-main RAW restored on #16 (120 frames gaps=0, dma/receiver errors=0, 24 FPS).
- [x] Native color provider (RAW10→bayer2rgb→NV12→PipeWire Video/Source Camera;
      14.88 FPS processed; genuine JPEG still via capture_photo()).
- [x] Standard portal detection fixed (exynos9820-csis, IsCameraPresent=true).
- [x] Software 401 fixed + deployed (native-software issuer + LoadCredential;
      401 unauth, 403 self-bootstrap, Security G0 ALL PASS).

REMAINING (owner-visible; device session locked blocks GUI launch):
- [ ] Install org.gnome.Snapshot through the visible Software GUI.
- [ ] Wire provider into Nuxel Camera shutter (call capture_photo() -> save to
      /var/lib/nuxel/media/pictures/Nuxel Camera/ and register via bridge
      camera.capture media_store).
- [ ] Ensure nuxel-camera-portal-impl + provider start on demand (systemd user
      units) for GNOME Camera + Nuxel Camera.
- [ ] Launcher icons (both apps), remove stale GNOME Calls entries (Nuxel Phone stays).
- [ ] Gallery indexing of both apps' photos; reboot persistence; alternating
      open/preview/capture/close cycles; optical color/orientation check.
- [ ] Commit + push final state, update PR #126.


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

## 2026-12-18 — MISSION 10 prerequisite gate (BLOCKED, not started)

- Mission 10 prerequisite requires Mission 09 PASS or ALREADY_VERIFIED with evidence; Mission 09 is BLOCKED at its own prerequisite gate (Mission 08/07 BLOCKED), so no Mission 10 implementation was started.
- Read-only verification at HEAD `68732d4f`: PR #126 open/unmerged; kernel #16, runtime active, `s5k-cis` bound only to `0-0010`; 4HA live DT node `fimc-is-4ha@10` present with `status=disabled`, `reg=<0x10>`, no sysfs `6-0010` client, no 4HA media entity or RAW artifact; no `s5k4ha.s5k` firmware. Offline camera gates: 29 pytest passed, 52 offline-gate tests OK, CSIS IRQ model PASS. Reboots/flashes 0/0.
- Source notes only: stock 4HA module/cis headers declare 2-lane 977 Mbps VC_ONLY PD_NONE (up to 3104x2326, 278.2 MHz pixel rate) and read model 0x0000 / revision 0x0002; native overlay currently puts CSIS/4HA `status=disabled` with 4 lanes and 598 MHz link (`nuxel-camera-v4l2.dtso:198,368-395`), and native `s5k-cis.c` has no 4HA model while `exynos9820-csis.c` only admits 2L4 mode5. No code, module, overlay, firmware, manifest, probe, capture, GPIO/regulator action, reboot or flash was performed.
- [x] Verify prerequisite absence and record read-only gate evidence.
- [ ] Obtain Mission 09 PASS/ALREADY_VERIFIED (and Mission 08/07 prerequisites), then start Mission 10: reconcile 2-lane 977 MHz stock 4HA contract vs overlay, add native model + firmware container + guarded CSIS stream path, qualify CIS1/DFTMUX1/shared resources, chip ID, graph and physical RAW frames.
- Next mission remains blocked on the prerequisite chain: resolve Mission 07, then 08, then 09; do not start Mission 10 work early.

## 2026-12-18 — MISSION 09 prerequisite gate (BLOCKED, not started)

- Mission 09 prerequisite requires Mission 08 PASS or ALREADY_VERIFIED with evidence; Mission 08 is BLOCKED (its own Mission 07 gate), so no Mission 09 implementation was started.
- Read-only verification at HEAD `3176fa14`: PR #126 open/unmerged; kernel #16, runtime active, `s5k-cis` bound only to `0-0010`; `2-0010` (3J1) unbound with live DT `status=disabled`; no 3J1 media entity or frame artifact. Offline camera gates: 29 pytest passed, 52 offline-gate tests OK, CSIS IRQ model PASS. Reboots/flashes 0/0.
- Source notes only: 3J1 is mapped to `hsi2c_2@10` with `CIS_CLK1`/`DFTMUX1` 158/152, reset `gpg2 5`, shared `gpg4 3` subcam mux and `buck2/ldo13/ldo6/ldo5`; `s5k-cis.c:1054-1055` currently rejects non-2L4 probes and `exynos9820-csis.c:1059-1073` has only the 2L4 mode5 stream contract. No code, module, overlay, manifest, probe, capture, GPIO/regulator action, reboot or flash was performed.
- [x] Verify prerequisite absence and record read-only gate evidence.
- [ ] Obtain Mission 08 PASS/ALREADY_VERIFIED (and Mission 07/Mission 06 prerequisites), then start Mission 09 S5K3J1 work.
- Next mission remains the prerequisite failure chain: resolve Mission 07, then Mission 08; do not start Mission 09 work early.

## 2026-12-18 — MISSION 08 prerequisite gate (BLOCKED, not started)

- Mission 08 prerequisite requires Mission 07 PASS or ALREADY_VERIFIED with evidence; Mission 07 is BLOCKED (see MISSION 07 entries below/above) with zero S5K3P9 silicon evidence.
- Read-only verification only: HEAD `724035ab` == origin, kernel #16, runtime active, `s5k-cis` bound only to `0-0010`; `1-002d` (3P9) and `6-002d` (3M3) unbound; no 3P9 graph/entity/RAW artifact. Reboots/flashes 0/0.
- No Mission 08 implementation, build, deploy, probe, GPIO/regulator action or capture performed. Stopped at the prerequisite gate.
- Next action: resolve Mission 07 blocker to PASS/ALREADY_VERIFIED, then start Mission 08 (lens assignment + 6-002d mapping, mux/pinctrl/shared CIS0/DFTMUX0/reset/AF-OIS/power sequencing, chip ID, graph, real RAW frames, previous-sensor retest, safe bus/resource release).

## 2026-12-18 — MISSION 07 prerequisite gate (BLOCKED, not started)

## 2026-12-18 — MISSION 07 S5K3P9 implementation status (BLOCKED)

- Board mapping, CIS3/DFTMUX3, reset, VTIO/shared rails and vendor power contract were reconciled against live rev26 DT and stock source. No board mismatch.
- Native deployable path remains blocked: 3P9 probe is excluded by `rear_only`; CSIS `csis_start_streaming()` is hard-coded to 2L4 mode5; rebuilt `s5k-cis` fails modpost/module ABI qualification with undefined mux/fwnode symbols because the exact-tree `Module.symvers` lacks those exports.
- No 3P9 chip ID, graph, real RAW frame, or rear-main regression was claimed. Backups are in `/root/cam-m07-pre/`; boot partitions untouched.
- Next experiment: fix/regenerate exact-tree export metadata, reject modpost warnings, add the pinned 3P9 stream contract, then resume bounded physical acceptance.

- [x] Read Mission 06 checkpoint and verify it is BLOCKED, not PASS/ALREADY_VERIFIED.
- [x] Confirm live HEAD/kernel/camera state read-only; preserve dirty work.
- [x] Record board/source evidence for 3P9 mapping, CIS3/DFTMUX3 clocks, reset, VTIO and shared rails.
- [ ] Mission 06 repeatable physical capture gate (blocked on boot-time global CMA exhaustion; requires approved boot-memory fix).
- [ ] S5K3P9 implementation, build/deploy, independent chip ID/graph/RAW frames, rear-main regression, and clean shutdown (not started).


## 2026-12-18 — MISSION 06 implementation status (BLOCKED pending owner flash)

- [x] Read Mission 05 PASS evidence and preserve dirty work; no inventory repeat.
- [x] Tighten rear-main diagnostic: 3-slot capture cycle, exact SHA-256/timestamps, monotonic+SOE flags, 10-bit GRBG bounds/distribution, CMA preflight, private report cleanup.
- [x] Fix CSIS slot ownership from two to three hardware slots; add 3-slot rotation and repeated-cycle software regressions.
- [x] Native Linux build against exact #13 ABI; vermagic and symbol resolution verified; install v12 module with rollback and approval manifest update.
- [x] Bounded host tests: 29 pytest cases pass; CSIS fault-injection harness PASS.
- [x] Physical attempts and failure isolation: 2-slot drop signature reproduced; post-fix CMA preflight/log shows `CmaFree=0`, `used=11631/16384`, `maxchunk=4704`; controlled reboot did not change boot allocation; zero flash.
- [x] ROOT-CAUSE the CMA blocker: global default CMA (64 MiB) exhausted/fragmented at boot by DRM/GPU udmabuf; no loadable-module fix (see docs/camera/mission06-cma-root-cause.md).
- [x] Build + qualify the boot fix: `CONFIG_CMA_SIZE_MBYTES 64->128`; native rebuild (Image `b32cfbd5…`, vermagic unchanged); repack BOOT candidate `7a3c9c58…` + rollback `7565422b…` to `/root/cam-m06-cma128/`.
- [ ] OWNER APPROVAL + flash `sda14` + reboot + verify `CmaTotal=131072 kB`.
- [ ] Repeatable physical capture acceptance (Phase 6: 1/8/30/120 frames, 10x STREAMON/OFF, 60s).
- [ ] Do not start Mission 07.

# Runtime-overlay finalization addendum — 2026-12-17
## 2026-12-19 ~19:45 CET — MISSION 12 FINISHER: 1080p30 acquired (implementation-plan update)

The 1080p30 delivery path is complete and deployed live:
1. [x] Integer-LUT native demosaic (`gstnuxelnv12`, `gstnuxelbayer`, `nuxelisp.c`).
2. [x] Native `nuxel-isp` engine (12 DMA buffers, memcpy DMA->cached, scaled NV12, PipeWire).
3. [x] Provider prefers native engine; BUFFER_COUNT 12; calibration scale.
4. [x] Per-sensor calibration profiles (`calibration/*.json`).
5. [x] Live 1080p30 measured (31.1 fps / 0 gaps engine; 30.2 fps provider).
6. [ ] Five-sensor visual colour/brightness/orientation — BLOCKED on dark scene (owner action).
7. [ ] Multi-sensor media-bus negotiation for the other four eyes (next headless step).

Remaining is owner-visible light + per-sensor media negotiation, not a
performance defect.  See `docs/camera/mission12-native-image-processing.md`.




**ONYX MISSION 03 (2026-12-18 ~01:15 CET, PASS):** step 3 is now **done and live**. The link-list defect is
fixed in `exynos9820-csis.c` by creating the sensor→CSIS-sink link in `csis_notify_complete()` (after
`v4l2_async_test_notify()` has registered each remote entity), not in `csis_notify_bound`; modules were rebuilt
natively against the #13 ABI, re-qualified (vermagic match, 0 unresolved symbols) and installed. The approval
manifest was regenerated non-empty (694 B, root:root 644) and guarded activation via
`systemctl start nuxel-camera-runtime` succeeded on a clean boot after one controlled normal reboot: rear-main
2L4 bound (`model 0x20c4 revision 0xa102`), `/dev/media0` created, `s5k2l4 0-0010` subdev registered. Rollback
is staged at `/root/cam-m03b-rollback-20261217/`. No boot-critical writes were performed and no owner action is
required for this mission. Next work is **mission 04**: bounded rear-RAW first light (S_FMT/QBUF/DQBUF only, no
vendor STREAMON replay) against `video0`, plus cleanup of the three carried defects — the `rear_only` filter not
excluding `6-002d` (s5k3m3), the disabled/mis-compatibled `camera-csis@17090000`, and the missing boot
persistence for the camera stack.

This addendum supersedes any older instruction to flash a modified DTBO or assume #9 is running. Read current-state and run ledger first. Preserve existing plan below.

**ONYX MISSION 01 re-run #4 (2026-12-17 ~23:55 CET, PASS — supersedes the entries below):** step 1 is
re-verified at HEAD `d0d34fe2` with material corrections. Steps 2–3 are **partially done by a concurrent agent**:
the mission-02 qualified modules (`b587968b`, `5ef47b24`, `56d560ca`, `30e7dee9`, `45bb0da1`) and the rear-only
overlay blob `5bf9e6e9` are installed/deployed on device, but nothing is loaded, the DT tree is clean, boot
persistence was deleted (`nuxel-camera-native.service` removed) and `/etc/nuxel/camera/runtime-approved.json`
is **0 bytes**. Activation panics: `csis_notify_bound → media_create_pad_link → media_add_link` dereferences a
never-initialized sensor `entity.links`. Remaining step-3 work is therefore the link-list fix in
`exynos9820-csis.c` (register the remote subdev before linking), rebuild + requalification against the #13 ABI,
manifest regeneration and guarded activation on a clean boot. No boot-critical writes pending; no owner action
required yet for this mission.

**ONYX MISSION 01 status (2026-12-17 ~20:45 CET, PASS):** step 1 complete — baseline at
`3e6782ad` verified live and recorded (run-ledger "ONYX MISSION 01" section). Kernel #13
running; boot-critical hashes unchanged; runtime overlay applied and now persisted via
`nuxel-camera-native.service`; s5k-cis probe succeeded on 2L4/3P9/3J1 (DFTMUX MCLK gate
`ddbf39c8` effective); 3M3 unbound. Deployed modules correspond to `ddbf39c8`, NOT HEAD:
steps 2–3 must rebuild from `8287fe41`/`3e6782ad` against exact #13 ABI and regenerate
the runtime overlay with the updated `mk_runtime_overlay.py` before any deployment
(mission 02), then bounded rear-RAW first light (mission 03,
`tools/s10plus/camera-first-light.py`) to prove CSIS<->sensor link + DQBUF. Host gates:
14/15 offline tests pass at HEAD (`test_abi` is Linux-only by design). No boot-critical
writes pending; no owner action required yet.

**ONYX MISSION 01 reconfirmation (2026-12-17 ~20:55 CET, ALREADY_VERIFIED):** mission
re-run found step 1 already complete at HEAD `8750e23c` (pushed; PR #126 open/unmerged).
Read-only liveness probe confirms no drift since the audit: kernel #13 still running
(uptime 7h08m, boot ~13:47 CET), persistence service enabled, zero failed units. Steps
2–3 remain the next gate as MISSION 02 (rebuild from HEAD against exact #13 ABI +
regenerate runtime overlay with updated `mk_runtime_overlay.py`); no boot-critical writes
pending and no owner action required yet.

**ONYX MISSION 01 re-verification #2 (2026-12-17 ~21:25 CET, ALREADY_VERIFIED):** second
re-run again found step 1 complete at HEAD `e47d10ce` (pushed; PR #126 open/unmerged,
mergeStateStatus=DIRTY vs main's +2 — rebase before any merge). Read-only liveness probe
confirms no drift: kernel #13 running (uptime 7h37m), persistence service enabled, zero
failed units, overlay blob unchanged. Steps 2–3 remain the next gate as MISSION 02; no
boot-critical writes pending and no owner action required yet.

1. Fetch main and branch, compare camera-specific changes and preserve concurrent subsystem work. Revalidate #13, effective config, exact ABI, active FDT, backups and phone health. No boot-critical writes now.
2. Audit runtime overlay generator and loader: bind to exact baseline FDT and board identity, validate all phandles, resources, endpoints and exclusivity, reject incompatible trees; ensure one-time application, safe failure and lifecycle. Audit shared PHY MMIO ownership and camera_class stub. Do not unload a live overlay with bound consumers.
3. Rear 2L4 first: reconstruct vendor power/reset/pinctrl/clock sequence from pinned source; inspect actual CCF/CAL parent, rate and enable state, physical MCLK if measurable, required OIS/AF rails, voltage and delay constraints. No blind GPIO toggles, arbitrary register writes or regulator voltage guesses. Compare successful vendor sequence with native implementation. Instrument bounded chip-ID transactions and cleanup. Resolve 3M3 mux separately. Rebuild exact-ABI modules, test and repeat. If built-in change truly required, prepare verified rollback and request owner approval for minimal BOOT deployment only; no historical DTBO retries.
4. Verify actual sensor ID, subdev and media graph, RAW10 DQBUF, changing physical chart, stride, timestamps, 300 frames then sustained stream. Repeat for 2L4, 3M3, 3P9, 3J1; implement 4HA native role based on verified hardware. Qualify supported AF/OIS/flash and modes, power cycling and suspend.
5. Native libcamera pipeline and software ISP: real Bayer unpack/demosaic, AE/AWB/AF, tuning, rotation, caps and timestamps. Publish only verified physical camera nodes via PipeWire and standard restricted camera portal; enforce per-app camera/mic consent, revoke and cleanup. No Android HAL, fake frames, private vendor video-node scans or global permissions.
6. In parallel diagnose Software Flathub 401: capture exact failing URL/status and GNOME Software/Flatpak logs (redact credentials), compare system/user remote configuration, official Flathub URL, proxy/authenticator, clock/TLS, AppStream and OSTree endpoints. Test CLI as desktop user and Software separately; repair actual cause in persistent provisioning with tests. Never disable TLS/GPG verification or embed credentials. Install GNOME Snapshot (org.gnome.Snapshot, verify available aarch64 ref) through Software UI, verify installed ref and exported desktop/icon, app drawer launch. CLI diagnostic install alone does not satisfy UI acceptance. Remove only stale GNOME Calls desktop IDs from actual launcher sources/cache and persistent image provisioning; preserve Nuxel Phone and shared telephony services.
7. Test both Nuxel Camera and Snapshot on physical device: preview, lens switching where supported, actual still and >=30s video with microphone consent, moving chart and audible non-private test signal. Inspect files with ffprobe, decode video/audio, verify non-silent audio, changing frames, A/V sync, duration, gallery playback, correct orientation and permissions. If Snapshot lacks audio support in installed version, verify upstream capability and choose an independent GTK Flatpak supporting audio recording as additional acceptance; do not claim silent video is success.
8. Persist verified overlay/module/service ordering with boot identity guard, fail closed, no boot dependency on camera success, rollback and privacy default. Test cold boots, suspend/resume, repeated launches, denied/revoked access, thermal and memory endurance; regression-test GPU, rotation, telephony, audio, NFC, GNSS, USB, fingerprint and network. Keep evidence private; commit code, tests, reproducible build metadata and redacted ledger to existing PR #126. No merge/tag/version bump. Continue through engineering blockers; request precise owner action only when needed. No false PASS.

---

# OPERATION PWN CAM FINAL — agent master execution contract

## Latest priority: BOOT-only gate passed; activate native camera without regressing #7

Read current-state and ledger section 17 first. Do not rebuild/reflash #7 merely because an older section says BUILT. Revalidate exact running build ID, boot/DT hashes using verified live device and actual byte count (empty-input hash in final agent log is invalid); owner-held signed rollback, disk space and current main ancestry. The next boot-critical action is a minimal, independently qualified DTBO activation, not another BOOT trial. Keep existing BOOT and base DTB unchanged unless proven necessary. Verify module ABI/Module.symvers and rebuild updated 2L4 retention-voltage driver and gpio-mux provider (`CONFIG_MUX_GPIO`, `mux-gpio.ko` if module) against #7, plus required deps. Run config gate and negative regression cases; no claim that earlier 51+3 tests cover new changes. Confirm new regulator request succeeds, verify correct dedicated rail and supplier ownership. Finish conditional AF/OIS rails and sequencing, exact adapter pinctrl vs sensor MCLK control with shared clock arbitration, error unwind, firmware hashes, and per-sensor power-off. Do not activate unqualified sensors. 3P9 driver expects 1,027,000,000 Hz while current DT lists 676,000,000/596,000,000: resolve with pinned PLL/setfile and lane/DDR contract, not guesses. Test rear 2L4 first; qualify other lenses in isolated stages and keep 4HA disabled until its real role/driver proven.

Build exact stock base + entry[9] camera candidate, use existing overlay merge/rebuild tools, compare active merged FDT and other DT_TABLE entries byte-for-byte, verify phandles, CSIS resources, regulator providers, ownership, kernel symbols, and actual bootloader-compatible packaging. No no-op DTBO or base replacement. Where possible pre-stage all qualified nodes without powering them and activate by supported reversible mechanism; if static DT is required, request one explicitly authorized TWRP session after all gates and rollback are ready. If another flash is required for hardware-safe staging, explain and document why. Never claim offline S-Boot compatibility proves actual boot. If boot fails, restore verified known-good DTBO and diagnose, not blindly retry. After first DQBUF continue through full plan below. In parallel prepare native ISP packages, permissions, Nuxel GTK/PWA real preview and A/V, and independent GNOME Snapshot through Nuxel Software. Verify installed version audio support; if absent also install a standard GTK camera app supporting mic recording. Independently capture real photo and >=30 s camera+mic video in each; decode files, validate visible motion, intelligible speech, clap sync <=100 ms, and reboot persistence. Do not stop at module load or preview. Owner action only for necessary physical gates. Keep test media and secrets out of Git; PR #126 draft, no merge/tag/version bump.

## Priority continuation from #7 build (2026-12-15; overrides older assumptions)

1. Read the updated current-state and run ledger correction; do not redo the completed baseline/build work, and do not implement a speculative FIMC-only I2C transport. Verify actual I2C clients using sysfs names, driver symlinks, of_node/reg and controller OF parents (no indiscriminate i2cdetect, no device writes). Use the exact rev26 board source CIS nodes and all five vendor i2c_driver registrations; logical sensor_i2c_ch is not an adapter number.
2. Keep the four proven 7-bit bus/address pairs. In the native overlay replace the exact existing CIS node names, not a second node at the same address. Disable conflicting vendor module and actuator owners only after proving dependencies; preserve unrelated EEPROM/charger/SSP/NFC nodes. For first light start with 2L4, and qualify other native cameras independently. 4HA needs its own supported native role/driver and shared-channel arbitration; do not mislabel it as IR.
3. Derive supplies and delays from vendor module power_setpin paths and exact DT regulator names, including shared rails/clock refcounts; explicitly bind each required *-supply. Resolve reset polarity, GPIO mux selection, I2C on/off pinctrl vs sensor MCLK pinctrl, actuator and clock bindings, and CSIS/PHY/DMA mapping. Fix the driver if the board contract differs; do not create dummy supplies, blindly change flags or touch unrelated consumers. Run the new camera-i2c-handoff.py with hash-pinned live merged baseline and candidate, selecting each RGB sensor under test, then existing camera-dt-gate.py, camera-dt-diff.py and release trust gates. The corrected overlay remains NO-GO until these pass and ownership is proven.
4. Use the #6 tree and exact live config as baseline. #7 build already proved six intentional additions; the new --camera build opt-in stages drivers and composes only the proven additive config with the existing default capabilities. Use a case-sensitive Linux host or exact clean native scratch tree; validate real source/patch provenance and config diff, module ABI, image and DT metadata. Do not treat the wrapper's historical pinned base as automatically identical to #6. Preserve current main orientation and zero-copy work. Use current verified rollback copies, owner-signed artifact and readback. BOOT-only first with unchanged DT, then independently qualified DT activation. No flash merely to see whether a guessed DT works.
5. After native first light, execute every remaining section below, including real ISP tuning, permission revocation, Nuxel GTK and PWA capture UI, install GNOME Snapshot through Software (AArch64), and independently test actual photo and video/audio. If Snapshot lacks audio capture in installed version, additionally install an audio-capable GTK/Flatpak client via Software; no silent or post-mux substitutes. Confirm by full decode, streams/timestamps, intelligible mic and clap sync, owner-visible playback and three reboots. Update PR #126 with evidence and leave draft/unmerged until all physical gates pass. No Android userspace, no fabricated frames, no private media or credentials in Git.


Repository: illdynamics/nuxel. Branch: cs/pwn-cam-final. Target: Samsung Galaxy S10+ SM-G975F beyond2lte Exynos9820, historical board rev 26 and kernel 4.14.253. Mission: real integrated cameras working end-to-end on native Nuxel, no Android userspace dependencies. Work from actual current repository and phone, not historical assumptions. Read pwn-cam-final-current-state.md first. Keep unrelated modem/SSP/NFC/GPU work out unless a camera-caused regression demands a minimal fix. No version bump, release tag or merge requested at this stage; push tested changes to existing PR and leave it open for review.

### Power sequencing follow-through
Four reset lines now use active-low descriptor flags based on vendor normal-on/off sequences. Driver rejects missing/disabled explicit supply phandles and active-high reset before driving output. Direct regulator links are staged in DTS; resolve every conditional rail and timing, regulator voltage (especially 2L4 retention), exact 3P9 reset GPIO mapping, adapter pinctrl and GPIO mux ownership before loading drivers. Check vendor driver power_setpin for each SKU and compare exact effective .config. First qualify only 2L4; do not load a multi-sensor graph with incomplete dependencies. Run python3 tools/s10plus/tests/test-camera-handoff.py and existing offline gates; compilation and physical verification of these new edits remain mandatory.

## 0. Authority, safety and persistence

Owner authorizes camera engineering, local host builds, SSH to their own Nuxel, package installation via Software, and foreground camera UI testing. Use existing configured SSH identity (historical target root@10.11.12.99; confirm identity, do not expose keys). Owner must be available for physical lens targets, camera privacy consent, recovery and boot-critical authorization required by repository gates. Never bypass signing, boot validation or hardware safety. Do not install an Android camera HAL, Droidian runtime, libhybris, fake camera, virtual loopback or use webcam as integrated-camera evidence. Do not publish owner firmware, keys, logs containing secrets or private photos/videos; use a neutral test chart and non-identifying audio with owner consent. No changes to EFS/IMEI, EEPROM calibration, bootloader or unrelated partitions. Never guess block devices. Preserve rollback and known-good system.

Work in small reproducible commits. For every failed gate: capture exact command, error, source/config, logs, hypothesis, fix, tests and re-run. Maintain a ledger in pwn-cam-final-current-state.md or separate results log with SOURCE_VERIFIED / OFFLINE_TESTED / BUILT / LIVE_VERIFIED / OWNER_VERIFIED / FAILED / BLOCKED. Do not stop because the next layer is hard. If physical action or verified artifact is needed, complete every independent safe task, request the precise necessary action, and continue after it. Never fabricate PASS or repeatedly attempt a known-crashing operation. No destructive blind retries.

## 1. Reconcile source and establish evidence

git status, git fetch --all --prune, git log and git diff main...HEAD; verify the exact baseline, inspect all remote refs for remaining camera-specific changes (including generic names, path-limited git log/diff). Use patch identity and per-file compare, not ahead count alone. Read pwn/CAMERA_IMPLEMENTATION_LOG.md through Session 7, pwn-cam/99_CAMERA_STATUS_AUDIT.md, pwn-cam/01_PROMPT_00_11_CAMERA_TRUST_AND_FINAL_GATES.md, pwn/CAMERA_DRIVER_ARCHITECTURE.md, CAMERA_LIVE_ACCEPTANCE.md, CAMERA_RECOVERY_AND_ROLLBACK.md, CAMERA_REPRODUCIBLE_BUILD.md, pwn/VERIFIED_PUBLIC_REFERENCES.md, cam-report.md (historical), docs/a52-camera, and actual source. Resolve conflicting historical claims by newest reproducible evidence.

Read-only live baseline: date, model, board/revision, uname, kernel image and config hash, commit/build identity, mounts, boot cmdline, installed Nuxel version, active DT tree, actual boot-chain layout from by-name links and partition sizes, pstore/last_kmsg, dmesg, systemctl failures, compositor/GPU, audio/mic, WiFi, USB/SSH, battery/temperature. Inventory sysfs driver links, video/media nodes and permissions without opening private MFC/FIMC nodes. Use bounded diagnostics; inspect D-state processes. Save baseline with private host timestamps and hashes. Discover TWRP/Download recovery path, confirm working host USB tooling and verified copies of current known-good boot-critical partitions off-device; do not reuse old hardcoded sda12/13/14/31 or hashes. Preserve enough disk and power. Establish that device is healthy before any trial.

## 2. Kernel provenance, build and test

Primary strategy B: native CSIS + sensor + V4L2 + libcamera software ISP. Vendor FIMC-IS2 reached ION QBUF but watchdog at STREAMON; retain as rollback and source reference, not active default. Do NOT replay old capture3 streaming sequence. Only revisit vendor ISP if native route cannot cover a verified capability and a fully reasoned safe native protocol is implemented, never Android HAL.

Use exact pinned downstream kernel source, full patch series (including ABOX 0004, NFC 0007, UDMABUF and current later patches), current known-good config plus additive camera fragment; retain all working features. Make a deterministic build entry point with explicit camera opt-in, no silent replacement of default GPU capability fragment. Integrate drivers/s10-camera-v4l2 into actual scratch kernel Kconfig and Makefile, idempotent and recorded. Validate required CONFIG_MEDIA_CONTROLLER, VIDEO_V4L2_SUBDEV_API, V4L2_FWNODE, VIDEOBUF2_DMA_CONTIG, VIDEO_S10_CAMERA, module symbols, vermagic and dependency order. Build Image + DT artifacts and modules from pinned source; run modpost and strict warnings. Compare effective config to running baseline with intentional delta allowlist. Verify upstream APIs against actual 4.14 tree, not Linux 6.x docs. Test compat media backlink and include guard changes; audit TRY/ACTIVE formats, async notifier lifetime, link frequency, PM refcounts, clocks, reset, IRQ enable/disable race, stream error unwind, queue ownership and locks; validate DMA mapping, address width, stride, planes, frame sequence, IRQ ack and stop. Check s5k table parser bounds/endianness/checksum, modes, exposure/gain, AF actuator controls and regulators. Prove load/unload, failure and retry paths. Add regression tests and source-only CI; no binary-only fixes. Host Linux case-sensitive filesystem (VM if Mac), pinned compiler, no stale /root/kbuild tree. Record source SHA, config, toolchain, modules, artifact hashes.

## 3. DT/DTBO — critical path, no shortcuts

Read live flattened DT and boot-chain images; reproduce stock board overlay selection and container/header/entry table/checksum/padding/phandles. Current staged dtso uses fragment@100 target-path="/" and test hold/clock nodes; past merged DTBO rejected and base-DTB/no-op DTBO triple flash hard-hung. Treat those artifacts as NOT deployable. Reconstruct minimal phandle-targeted change against exact board selection; prefer bootloader-compatible packaging with stock base DTB and unchanged non-camera entries. No blanket disabling of vendor blocks outside conflicting resources. Prove bidirectional endpoints, exact bus addresses, mux/pinctrl, rails, clocks, power domains, MIPI PHY, settle/lane mapping, sensor reset, IRQ, SysMMU/DMA and resource ownership; FIMC and native CSIS must never contend. Check each variant and camera role. Keep fallback vendor configuration reversible. Compare final merged tree to baseline with camera-only semantic delta, verify no change to ABOX/NFC/GPU/USB/touch/display/storage/modem nodes. Run dtc/fdtoverlay with exact inputs and existing camera-dt-gate.py, camera-dt-diff.py, dt-merge-verify.py, verify-boot-image.py, test-camera-offline-gates.py and camera-release-gate.py per their documented CLI. Run negative fixtures and prove unsafe delta rejected. Ensure raw Image and Android boot header v1 packing; verify image sizes against discovered capacity. No base-DTB replacement or no-op overlay trial without independent proof of bootloader acceptance and explicit owner approval. Do not assume Linux overlay application implies Samsung S-Boot compatibility.

Separate kernel-only qualification (unchanged known-good DT, camera inactive) from minimal DT activation; preserve an independently bootable rollback. Signed manifest covers exact candidate bytes, kernel/DT/DTBO, baseline hashes, board and authorized owner action. Use owner-held signing keys, not assistant-generated substitutes. Follow scripts/camera_readback_host.py and repository trust protocol. Flash only the approved minimal artifact set via proven TWRP procedure, verify full readback before reboot. If boot fails: stop trial, collect evidence, restore known-good using current backup and verified mapping with owner physical help; diagnose before next candidate. After each boot verify SSH/UI/touch/audio/NFC/GPU/modem/WiFi/USB and stability beyond former ABOX crash window (at least 5 min idle + active audio). No unsafe retry loops or fastboot assumptions.

## 4. Native first light and full hardware coverage

Prove probe/bind for exact sensor modules; identify I2C chip IDs, power sequencing and runtime firmware load hashes. Reproduce four GPL sensor tables from pinned source; install correct .s5k firmware paths; verify against driver manifest; separate owner-held vendor blobs if needed and validate ABI/legal provenance. No write to EEPROM/OTP, no random register tables. Resolve front depth 4HA vs s5k4h7 nomenclature and module ID from physical/vendor board sources, implement appropriate depth/aux driver and expose correct role rather than pretending it is IR or a full RGB camera.

Use safe bounded native media-ctl/v4l2-ctl or purpose-built capture utility on verified native driver only. Confirm topology and negotiated native RAW10 format, vb2 buffers and physical frame dequeue. Validate frame size/stride/packing, CRC/hash, timestamps, sequence, bytesused, errors, IRQ/DMA and no IOMMU faults. Capture dark vs bright and moving chart, compare changes and decode real Bayer; save local evidence. Start low resolution supported mode, bounded frames, then 300 frames, then sustained stream. Investigate no IRQ, timeout, all-zero frames, stripe/packing errors or kernel faults at first failing layer; fix/retest. Qualify 2L4 rear main, 3M3 tele, 3P9 UW, 3J1 front main, depth/aux separately; enumerate actual supported modes. Implement safe lens switching, focus/exposure/gain, AWB/AE/AF, sensor orientation, mirror, calibration, OIS/dual aperture where hardware supports, torch/flash with safe timing and thermal limits. Feature advertised only if tested; unsupported required hardware keeps full gate open. Do not require depth sensor to masquerade as standard RGB camera; provide appropriate depth capture/API and evidence. Simultaneous capture only where supported and no shared-resource conflict.

## 5. Real libcamera/ISP and camera provider

Pin compatible libcamera version and patches from native comparator, verify actual media graph and pipeline handler binding for beyond2lte; backport missing kernel controls/media API or userspace handler, never assume generic libcamera installation suffices. Implement RAW10 unpack/demosaic, black level, color matrix, AE/AWB, exposure/gain feedback, autofocus, lens tuning, rotation/crop/scaling, conversion to NV12/I420/RGB and timestamps. Use software ISP initially, optimize with GPU/DMA-BUF only after correctness; do not block first light on zero-copy. Benchmark CPU/memory, thermal, frame rate; use bounded queues and backpressure. Prove processed color images with camera-specific chart and motion, not raw dumps alone. Ensure GStreamer libcamerasrc or validated equivalent negotiates actual modes; build native AArch64 packages and dependency manifests. Include libcamera tools, GStreamer PipeWire/GTK and audio/encoder/muxer plugins and required Fedora components.

Create production camera service/provider using only safe native graph, not FIMC first /dev/video* discovery or fixed mmap YUYV. Publish Video/Source nodes with camera media role and stable per-camera identifiers, metadata and correct caps; discover nodes by role/driver/serial and boot-scoped generation, not hardcoded node IDs. Readiness is decoded real-frame evidence with freshness/boot identity, not PLAYING state or file existence. Report separate enumerated/available/streaming/verified/error states. Watch bus errors and node removal, revoke old status, clean all fds and buffers on client death, lock/suspend/stop and service restart. Synthetic VM path only behind explicit test mode, never published as physical on handset. Resolve WirePlumber 99-nuxel-no-v4l2.conf: do not globally turn video-capture on until private MFC/FIMC device scanning is excluded before open. Use filtered/isolated provider or safe policy, preserve required audio and Bluetooth features, verify wpctl responds, no D state, calls and microphone unchanged. Validate both boot and post-resume.

## 6. Standards-compliant camera permission integration

Inspect installed xdg-desktop-portal, PipeWire, WirePlumber versions and actual D-Bus introspection/upstream XML and src/camera.c. Public org.freedesktop.portal.Camera is owned by xdg-desktop-portal; upstream uses restricted PipeWire remote and access dialog/PermissionStore, not arbitrary impl methods. Replace misleading custom impl routing as needed; maintain separate org.nuxel.Camera broker. Never use os.open on Unix socket or return an unrestricted connection; use supported portal API and per-client restricted PipeWire grants, correctly handle Unix FD lifetime. Reconcile canonical Bridge CheckPermission(app_id, camera:capture/preview) with portal permission store and global privacy. Remove production test bypass, insecure bool/string grants and ambiguous fallback stores; authenticate app identity, honor deny/revoke/expiry, no automatic broad permissions. Global block stops active camera/recording or refuses start, revokes node access, clears indicator; unblocking does not silently grant app. Apply analogous mic consent separately, no audio captured when blocked. Test denied/default/corrupt/missing policy, allow once/always, revoke while streaming, app restart, competing clients and direct access restrictions. Existing capture-store fail-closed fix does not enforce hardware itself. Make camera status live and authoritative via trusted provider; never let app-supplied bytes or stale JSON set capture_verified. Test public portal AccessCamera/OpenPipeWireRemote from unprivileged sandbox and ensure only authorized camera nodes are exposed, not mic/screen/other clients.

## 7. Make Nuxel Camera genuinely usable

Complete both existing Nuxel frontends: GTK4 org.nuxel.CameraNative and Camera Gallery PWA. No second incompatible backend or storage database. GTK: real preview via authorized PipeWire/GStreamer; shutter with JPEG encode, video start/stop with timestamped mic stream (PipeWire/Pulse), supported mode/resolution and lens selector, focus/exposure controls, torch, recording timer, truthful status, errors, orientation/mirroring and accessible mobile controls. Implement async bus handling, bounded queues, final EOS/mux flush, file finalization and cancellation. PWA: verify WebKit getUserMedia/MediaRecorder support and real cameras, secure context/permission and mic, track shutdown on hide/lock. If native WebKit camera input cannot work, implement a permission-checked native capture bridge and preview transport, not fake media or insecure localhost endpoint. Persist using canonical Photos/media store; bounded streaming writes for long video instead of giant base64 D-Bus requests, atomic finalization, free-space and quota checks, MIME/content validation and permission gate. Correct gallery thumbnail/EXIF orientation, preview, playback with audio, share/delete; files persist reboot. Update desktop icon/launcher, metainfo, settings/hardware inspector and permission UI to live capability; no stale hardcoded hardware blocked or falsely ready statuses. Existing apps and audio stack remain independent.

## 8. Independent standard camera app via Software

Open Nuxel Software in the visible session; find GNOME Camera (Snapshot, org.gnome.Snapshot, https://apps.gnome.org/Snapshot/ and https://flathub.org/apps/org.gnome.Snapshot). Install stable compatible AArch64 Flatpak through Software, verify AppStream source/runtime/package identity and launch normally. If Software catalogue lacks it, fix legitimate AppStream/Flatpak integration then install through UI; record fallback CLI only for diagnosis. Also test a Fedora RPM GTK camera client if available (Snapshot or Cheese) for unsandboxed interoperability; prefer the independent app's unmodified normal capture path. Verify installed version's video+microphone recording feature, and if Snapshot version cannot record audio, choose a known audio-capable GTK/Flatpak camera client via Software as well; do not substitute silent video or post-mux unrelated audio. No fake node, no flatpak --device=all or host filesystem wildcard, no special root execution. A successful app install/preview is not a recorded-media PASS.

## 9. Physical acceptance matrix (mandatory)

Use neutral test chart with changing text/clock or movement; speak a neutral phrase/clap with consent. For EACH Nuxel native GTK, Nuxel PWA and independent GTK/Flatpak app, exercise rear main and front main at minimum, then all accessible RGB lenses and applicable depth/aux path. Capture still and >=30s video with microphone audio, ideally 60s; independent app must produce its own files through its normal UI. Validate photo via file/identify or equivalent: nonzero dimensions, actual image decode, correct orientation, expected colors, real scene differs between successive frames. Validate video via ffprobe -v error -show_streams -show_format -of json FILE, full ffmpeg decode to null, verify one video and one audio stream, frame timestamps, duration, observed FPS, nonblack nonstatic scene, non-silent intelligible mic audio, no robotic gaps/clipping, visible clap-to-audio sync (target <=100ms, explain measurement), normal playback in gallery/player. No unrelated audio track; owner verifies visible preview and playback. Save private test files on phone and report paths, sha256, media metrics, logs, app ID and lens; do not commit personal media. Record permissions and indicator state throughout.

Repeat 20 open/close, 20 lens switches, 5 photo bursts, 5 start/stop videos, 10min sustained preview and 5min AV recording at supported resolution, lock/unlock, suspend/resume, camera privacy toggle while streaming, denied client, competing apps, app kill and restart, disk-full/error cleanup, at least 3 normal reboots and cold-start. Use safe temperature/battery limits and baseline comparison, no kernel panic, IOMMU fault, uninterruptible tasks, leaked DMA buffers/FDs, persistent rail, audio regression, stale camera node or corrupted files. Verify GPU compositor, phone mic/speaker, calls (owner-approved non-emergency test only), SMS, network, NFC and boot baseline remain healthy. Check thermal/performance at 720p/1080p where supported; record real negotiated mode/FPS rather than require unsupported resolutions. Repeat any failing test after fixing root cause. Capture release-ready build with source-only CI and fresh install rather than relying on live patches.

## 10. Finalization

Maintain detailed final gate table: boot/DT and rollback, module ABI, each sensor, first DQBUF, processed preview, photos, A/V recordings per app/lens, flash/focus/controls, permissions, gallery persistence, endurance, regression, reproducible clean build/packaging. Each PASS needs exact artifact and evidence. If any required gate remains unverified, overall result is PARTIAL/FAILED/BLOCKED, never CAMERA_FULLY_FUNCTIONAL. Work through every actionable blocker, not merely document it; owner-dependent physical tasks should be specific and resume from saved state. Do not declare first light as completion. Update current-state, docs/a52-camera, README/status and deployment/rollback instructions with measured results only. Ensure build/release payload maps include fresh camera binaries, services, policies, firmware generation and package deps without leaking proprietary blobs. Run existing camera/bridge/frontend/portal/DT/boot/release tests, new regressions, shellcheck/pytest and applicable CI. Review git diff --check and camera-only scope. Commit and push cs/pwn-cam-final, update existing PR with test matrix, exact failed/blocked gates if any, recovery instructions and evidence paths. Leave PR unmerged until owner reviews real hardware acceptance. No arbitrary version/tag changes. Finish only when target is genuinely satisfied or a concrete external physical dependency prevents safe further progress.

Reference: upstream camera portal XML https://github.com/flatpak/xdg-desktop-portal/blob/main/data/org.freedesktop.portal.Camera.xml ; libcamera pipeline guide https://docs.libcamera.org/master/guides/pipeline-handler.html ; pinned native comparator and exact-device topology references in pwn/VERIFIED_PUBLIC_REFERENCES.md.

## Mission 02 entry point (recorded by ONYX mission 01 re-run #3, 2026-12-17 21:50 CET)

Verified prerequisites for the rebuild, so mission 02 does not re-derive them:
- Target ABI is proven from `/root/usbc-kernel-candidate/include/generated/utsrelease.h`
  (`4.14.253-g73727632c863-dirty`) — **not** `kernel/release`, which does not exist on device.
  Module.symvers is present; GCC 15.3.1 (Red Hat) aarch64 builds natively there.
- Staging path for camera sources: `/root/usbc-kernel-candidate/drivers/media/platform/s10-camera-v4l2/`
  (repo source lives at `drivers/s10-camera-v4l2/`; `kernel/s10plus/build-kernel.sh --drivers`).
- All three modules must be rebuilt, because every deployed one predates HEAD: s5k-cis.c
  (`3447eeb1` -> `44d6c5d2`), exynos9820-csis.c (`b0fdea70` -> `eff73f26`), s10-dt-overlay.c
  (`003b2896` -> `009cd0e2`). Installed .ko set to replace: s5k-cis, exynos9820-csis,
  s10-dt-overlay (ak7374/mux-core/mux-gpio/s10-isppre-hold unchanged in source but rebuild for
  a single consistent Module.symvers pass).
- Overlay regeneration is required: HEAD `kernel/s10plus/dts/nuxel-camera-v4l2.dtso` (`d1dd2a1c`)
  and `kernel/s10plus/dts/merged/mk_runtime_overlay.py` (`d6fafc1b`) postdate the live blob
  `camera-runtime.dtbo` (`b15248c1…`). Regenerate offline, then qualify before any deploy.
- Host gate baseline to match after changes: `tools/s10plus/tests/test-camera-handoff.py`,
  `test-camera-runtime.py`, `test-camera-first-light.py` = 14 passed / 1 failed (`test_abi`
  needs Linux `<linux/videodev2.h>`; run it on device or under a Linux sysroot).

Carried blockers into mission 02/03: (a) S5K3M3 tele at `6-002d` unbound via subcam-mux;
(b) sensor bind-at-boot persistence is unproven — `nuxel-camera-start` modprobes but never
binds, and dmesg carries no camera lines to confirm boot-time probe; (c) dmesg ring wrap from
max77705 CCIC/SPI spam hides probe evidence — add bounded capture rather than widening it;
(d) rootfs at 92% with only 9.2G free constrains kernel rebuilds and media captures;
(e) load average ~13 unexplained. No boot-critical flash is planned for mission 02: modules +
guarded runtime overlay only, with verified backups and rollback before any deploy.

## MISSION 02 COMPLETE — qualified artifacts for mission 03 (2026-12-17)

Done, so mission 03 must not redo it:
- Modules rebuilt on device from HEAD `6c74bd6b` against #13 ABI. Qualified hashes: s5k-cis
  `b587968b…`, exynos9820-csis `5ef47b24…`, s10-dt-overlay `56d560ca…` (plus ak7374 `30e7dee9`,
  s10-isppre-hold `45bb0da1`). vermagic matches the running kernel; 0 unresolved symbols; 0 build errors.
- **Build invocation to reuse** (the Android-toolchain default breaks modpost):
  `make -C /root/usbc-kernel-candidate M=/root/usbc-kernel-candidate/drivers/media/platform/s10-camera-v4l2 CC=gcc LD=ld OBJDUMP=objdump NM=nm AR=ar STRIP=strip modules`
- Overlays ready at `/root/cam-m02-runtime.dtbo` (all sensors, `f7d0fbaa…`) and
  `/root/cam-m02-runtime-rear.dtbo` (**rear-only**, 3J1 disabled, `5bf9e6e9…`). Regeneration recipe:
  unflatten `/sys/firmware/fdt` (device dtc has no `-O fs`; use `/root/fdt_unflatten.py`) →
  `mk_runtime_overlay.py <dtso> out.dts --live-tree <base dir>` → `dtc -I dts -O dtb -@`.
- Verified clock map for mission 03 probing: rear main 2L4 = CIS_CLK0 **157** + DFTMUX **151**, tele
  3M3 = same, UW 3P9 = 160+154; MCLK must be exactly 26 MHz (driver enforces `-ERANGE`).

Mission 03 plan: deploy the three rebuilt .ko to `/lib/modules/$(uname -r)/extra/` and install the
rear-only blob as `/lib/firmware/camera-runtime.dtbo`, then reboot for a **clean** tree (overlay apply
and `nuxel-camera-runtime` both refuse an already-overlaid tree), modprobe the chain, and run bounded
rear-RAW capture. Rollback: restore from `/root/cam-m02-backup-20261217/` (`ko-installed/*` + original
dtbo). Boot-critical exposure is limited to modules + runtime overlay; **no DTB/DTBO partition flash**.
This swap needs explicit owner approval and a coordinated reboot.

Carried blockers unchanged: 3M3 `6-002d` unbound via subcam-mux; bind-at-boot persistence unproven;
dmesg ring wrap hides probe logs (use bounded capture, not widening); rootfs 92% (9.2G free) constrains
captures; load average ~12 unexplained.

## Mission 02 re-verification (2026-12-18) — ALREADY_VERIFIED at d0d34fe2

No rebuild needed: the mission-02 qualified artifacts are installed on-device and hash-identical to
the ledger table, vermagic matches kernel #13, and live state shows zero drift since the `775640ae`
checkpoint (same boot, modules unloaded, overlay unapplied, manifest empty). Mapping and 26 MHz
enforcement reconfirmed from HEAD sources. Next gate remains MISSION 03 re-run: fix the sensor
entity.links list-init defect (`csis_notify_bound` → `media_create_pad_link` on an uninitialized
link head), rebuild exynos9820-csis (and s5k-cis if touched) against #13, regenerate a non-empty
approval manifest, then guarded activation on a clean boot. Rollback remains `/root/cam-m02-backup-20261217/`.

## Mission 04 COMPLETE — genuine rear-main chip ID proven (2026-12-18 ~02:15 CET)

Acceptance gate met at `0-0010`: model `0x20c4`, revision `0xa102`, confirmed twice by independent routes — the
boot-time kernel log recovered from the persistent journal (`journalctl -k -b 0`, because the dmesg ring wrapped),
and a direct userspace read over `/dev/i2c-0` after resuming the sensor through its own runtime-PM path:
`w2@0x10 0x00 0x00 r2 -> 0x20 0xc4`, `w2@0x10 0x00 0x02 r2 -> 0xa1 0x02`, stable x3, with `0x11`/`0x2d` on bus 0
returning ENXIO (so the ACK is sensor-specific). The setfile header of `s5k2l4.s5k` carries the same two values.

Subdevice registration is proven at graph level by the new bounded tool
`tools/s10plus/camera-media-topology.c`: entity 10 `'s5k2l4 0-0010'`, type `0x00020001` (CAM_SENSOR), one source
pad linked to the CSIS sink pad of entity 1, which in turn links to `'exynos9820-csis capture'`.

**Diagnostic recipe worth reusing.** When probe logs are missing from dmesg, read `journalctl -k -b <boot>`; and
when a userspace I2C read returns EIO on a bound sensor, check `/sys/bus/i2c/devices/<dev>/power/runtime_status`
first — a suspended sensor has MCLK gated and I2C pinctrl in `off_i2c`, so `echo on > …/power/control` is the
correct bounded way to make the bus live again (restore with `auto`).

**Escalation carried to mission 05 (`6-002d` probe path).** The `rear_only` filter at `s5k-cis.c:1054` should return
`-ENODEV` for the 3M3 client, and the installed binary provably contains that branch (disassembly of `s5k_probe`:
`tbz rear_only` → `bl of_device_get_match_data` → `cmp` vs `&s5k2l4_model` → `b.ne` to `-ENODEV`). Yet the same
client produced `-EINVAL` with a pinctrl rollback (`drivers/pinctrl/core.c:1243`) at boot and again on a manual
bind at 01:49:05, while a bind at 02:10:11 was silently rejected. Next experiment: add an entry-point `dev_info`
in `s5k_probe` printing `rear_only`, `of_device_get_match_data(dev)->name`, adapter id and client address; rebuild
natively with the mission-02 invocation, qualify vermagic + sha256, then `rmmod exynos9820-csis s5k_cis` (CSIS
refcount is 0) and re-insmod without a reboot to record which path each of the five clients takes.

Unchanged carried items: `camera-csis@17090000` disabled with compatible `samsung,exynos982-csis`; no boot
persistence (static unit, timer disabled); **capture still unverified**. Reboots this mission 0, flashes 0.

Next gate: MISSION 05 — bounded rear-RAW first light on `video0`/`media0` (S_FMT/QBUF/DQBUF only, no vendor
STREAMON replay), then the escalated probe-path experiment and the two DT defects.


### Astra live reconciliation — 2026-12-18
Kernel #13 remains live over SSH; no modules loaded, runtime service inactive, no media node. Read-only runtime manifest passes clean-state checks. Installed CSIS v7 SHA256 is d12d3f2cc677c8c47ca96dd5282bd671d06585534a5d2721d6c11d0eebfb2bfc, whereas runtime-approved.json requires 87f878ce018be752211274b5f0c86b96afb024b609d84bd9d49a36f8938e35c4. Other manifest fields match. Do not bypass this gate or fabricate approval.

CMA diagnosis corrected: CmaFree=0 is not proof of DMA ownership exhaustion. Debugfs cma-reserved: count=16384, used=11631, maxchunk=4704 pages; crypto and vstream pools report used=0. DMA-BUF lists 178 udmabuf objects totaling 123572224 bytes; ownership by processes remains unresolved. ISPPRE reports off-0; applicability of the hold driver's power-cycle warning to this downstream kernel needs verification before touching registers.

No runtime writes, capture attempts, reboots or flashes in this intervention. Existing source changes preserved. First light remains unverified. Next: audit exact downstream routing and power-domain implementation, qualify corrected module, restore approval-compatible runtime through the existing workflow, then bounded capture. Mission 06 not started.

### MISSION 05 (Astra) — BLOCKED, 2026-12-18
v6 SRAM 0x280, v7 SysMMU + ISPPRE glue (SC_CON2=0), v8 lazy scratch (CMA -ENOMEM fix). Remaining blocker isolated to missing 400 MHz ISPPRE bus parent: `MUX_CLKCMU_ISPPRE_BUS_USER` undefined in `drivers/clk/samsung/clk-exynos9820.c`. Next: enumerate real `clk_get_parent` chain for clock 380; if no 400 MHz parent, register the ISPPRE bus mux/divider and retry; also verify `GATE_IS_ISPPRE_PDP_TOP_DMA` (385) enablement for the 0x170e0000 top block. Reboot/flash +1/0 this intervention.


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


## 2026-12-18 ~17:00 CET — CMA256 final build (owner target, supersedes 128)

Owner selected 256 MiB default CMA instead of the 128 MiB prepared in 4663e148. The 128 MiB
candidate is retained as a sibling artifact but will not be flashed. The 256 MiB build was
produced from the verified `/root/usbc-kernel-candidate` tree (HEAD `73727632c863`) with a
single config delta `CONFIG_CMA_SIZE_MBYTES 64->256` (verified one-line diff via
`config-delta.txt`). Incremental rebuild (`make ARCH=arm64 CROSS_COMPILE= -j8 Image`) reused
the #13 object store; no full clean rebuild. Repacked BOOT via the proven byte-swap: the new
Image swapped into the verified `boot-rollback.img` donor frame (header_version=1, page 2048),
preserving ramdisk/cmdline/append region; byte-diff vs the verified 128 candidate is 35 bytes.

Deployment remains BOOT-only (`sda14`), TWRP `adb` + `dd`, no DTB/DTBO/recovery/EFS/vbmeta
writes. Recovery path: `boot-rollback.img` sha256 `7565422b…` == live sda14. Artifact-specific
owner approval required before flash.


## 2026-12-18 ~17:40 CET — CMA256 EXECUTION COMPLETE

Deployment of the owner-approved CMA256 BOOT candidate is DONE and Mission 06 physical
acceptance has passed. Plan status: all remaining steps completed.

1. [x] Flash `boot-cma256.img` (`7d25e1ff…`) to sda14, readback verify.
2. [x] Reboot into Nuxel #16, confirm CMA 256/352 MiB.
3. [x] Requalify camera runtime baseline (#16), auto-activate on boot.
4. [x] Physical RAW acceptance (1/8/30/120/300 + 10 cycles + 60 s sustained) — gaps=0.
5. [x] Fix capture-stability readout: identified no driver defect; tooling corrected.
6. [x] Reboot persistence + regression verified.
7. [x] Docs updated, PR #126 open/unmerged.

No further implementation work remains for Mission 06. Mission 07 deferred to Flash Thinking.

## First Sight execution plan (fresh session, 2026-12-18 ~22:40 CET)

Carried state re-verified live (see ledger entry). The two hardest blockers (color
pipeline + 401) are solved and re-confirmed. Remaining work is integration + owner-visible.

### Phase A — wire the verified provider end-to-end (headless-verifiable)
1. Deploy repo `nuxel_camera_portal_impl.py` (54ac4a3b) to
   `/usr/libexec/nuxel/nuxel-camera-portal-impl`; verify `IsCameraPresent`/`--selftest`
   reports `present=True` + `exynos9820-csis capture` (not fimc-is).
2. Add an on-demand provider launcher that publishes `org.nuxel.Camera.main` only when
   an authorized foreground camera app opens the portal (bounded, session-scoped,
   fails closed). The provider already handles RAW10->NV12 + capture_photo; wire it
   to /usr/libexec/nuxel and a systemd helper (not root-only manual run).
3. Make bridge `_camera_status_payload()` gate `capture_verified` on a real,
   provider-written verification marker (a genuine decoded frame present), never
   hardcode False and never fabricate True. Keep `privacy_blocked` honest.
4. Verify RAW (120 frames gaps=0) + processed (node published, JPEG) live; browserless.

### Phase B — launcher, icons, stale Calls, Gallery, provisioning
5. Ensure Nuxel Camera + GNOME Camera launcher icons visible; remove stale GNOME Calls
   from on-disk registry + provisioning (bridge already filters it from served list).
6. Confirm Gallery indexes photos from both apps via canonical media_store (already
   wired in bridge CameraCapture); add Snapshot pictures-subdir discovery if needed.

### Phase C — Software install + owner-visible ceremony
7. Install org.gnome.Snapshot via authenticated Nuxel Software (positive/negative auth).
8. Reboot persistence: runtime auto-activate, icons persist, both apps preview+photo.

No boot/flash writes. Controlled reboot only if a clean overlay state is required.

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

## Solar BNE #18 execution state (2026-12-21)

The exact version-gated #18 runtime and approval pair were independently qualified, installed and tied to repository deploy sources. Camera activation, five physical switch leases, five fresh 60-second previews and 25 still capture attempts are complete. Rear-main ten-minute endurance passed the delivered-rate requirement at 29.98 FPS; four ten-minute sensors, strict short-cycle reruns, recovery, native consumer, display and final system regressions remain to execute. The physical scene is dark, so optical calibration and owner-visible colour/motion acceptance remain open; no profile is marked calibrated. Continue independent gates and record actual results in the Mission 12 report. No reboot/flash or GNSS change was issued.

## 2026-12-21 owner override and final-artifact continuation

Normal-light optical calibration is `DEFERRED_BY_OWNER`. The five per-sensor
profiles remain `calibrated:false`; the daylight-only follow-up is
`docs/camera/mission12-daylight-follow-up.md`. No owner action is requested in
the current dark room.

Engineering source now shares one gamma table between native live preview and
the still library; performs aspect-preserving centre crop; checks V4L2 control
readback and bounds AE/AWB; selects and validates per-role profiles; preserves
EXIF Orientation=1 after pixel rotation; and checkpoints/validates private
capture provenance. Installed native ISP and still library are
`e7927f89cd7960412bfe3148518611572a6a86e33aa5d25787f6accd5380fe9f`
and `3de682bec2cae389d5e87f584092e415aafaa26577439c084d3f423a3021bb1d`.
Rollback copies are under `/root/cam-m12-final/rollback/final-userspace/`.

The selected dark-room set is 25/25 logged, unique RAW/JPEG pairs with identity,
BA10/GRBG, dimension, profile, hash and independent decode validation. The
five-eye baseline 600-second results remain version-specific evidence and
must not be cited as final-artifact endurance. A final-artifact 50-cycle run
was started with separate startup and sustained-rate metrics; the last
reachable checkpoint was 33/50, all 33 steady-rate passes. The SSH link then
went down. Once it returns, inspect the checkpoint and camera lease, then
finish remaining cycles, switching/concurrency/recovery, final 600-second
endurance, app/privacy/system regression and health checks without repeating
valid completed work. Do not start Mission 13.

## 2026-12-21 remaining engineering gate

The installed final ISP does not pass sustained GStreamer delivery or unclean
reconnect. The isolated physical comparison in
`docs/camera/mission12-reconnect-escalation.md` implicates GStreamer input
buffer return or its interaction with stock PipeWire: native consumer 29.6 FPS
and zero busy events after three exits, default GStreamer 17.7 FPS and 146
busy events, GStreamer no-pool/copy 24.2 FPS and 57 busy events. Instrument
`gstpipewiresrc` buffer acquire/release and the matching `spa_meta_busy`
reference transitions on the actually linked exported client-node path.
Correct the first mismatched transition, then rerun the six final-artifact
60-second runs, five 600-second runs, reconnect and application compatibility.
Keep the 25 logged dark-room captures as encoding evidence; normal-light
visual calibration is `DEFERRED_BY_OWNER`.

### Recovered final-artifact checkpoint, 2026-12-21

The private 50-cycle checkpoint is complete: all starts delivered frames,
47 steady-rate passes, 44 strict full-window passes, and startup separately
measured at 0.078–0.250 s. The final ISP's rear-main 600 s GStreamer run
delivered 13,736 buffers (22.89 FPS); isolated GStreamer reconnect failed
while native PipeWire reconnect passed. Trace actual GStreamer/PipeWire busy
reference transitions, correct the first mismatch, then rerun the affected
final-artifact endurance, failed cycles, reconnect and app compatibility.
The selected 25 captures and five baseline 600 s tests remain saved; avoid
unnecessary repeats. Daylight-only optics remain `DEFERRED_BY_OWNER`.

## 2026-12-22 — final state: ownership correction integrated and requalified

The reconnect/ownership correction is now permanent and qualified on the final
artifacts (see `docs/camera/mission12-reconnect-escalation.md` and
`docs/camera/mission12-native-image-processing.md`):

- tracked PipeWire patch + installer: `shell/nuxel-camera-portal/pipewire/0001-client-node-retire-dead-consumer-busy.patch`,
  `shell/nuxel-camera-portal/install-pipewire-client-node.sh`;
  installed `libpipewire-module-client-node.so` `743dccca…`;
- final-artifact reconnect 5/5 PASS; buffer-ownership safety + multi-consumer
  PASS; 60 s matrix 5/5 PASS; 50-cycle 50/50 strict+steady PASS; 600 s
  endurance 5/5 PASS (3000 s); 20 directed switching transitions PASS;
  system regressions PASS;
- downstream Mission 13 handover: `docs/camera/mission12-mission13-handover.md`.

Open, physical-access only: `OPTICAL_DAYLIGHT_QUALIFICATION` is
`PENDING_PHYSICAL_LIGHT` (unlit scene, rear-main green mean ~53–62/1023 at
max exposure+gain vs 115 target).  All profiles `calibrated:false`.
`MISSION_12_ENGINEERING_PASS` is established; unconditional `MISSION_12_PASS`
awaits the daylight optical gate.
# Mission 14 continuation gate — 2026-12-24

At 00:09 CET the owner Camera window is still running. Continue this gate
after a normal close; the current source review confirms browser device
enumeration cannot switch the single-role provider, so coordinated switching
needs a guarded backend path and a fresh physical test.

1. Owner closes the existing Camera window so the installed native app can be
   relaunched and the single-role provider can be switched without disrupting
   an active session. Do not restart the owner process remotely.
2. Verify fresh GTK and PWA moving preview, native and browser permission
   denial/revocation, privacy indicator, still JPEG decode, bridge save/list,
   Photos gallery persistence, close/release, and orientation against the
   selected calibration profile. Record actual frame/photo evidence.
3. Implement a coordinated lens-switch path against the qualified single-role
   provider and re-run the five-role matrix. Current PWA `enumerateDevices()`
   fallback cannot switch a provider that advertises only one role; native GTK
   has no lens control yet. Switching restarts the provider service.
4. Finish Mission 14 acceptance only after the above tests pass. Keep PR #126
   open and unmerged, and do not start the next mission.
# Mission 14 continuation — 2026-12-24 00:17 CET

Next: expose qualified provider role switching through a permission-checked bridge/portal operation that coordinates active leases, then wire native GTK and PWA selectors. Verify actual PWA preview, capture, gallery reload, orientation and permission-revocation UI on device. Retest clean release after switching. Keep Mission 12 daylight optical calibration separate. Do not claim Mission 14 PASS until those physical gates have evidence. See latest run-ledger checkpoint.

## 2026-12-24 next gate

Gallery media delivery is corrected and deployed; the bearer-protected byte endpoints passed live hash and authorization probes. Once the owner unlocks the handset, reload Gallery, verify the new service worker and real thumbnail/full-image rendering, then continue the shared five-lens selector and readiness work. Keep Mission 14 blocked until the full physical matrix passes. See `docs/camera/mission14-camera-gallery-acceptance.md`.

## 2026-12-25 — Mission 15 entry

Video + microphone recording implemented for Camera Web (bridge-owned GStreamer
recorder) and GTK Camera (in-app GStreamer pipeline, same codecs).  Next: fix
the GTK long-recording stop, run the 300 s recording, obtain a correlated
physical A/V event (owner clap in front of the camera, or move the stimulus
display fully into frame) to measure offset/drift, then verify Gallery video
playback, the permission/recovery matrix and regressions before claiming
MISSION_15_PASS.

## 2026-12-25 (afternoon) — Mission 15 remaining work result

Implemented and deployed (source == device):
- **GTK long-recording blocker:** same-filesystem staging `/var/lib/nuxel/media/.staging`
  (root:nuxel 0770; provider + tmpfiles) → `CameraCaptureFile` D-Bus (name only)
  → `MediaStore.save_staged` (atomic os.replace, no D-Bus payload, no full-file
  copy); GTK records to `<nonce>.part` → `<nonce>.mp4`, chmod 0640, orphan sweep
  >1 h; auto-stop counted from recording start.  Verified GTK 69.71 s clip.
- **Rear moving-scene videos (GTK app):** rear_main 18.61 s · rear_wide 19.17 s
  (+33.74 s retry) · rear_tele 36.84 s — motion quantified per block, mic audio.
- **Gallery video:** `photos.js directVideoUrl()` (same-origin `?t=` page-token
  URL since WebKitGTK stalls `blob:` video), `api.py` `_stream_media_file`
  HTTP Range for `/gallery/camera-media`, `?t=` accepted for gallery media
  routes with Photos+launcher identity.  Thumbnails/metadata/auth verified.
  Playback starts but stalls partway in the long-lived launcher WebProcess —
  the one remaining functional blocker.
- **Privacy / recovery:** camera & mic deny, restore, live revocation, cancel,
  SIGKILL, recovery recording verified; fixed permission-store ACL after bridge
  persist and stopped in-memory grants resurrecting portal revokes.
- **Deferred_owner_authorized (Mission 17):** A/V offset, 60 s drift, repeated
  ten-combination matrix, exhaustive extended recording, 300 s sustained, final
  performance qualification; Mission 12 daylight optics remains separate.

Next: fix the WebKitGTK media stall in the long-lived launcher process (e.g.
recycle the WebProcess before a Gallery video session, or route playback to the
native player), then Mission 17 qualification (owner-authorized gates).
See `docs/camera/mission15-video-audio-acceptance.md` and the run ledger.


## Mission 21 execution status (2026-12-25)

- [x] Establish live baseline and inspect native GPU/DMA-BUF/ISP/MFC capabilities.
- [x] Implement opt-in Mali-G76/Panfrost GLES2 shader ISP and linear udmabuf DMA-BUF PipeWire publisher with MemFd compatibility offer.
- [x] Qualify EGL DMA-BUF import/export, live DmaBuf vs MemFd negotiation, CPU fallback regression, and direct 20-cycle/G2D/MFC evidence.
- [ ] Complete all five-sensor accelerated physical qualification and named application preview integration.
- [ ] Complete mandatory 60 FPS stop/restart/application/recording matrix against a reproduced historical failure.
- [ ] MFC hardware encoding (blocked: missing qualified `mfc_fw.bin`) and FIMG2D kernel fix (blocked: IOMMU panic).
- Result: `MISSION_21_BLOCKED`; `MISSION_22_READY=NO`.
# Mission 21 next qualification (2026-12-26)

After explicit exclusive handset transfer: build the corrected ISP from this
source, validate UV byte interleaving against the CPU reference on all five
sensors, then compare GPU performance against the existing CPU baseline.
Probe `VIDIOC_EXPBUF` only after MMAP `REQBUFS`, retaining each exported fd
until its consumer releases it; validate one camera at a time, then test GPU
RAW import and synchronization. Do not remove the RAW staging copy before
the import and buffer lifetime are proven. Keep CPU/MemFd default.
Complete the 60 FPS lifecycle matrix and application preview qualification
before changing defaults. FIMG2D remains disabled after the recorded panic;
MFC firmware remains unverified.

# Mission 16 execution status (2026-12-25 → 2026-12-26)

Gates 00–08 of ONYX MISSION 16 (independent Linux camera = org.gnome.Snapshot 51.0
Flatpak, native aarch64 GNOME platform):

- [x] 00 Prerequisites: Mission 15 functional PASS verified; M13/M14 qualification
      preserved; M12 daylight deferred to owner (nighttime execution).
- [x] 01 Recovered Mission 16 BAMs: Snapshot 51.0, native runtime, graphical launch,
      portal camera access, 1920x1080 JPEG, H264 video, mic audio, XDG media dirs,
      session env, WirePlumber recovery — all verified and preserved; no reinstall of
      historical artifacts; Snapshot kept (no unresolved compatibility blocker).
- [x] 02 Nuxtore Software integration: trusted Flathub remote, catalog discovery
      (3176 apps), search via Stevia OSK, AppStream metadata/icon byte-identical,
      architecture/runtime resolution, authentication, install progress, installed-state
      detection, drawer refresh, launcher icon, graphical launch, removal + reinstall
      with media preserved — all through the actual graphical Nuxel Software.
- [x] 03 Standard interfaces: XDG desktop portal (IsCameraPresent/AccessCamera/
      OpenPipeWireRemote), PipeWire camera node org.nuxel.Camera.main, WirePlumber,
      GStreamer stack, mic via Pulse/PipeWire alsa_input.hw_0_13, bwrap sandbox,
      identity org.gnome.Snapshot. No native five-lens selector in Snapshot — Nuxel
      system-level role switching (nuxel-camera-switch@<role>, owner.json verify)
      documented as the actual selection interface; no fork introduced.
- [x] 04 Physical media acceptance: moving preview per sensor, ≥1 JPEG per sensor,
      ≥1 A/V recording per sensor, ≥15 s / 30 s / 60 s durations, real mic sound,
      measured A/V sync (front_aux +0.930/+0.353 s offsets, −0.577 s drift/32.53 s),
      independent decoding, orientation/aspect 1080x1920, clean finalization.
- [x] 05 Gallery/storage: XDG Pictures/Videos nuxel-owned, byte-identical REST serving,
      graphical photo viewing + video playback with audible sound (native mpv path;
      WebKit H264 <video> error → honest fallback), persistence across restart.
- [x] 06 Permissions/lifecycle: P0–P14 battery complete (grant/deny/restore camera+mic,
      live revocation, identity isolation, global disable + privacy indication, 20/20
      cycles, 10/10 SIGKILL recovery, clean mic release, no stale workers).
- [x] 07 Persistence/non-regression: cycle-fix + bridge drop-ins committed and verified
      post-reboot; device==repo hashes verified; M13/M14/M15 regressions run; reboots=2,
      flashes=0; no Android/HAL/libhybris/fake frames/sandbox weakening.
- [x] 08 Finalize: acceptance doc rewritten (MISSION_16_PASS), current-state/plan/ledger
      updated, artifacts+harness committed under tools/s10plus/m16/, SCP commands for
      representative media, private media outside Git, PR #126 open/unmerged.

Result: `MISSION_16_PASS` with post-boot #3 defect cluster documented and escalated;
Mission 12 daylight optical dependencies inherited-unresolved, recorded separately.

## Mission 21 final-finisher continuation

- Qualify the corrected RAW DMA-BUF / MemFd ownership path.
- Renew RAW exports and EGL imports during accelerated idle reacquisition.
- Run graphical, five-sensor, lifecycle, sustained-load and privacy gates with
  exclusive handset ownership.
- Keep M22 hardware encoding and new modes, M12 optics, and later media
  acceptance in their assigned missions.
## 2026-12-26 R4 live checkpoint

The verified `2449fbea` ISP was installed with rollback at `/root/nuxel-camera-rollback/mission21-r4-20261226/`. Fresh DmaBuf delivery works; idle STREAMOFF reacquisition loses the linked PipeWire consumer when a fresh engine generation replaces the node. Next correction: retire GPU work on the EGL-owning thread, close old RAW exports/imports, recreate V4L2 buffers and their imports, and resume the existing published node; prove ten idle cycles before application qualification. Preserve all other M21 gates. Hardware codec gates are `DEFERRED_OUTSIDE_CAMAGEDDON` under R4.

## 2026-12-26 — M21 R5 next step
Fix the MemFd-fallback negotiation (GStreamer `pipewiresrc` 1.4.11 consumer
pool vs producer `PW_STREAM_FLAG_ALLOC_BUFFERS`), then re-qualify GTK/PWA/
Snapshot graphical preview, the Camera Web recorder helper (real MP4+mic
finalize), and the Ctrl-C/SIGKILL MemFd-consumer idle path. DmaBuf 60 FPS,
five sensors, lens switching, lifecycle and 600 s sustained are qualified on
`18d0e5e8…`.

M21 R7 next: inspect producer Format reset and PipeWire link activation after a normal MemFd EOS (A active/NV12, B init/no format on same node and serial), compare DMA-BUF and mixed orders, then apply the smallest proven source fix, deploy with R7 backup, rerun reconnect and affected 18 gates. See target `/tmp/m21-r7-repro-20261226/`.
# R8 continuation — 2026-12-27

Preserve the deployed ISP and GTK hashes recorded in `evidence/mission21-r8/checkpoint.md`. PWA photo session scoping and runtime boot ordering have been corrected and installed. Resume long physical runs only with adequate charging reserve. Recover the missing endurance result by rerunning both 600-second transports; then close the graphical, recording, five-eye, lifecycle, privacy and parity gates against the final artifacts. Short R8 transport checks are evidence for reconnect behavior only. Hardware codecs remain `DEFERRED_OUTSIDE_CAMAGEDDON`.

## 2026-12-27 — Mission 21 R9 final qualification: COMPLETE

R9 closed the remaining physical gates on the installed accelerated stack
(ISP `1068098a`, boot `8959c560`): DMA-BUF 600 s endurance (36500/36500,
59.4 fps), ten genuine PWA Home/reopen cycles after the suspend-ack + per-app
retire fix, per-app camera consent on the MJPEG/recording routes, five-sensor,
20 directed lens edges, Snapshot (MemFd fallback + photo), five recording
cycles, privacy matrix, regression 84/5. Verdict `MISSION_21_COMPLETE=YES`,
18/18 gates, `MISSION_22B_READY=YES`. Ledger:
`docs/camera/mission21-r9-acceptance-ledger.md`. Codecs/FIMG2D remain
`DEFERRED_OUTSIDE_CAMAGEDDON`. Mission 22B not started.


## Mission 22 isolated implementation boundary

The S5K2L4 stock 4032×2268@60 table, firmware and receiver contract are candidate code on `cs/pwn-cam-m22`; complete offline build, reconcile Mission 21, obtain explicit handset handover, then qualify source cadence and lifecycle before enabling applications. Remaining five-sensor source modes, controls and recording capabilities remain functional work, not presumed unsupported.

## Mission 22A completion status (2026-12-26, sessions 5–7)

All independently achievable offline implementation tasks are complete:

- [x] Sixty-one source-backed native modes across all five sensors (5 preserved
      baselines + 56 IMPLEMENTED_OFFLINE), exact stock-derived register tables,
      mode-specific PLL/timing, MIPI lane contracts, RAW10/SGRBG10 receiver
      geometry, PD-tail CSIS configs, MODE_SELECT disambiguation, transactional
      switching with unwind.
- [x] Kernel ABI: forced-vermagic build matches the exact handset release string
      `4.14.253-g73727632c863-dirty`; CRC harness green; module-vs-boot
      classification done (loadable modules + firmware tables; TWRP only as a
      contingency if live CRCs diverge). Live-commit recovery procedure documented
      for M22B read-only retrieval.
- [x] Full-resolution stills: device RAW10 capture → PGM/DNG/RAW16+sidecar with
      exposure/gain readback; DNG encoding byte-for-byte canonical (exiftool
      validated); preview→max-res transactional transitions via MODE_SELECT.
- [x] Hardware controls implemented where source-backed: manual focus (ak7374),
      manual exposure/gain (all sensors), PD_TAIL readback, driver-consumed bursts;
      AE/AWB/flash/torch/HDR/EIS/zoom classified BLOCKED or PROVEN_UNSUPPORTED with
      measured reasons — no fake controls.
- [x] Recording: Mission 15 software baseline preserved; sensor/processed/preview/
      encoded FPS distinguished; codec-limited profiles (4K60) hidden with measured
      reasons; hardware MFC DEFERRED_OUTSIDE_CAMAGEDDON per owner ruling R4.
- [x] M21 GPU path preserved unchanged (V4L2/DMA-BUF/EGL/Panfrost/NV12/PipeWire/
      MemFd/CPU fallback/fence sync); no FIMG2D.
- [x] Offline test sweep: 113 ran / 112 passed / 1 skipped (build-host GStreamer C
      lib) + csis-irq PASS + handoff OK + MFC regression 39/0/0 + CRC pytest 2.
- [x] Deliverables: capability matrix (61 modes), sensor-mode timing doc, kernel
      candidate manifest, hardware-controls doc, M22A offline acceptance, M22B
      physical handover package.

Remaining work is genuinely physical or retrieval-bound: live running-kernel commit
`73727632c863` recovery + CRC comparison (M22B read-only), physical qualification of
the 56 new modes (sustained cadence, CMA at max geometries, 3J1 Bayer-phase alignment,
PDAF tails, known post-boot regressions), gated hardware-control qualification and
recording-profile measurement at the new sensor geometries.

Status: MISSION_22A_OFFLINE_COMPLETE_WITH_DOCUMENTED_BLOCKERS; MISSION_22B_READY=YES.
Overall Mission 22 estimate ~75%. No handset connections, reboots or flashes in M22A.

## M22B R5 execution delta — 2026-12-28

The R4 candidate was deployed and all five baseline regression captures passed. The R5 61-row delta ledger records reused R4 subtests, clean eight-buffer sustained RAW results for 3P9-A13, 4HA-A06 and 3J1-A20, and a clean 2L4-A01 600 s RAW run. Native RAW16/DNG/JPEG files exist for all five sensors, with 50/50 full-resolution DNG capture and baseline return cycles. 3P9-A13 completed an isolated clean 64.471 s GPU/DMA-BUF producer run. Continue exact outstanding gates in `docs/camera/mission22b-r5-delta-ledger.md`: 3M3-A06 source-backed tail geometry, optical and application still checks, remaining physical controls, other new-mode GPU/transport, software recording, application lifecycle and final regressions. Restore the fresh verified rollback if qualification remains blocked.

R5 final checkpoint: corrected DNG CFA metadata passed repeated 50/50 physical
still cycles; 2L4-A08 added a 60 s native high-resolution GPU/DMA-BUF
transport subgate. The video-only 2L4-A01 software path encoded 29.77 fps
because MemFd processing was guarded at 30 fps; 1080p60 recording stays
unavailable. The legacy rollback load order exposed missing shared/front
receivers; the safe five-sensor configuration is the exact R5 CIS/CSIS with
`rear_main_60=N maximum_modes=N`, loaded CIS before CSIS. Five 30-frame
baselines passed, provider idle STREAMOFF verified, exclusive lease released.
Remaining gates and owner-dependent optics/flash/microphone checks stay open;
physical acceptance §11.3–11.6 is authoritative.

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

## M23A offline fifth-eye implementation checkpoint — 2026-12-29

1. Shared schema v2 model remains the only inventory. Generator now carries
   exact 4HA register output geometry, optical evidence all-UNKNOWN, neutral
   Front auxiliary label, front 1× label, hardware-control exclusions, and
   latest B05 module-compatibility gate. Seven setA modes only.
2. Real provider resolves mode IDs from that model and hard-pins geometry and
   MODE_SELECT on the V4L2 boundary; marker/geometry/frame freshness and
   cleanup are isolated under host fixtures. App selectors remain neutral;
   no invented zoom ratio and no mid-record changes. GTK/PWA/bridge roles and
   preference store remain shared.
3. Offline paired optical comparison validates paired metadata and rejects
   invalid/swapped fixtures; physical FOV is never inferred. Physical runner
   is opt-in/dry-run by default with 50/50/20/20/one ≥600 s checklist and
   strict no-mock/no-concatenation counters.
4. Remaining implementation/build action for M23B: obtain isolated Linux
   camera source/modules headers, link CIS/CSIS/DTBO and ARM64 nuxel-isp, verify
   current module ABI/imports, then perform exact physical qualification;
   all handset paths remain UNQUALIFIED. MFC stays
   DEFERRED_OUTSIDE_CAMAGEDDON.

Status: **MISSION_23A_OFFLINE_BLOCKED**; M23B_READY=NO; PHYSICAL_TESTS_RUN=0;
actual handset access count=0. No `MISSION_23_PASS`.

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

## M23B R2 implementation checkpoint (2026-12-29)

Implemented and deployed R2 userspace fixes in GTK (`nuxel_camera_native.py`):
provider-owned PipeWire node wait, explicit GStreamer error propagation, and
no in-process duplicate V4L2 transactional stream while the service owns the
capture node. Fixed missing `os` import in switch adapter. Offline mission23/
24 suites pass. Unchanged: kernel `s5k-cis.ko`, firmware containers, provider
manifest and shared schema-v2 model. Remaining implementation decision is
exposure register-path evidence for 4HA only; no further speculative writes.

## M23B R3 checkpoint (2026-12-29)

No shipped source change in R3; handset-only driver instrumentation (discarded,
approved `d9420550…` restored). Remaining implementation decision is solely
S5K4HA exposure in a **lit** scene: the driver control path is proven
(0x0200 fine + 0x0202 coarse + 0x0104 group hold, 0x0204 gain; readback
correct) — the earlier "unresponsive" verdict was taken in a dark scene
(3J1/2L4 comparators equally flat). Next: owner-lit stationary scene sweep,
then optical coverage pair. Portal+PipeWire and Snapshot PASS; WebRTC
blocked by Chrome environment. **MISSION_23_BLOCKED**, **MISSION_24B_READY=NO**.


## M23B R7 · 2026-12-30 · incomplete

Resume the privacy matrix after owner unlock, then verify both independent
apps and production PWA. Build and test the Firefox listener removal change
with adequate storage. Verify Chrome with an unlocked keyring and actual
permission prompts. Complete affected physical regressions before integration.
See the [R7 checkpoint and gate matrix](docs/camera/mission23b-r7-checkpoint.md).

## M23B R8 · 2026-12-30 · incomplete

Use the R8 evidence for Snapshot recovery. Finish reverse isolation, saved handedness and GUI regressions after unlock. Build the pinned Firefox candidate on Fedora ARM64. Keep integration blocked.
See the [R8 acceptance matrix](docs/camera/mission23b-r8-final-acceptance.md).

## M23B R9 · 2026-12-30 · incomplete

Keep M23B open. Reuse tested isolation, five physical identities and
unaffected R6 endurance. Camera Web f8da3bca is live. Check absolute
saved handedness with an upright reference and qualify the restricted
COSMIC c6484af8 build on an unlocked session. Finish the normal-profile
Chrome matrix after owner keyring setup and Firefox after ff893bef yields
a verified RPM. Recheck affected regressions before integration.
See the [R9 acceptance matrix](docs/camera/mission23b-r9-final-acceptance.md).

## M23B R14 · 2026-12-31

Use the R14 launch command for Chrome WebRTC. The original Chrome invocation
returned NotFoundError before consent. G5 and G6 passed. All six M23B
non-power gates are closed. M18B power qualification remains pending and M12
artistic calibration stays deferred.

See the [R14 acceptance matrix](docs/camera/mission23b-r14-final-acceptance.md) and
[physical handover](docs/camera/mission23b-physical-handover.md#m23b-r14--2026-12-31).
