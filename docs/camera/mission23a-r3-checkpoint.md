# M23A R3 — fifth-eye offline finisher checkpoint

Verdict: **MISSION_23A_OFFLINE_PASS** (8/8 offline gates evidenced; physical
qualification remains M23B and is NOT RUN). Handset access count 0,
`PHYSICAL_TESTS_RUN=0`, TWRP flashes 0, reboots 0.

## Delta from R2

- **Kernel build blocker re-audited from full logs**: the R2 failure chain was
  `wl_android.c:12016 -Werror=address` (GCC 15) then a `CONFIG_V4L2_FWNODE`
  downgrade from re-running defconfig after the fragment; the R2 recipe
  fixed both (scratch-tree `BCM4375`/`BCMDHD_PCIE` disable + fragment re-apply).
  Re-running the verifier on the preserved `out3` outputs passes
  `KERNEL_MODULE_ABI_VERIFY_OK` (4 `.ko`, 159 CRC imports, 0 mismatches).
  The generated `Module.symvers`, 4 camera modules and 2 mux modules are reused
  for this unchanged source pin (`manifest: mission23a-r3-build-manifest.md`).
- **`nuxel-isp` genuinely linked for ARM64** (was BLOCKED in R2): real
  AArch64 executable with interpreter, dynamic section and 143 imports
  resolved against the handset's `libpipewire-0.3.so.0/libcrypto.so.3/
  libEGL.so.1/libGLESv2.so.2` sonames; SHA-256
  `36614ec71e26e111e98b33290e9d1de7fd11954bd2fbe072874eabf280d991f8`, 68832 B.
  Build used host-only compile shims for headers absent from the cross sysroot
  (documented provenance caveat; not an object-only result).
- **`nuxel-isp.c` fix**: removed a duplicate `c8i`/`R16` definition introduced
  in R2 and added `#include <errno.h>` so the AArch64 CU compiles cleanly;
  R2 crop-aware 180-degree transform retained.
- **Orientation test rewritten (AESSWYPE exterminated)**:
  `test-mission23a-orientation.py` now has 5 tests: deterministic independent
  geometry table for all 4 corners × 4 rotations × 2 mirrors in portrait AND
  landscape crops; real synthetic RAW through production
  `demosaic_nv12_scaled` with independent single-sample probes; and
  preview/photo/video mirror pipeline independence against production
  `nuxel_camera_native` builders. No self-comparison, no `if False`. Mutation
  check against 4 deliberate faults (mirror off, cw/ccw swap, 180 ignoring
  crop, preview mirror dropped) — each FAILED; restored implementation PASSES.
  Mutation copies were temporary and never committed.
- **Install certification completed**: fresh temporary root (61 files, modes +
  SHA-256 manifest verified, `PREFS_PRESERVED_ON_REINSTALL`,
  `STAGED_MODEL_COUNT=1`, `COMPETING_SCHEMAS=0`, `NO_SOURCE_CHECKOUT_IMPORT`,
  staged model 71 modes, staged GTK import OK). Two real install defects fixed:
  helper modules now mode 0755 (was 0644), native GTK camera installed at
  registry path `/usr/lib/nuxel/nuxel-camera-native/` with helpers beside it.
- **Runtime DTBO**: reference built with `mk_runtime_overlay.py` against a
  synthetic rev26 rail tree (`beyond2lte-rev26-runtime-camera-REFERENCE.dtbo`,
  13102 B, 60 fragments, board/rev identity, CSIS/ISPPRE/subcam-mux nodes
  parseable). Not a device DTBO (S-Boot rejects recompiles; phandles are
  boot-assigned); M23B must run the marked-live-tree recipe.
- **Fifth-eye integrity**: model unchanged (71 modes, schema v2,
  `8d84cbd2…`); A00 ~24 fps historical, A01/A03 candidates armed/gated,
  A06 special gated, B05 blocked; neutral **Front auxiliary** label; optical
  comparator computes isotropic shared-scene coverage, not metadata.
- **Forensic snapshot**: `camageddon-modes.md` unmodified, SHA-256
  `a32f85753c9d8824e8121071ba6ecb16e162f3e977c8fe0b0b7a13765018087c`.

## Final regression sweep (unique tests, host-only)

- M22 mode 10/10 PASS; M23 provider 7, capture 1, wiring 6, optical 6, harness
  2, orientation 5 (was 1 skip; now executes); M24 capability 11, switching
  32, GTK 9, PWA 14; legacy provider 14/14 (the 4 previously skipped GI tests
  run with the host GI shim; 0 skipped); camera runtime 18; module-CRC 10
  checks; DTBO pack 10; camera bridge `0 failure(s)`.
- Unique Python unit tests: 145 PASS, 0 FAIL, 0 ERROR, 0 SKIP (bridge runner
  reports its own 0-failure summary; shell harness dry-run/mock pass).
- `py_compile`, `node --check`, `sh -n` all clean.

## Gates

| Gate | Status | Evidence |
|---|---|---|
| 1 Inventory/source authorization | PASS | §39 matrix model SHA `8d84cbd2…`; snapshot hash verified before/after |
| 2 Capture/mode selection | PASS (offline) | provider/capture tests; physical M23B |
| 3 Production application wiring | PASS (offline) | wiring test 6, GTK/PWA suites; rendered physical M23B |
| 4 Regression tests | PASS | unique 145/145, zero skip |
| 5 Optical comparison | PASS (tool) | 6 optical tests; physical FOV M23B |
| 6 Physical harness prep | PASS | dry-run + mock fixtures; counters disabled |
| 7 Linked build/install/delivery | PASS (offline) | R2 module link + verifier; new ARM64 nuxel-isp; staged install |
| 8 M23B handover | PASS | `mission23b-physical-handover.md` |

## M23B acceptance remains (all NOT RUN)

50 front/front switches (both directions); 50 front/rear switches across all
three rear cameras; 20 preview cycles; 20 genuine auxiliary photos; one
continuous ≥600 s front-aux recording with natural audio; all five camera
regressions; matched optical coverage; third-party camera/portal; privacy and
cleanup; thermal/power/A-V; suspend/resume + authorized reboot. Prerequisites:
operator checkout + handset vermagic/config verification, M22B recovery
isolation, and M24 reconciliation.

## Not committed

The compiled binaries and DTBO reference live in `/tmp/m23a-build` only
(no binaries committed). Owner prompt files `M23A-Offline.md`, `M23A-R2-Flashbang.md`,
`M23B-Online.md`, `m23a-r3.md` remain untracked and unstaged.
