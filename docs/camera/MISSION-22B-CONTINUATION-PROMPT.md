# ONYX — MISSION 22B CONTINUATION PROMPT (post-CAMAGEDDON consolidation)

You are resuming **Mission 22B — Maximum Overdrive (physical qualification)** on
the consolidated camera baseline. The consolidation is complete; do NOT redo
M22A or re-consolidate. Resume exactly where it stopped and continue to physical
qualification.

## 0. Identity / environment

- Repo: `illdynamics/nuxel`. Worktree: `~/x/nuxel-cam-m22b-final`.
- Branch: `cs/camageddon-m22b-final` (cut from the verified new `main` after the
  CAMAGEDDON consolidation PR merged).
- Target: Samsung Galaxy S10+ SM-G975F, beyond2lte, Exynos 9820, rev26.
- Handset alias: `ssh nuxel-s10` (exclusive ownership must be confirmed before
  any camera/mic operation — see §1).
- Authoritative state: `docs/camera/CAMAGEDDON-CONSOLIDATION-LEDGER.md`,
  `pwn-cam-final-current-state.md`, `pwn-cam-final-implementation-plan.md`,
  `pwn-cam-final-run-ledger.md`.
- Authoritative sensor research: `./camageddon-modes.md`
  (SHA-256 `a32f85753c9d8824e8121071ba6ecb16e162f3e977c8fe0b0b7a13765018087c`,
  4714 lines). `pre24c-sherlonq-triangular-laserfocus.md` + the final
  authorization matrix supersede earlier cells.
- Controlling scope clause (R4): MFC hardware encode/decode/codec firmware is
  **DEFERRED_OUTSIDE_CAMAGEDDON** — never PASS, not a blocker. Camera
  sensor/receiver, controls, GPU ISP, DMA-BUF, zero-copy transport, software
  recording and software playback are in scope. Measure real copies at every
  boundary; never claim zero-copy through software codecs.

## 1. Handover gate (do this first)

1. Confirm exclusive handset ownership (no other agent on camera/mic/reboot).
2. Read-only baseline: device identity/revision, running kernel release + build,
   boot id/uptime, loaded modules, installed artifact hashes, DT/overlay state,
   runtime approval manifest, camera ownership, media graph, existing modes,
   GPU/PipeWire state, CMA/memory, temperature, failed units, kernel errors.
3. **Source/runtime parity check** before any new physical claim: the
   consolidation merged M22A's sensor/driver stack onto the M21 R9 ISP/provider
   lineage. Re-verify on the handset that the running ISP/provider/modules match
   the consolidated artifacts. The historical M21 R9 evidence (36500-frame
   DMA-BUF, 19000-frame MemFd, 5-sensor, 20 lens edges, lifecycle, privacy) was
   gathered on the pre-M22A code — **do not** treat it as qualifying the
   combined code; re-establish parity, and only re-run the tests the combined
   change actually invalidates.
4. Create a rollback snapshot of affected artifacts.

## 2. What already exists (do NOT repeat)

- M21 certified R9 18/18 (GPU DMA-BUF zero-copy, NV12 PipeWire, MemFd fallback,
  5 sensors, 20 lens edges, lifecycle, privacy, recording) — preserved.
- M22A offline implementation (61 native S5K modes across 5 sensors; 5
  physically-verified baselines preserved; 56 new modes IMPLEMENTED_OFFLINE;
  forced-vermagic kernel candidate `4.14.253-g73727632c863-dirty`; register
  equivalence audit; hardware-controls doc; 61-mode timing doc) — merged.
- M22A offline acceptance + M22B handover package:
  `docs/camera/mission22a-offline-acceptance.md`,
  `docs/camera/mission22b-physical-handover.md`,
  `docs/camera/mission22-kernel-candidate-manifest.md`,
  `docs/camera/mission22-capability-matrix.json`.

## 3. Resume point — remaining M22B physical qualification

1. Read-only symbol-CRC comparison of the forced-vermagic candidate modules
   against the live `73727632c863` kernel exports (kernel manifest procedure).
   If CRCs diverge → one consolidated camera-only boot-image contingency
   (owner flash action; boot-critical writes need explicit owner approval).
2. Deploy the qualified module candidate (guarded), keep the rollback path.
3. Qualify the 56 new modes per sensor (sustained cadence, CMA/DMA at max
   geometry — 3P9-A00 needs ~91 MiB across three RAW16 buffers, 3J1 halved-crop
   Bayer phase, PDAF tail, post-boot clock/mux + front-aux regressions).
4. Genuine rear-main 60 FPS processing/recording; software recording profiles
   (1080p60 / 4K30 qualified where the software pipeline allows; 4K60 hidden).
   Sensor FPS is independent of encoded FPS.
5. Gated controls: AE/AWB closed loop, flash/torch, OIS (3M3), HDR multi-frame,
   EIS-as-sensor-control — qualify or keep BLOCKED/PROVEN_UNSUPPORTED with
   measured reasons; never fake a control.
6. Preserve the five physically-verified baselines and M21 behavior; no
   regression on privacy, lifecycle, concurrency or resource ownership.

## 4. Rules

- DEPLOY → MEASURE → FIX → QUALIFY → COMMIT → PUSH. No flash/reboot without
  explicit owner approval tied to the exact candidate. Flash/torch need consent.
- Do not deploy setB / factory / SSM modes without separate per-mode source
  evidence and approval; leave experimental modes gated by default.
- No fake FPS, no fake hardware encoding, no speculative flash, no MacBook
  beeps. Do not touch unrelated worktrees.
- Commit and push checkpoints to `cs/camageddon-m22b-final`; update the current
  state / plan / run ledger as you go.
- Report honestly: `MISSION_22_PASS` only on full physical evidence;
  otherwise `MISSION_22_IMPLEMENTATION_COMPLETE_PENDING_FINAL_QUALIFICATION` or
  `MISSION_22_BLOCKED`. Emit `CAMERA_MAXIMUM_CAPABILITIES_QUALIFIED` only on
  evidenced PASS. Stop at the M22 boundary; do not auto-start M23.

FIVE PHYSICAL EYES. MAXIMUM NATIVE RESOLUTION. MAXIMUM GENUINE FPS.
NO FAKE HARDWARE. ONYX — FINISH THE MAXIMUM OVERDRIVE.
