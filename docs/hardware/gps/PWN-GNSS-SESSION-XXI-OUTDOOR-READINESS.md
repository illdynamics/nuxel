# PWN GNSS — Session XXI: the Pike unlock (RF 0x23 normalization) and remaining blockers

Date: 2026-12-18 (Europe/Amsterdam)
Branch: `cs/pwn-gnss-final` (PR #127)
Device: Samsung Galaxy S10+ SM-G975F / beyond2lte / Exynos 9820
GNSS silicon: BCM47752KUB1G, ASIC ID `0x004775B0`
Artifact: vendor `gpsd` SHA-256 `502447386fbf55b7174827d61bb8f5b32d53dcbddba860ab9c79b489e98133fd`
(owner-local `~/nuxel-gnss-artifacts-DTK9/gpsd`, not committed)

- Starting commit: `2d596c2a12fcb3ce81760021e9f2a329f83d3c01`
- Ending commit: see `git log -1` for this document's commit (incremental on 2d596c2a)

## Outcome summary

**Outdoor test is still NOT ready.**  No terminal readiness marker is emitted
(no BAM-A/BAM-B/BAM-RUNNER/BAM-PREFLIGHT/BAM-DEPLOY/ULTIMATE).

This session **resolved the primary RF blocker in evidence**: the vendor
itself normalizes the beyond2lte gps.xml literal `GL_RF_4755_BRCM_EXT_LNA`
(0x23) to `GL_RF_4755_BRCM` (0x22) at the settings / asic-config codec
boundary, so the production path is the **Pike (BCM47752) 0x22 branch**
(family 3, 70 satellites, 3 carriers).  The raw 0x23 enum is *not* handled by
`GlMeSrdAsicConfig::SetRfType`; nothing is hardcoded and no synthetic
substitution was made.

What remains open (exact, unchanged from Session XX except where noted):

1. `GlMeReceiverParametersIfc` object graph is still unresolved.  This session
   mapped the real class: object vtable `0x79dfb0`
   (`GlMeSrdReceiverParameters`), the `GlMeRxParamStd` vtable `0x791580`, the
   `rRxIfc()` lazy adapter (0x475924) that builds the inline
   `GlMeRxParam4755Imp` from the vendor's static default parameter block at
   `0x7916f0`, and the `+0x78` slot (`GetAllCnstlTrkParams`).  The concrete
   `GlMeRxParams` data-model graph is still not constructed, so
   `ProgramReceiverParameters` (0x54ade8) still stops after the 10 genuine
   `Add()` calls at `0x54b33c` (`ldr h14,[x0,#24]` on an unpopulated pointer).
2. CNTIN configuration not resolved.
3. Required acquisition transaction serializers beyond the 2 byte-exact ones
   (`rf_set_frequency_plan`, `sat_init`) not recovered.
4. No start/stop, ACK/NACK, cancellation implementation.
5. Installed handset `nuxel-ssp-bridge` has **zero** GNSS references (pre-GNSS
   lease version, Dec 15 15:38); the repo's GNSS lease/queue bridge is not
   deployed.  Deployment parity is NOT established and not changed.
6. No outdoor runner exists yet.

## The Pike unlock — exact RF 0x23 resolution

The matched gpsd contains three explicit `0x23 -> 0x22` rewrites:

| Site | Address | Instruction evidence |
|---|---|---|
| `GlDbgCodec::Write(GL_RF_TYPE const&)` | `0x2e74f8` @ `0x2e75b0` | `cmp w8,#0x23 ; b.ne ; mov w8,#0x22 ; str` |
| `GlDbgCodec::Read(GL_RF_TYPE&)` | `0x2db0dc` @ `0x2db148` | `cmp w8,#0x23 ; b.ne ; mov w8,#0x22 ; str` |
| `GlPeAsicCfgData::Deserialize` | `0x3e47b0` @ `0x3e491c..0x3e4940` | `ldrb w9,[x20,#12] ; cmp w9,#5 ; ccmp w8,#0x23,#0,cc ; csel w8,w11(0x22),w8,eq ; str [x19,#104]` |

Supporting facts:

- `GL_RF_TYPE` table (0x787620): `GL_RF_4755_BRCM_EXT_LNA` = 0x23,
  `GL_RF_4755_BRCM` = 0x22, `GL_RF_4755_BRCM_1P3V` = 0x24.
- `GlMeSrdAsicConfig::SetRfType` (0x4a6a38) jump table (0x156414 over
  0x12..0x24) routes 0x23 to the "not supported" branch (0x4a6be0) → asic
  family stays 0 (Session XX).  Only 0x22/0x24 select Pike (family 3),
  `GetMaxNumSats`=70, `GetMaxNumCarriers`=3 (Session XX, re-verified this
  session: `probe_rf_type_switch` reproduces `0x23 -> (0,0,0)`,
  `0x22/0x24 -> (3,70,3)`).
- `GlSettingsImpl::ExternalLna()` (0x3890f8): mask `0x2_5550_4c40` over rfType
  0x00..0x22, plus special case rfType==0x22 → `ldrb [x0,#68]` (the LNA mask)
  `& 3`.  For rfType 0x23 it returns 0.  With `MultiCarrLnaMask = L1_EXT_ON`
  (`GpsReadMultiCarrLnaMask` 0x2b4788 → bit 0), the LNA mask is non-zero, so
  `ExternalLna()` is true only on the normalized 0x22 path.
- `GlSettingsImpl::SetLnaMask` (0x3894c0) → `[+68]`;
  `GlMeSrdAsicConfig::SetPikeLnaMask` (0x4ad494) → `[+836]`, `[+23]`.
- There is no *other* normalization in the live chain
  `GlReqSm::SetAsicParams` (0x3a4774 reads settings `[+64]` = RfType) →
  `GlMeSrdUpstreamMgr::SetRfType` (0x541c78) → `GlDineCtrl::SetRfType`
  (0x481304) → `GlMeSrdAsicConfig::SetRfType` (0x4a6a38): the raw settings
  value is passed through; the 0x23→0x22 equivalence is established at the
  serialized-settings / asic-config codec boundary, which is where the
  beyond2lte value actually crosses between the GL settings layer and the
  ASIC config layer.

### Implemented this session (code + tests)

- `tools/s10plus/ssp-runtime/asic_config_tables.py`:
  `RF_4755_BRCM=0x22`, `RF_4755_BRCM_1P3V=0x24`, `RF_4755_BRCM_EXT_LNA=0x23`,
  and `normalize_rf_type_for_config(rf_type, *, pike_flag=0)` mirroring the
  vendor rewrite (0x23 → 0x22 when the guard flag < 5).
- `tools/s10plus/ssp-runtime/acquisition_driver_harness.py`:
  `run_receiver_parameters_real(chip_type="production")` drives the
  beyond2lte path (gps.xml 0x23 normalized to 0x22 → Pike family 3).
- `test_asic_config_tables.py`: `test_rf_type_0x23_normalizes_to_0x22_pike_branch`
  (incl. the `pike_flag` guard).
- `test_acquisition_driver_harness.py`:
  `test_production_rf_normalization_matches_pike_branch` — the production
  (normalized) transaction set equals the Pike (0x22) set and differs from
  the raw 0x23 (family 0) set.

### What "resolved" does and does not mean

`BAM-PIKE: EXACT BEYOND2LTE RF CONFIGURATION RESOLVED` is supported for the
**RF-type selection** (0x23 is an alias for the 0x22 Pike branch; external
LNA comes from the LNA mask on the 0x22 branch).  It does not mean the full
ASIC config graph / acquisition transaction is verified — those remain open
below.  No 70/3 value is hardcoded in the production code path; the harness
derives them by executing the real `SetRfType` on the normalized enum.

## Receiver interface graph — mapped boundary (not resolved)

- `GlMeReceiverParametersIfc` concrete object: `GlMeSrdReceiverParameters`, vtable
  object pointer `0x79dfb0` (slots: +0x10 `GetAllParams`, +0x78
  `GetAllCnstlTrkParams` = 0x4837f0, +0x68 `IsModeSupported`, +0xf8 `GetRxType`,
  ... in interface slot order).
- The `+0x78` call in `ProgramCommonParameters` (0x54b330) is
  `GlMeSrdReceiverParameters::GetAllCnstlTrkParams`, a forwarder:
  `bl 0x475924 (rRxIfc) ; ldr x8,[x0] ; ldr x1,[x8,#0x78] ; br x1`.
- `rRxIfc()` (0x475924) returns `[this+8]` if non-null; otherwise it builds the
  **inline** `GlMeRxParam4755Imp` adapter at `[this+24]` from the vendor's
  static default parameter block at `0x7916f0` (a flat packed param blob; a
  vtable-like pointer `0x791570` is stored at `+24`).  The settings-like object
  at `[this+16]` is queried through vtable slots 0xE0/0xE8/0xF0 (a boolean
  feature predicate: "70 vs 84" log values, not `GlSettingsImpl`'s table).
- `GlMeRxParamStd` (vtable `0x791580`): `[this+8]` → rx-type word (<5),
  `[this+16]` → `GlMeRxParams`-shaped data (`+48` = 0xc8-stride per-constellation
  trk params array; `+32` GetAllParams; `+40` bias struct; ...).
- Remaining gap: constructing the `GlMeRxParams` data-model graph (not
  fabricated).  A synthetic attempt to wire the static `0x7916f0` blob as the
  data struct faults at 0x54b33c (`ldr h14,[x0,#24]`), confirming it is not
  the `GlMeRxParams` layout.  `ProgramReceiverParameters` still emits exactly
  the same 10 genuine Add() calls (method 0x4 sub 0x2 ×1, sub 0x4 ×9) before
  that boundary.

## CNTIN

Not resolved.  `SetCntinConfiguration` (0x4a88b4) → `[+0x38]`,`[+0x3c]`,`[+0x3e]`;
no values recovered; `GlMeSrdCntIn` ctor (0x509090) not driven.

## Verified acquisition transaction sequence

Unchanged from Session XX: 10 genuine `GlMeSrdTransaction::Add()` calls with
the Pike config (JD tm_set_all + 9 × sm_set_all).  No complete sequence, no
start/stop, no ACK/NACK/cancellation implementation.  Two byte-exact
serializers remain (`rf_set_frequency_plan`, `sat_init`).

## Live handset preflight (read-only, 2026-12-18)

- Kernel `4.14.253-g73727632c863-dirty`; boot_id
  `2aefa1e2-8a02-4639-9bfa-dfa291a59711` (fresh boot since Session XX).
- `/run/nuxel-mcu/state.json`: `firmware_loaded: true`,
  `"fresh firmware initialize_mcu ok"`.
- Exactly one `/dev/ttyBCM` + `/dev/bbd_sensor` owner: `nuxel-ssp-bridge`
  PID 12754 (`--no-bringup --verbose --time-sync-trigger ...`), child of
  `nuxel-mcu-supervisor` PID 9861; `fuser` confirms both device nodes held
  only by 12754.
- `owners/sensors.json` lease present under the current boot_id.
- Fresh accelerometer + gyroscope samples confirmed changing over 1 s
  (`accel 3562,77,2049 → 3564,78,2050`; `gyro` changed).
- `/run/nuxel/ssp-06_01/` does **not exist** → no `gnss-owner-authorized`
  marker: authorization gate absent, as required (no outdoor authorization).
- No GNSS acquisition process or lease active.

### Deployment parity (NOT established, unchanged)

- Installed `/usr/libexec/nuxel/nuxel-ssp-bridge` sha256
  `7309aceb8ca62a8299c4f335889337fb7cba55f05d5d1b0fbb3ace221bf02595` (Dec 15
  15:38) — `grep -c gnss` = 0: it predates the GNSS shared-owner lease/queue
  changes (commit 0432f817).  Local repo bridge sha256
  `2d63cb1dfc3ffebb86668960fcfe92fcac0e35af735dfeacc6f223ecf3c22166`.
- Installed `nuxel-mcu-supervisor` sha256
  `9f98ffa0b09ea108c7f7f71cd2aa53803b2c5dbb2a0f7d6217d6c56af7a53d0d` matches
  local `services/nuxel-orientation/nuxel_mcu_supervisor.py`.
- No deployment was performed this session (requires owner approval for the
  service restart; not requested).

## Regression test results

| Suite | Result |
|---|---|
| pytest orientation+gnss+provider+completion+location+policy+maps+mcu | **241 passed** |
| ssp-runtime `make check` (incl. acquisition harness 7 tests, tables 4 tests) | PASS |
| ssp-native `all check` | PASS (8 watchdog; lease 1 skip no host boot_id) |

## Outdoor readiness acceptance matrix

| Item | State |
|---|---|
| ASIC identity (0x004775B0) | PASS (offline config accessor) |
| Exact Samsung RF 0x23 → Pike (0x22) resolution | **PASS** (vendor normalization, this session) |
| External LNA behaviour | PASS via LNA mask on 0x22 branch (`L1_EXT_ON` → mask bit 0) |
| Satellite/carrier capacities (70/3) | PASS from real SetRfType branch (not hardcoded) |
| Receiver parameter interface graph | **FAIL** — boundary mapped, `GlMeRxParams` graph not constructed |
| Clock / CNTIN | clock via FrqPlan PASS; **CNTIN FAIL** |
| Minimum standalone acquisition transaction | **FAIL** — 10 Add() only |
| Byte-exact serializers | 2 (`rf_set_frequency_plan`, `sat_init`) |
| Start/stop/cancellation | **FAIL** |
| ACK/NACK handling | **FAIL** |
| Shared-owner queue integration (repo) | present in repo; **not deployed** |
| Firmware loaded/healthy | PASS (supervisor state, read-only) |
| Exactly one ttyBCM owner | PASS (bridge 12754 only) |
| Fresh sensor samples | PASS (accel + gyro changing) |
| Authorization gate absent | PASS (no `/run/nuxel/ssp-06_01`) |
| Installed component parity | **FAIL** (bridge predates GNSS lease code) |
| Outdoor runner | **FAIL** (does not exist) |
| Raw measurement / nav capture ready | **FAIL** |
| Rollback ready | design only |

## Owner action required

Do **not** go outside yet.  No hardware operation and no deployment were
performed; no authorization is requested in this session.

## Completion estimate

Approximately 72% (RF blocker resolved in evidence; interface graph, CNTIN,
serializers, start/stop, deployment, and runner remain open).  Outdoor test
readiness: **NOT READY**.

## Regulatory / restriction compliance

No fabricated values, no hardware command, no device reset, no rail change,
no second ttyBCM owner, no TWRP/flash, no commit of proprietary artifacts, no
main merge, no version bump, no outdoor acquisition.
