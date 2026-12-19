# PWN GNSS — Session XX: pre-acquisition blockers & outdoor-readiness assessment

Date: 2026-12-18 (Europe/Amsterdam)
Branch: `cs/pwn-gnss-final` (PR #127)
Device: Samsung Galaxy S10+ SM-G975F / beyond2lte / Exynos 9820
GNSS silicon: BCM47752KUB1G, ASIC ID `0x004775B0`

- Starting commit: `dba6741e364c2996cce069bbf2839a12953ce49c`
- Ending commit: see `git log -1` for this document's commit (this session's
  commits are incremental on top of `dba6741e`).

## Outcome summary

**Outdoor test is NOT ready.**  No BAM marker is emitted (no BAM-CAP, BAM-A,
BAM-B, BAM-PREFLIGHT, BAM-DEPLOY, ULTIMATE).  This session produced real
offline implementation progress and corrected a false Session XIX conclusion,
but the mandatory acquisition prerequisites remain unresolved:

1. The beyond2lte gps.xml RF type `GL_RF_4755_BRCM_EXT_LNA` = 0x23 is **not
   handled** by `GlMeSrdAsicConfig::SetRfType`; it leaves the asic family at 0
   and the config unpopulated (MaxSats/MaxCarriers 0; no EswRpc encoder).
   Pike (BCM47752) is selected by 0x22/0x24.  Whether the vendor normalizes
   EXT_LNA to the base 4755 type is unresolved.
2. `GetMaxNumSats`/`GetMaxNumCarriers` are **not** firmware-capability gated as
   Session XIX claimed (they come from the SetRfType chip branch).  The
   firmware dependency story must be re-derived from `bri_wait4asic_ready`.
3. The real walk (with a Pike config) emits 10 real `Add()` calls and then
   needs the `GlMeReceiverParametersIfc` object graph (vtable+0x78).
4. CNTIN, RF calibration, remaining serializers, start/stop, ACK/NACK, and the
   firmware capability flow are still open.
5. No owner authorization marker exists; no hardware operation was performed.

## What was implemented / verified this session

### Harness bug fixes (the Session XIX walk never actually ran)

- `acquisition_driver_harness.py`: imported the missing `UC_ARM64_REG_X3`/`_X4`
  (previously `NameError`).
- Fixed the hand-encoded ARM64 stub: `movk x0, #imm16, lsl #16/32/48` needs
  opcode `0xF2800000` (x0) not `0xF2A00000` (w0).  Before the fix the returned
  builder pointer became 0x140 and the walk jumped into data.
- Added `probe_rf_type_switch()`, `construct_real_transaction_manager()`,
  `construct_real_programmer()`, `run_receiver_parameters_real()` and
  `ACCESSORS_INV`.

### Real object graph

- Construct the real `GlMeSrdTransactionManager` (0x494a98) — its ctor builds
  the real TransactionBuilder (+0x20), PacketManager (+0x48), EswRpcEnc
  (+0x3ba0) and GllRpcDec (+0x3c40) with relocated vtables — plus the real
  `GlMeSrdReceiverParametersProgrammer` (0x5497d4).
- Run the real `ProgramReceiverParameters` (0x54ade8): with Pike config it
  emits 10 genuine `GlMeSrdTransaction::Add` calls (see TRANSACTION-SERIALIZER
  §10), then stops at the GlMeReceiverParametersIfc vtable+0x78 dependency.

### Configuration graph evidence

`SetRfType` switch probe (as real executed): 0x22/0x24 -> family 3 Pike,
sats 70, carriers 3; 0x23 EXT_LNA -> family 0, sats 0, carriers 0; 0x19 ->
Carp (2), sats 61; 0x15 -> Sardine (1), sats 70.  The gps.xml enum mapping
(Session XIX) is unchanged: RfType 0x23, FrqPlan 0x2f, MultiCarrRFMode 0x1.

### Firmware capability evidence

None recovered yet.  `GetMaxNumSats` (0x4ad95c) reads `[cfg+0x34f]`;
`GetMaxNumCarriers` (0x4ada4c) reads `[cfg+0x351]`; both written by the
`SetRfType` chip branch (not by `bri_wait4asic_ready`).  What (if anything)
`bri_wait4asic_ready` (0x4896f4) additionally feeds is still to be traced.

### CNTIN resolution

Not resolved.

### Verified acquisition transaction sequence / byte-exact serializers

No complete sequence.  Only the previously verified `rf_set_frequency_plan`
and `sat_init` serializers remain; the new Add() records above are raw
`Add(method, sub, payload, len)` arguments, not yet round-tripped through the
full transaction bit-stream.

### Start/stop/cancellation

Not implemented / not verified.

### Hardware / live state (read-only)

- SSH reachable; kernel `4.14.253-g73727632c863-dirty`; boot_id
  `463c2a87-4a53-4c0f-9b83-c6957602f4e7`.
- Exactly one `/dev/ttyBCM` and `/dev/bbd_sensor` owner: `nuxel-ssp-bridge`
  (PID 12668, `--no-bringup`), child of `nuxel-mcu-supervisor` (PID 9999).
- `/run/nuxel-mcu/state.json`: `firmware_loaded: true`,
  `"fresh firmware initialize_mcu ok"`; `owners/sensors.json` registered.
- `/run/nuxel/ssp-06_01/gnss-owner-authorized` absent; no GNSS acquisition
  authorized or started.

### Sensor health

`nuxel-ssp-bridge` holds both sensor and tty devices; `owners/sensors.json`
registered under the current boot_id.  No fresh sample capture was performed
this read-only session.

### Deployment parity

Not changed; no deployment performed.

## Regression test results

| Suite | Result |
|---|---|
| pytest orientation+gnss+provider+completion+location+policy+maps+mcu | **241 passed** |
| ssp-runtime unittest (Makefile check), incl. acquisition harness | all pass; **6** in acquisition harness (2 new) |
| ssp-native all + check | pass (8 watchdog; lease 1 skip no host boot_id) |
| Node geolocation shim | ALL PASS |
| Node maps-core | 17 passed |
| `test_lhd_response.py` | 57 passed, 1 skipped when matched lhd fixture present; 58 skipped with explicit fixture reason when absent |

### Missing-fixture investigation

The 56 failures Session XIX reported are `test_lhd_response.py` needing the
owner-local matched vendor `lhd` binary at
`packs/sensors/acquired/vendor-bin-hw-lhd` (sha256
`6362e80d1f2ae37c76dd5f468bf08abacb89e1c2d2b80976d5b1c3abbf761dfe`,
318024 B).  `packs/` is `.gitignore`d and the proprietary artifact is not
committed.  With it placed there: 57 passed, 1 skipped.  The suite now skips
with a clear reason when the artifact is absent rather than 56 failures.

Pre-existing unrelated: several `pwa/nuxel-home/tests/*.js` fail on this host
due to a missing `document.body` in their DOM harness (not touched).

## Remaining blockers (exact)

1. Resolve EXT_LNA (0x23) vs Pike (0x22/0x24) RF-type normalization.
2. Construct the `GlMeReceiverParametersIfc` object graph (vtable+0x78).
3. Re-derive the firmware capability flow from `bri_wait4asic_ready`.
4. CNTIN configuration, RF calibration, remaining serializers, ordering,
   start/stop, ACK/NACK, cancellation, safe lease release.
5. Owner authorization + firmware-loaded healthy state + outdoor sky.

## Outdoor readiness acceptance matrix

| Item | State |
|---|---|
| ASIC identity (0x004775B0) | established offline (config accessor) |
| Genuine firmware capability values | NOT established |
| Complete config graph | NOT resolved (RF-type issue + receiver-params graph) |
| CNTIN / clock verified | clock via FrqPlan; CNTIN NOT |
| Minimum acquisition transaction | NOT recovered (10 Add() only) |
| Byte-exact serializers | 2 (rf_set_frequency_plan, sat_init) |
| Start/stop/cancellation | NOT verified |
| ACK/NACK handling | NOT implemented |
| Shared-owner queue integration | not for acquisition |
| Firmware loaded/healthy | supervisor state: true (read-only) |
| Firmware-generation token | NOT verified this session |
| Exactly one ttyBCM owner | yes (bridge 12668) |
| Fresh sensor samples | not re-sampled this session |
| Native components built | ssp-runtime/ssp-native host-only |
| Installed parity | NOT established |
| Raw measurement capture ready | no |
| Navigation message capture ready | no |
| Bounded acquisition package | not ready |
| Cleanup/rollback ready | design only |
| Concurrent agents finished | NOT confirmed for this session |

## Owner action required

None for hardware yet: do **not** go outside.  No authorisation is requested in
this session; the blockers above are offline and must be resolved first.

## Completion estimate

Approximately unchanged-to-slightly improved (~70%); outdoor acquisition is
not ready.  No BAM potential is claimed consumed beyond the offline config
graph progress.

## Regulatory / restriction compliance

No fabricated values, no hardware command, no device reset, no rail change, no
second ttyBCM owner, no TWRP/flash, no commit of proprietary artifacts (the
`packs/` fixture copy is local-only and .gitignored), no main merge, no version
bump.
