# Mission 24A R3 — SherloNQ Certification Exterminator

Strictly offline surgical certification pass over the M24A R2 checkpoint.
No handset SSH/ADB, no deployment, no TWRP, no reboot, no VM/QEMU, no Docker,
no camera/microphone access.

- Start commit (M24A R2 checkpoint): `b37d6a01d0da4d3c19d6ed17bd89284b5789d619`
- Pinned M22B base: `0d54e03c`
- Branch: `cs/pwn-cam-m24` (no merges)
- Target: Samsung Galaxy S10+ SM-G975F / beyond2lte / Exynos 9820 / rev26
- Forensic document: `camageddon-modes.md` SHA-256
  `a32f85753c9d8824e8121071ba6ecb16e162f3e977c8fe0b0b7a13765018087c`

## R3 commits (all pushed to origin/cs/pwn-cam-m24)

| Batch | Commit | Scope |
|-------|--------|-------|
| 1 | `1b3fa0b2` | kernel modpost/genksyms packaging; production wiring fixes (policy-backed switcher, photo mode, PWA photo/video mirror) |
| 2 | `75fa5295` | actual decoded still + encoded VP8/WebM mirror evidence (40-case matrix) |
| 3 | `1fe18dbf` | capability exposure audit + PreferenceStore fail-closed guard |
| 4 | `3749b2f4` | rollback-failure semantics, preference concurrency, GTK/PWA parity |
| 5 | `d2ed46ed` | reproducible offline packaging of the Camera Freedom runtime |
| 6 | `8537a490` | camera policy bridge-verb contract reconciliation (A52 diag) |

## Initial defects found and corrected (independent evidence)

1. **Kernel module packaging (Boss Fight I).** R2 left MODPOST failing
   (`scripts/mod/modpost: No such file`). Root cause: host tools were never
   built correctly for the macOS arm64 host (missing `elf.h`/uapi `asm/*.h`,
   Linux `stat -c`). R3 built `genksyms` + `modpost` (host), linked the full
   `vmlinux` producing an authoritative `Module.symvers` (9983 symbols), built
   `drivers/mux` (mux-core exports for the sub-camera mux) and packaged all
   four camera `.ko` with **real MODVERSIONS CRCs**. See §Kernel below.
2. **Transactional switcher policy hole.** `_transactional_switch` built a bare
   `TransactionalModeSwitcher` whose permission/privacy/ownership/recording
   defaults are open-for-all test doubles. Added `ProductionPolicy` +
   `build_switcher()` enforcing real permission-grant files, the fail-closed
   privacy document and recording state; GTK now uses it.
3. **Non-selectable modes programmable.** `make_active_config` accepted
   `3P9-A00`/ENUM_ONLY rows if a caller passed them. It now rejects
   `MODE_NOT_SELECTABLE` / preserves `GATE_NOT_ARMED` at validation.
4. **`photo_mode` preference stored but never applied (GTK).** Added
   `_target_photo_mode` + `_capture_photo_mode` (via `capture_max_still`, preview
   restored) into the photo capture path.
5. **PWA saved-photo mirror unused.** `mirror_photo` was saved but never applied
   to saved pixels; `capturePhoto` now mirrors the canvas (canonical provider
   mounting kept separate, no double mirror).
6. **PWA recorded-video mirror unused.** `mirror_video` never reached the bridge
   recorder; the bridge now passes `--mirror-video` to the software VP8
   recording helper (videoflip on the encoded branch only).
7. **PreferenceStore persisted blocked/gated/ENUM_ONLY mode ids.**
   `set_role`/`migrate` now recover any non-selectable mode to `None` under
   unarmed gates (shared model authoritative).
8. **Raw hardware exceptions escaped without rollback.** A non-`SwitchError`
   (e.g. ioctl `OSError`) at a hardware boundary now wraps as `HardwareFault`
   and rolls back deterministically; rollback failure raises `RollbackError`
   and leaves `active` unpublished (no stale active-mode reporting).
9. **PreferenceStore concurrency.** Shared `.tmp-<pid>` name raced
   (`FileNotFoundError`) and read-modify-write could lose updates. Now a store
   lock + unique per-write temp names.
10. **Packaging omissions.** `nuxel_camera_caps.py`, `nuxel_camera_prefs.py`,
    `nuxel_camera_switch.py` and `configs/nuxel/camera/capability-model.json`
    were in no live-payload/rootfs/install map; bridge only resolved modules via
    `NUXEL_CAMERA_REPO`. Added to package-live, deploy-live, rootfs builder,
    install-camera-provider.sh; bridge searches the device layout; PWA manifest
    advertises the new verbs.
11. **Camera policy bridge-verb contract (pre-existing).** A52 diag failed since
    R2: `configs/nuxel/camera/camera.json` omitted `camera.roles` /
    `camera.select-role` declared by the manifest. Reconciled to manifest +
    M24A verbs.

## Kernel module packaging verdict (Boss Fight I)

- Kernel source: `kernel/s10plus/.build/src` @ `f7194c1d15ed` (Linux 4.14.253).
- Cross GCC: `aarch64-linux-gnu-gcc` 15.2.0; host arm64 macOS.
- Host-only shims (zero kernel source bytes changed): `stat -c` → `stat -f %z`,
  cross sysroot `<elf.h>`/uapi `asm/*.h` for HOSTCC. Reproducible script:
  `docs/camera/mission24a-r3-kernel-build.sh`.
- Results: genksyms built; `modpost` built; full `vmlinux` + 9983-symbol
  `Module.symvers`; `drivers/mux/mux-core.ko` (13 exports) built; four camera
  modules MODPOST 4 modules, **zero undefined-symbol warnings**.
- Each `.ko`: ELF64 little-endian AArch64 `REL`. Vermagic
  `4.14.253-gf7194c1d15ed-dirty SMP preempt mod_unload modversions aarch64`
  (matches the vmlinux release). `s5k-cis.ko` `depends=mux-core`; CRC imports
  verified against authoritative tables (ak7374=37, exynos9820-csis=32,
  s10-isppre-hold=7, s5k-cis=83 — 159 CRCs, 0 mismatches).
- Verifier: `tools/s10plus/verify-kernel-modules.py`; regression
  `test-kernel-module-verify.py` (6).
- SHA-256 (see `mission24a-r3-kernel-packaging.log`): s5k-cis.ko
  `3100c6e68050fc980613a70cb8225cae3593f47093740eff6e691484988d4fac`, etc.
- MODULE_PACKAGING = PASS. Physical load/insmod + CMA/DMA-BUF remain M24B.

## Capability exposure verdict (Boss Fight IV)

Independent audit (`test-mission24a-r3-exposure.py`): 71 entries; 50 exposed
(`STREAM_ORDINARY` only), 20 gated (`rear_main_60` / `maximum_modes`), 1
ENUM_ONLY (`2L4-A00`); 5 qualified / 45 pending requalification / 21 implemented
pending physical. Ten special MODE_ENUM rows all gated; `3M3-A06` preserved
(EXISTING_PENDING_REQUALIFICATION); `4HA-A06` gated; `4HA-B05` setB blocked and
absent. Every blocked config fails safely through GTK stream options, profile
resolution, restored preference migration, transaction switch, and the PWA JS
resolver (node-driven). UNAUTHORIZED_MODE_EXPOSURE = 0.

## Mirror media evidence (Boss Fight III)

`tools/s10plus/tests/mission24a-r3-mirror-media.py` runs the production
pipeline builders with the hardware source swapped for deterministic asymmetric
fixtures, encodes real JPEG stills and a real VP8/Opus WebM, then decodes with
PIL / ffmpeg / ffprobe. Full 5-role × 8-combination matrix: **40/40 PASS**
(preview + photo stills and video). Evidence:
`docs/camera/mission24a-r3-mirror-matrix.json`,
`docs/camera/mission24a-r3-mirror-media.md`.

## GTK/PWA parity + switching + preferences (Boss Fights V)

- `test-mission24a-r3-parity.py`: Python vs JS resolver equality across
  5 roles × 7 profiles × 4 gate states + mirror defaults/support; branding and
  internal-id parity; unsupported slow-motion consistency.
- `test-mission24a-r3-transactional.py`: rollback-failure injection (2
  boundaries), repeated/conflicting requests, client revocation, service
  restart recovery, reacquisition after failure, max-still preview restoration;
  preference integrity across 7 profiles, obsolete/blocked stored ids, missing
  model, concurrent writes.

## Packaging verdict (Boss Fight VI)

`test-mission24a-r3-packaging.py`: isolated temp-root staged install verifies
source-to-install SHA-256 identity, byte-identical shared model (canonical =
PWA bundle), device-layout import resolution, repeatability, and no
prompts/forensic docs in the packaged set.

## Test accounting (recalculated from actual execution, no inflation)

Unique automated pytest tests in `tools/s10plus/tests` (all pass, `-q`):
264 passed. Per-suite collection: dtbo-pack 10, first-light 10, handoff 3,
media 5, module-crc 2, native 3, offline-gates 52, rawcap 7, runtime 21,
kernel-module-verify 6, mission22-mfc 8, mission22-mode 10, capability 11,
gtk 17, mirror-media 7, pwa 17, r3-exposure 13, r3-packaging 8, r3-parity 6,
r3-transactional 16, switching 32. (`test-camera-csis-irq.py` collects 0;
device-only harnesses not run.)

Non-pytest suites (custom runners, all 0 failures): bridge media-store 21
checks, camera-bridge 34, security-g0 67, grant-store 13; a52 frontend 17,
inventory 7, portal-impl 11, portal-contract 9; dt-gate synthetic PASS;
fixtures regenerate with zero drift. `tests/a52/run-all.sh` ALL PASS.

## Remaining physical / M24B dependency

Kernel module load + boot, DMA-BUF/fence kernel cleanup, real sensor cadence,
CSI errors, exposure/AF/PDAF/OIS, GPU ISP, A/V sync and all physical gates
remain M24B. Final M22B/M23 reconciliation belongs to M24B.
