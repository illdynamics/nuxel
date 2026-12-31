# CAMAGEDDON — Consolidation Ledger (FLASHBANG, 2026-12-27)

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


Authoritative record of the CAMAGEDDON camera-work consolidation into the
single `main` baseline. Produced by FLASHBANG (worktree exterminator & main
branch unification). Read-only discovery preceded every change.

- Repository: `illdynamics/nuxel`
- Consolidation branch: `cs/camageddon-consolidated`
- Consolidation worktree (during mission): `~/x/nuxel-cam-consolidated`
- Base: `origin/main` @ `432526f0` (Merge PR #139 cs/fix-settings)
- Target device: Samsung Galaxy S10+ SM-G975F / beyond2lte / Exynos 9820 / rev26
- Handset accessed: **NO**. Deployment/flash/reboot/TWRP: **NO**.

---

## 1. Discovered camera worktrees (Git worktree list --porcelain)

All nuxel camera checkouts are registered worktrees of the single common git
directory `/Users/wicked/x/nuxel/.git` (one repository, one object store).

| # | Worktree path | Branch | HEAD at discovery | Dirty | Mission identity |
|---|---|---|---|---|---|
| 1 | `~/x/nuxel` | `main` | `7be90077` | main worktree (3 deleted design docs + untracked notes; unrelated to camera) | primary repo |
| 2 | `~/x/nuxel-cam-final` | `cs/pwn-cam-final` | `8d996d40` | clean | M01–M16 foundation + M21 certified (PR #126 head) |
| 3 | `~/x/nuxel-cam-m16` | `cs/pwn-cam-m16` | `4618c140` | untracked M22A/M22B prompt docs | M16 + M22 prompt records |
| 4 | `~/x/nuxel-cam-m21-offline` | `cs/m21-finish-offline` | `28699638` | untracked `camageddon-modes.md` | M21 offline duplicate (patch-equivalent to `119d8350` in cam-final) |
| 5 | `~/x/nuxel-cam-m22` | `cs/pwn-cam-m22` | `94397f52` | **DIRTY** — M22B prompt, research doc, deferred MFC tooling | **M22A implementation (16 commits)** + M22B partial checkpoint |
| 6 | `~/x/nuxel-cam-sherlonq` | `cs/pwn-cam-sherlonq` | `7be90077` | untracked `camageddon-modes.md` + `pre24*.md` | SHERLOCK PRE24 research (no code commits; branch was == main) |

Out-of-scope worktrees of the same repo (NOT touched, NOT merged):
`nuxel-pwn-ear-final`, `nuxel-pwn-finger-final`, `nuxel-pwn-gnss-final`,
`nuxel-pwn-nfc-final`, `nuxel-pwn-tel-in-final`, `nuxel-pwn-usbc-final`,
`nuxel-beyond1ltexx-release`, `/private/tmp/nuxel-tel-r2-integration`
(detached), `nuxel/.tmp-emu/wenv` (detached emu env).

Independent clones (different repo identity, out of scope): `~/x/nuxel-amp`
(`illdynamics/nuxel-amp`).

## 2. Discovered camera branches

Camera-relevant branches in `illdynamics/nuxel` and their disposition:

| Branch | Tip at consolidation | Unique vs `origin/cs/pwn-cam-final` | Disposition |
|---|---|---|---|
| `cs/pwn-cam-final` | `8d996d40` | base (M01–M16 + M21 certified) | **MERGED** (merge `8f0a273c`) — camera backbone |
| `cs/pwn-cam-m22` | `2860a5ae` (was `94397f52`) | 16 M22A commits + 1 new M22B checkpoint | **MERGED** (merge `61d9f06d`, then `bafddec4`) |
| `cs/pwn-cam-sherlonq` | `d9c6e56f` (was `7be90077`) | research docs only (+ main lineage) | **CHERRY-PICKED** research commit `d9c6e56f` → `c70ec90c` |
| `cs/pwn-cam-m16` | `a9fe1099` (was `4618c140`) | prompt docs only (branch was cam-final + merge) | **PRESERVED** on branch (pushed `origin/cs/pwn-cam-m16`); prompts also in consolidated via cam-m22 merge |
| `cs/m21-finish-offline` | `28699638` | 1 commit, **patch-equivalent** to `119d8350` (in cam-final) | **SUPERSEDED** (equivalent) — preserved, not merged |
| `cs/pwn-cam-m12-final-bam` | `944c1cd8` | 0 unique (ancestor of cam-final) | **INCLUDED** via ancestry |
| `cs/pwn-cam-m12-solar-bne` | `4e0d4579` | 2 commits, patch-equivalent in cam-final | **INCLUDED** (equivalent) |
| `cs/cam` | `21a56e40` | 13 (legacy Strategy-B era, base `4b4e1702`) | **SUPERSEDED** — preserved on branch, not merged |
| `ds/cam` | `1690ae4f` | 11 (early DTBO/driver port, base `4b4e1702`) | **SUPERSEDED** — preserved on branch, not merged |
| `feat/cam` | `414f0b9b` | 1 (README tweak, base `65d619a3`) | **SUPERSEDED** — preserved on branch, not merged |
| `origin/nuxel/r27-camera-gallery` | `6e12ef4e` | 2 prompt-only commits | not a CAMAGEDDON mission (R27) — not merged |

Remote-only legacy/other camera-adjacent branches (`origin/cs/cam`,
`origin/ds/cam`, `origin/feat/cam`) mirror the local branches above.
Camera stashes: `stash@{6}` (`ds/cam` legacy emergency-recovery preserve) —
left untouched (legacy, superseded lineage).

## 3. Recovered uncommitted work (all preserved, nothing discarded)

| Location | Content | Disposition |
|---|---|---|
| `~/x/nuxel-cam-m22` | `22b-onyx-maximum-overdrive-online-finisher.md`, `m22.md`, `camageddon-modes.md`, `pwn/mfc-fw-out/mfc-fw-provenance.json`, `scripts/mission22-extract-mfc-firmware.sh`, `tools/s10plus/mfc/{v4l2_mfc.py,nuxel_mfc_recorder.py}`, `tools/s10plus/tests/test-mission22-mfc.py` | committed `2860a5ae` to `cs/pwn-cam-m22`, pushed; **merged** `bafddec4` into consolidation |
| `~/x/nuxel-cam-m22` | `pwn/mfc-fw-out/mfc_fw.bin` (686 KiB extracted vendor blob) | **EXCLUDED** from git (reproducible from retained `vendor.raw.img` via the extraction script; DEFERRED_OUTSIDE_CAMAGEDDON per R4). Preserved locally at `~/x/local-excluded-evidence/mfc-fw/mfc_fw.bin` (sha256 `e4314a30…`) |
| `~/x/nuxel-cam-sherlonq` | `camageddon-modes.md`, `pre24.md`, `pre24b-…`, `pre24c-final.md`, `pre24c-revised.md`, `pre24c-sherlonq-triangular-laserfocus.md` | committed `d9c6e56f` to `cs/pwn-cam-sherlonq`, pushed; **cherry-picked** `c70ec90c` into consolidation |
| `~/x/nuxel-cam-m16` | `22a-onyx-maximum-overdrive-offline-finisher.md`, `22b-…md`, `m22a.md` | committed `a9fe1099` to `cs/pwn-cam-m16`, pushed (`origin/cs/pwn-cam-m16`) |

Excluded from publication: only the 686 KiB MFC firmware blob (reproducible,
outside CAMAGEDDON scope). No credentials, keys, private media or personal
data were present in any camera worktree's uncommitted set.

## 4. Mission 22A — where it was hiding

- **Worktree:** `~/x/nuxel-cam-m22`
- **Branch:** `cs/pwn-cam-m22` (tip `94397f52`, upstream was mis-set to `cs/pwn-cam-final`)
- **Base:** `39b6ad8a` (M21 shader-ISP) — i.e. branched **before** the later M21
  R1–R9 certification commits, so it was **not** an ancestor of `cs/pwn-cam-final`.
- **Commits (16):** `48237964` `0b1379f0` `fdd19128` `3dce74b1` `d5c6ceea` `1e6cea5a`
  `dff7e26c` `6a37f73a` `c01a4b5a` `d33cc148` `2c7e1f61` `f523a481` `c2bdb6c3`
  `0c943d0a` `530f269c` `94397f52`.
- **Source commits:** 61-mode native S5K stack (5 sensors: 2L4×12, 3P9×14,
  3M3×9, 3J1×19, 4HA×7), source-converted `.s5k` containers, MODE_SELECT + PD-tail
  CSIS contracts, ordered register equivalence audit, forced-vermagic kernel
  candidate manifest, hardware-controls doc, sensor timing doc, rawcap3 still
  extensions, 61-mode test suite, acceptance/handover docs.
- **Offline acceptance:** `MISSION_22A_OFFLINE_COMPLETE_WITH_DOCUMENTED_BLOCKERS`
  (`docs/camera/mission22a-offline-acceptance.md`). Tests actually executed by
  M22A: 113 ran / 112 passed / 1 skipped + csis-irq + handoff + MFC 39/0/0 +
  module-CRC 2 passed. Offline kernel candidate built (forced vermagic
  `4.14.253-g73727632c863-dirty`).
- **M22B inheritance:** M22A did NOT inherit the later M21 R9 commits; the
  consolidation merges both lineages so the consolidated branch has M21 R9
  **and** M22A.
- **Duplicate check:** M22A is not present in `cs/pwn-cam-final` under any other
  hash (cam-final has no `s5k-fw.h` 61-mode tables; the 16 commits are unique).

## 5. Mission 22B progress (recovered, NOT oversold)

- M22B never executed physically. `~/x/nuxel-cam-m22/m22-run.log` ends at
  `MISSION_22_BLOCKED` (M22A session). No M22B deployment, capture or physical
  acceptance exists.
- M22B checkpoint preserved = the controlling prompt
  (`22b-onyx-maximum-overdrive-online-finisher.md`, R4 camera-only scope,
  PRE24B handover clause) + deferred MFC tooling + authoritative research doc.
- M22B outstanding physical gates remain (see §11). `MISSION_22B_READY=YES`
  from M21 R9 means the *M21* stack is ready to start M22B qualification.

## 6. SHERLOCK PRE-24 research — authoritative document

- Four copies found (`nuxel`, `nuxel-cam-m21-offline`, `nuxel-cam-m22`,
  `nuxel-cam-sherlonq/camageddon-modes.md`) — all **byte-identical**, SHA-256
  `a32f85753c9d8824e8121071ba6ecb16e162f3e977c8fe0b0b7a13765018087c`,
  570623 bytes, 4714 lines.
- Authoritative consolidated copy at repo root: `./camageddon-modes.md`
  (same SHA-256). Covers all five sensors (S5K2L4, S5K3P9, S5K3M3, S5K3J1,
  S5K4HA): native modes, resolution/FPS, timing, binning/cropping, RAW/MIPI,
  high-speed, AF/OIS/HDR, EGR/limitations and physically-unresolved items,
  with PRE24B and PRE24C (`pre24c-sherlonq-triangular-laserfocus.md`,
  final authorization matrix).
- `docs/camera/mission22-ordered-register-audit.{md,json}` regenerated to record
  the same hash (4714 lines) — the audit's forensic-document reference.

## 7. Integration order (dependency order preserved; real ancestry)

1. `origin/main` `432526f0` — base (unrelated main work preserved).
2. **M21-certified camera backbone** — merge `origin/cs/pwn-cam-final` (`8d996d40`) → `8f0a273c`.
   Brings M01–M16 foundation, M13 portal, M21 GPU/DMA-BUF/MemFd/PipeWire stack
   and the certified R9 18/18 acceptance (`5dc64040`, `99d8d229`).
3. **M22A offline implementation** — merge `origin/cs/pwn-cam-m22` (`94397f52`) → `61d9f06d`.
   61-mode native S5K stack + register audit + kernel candidate manifest + controls.
4. **M22B pre-qualification checkpoint** — merge `origin/cs/pwn-cam-m22` (`2860a5ae`) → `bafddec4`.
   Prompt + authoritative research doc + deferred MFC tooling.
5. **SHERLOCK PRE24 research** — cherry-pick `d9c6e56f` → `c70ec90c`.
6. **Stale A52 frontend-test fix + regenerated register audit** — final commit (see §8).

Real ancestry: `5dc64040` (M21 R9) and `8d996d40` (cam-final) are ancestors of
the consolidated HEAD. M22A's 16 commits are ancestors via merge `61d9f06d`.

## 8. Conflict resolutions (semantic, not ours/theirs blanket)

Merge 1 (`main` × `cs/pwn-cam-final`) — 5 conflicts:
- `.gitignore` — union (kept main's pwn-finger ignores + cam-final's `.camwork-20261216/`).
- `services/nuxel-s10/bin/nuxel-audio-session.sh` — took cam-final's camera-portal
  WirePlumber DBus-session-bus wiring on top of main's invocation (`bash -n` OK).
- `pwa/nuxel-home/js/app.js` — union: kept main's `NuxelFpGlassOverlay.close()` (fingerprint
  enrollment overlay) **and** cam-final's `_retireCameraPreviewAfterSuspend()` (M21 retire).
- `pwa/nuxel-home/sw.js` — `CACHE_VERSION = 'camageddon-consolidated-1'` (unique for
  combined content; fixes the pre-existing cam-final mismatch).
- `pwa/nuxel-home/manifest.json` — `pwa_version 0.9.90-beta` (main's newer; matches
  `status-bar.js` VERSION), `cache_version camageddon-consolidated-1` (matches sw.js),
  `registry_version 25` (matches merged `app-registry.json` + `apps.js` 25; fixes
  main's 18-vs-23 drift). App registry = cam-final superset (50 apps).

Merge 2 (`consolidation` × `cs/pwn-cam-m22`) — 5 conflicts:
- `tools/kernel-case-collision-fix.sh` — took M22A's APFS-safe `git show HEAD:`
  + `cmp` restore of both `xt_TCPMSS.c` and its UAPI header (supersedes the
  hard-coded-blob cam-final version; `bash -n` OK).
- `tools/s10plus/tests/test-camera-native.py` — union: M22A's `gi`-stubbing AST
  fixture + M21's `role/runtime_generation/frame_ns` authorize assertions
  (matches merged `nuxel_camera_native.py`; 2 tests pass, 1 skip).
- `pwn-cam-final-current-state.md`, `-implementation-plan.md`, `-run-ledger.md`
  — append-only ledgers: union of both sides (HEAD's M21 R4–R8 entries + M22A's
  M22A entries); no content dropped.

Merge 3 (`consolidation` × updated `cs/pwn-cam-m22`) — clean, no conflicts.
Cherry-pick research — clean.

Final commit — stale `tests/a52/test-camera-frontend.py`: 3 source-guard checks
referenced the pre-M15/M21 camera.js API (`selectedDeviceId`, `currentFacing()`,
`'camera','open'`); updated to the current equivalent (bridge-role `state.role`/
`selectRole()`, unified `storage.media-list`/`storage.delete`) — still real
guards, now green. (Pre-existing on cam-final, not a merge regression.)
`docs/camera/mission22-ordered-register-audit.{md,json}` regenerated to the
current authoritative research-doc hash.

## 9. Combined offline qualification (run on the consolidated source)

Kernel build tree: shared pinned Linux4 tree via symlinked
`kernel/s10plus/.build` (gitignored; symlink not committed). ARM64 toolchain
`aarch64-linux-gnu-gcc` (Homebrew); forced `CONFIG_LOCALVERSION=-g73727632c863-dirty`.

| Check | Result |
|---|---|
| `test-camera-offline-gates.py` | **PASS** (52) |
| `test-camera-dt-gate.sh` | **PASS** (52 synthetic; live prompt00 non-verifiable offline) |
| `test-camera-csis-irq.py` | **PASS** (IRQ bounds, W1C, starvation, timestamps, 5-sensor contracts, clock unwind) |
| `test-camera-dtbo-pack.py` | **PASS** (10) |
| `test-camera-first-light.py` | **PASS** (10) |
| `test-camera-handoff.py` | **PASS** (CAMERA_SOURCE_STAGED 6 files, no hardware action) |
| `test-camera-media.py` | **PASS** (5) |
| `test-camera-native.py` | **PASS** (2, 1 skip — GStreamer C lib) |
| `test-camera-rawcap.py` | **PASS** (7) |
| `test-camera-runtime.py` | **PASS** (18) |
| `test-mission22-mode.py` | **PASS** (9; includes register equivalence + MODE_SELECT/PD-tail) |
| `test-mission22-mfc.py` | **PASS** (37, 1 skip — blob excluded, reproducible) |
| `test-camera-module-crc.py` (pytest) | **PASS** (2) |
| `services/nuxel-bridge/test-camera-bridge.py` | **PASS** (0 failures) |
| `services/nuxel-bridge/test-grant-store.py` | **PASS** |
| `services/nuxel-bridge/test-media-store.py` | **PASS** (0 failures) |
| `services/nuxel-portal/test-portal-policy.py` | **PASS** |
| `shell/nuxel-camera-portal/test-camera-provider.py` | **PASS** (14, 4 skip) |
| `tests/a52/test-camera-{frontend,inventory,portal-impl}.py` + `test-portal-contract.py` | **PASS** (frontend fixed) |
| `tests/pwnage97000/test_{portal_protocol,integration_contract}.py` | **PASS** (rc=0) |
| `tools/s10plus/a33/verify-app-registry.py` | **PASS** (51 apps, 0 problems; 1 deferral unrelated) |
| Shell `bash -n` on camera scripts | **PASS** |
| Python `py_compile` on camera/mission22 scripts | **PASS** |
| `git diff --check` | **clean** |
| `verify-kernel-config.py` (live S10+ capability parity) | **PASS** |

**Kernel build (combined camera source):** incremental `make … M=drivers/media/platform/s10-camera-v4l2 modules`
from the consolidated drivers (byte-identical to M22A staged source) →
`MODPOST 4 modules` with **zero undefined symbols**; all four modules carry
vermagic `4.14.253-g73727632c863-dirty SMP preempt mod_unload modversions aarch64`
(handset-exact). Rebuilt module hashes (this build):
`ak7374 31a163d8…`, `exynos9820-csis 6b8d9ce4…`, `s10-isppre-hold b0fd98e8…`,
`s5k-cis 046f825a…`. (M22A's originally-built boot candidate hashes remain in
`docs/camera/mission22-kernel-candidate-manifest.md` and
`docs/camera/mission22a-offline-acceptance.md`.)
Not run here: a full `Image.gz`/dtbs rebuild and the Linux-only `nuxel-isp.c`
PipeWire/EGL native compile (host = macOS, no pipewire/EGL headers). M22A's
recorded full forced-vermagic build (`6a37f73a`) and the M21 R9 on-handset ISP
parity (`1068098a…`) remain the reference build artifacts; the consolidated
tree's drivers are byte-identical to the source they were built from.

**Pre-existing unrelated failures (present on main & cam-final, unchanged):**
`test-boot-surface-contract.py` 2× `penguru` icon `?v=` query-string checks —
not camera.

## 10. Source-branch → consolidation mapping (zero lost BAMs)

| Source branch | Mapping |
|---|---|
| `cs/pwn-cam-final` | merged (`8f0a273c`) — included through merge |
| `cs/pwn-cam-m22` (M22A 16 commits) | merged (`61d9f06d`) — included through merge |
| `cs/pwn-cam-m22` (M22B checkpoint `2860a5ae`) | merged (`bafddec4`) — included through merge |
| `cs/pwn-cam-sherlonq` research commit | cherry-picked (`c70ec90c`) |
| `cs/pwn-cam-m16` prompt commit | included via cam-m22 merge (same docs); branch preserved & pushed |
| `cs/m21-finish-offline` | superseded by equivalent `119d8350` (in cam-final) — preserved |
| `cs/pwn-cam-m12-final-bam` | included through ancestry |
| `cs/pwn-cam-m12-solar-bne` | patch-equivalent in cam-final — included (equivalent) |
| `cs/cam`, `ds/cam`, `feat/cam` | superseded legacy Strategy-B lineages — preserved on branches, not merged |
| `origin/nuxel/r27-camera-gallery` | not a CAMAGEDDON mission (prompt-only) — not merged |

No unexplained missing camera change. Unrelated feature branches
(`cs/pwn-ear-final`, `cs/pwn-usbc-final`, `cs/pwn-tel-in-final`, finger, GNSS,
NFC, btaudio, `feature/beyond1ltexx-release`) were **not** merged.

## 11. Remaining physical qualification (M22B, not claimed here)

- Deploy the forced-vermagic 61-mode module candidate (read-only CRC compare
  against the live `73727632c863` kernel first; one consolidated camera-only
  boot-image contingency if CRCs diverge).
- Physically qualify the 56 new M22A modes (sustained cadence, CMA/DMA at max
  geometry, 3J1 halved-crop Bayer phase, PDAF tail, known post-boot clock/mux
  and front-aux regressions).
- Genuine rear-main 60 FPS processing/recording; 1080p60/4K30/4K60 software
  recording profile qualification (4K60 hidden); hardware MFC deferred outside
  CAMAGEDDON.
- Gated controls: AE/AWB closed loop, flash/torch, OIS (3M3), HDR multi-frame,
  EIS-as-sensor-control — classified BLOCKED/PROVEN_UNSUPPORTED with reasons.
- M21 R9 physical evidence (36500-frame DMA-BUF, 19000-frame MemFd, 5-sensor,
  20 lens edges, lifecycle, privacy) does **not** automatically qualify the
  combined + M22A-modified code — source/runtime parity must be re-established
  in M22B before further physical PASS.

## 12. Mission roadmap (evidence-based; not with inflated consolidation)

| Mission | State | Impl | Offline | Physical | Notes |
|---|---|---|---|---|---|
| M01–M06 native drivers/first light | complete | 100 | 100 | 100 | preserved |
| M07–M10 sensors (wide/tele/front/front-aux) | complete | 100 | 100 | 100 | preserved |
| M11 five-camera switching | complete | 100 | 100 | 100 | preserved |
| M13 camera/mic portal | complete | 100 | 100 | 100 | preserved |
| M21 GPU acceleration + zero-copy | certified | 100 | 100 | 100 | R9 18/18, `5dc64040`/`8d996d40` |
| **M22A offline implementation** | complete w/ documented blockers | 100 | 100 | 0 | 61-mode stack, 56 new modes offline |
| **M22B physical qualification** | **not started (0%)** | 0 | 0 | 0 | prompt + handover preserved |
| **M22 combined (A+B)** | — | ~50 | ~50 | 0 | M22A ≈ 75% of M22 offline scope; M22B 0% → ~37–40% combined (weighted impl+offline+physical) |
| SHERLOCK PRE-24 research handoff | complete (research only) | 100 | 100 | n/a | authoritative `camageddon-modes.md`; NOT physical feature qualification |
| M23 front ultrawide selfie | 0% | 0 | 0 | 0 | not started |
| M24 Camera Freedom / UX | 0% | 0 | 0 | 0 | not started |
| M12 optical calibration | ~96% (historical) | 96 | 96 | ~96 | daylight calibration deferred (M17) |
| M14 Camera+Gallery finisher | ~94% | 94 | 94 | ~94 | historical estimate |
| M15 video+mic finisher | ~97% | 97 | 97 | ~97 | historical estimate |
| M16 independent camera apps | ~97% | 97 | 97 | ~97 | historical |
| M17 full physical media acceptance | 0% | 0 | 0 | 0 | not started |
| M18 persistence/autostart | 0% | 0 | 0 | 0 | not started |
| M19 endurance/system regressions | 0% | 0 | 0 | 0 | not started |
| M20 final packaging/docs/PR | 0% | 0 | 0 | 0 | not started |

Engineering-weighted overall CAMAGEDDON estimate (weighted by engineering
effort, not a simple average): **≈ 68–72%** — completed foundation + M21
certification + M22A offline carry the bulk; remaining weight is dominated by
M22B physical qualification, M23, M24, and the M17–M20 final acceptance gates.
Git consolidation itself does not raise this estimate beyond preserving
existing work.

## 13. Artifacts, PR, main merge, continuation

- Consolidation PR: **#140** `CAMAGEDDON — Consolidated Camera Implementation & Mission 22B Baseline`
  (base `main`, head `cs/camageddon-consolidated`,
  https://github.com/illdynamics/nuxel/pull/140). PR #126 cross-referenced
  (its head `cs/pwn-cam-final` is fully contained in the consolidation; left
  open/preserved, not closed here).
- **Main merge commit = `70bdc31e20c17f6012cc6512a2ea89d57026d380`**
  (history-preserving merge, 2026-12-27T13:34:38Z). Remote `origin/main`
  verified = `70bdc31e`; M22A (`94397f52`), M21 R9 (`5dc64040`), the
  authoritative `camageddon-modes.md`, the M22B checkpoint and the ledger are
  all present in `origin/main`.
- CI on PR #140: `source-gates` PASS and `source and security app gates` PASS
  (after the camera-offline whitespace-check + deploy-mapping + GPU-manifest +
  Nuxtore-catalog integration fixes in `09532338`).
- Clean M22B continuation: branch `cs/camageddon-m22b-final`, worktree
  `~/x/nuxel-cam-m22b-final`, based on the verified new `main`, upstream
  `origin/cs/camageddon-m22b-final`, with the continuation prompt
  `docs/camera/MISSION-22B-CONTINUATION-PROMPT.md`.
- No handset access, no TWRP, no flash, no reboot, no production release.
- Original camera worktrees and branches preserved (nothing deleted).

## M22B physical-entry checkpoint · 2026-12-27 (FLASHBANG)

M22B physical qualification is **BLOCKED** at entry. A bounded read-only USB-SSH entry check
at boot `62b9d790-a2e4-4f3c-81ef-e7caa723411e`, kernel
`4.14.253-g73727632c863-dirty #18`, found an active unowned camera application
and `rear_main` runtime/V4L2 lease; `ssh nuxel-s10` remained unreachable. No
capture, service change, module load, flash, reboot, or source/runtime parity
qualification was attempted. All 56 new modes remain `IMPLEMENTED_OFFLINE` and
physical progress is **0/56**; `MISSION_22_BLOCKED`, `HANDSET_RELEASED=NO`.
See `docs/camera/mission22b-physical-acceptance.md` for current evidence.

## M22B R5 continuation — 2026-12-28

The R4 candidate was runtime deployed under a candidate-specific approval manifest with fresh rollback `/root/m22b-r5-rollback-20261228T1604/`. Five baseline 30-frame regressions, clean eight-buffer 60 s RAW runs on 3P9-A13, 4HA-A06 and 3J1-A20, and a clean 36,000-frame/599.551 s 2L4-A01 RAW run are recorded in physical acceptance §11. Corrected BA10 decode and DNG tags yielded native RAW16/DNG/JPEG files for all five sensors, 50 distinct DNG still captures with 50 clean baseline returns, and physical exposure/gain response on all five. New 3P9-A13 GPU/DMA-BUF transport delivered a clean 112.0 fps producer run for 64.471 s; full application and recording qualification remains open. 3M3-A06 VC1 tail VRESOL mismatch remains unresolved. Historical estimates above are superseded by the 61-row R5 delta ledger. No boot write/reboot/TWRP flash.

R5 final delta: the corrected DNG CFA writer passed a second 50/50 still
capture/return set, and 2L4-A08 passed an isolated 60 s 1920x1080 GPU and
DMA-BUF run. Video-only 2L4-A01→MemFd→OpenH264 encoded 29.77 fps from a
native 60 fps source; 1080p60 recording is not qualified. The legacy rollback
CSIS-first reload failed to create the shared/front receiver nodes; loading
the R5 CIS before CSIS restored all four receivers. Final five baseline
30-frame regressions passed, candidate high-load gates are off, and the normal
provider logged idle STREAMOFF. Full M22 physical and application acceptance
remains open; details in physical acceptance §11.3–11.6.

## M22B R6 checkpoint — 2026-12-28

See [R6 delta ledger](mission22b-r6-delta-ledger.md). The MemFd 30 FPS guard is in the production ISP capture loop and remains active. R6 added CPU demosaic timing, compiled the ISP natively, and installed binary SHA-256 `216c862dcedbfb86b9642f051d86099e5b67da03bbc801206ae222c2bca52e75` with the prior binary backed up on the handset. The first two probe setups were rejected by the normal provider lease and the read-only `rear_main_60=N` gate. A guarded CIS-before-CSIS reload then ran a video-only 65-second probe: 3,900 source frames (~60.11 FPS), 1,948 processed (30.0 FPS), 1,947 PipeWire queued and 1,923 encoded (~29.66 FPS). CPU demosaic averaged 21.253 ms/frame before RAW and publication copies; three source gaps were counted. The provider was restored, both high-load gates remain `N`, and idle STREAMOFF was logged. Five post-reload 30-frame baseline regressions passed with zero steady gaps or DMA/receiver errors. No R6 high-FPS, application, or A/V recording qualification is claimed.


## M23B R7 · 2026-12-30 · incomplete

R7 reconciled the build #2 manifest and deployed permd and WirePlumber
corrections. Direct video teardown observed. Preserve all earlier capture
evidence separately from permission qualification. No new power tests.
See the [R7 checkpoint and gate matrix](mission23b-r7-checkpoint.md).

## M23B R8 · 2026-12-30 · incomplete

8daa71e1 records CLI synchronization and isolation. f1a1f19c adds live preview enforcement. 6039a90a pins the unbuilt Firefox candidate.
See the [R8 acceptance matrix](mission23b-r8-final-acceptance.md).

## M23B R9 · 2026-12-30 · incomplete

R9 runs on cs/pwn-cam-m23 above owner 426062e1. Access policy 3bb0ba39,
role identity 4c502c6f, GTK ea03a04d, Camera Web 6112b8e0 and native
shutdown 50edb1f3 were deployed. f8da3bca fixes saved JPEG reflection,
with physical results in bd35fc51. e428e5f7 records the local COSMIC
build and signed Firefox rollback test. db16607c records read-only
observations. Both external candidates remain unqualified.
See the [R9 acceptance matrix](mission23b-r9-final-acceptance.md).

## M23B R14 · 2026-12-31

From cffa1104, 40da29ed verified keyring and secure startup. 63dcbf2a
enabled Chrome’s WebRTC PipeWire backend and correlated S5K3J1. 65f1c484
verified live revocation, denied retry and S5K4HA recovery. 7b3da6c0
closed G5. R14 closes G6 after the post-boot restoration checks.
All six M23B non-power gates are closed. M18B power qualification
remains pending and M12 artistic calibration stays deferred.

See the [R14 acceptance matrix](mission23b-r14-final-acceptance.md) and
[physical handover](mission23b-physical-handover.md#m23b-r14--2026-12-31).

## M22B R11 checkpoint — 2026-12-29 (FLASHBRAIN, final finisher)

See [R11 delta ledger](mission22b-r11-delta-ledger.md). On the preserved corrected
R9D kernel `4.14.253-g73727632c863-dirty #2` (boot ID `cbfbe345-e691-4050-bc43-3ca294fb8821`,
no reboot, no flash, no TWRP) R11 closed every remaining inherited RAW gate:

- Module-parameter blocker: `rear_main_60`/`maximum_modes` are `module_param(..., 0444)`
  and copied into `modes[].stream_mode` only at probe. A clean reload
  (`stop provider → rmmod exynos9820-csis,s5k-cis → modprobe s5k-cis rear_main_60=1
  maximum_modes=1 → modprobe exynos9820-csis → start runtime/provider`) was used, never forced.
- RAW **457/457** gates, **60/60** streamable modes fully qualified (2L4-A00 ENUM_ONLY excluded by design):
  2L4-A01 `lens_transitions`; 4HA-A06 `cycles_20`,`immediate_restarts_10`,`transitions_30_60`,
  `lens_transitions`; 3M3-A06 all seven gates with the exact R7 CIS/CSIS pair
  (`4d3c3bc3`,`06833864`) — no reset/panic. 3M3-A07 requalified too.
- Recording: bridge `--max-seconds` raised 300→bounded 900 (tracked + deployed
  `fce59b43…`). 10/10 CameraPWA REST lifecycle cycles PASS; 60 s PASS; 600 s PASS
  (599.61 s, 310 MB, VP8 1080p + Opus 48 kHz stereo, 0 decode errors, monotonic PTS).
- Production restored: `rear_main_60=N maximum_modes=N`, baseline modules, five-camera
  switch regression PASS, recording smoke PASS, Wi-Fi/ZeroTier/USB SSH active, no leak.
- M22B completion: every mandatory gate closed; see the R11 ledger for the residual
  out-of-scope items (1080p60 unavailable under the 30 fps guard; MFC/FIMG2D deferred;
  2L4-A00 ENUM_ONLY by design).
