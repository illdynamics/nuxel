# CAMAGEDDON — Authoritative Current State (single source of truth)

## v1.0.0 — 2026-12-31

The owner cleared release with suspend/resume and physical power-cycle qualification
**DEFERRED_BY_OWNER**. No reboot or cold boot pass is claimed. Earlier release
holds and test instructions below are historical.

M18 orders the approved camera runtime, bounded recovery and provider at startup.
M24A integrates permission checks, mirrored preview and saved media handling,
exposure controls and transactional camera switching across native and web clients.
M24B physical validation remains open. M12 remains deferred and hardware codecs
remain outside camera qualification.


## 2026-12-31 · M18B blocked before power qualification

M23A complete, M23B 6/6 non-power merged in #171. M18A integrated at
33fdfbba. [M18B physical checkpoint](mission18-persistence-acceptance.md) records d8017bb3,
199 focused tests, 10/10 selected files verified and healthy current idle.
Restore verified recovery access, finish launcher, lifecycle and media checks,
then qualify three reboots and one physical cold boot (0/4 so far).
Release held. M24B unstarted, M12 deferred, hardware codecs outside scope.


**2026-12-31 · [M23B R14](mission23b-r14-final-acceptance.md) passed all six non-power gates.** M18B power qualification remains pending. M12 is deferred.

### Historical M22B R11 checkpoint

The M22B physical qualification is **complete on the preserved corrected R9D
kernel** (`4.14.253-g73727632c863-dirty #2`, boot ID `cbfbe345-e691-4050-bc43-3ca294fb8821`,
no reboot/flash/TWRP). All 457/457 RAW gates and 60/60 streamable modes are
qualified (2L4-A00 is ENUM_ONLY by design), the 10-cycle + 60 s + 600 s
CameraPWA recording matrix passed, and production configuration is restored.
The 1080p60 recording path remains unavailable under the MemFd 30 FPS guard and
MFC/FIMG2D remain DEFERRED_OUTSIDE_CAMAGEDDON. See `mission22b-r11-delta-ledger.md`.

This is the single authoritative current-state document for the CAMAGEDDON
camera programme. Historical mission ledgers (`pwn-cam-final-current-state.md`,
`pwn-cam-final-implementation-plan.md`, `pwn-cam-final-run-ledger.md`,
`docs/camera/mission21-r9-acceptance-ledger.md`, per-mission acceptance docs)
are preserved unchanged and remain the detailed evidence record. Where they
disagree, this document + `docs/camera/CAMAGEDDON-CONSOLIDATION-LEDGER.md` win.

## Where the work lives

- **Authoritative baseline:** `main` (after the CAMAGEDDON consolidation merge).
- Consolidation source branch: `cs/camageddon-consolidated`.
- **M22B continuation:** branch `cs/camageddon-m22b-final`, worktree
  `~/x/nuxel-cam-m22b-final`, prompt
  `docs/camera/MISSION-22B-CONTINUATION-PROMPT.md`.
- Original camera branches/worktrees preserved (not deleted):
  `cs/pwn-cam-final` (PR #126 head), `cs/pwn-cam-m22` (M22A + M22B checkpoint),
  `cs/pwn-cam-sherlonq` (research), `cs/pwn-cam-m16`, `cs/m21-finish-offline`.

## One-paragraph status

The camera foundation (M01–M13), M21 GPU/DMA-BUF zero-copy certification (R9
18/18), and the M22A offline 61-mode native S5K sensor stack are all integrated
into `main` through the CAMAGEDDON consolidation. `./camageddon-modes.md`
(SHA-256 `a32f8575…`, 4714 lines) remains the authoritative research; PRE24C §39
is the controlling authorization matrix. **R3 post-reboot physical execution
(2026-12-27 17:51–18:40 CET, boot `7e55a02b…`) is the first real M22B physical
session.** The R5 "forced-vermagic" artifact proved un-deployable (built from a
wrong config: FIMC_IS2=y / OF_DYNAMIC off; the candidate CSIS was a 9-function
stub) and was rebuilt from the pinned f7194 source with the live kernel config.
A genuine M22A defect was found and fixed (PD-tail control CID collision with
V4L2_CID_GAMMA/EXPOSURE, commit `cb7bafc9`). With that: all five baselines and
five candidate modes physically pass (3M3-A00 4032×3024; 2L4-A04 3024×3024,
A06 2016×1134, A07 1504×1504; plus baseline streams 31/62/31/31/25 fps, 0 gaps),
while full-width 4032/4608 and the 2L4 60 fps candidate fail with CSIS
ERR_OVERFLOW_VC (open). The handset was restored to its baseline stack with the
provider active. M22B remains `MISSION_22_BLOCKED` (most of the 56-mode matrix,
lifecycle, stills, controls, recording and app gates are still open). No flash,
TWRP or reboot occurred this run; MFC/FIMG2D remain DEFERRED_OUTSIDE_CAMAGEDDON.

**R4 (2026-12-27 ~20:15 CET, same boot `7e55a02b…`):** CSIS overflow root-caused
and fixed. The 400 MHz ISPPRE bus parent cannot drain a 4032/4608-px CSIS line
(receiver ERR_OVER + ERR_CRC, abort at 16 errors; sram_split ruled out). The
driver now selects the 533 MHz `PLL_SHARED0_DIV4` parent for lines >3024 px and
keeps 400 MHz for ≤3024 (commit `6b9f54f7`). Result: **2L4-A01 4032×2268@60
physically passes** 1/8/30/120/300 frames, 60 s sustained (3600 frames, 0 gaps,
60.06 fps), 20 start/stop cycles, 30↔60 transitions, 60/60 unique frames;
2L4-A02/A08/A03 and 3P9-A00 4608×3456@30 pass; the full sweep is 2L4 11/11,
3P9 14/14, 3J1 19/19, 4HA 7/7, 3M3 8/9. The one open mode is 3M3-A06
1504×1504 (VC1 PDAF tail VRESOL_MISMATCH, isolated). Lifecycle for the other
modes, stills, controls, recording, GPU and app integration remain open;
M22B is still `MISSION_22_BLOCKED`.

## Mission state summary

| Mission | Impl | Offline | Physical | State |
|---|---|---|---|---|
| M01–M13 foundation | 100 | 100 | 100 | complete (preserved) |
| M21 GPU + zero-copy | 100 | 100 | 100 | certified R9 18/18 |
| M22A offline implementation | 100 | 100 | 0 | complete w/ documented blockers |
| M22B physical qualification | 0 | 0 | ~5 new modes + 5 baselines | in progress: R3 CID fix + correct-config rebuild; 4032/4608/60fps overflow open |
| SHERLOCK PRE-24 research | 100 | 100 | n/a | handoff complete (research only) |
| M23 front ultrawide | 0 | 0 | 0 | not started |
| M24 Camera Freedom / UX | 0 | 0 | 0 | not started |
| M12 / M14 / M15 / M16 finishers | ~96 / ~94 / ~97 / ~97 | — | — | historical estimates |
| M17–M20 final acceptance | 0 | 0 | 0 | not started |

Engineering-weighted CAMAGEDDON estimate: **≈ 68–72%**. M22A is ~75% of the
Mission 22 offline scope; M22B is 0% → Mission 22 combined ≈ 37–40%.

## Authoritative documents

- `docs/camera/CAMAGEDDON-CONSOLIDATION-LEDGER.md` — full consolidation record.
- `./camageddon-modes.md` — authoritative sensor research (PRE24/PRE24B/PRE24C).
- `docs/camera/mission22a-offline-acceptance.md` — M22A acceptance.
- `docs/camera/mission22b-physical-handover.md` — M22B handover package.
- `docs/camera/mission22b-physical-acceptance.md` — M22B entry evidence and open gates.
- `docs/camera/mission22-kernel-candidate-manifest.md` — kernel candidate + hashes.
- `docs/camera/mission22-capability-matrix.json` — 61-mode matrix.
- `docs/camera/mission21-r9-acceptance-ledger.md` — M21 certification.
- `docs/camera/MISSION-22B-CONTINUATION-PROMPT.md` — ONYX resume prompt.

## M22B R5 live checkpoint — 2026-12-28

Earlier M22B 0% and wrong-config entries above are historical. The exact R4 candidate (`s5k-cis c329e07d…`, `exynos9820-csis 29bd4fcd…`) was runtime deployed on live kernel #18 with a fresh rollback at `/root/m22b-r5-rollback-20261228T1604/`. All five baselines passed R5 30-frame zero-gap regressions. The three R4 starvation-affected RAW 60 s runs (3P9-A13, 4HA-A06, 3J1-A20) passed with eight buffers. Rear-main A01 passed a 36,000-frame/599.551 s RAW run at 60.04 fps with zero gaps or receiver/DMA errors. Five native RAW16/DNG/JPEG file subgates, 50/50 DNG still capture and baseline return cycles, and five exposure/gain physical response checks passed. New ultrawide A13 completed an isolated 64.471 s 112.0 fps GPU/DMA-BUF producer run with zero gaps/drops/copies; the DMA-BUF client received 6,720 buffers. Full still optics, 3M3-A06 PDAF-tail mismatch, controls, recording and application gates remain open. No reboot or flash. Current evidence: `mission22b-physical-acceptance.md` §11 and `mission22b-r5-delta-ledger.md`.

Final R5 checkpoint: corrected CFA-tag DNG writer passed a second 50/50
physical capture and baseline return cycle set. Isolated 2L4-A08 native
4032x3024→GPU→1920x1080 DMA-BUF transport published 1,461 frames in
60.806 s; 32/32 samples were unique. A video-only 2L4-A01→MemFd→OpenH264
probe encoded 1,927 1080p frames in 64.737 s (29.77 fps); the installed
MemFd guard reduced the 60 fps sensor input to 30 fps output, so 1080p60
recording remains unavailable. Final safe handset state uses the R5 module
hashes with `rear_main_60=N maximum_modes=N`; all five baseline 30-frame
regressions passed after CIS-before-CSIS loading. The normal provider is
active and logged five-second idle STREAMOFF. No test lease, reboot or flash;
§11.6 records exact hashes and logs. M22 remains BLOCKED.

## M22B R6 checkpoint — 2026-12-28

See [R6 delta ledger](mission22b-r6-delta-ledger.md). The MemFd 30 FPS guard is in the production ISP capture loop and remains active. R6 added CPU demosaic timing, compiled the ISP natively, and installed binary SHA-256 `216c862dcedbfb86b9642f051d86099e5b67da03bbc801206ae222c2bca52e75` with the prior binary backed up on the handset. The first two probe setups were rejected by the normal provider lease and the read-only `rear_main_60=N` gate. A guarded CIS-before-CSIS reload then ran a video-only 65-second probe: 3,900 source frames (~60.11 FPS), 1,948 processed (30.0 FPS), 1,947 PipeWire queued and 1,923 encoded (~29.66 FPS). CPU demosaic averaged 21.253 ms/frame before RAW and publication copies; three source gaps were counted. The provider was restored, both high-load gates remain `N`, and idle STREAMOFF was logged. Five post-reload 30-frame baseline regressions passed with zero steady gaps or DMA/receiver errors. No R6 high-FPS, application, or A/V recording qualification is claimed.

---

## Mission 24A (ONYX R2) — offline complete, physical pending M24B

- Branch `cs/pwn-cam-m24` from pinned base `0d54e03c`; batches c2db1f14 →
  fc127f3a → 2e7efcb1 → 406174b0 → 48f3a996 → batch-6 docs/packaging.
- Shared capability model schema v2 (71 modes across five sensors) is now the single
  authoritative runtime inventory for native provider, GTK Camera, PWA Camera and
  the trusted bridge; preference contract schema v1 shared by all surfaces.
- Transactional mode switching: 17 boundaries with deterministic rollback, fault
  injection verified at every boundary; max-still capture restores preview.
- Seven profiles resolve dynamically; owner-pinned rear-ultrawide 3P9-A10
  (2304×1728, native readout 60.04 fps) preserved as the everyday configuration.
- Three independent mirror controls × five cameras; Gallery branding enforced
  (Open Gallery), org.nuxel.Photos internal identity preserved.
- Ten §39 special-purpose MODE_ENUM rows implemented in s5k-cis.c and cross-compiled
  cleanly; .ko packaging pending M24B Linux CI. All physical qualification pending.
- Status: MISSION_24A_OFFLINE_PASS. Details: mission24a-offline-checkpoint.md,
  mission24a-offline-gates.json, mission24b-physical-handover.md.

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


## M23B R7 · 2026-12-30 · incomplete

Build #2 verified loaded. R6 endurance retained. R7 has partial physical
privacy evidence. Production GUI locked, browser video unqualified. M18B
integration remains blocked.
See the [R7 checkpoint and gate matrix](mission23b-r7-checkpoint.md).

## M23B R8 · 2026-12-30 · incomplete

Six groups open. Snapshot recovery and concurrent revocation observed. Camera Web needs graphical retest after HTTP repair. No browser certification.
See the [R8 acceptance matrix](mission23b-r8-final-acceptance.md).

## M23B R10 · 2026-12-30 · incomplete

Entry verification on boot C confirmed branch/HEAD parity, runtime hashes,
original permissions, provider idle and clean STREAMOFF. R10 closed no gate:
the GitHub Actions incident still had Firefox 52828975942 and COSMIC
52833503178 queued, and the handset's own 300 s idle timeout powered the
display off at 23:34 CET (`IDLE_SCREEN_OFF`), locking the session behind a
physical power press and normal owner unlock. COSMIC c6484af8 was re-staged
and hash-verified at `/root/m23b-r10/`. No candidate installed, no reboot.
Five gate groups remain open. See
[R10 acceptance matrix](mission23b-r10-final-acceptance.md) and
[R10 evidence](evidence/m23b-r10/README.md).

## M23B R9 · 2026-12-30 · incomplete

Privacy passed on the tested paths. All five sensors streamed through GTK.
Camera Web f8da3bca saved photos on both front sensors with independent
preview and photo mirroring. Absolute geometry, COSMIC recovery, Firefox,
Chrome and the affected regressions keep five groups open. C 23:03 verified
14 installed files, original permissions, front_main idle and STREAMOFF.
No integration handover.
See the [R9 acceptance matrix](mission23b-r9-final-acceptance.md).

## M23B R14 · 2026-12-31

G5 and G6 passed. All six M23B non-power gates are closed. M18B power
qualification remains pending and M12 artistic calibration stays deferred.

See the [R14 acceptance matrix](mission23b-r14-final-acceptance.md) and
[physical handover](mission23b-physical-handover.md#m23b-r14--2026-12-31).
