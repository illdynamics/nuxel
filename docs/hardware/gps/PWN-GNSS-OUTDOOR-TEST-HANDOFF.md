# PWN GNSS — Outdoor test handoff (after Session XXI)

**STATUS: DO NOT RUN AN OUTDOOR ACQUISITION YET.**
The outdoor runner (`--preflight` / `--dry-run` / `--outdoor`) does **not**
exist yet: it is blocked on the remaining offline reverse-engineering gates.
This document is the truthful next-session handoff for closing them.

## Exact branch and commit

- Branch: `cs/pwn-gnss-final` (PR #127, OPEN, not merged)
- Starting commit of Session XXI: `2d596c2a12fcb3ce81760021e9f2a329f83d3c01`
- Ending commit: `git log -1` on `cs/pwn-gnss-final` after the Session XXI push
- Readiness doc: `docs/hardware/gps/PWN-GNSS-SESSION-XXI-OUTDOOR-READINESS.md`

## What is DONE (use it, don't redo it)

1. **The Pike unlock (RF 0x23).**  The beyond2lte gps.xml literal
   `GL_RF_4755_BRCM_EXT_LNA` (0x23) is the vendor's own alias for
   `GL_RF_4755_BRCM` (0x22) — normalized in `GlDbgCodec::Write(GL_RF_TYPE)`
   (0x2e75b0), `GlDbgCodec::Read(GL_RF_TYPE)` (0x2db148) and
   `GlPeAsicCfgData::Deserialize` (0x3e491c..0x3e4940).  The production branch
   is therefore **Pike (BCM47752), family 3, 70 sats, 3 carriers**.
   `asic_config_tables.normalize_rf_type_for_config(0x23) == 0x22`.
   Do not hardcode 70/3: the harness derives them by executing the real
   `SetRfType` on the normalized enum.
2. **Real config object + 10 genuine `GlMeSrdTransaction::Add()` calls** with
   the Pike config (`acquisition_driver_harness.run_receiver_parameters_real`).
3. **Receiver-parameters class mapping** (see readiness doc): object vtable
   `0x79dfb0` (`GlMeSrdReceiverParameters`), `GlMeRxParamStd` vtable `0x791580`,
   `rRxIfc()` (0x475924) building the inline `GlMeRxParam4755Imp` from the
   vendor static default blob at `0x7916f0`, and the exact `+0x78` slot
   (`GetAllCnstlTrkParams`, 0x4837f0).
4. Two byte-exact serializers: `rf_set_frequency_plan` and `sat_init`.

## What is OPEN before the outdoor test can be authorized

| Gate | Exact blocker |
|---|---|
| G1 receiver-parameters graph | Build the `GlMeRxParams` data-model object (`[GlMeRxParamStd+16]`); then re-run `0x54ade8` and capture the next `Add()` set after 0x54b33c |
| G2 CNTIN | Drive `GlMeSrdCntIn` (0x509090) / `SetCntinConfiguration` (0x4a88b4); recover `[+0x38]/[+0x3c]/[+0x3e]` |
| G3 serializers | Recover payload structs for the remaining RM/TIM/JD/SAT/GEOMGR commands emitted by `Program*` |
| G4 order + start/stop | Recover `GlReqSm`/`GlMeSrdCtrlSm`/`GlMeSrdAcqMgrSm` ordering + start/stop transactions |
| G5 ACK/NACK/cancel | Implement bounded ACK/NACK, timeout, cancellation, safe lease release |
| G6 deployment parity | Install the repo `nuxel-ssp-bridge` (has GNSS lease code) — installed is Dec 15 pre-GNSS (sha256 7309aceb… vs local 2d63cb1d…); requires explicit owner approval for the restart |
| G7 runner | Create the single runner with `--preflight` (read-only), `--dry-run` (offline, never transmits), `--outdoor` (explicitly authorized) |

## Exact commands that work today (offline, hardware-denied)

Rebuild and re-run the offline evidence:

```bash
cd ~/x/nuxel-pwn-gnss-final

# 1. All python suites (must stay green)
pytest -q \
  services/nuxel-orientation/tests \
  services/nuxel-gnss/tests \
  tests/pwnage42000/test_gnss_provider.py \
  tests/pwnage64000/test_gnss_completion.py \
  tests/a72/test_location_provider.py \
  tests/a72/test_location_source_policy.py \
  tests/a72/test_maps_location_integration.py \
  tests/pwnage42000/test_mcu_shared_ownership.py

# 2. Offline vendor-reference harness (needs owner-local gpsd + gps.xml + unicorn)
make -C tools/s10plus/ssp-runtime OUT=/tmp/nuxel-ssp-helpers check
make -C tools/s10plus/ssp-native   OUT=/tmp/ssp-offline      all check

# 3. Reproduce the Pike unlock / RF normalization and 10 Add() calls
cd tools/s10plus/ssp-runtime
python3 -m unittest -v test_asic_config_tables test_acquisition_driver_harness
```

`capture_config_accessors()` (in `acquisition_driver_harness.py`) prints the
real accessor values; `run_receiver_parameters_real("production")` returns
`(adds, completed, err, family)` with `family == 3`.

## Read-only handset preflight (no mutation)

```bash
ssh -i ~/.ssh/wicked_wqn_id_rsa -o IdentitiesOnly=yes root@10.11.12.99 \
  'cat /run/nuxel-mcu/state.json; echo; cat /run/nuxel-mcu/owners/sensors.json; echo; \
   fuser /dev/ttyBCM /dev/bbd_sensor; echo; \
   test -e /run/nuxel/ssp-06_01/gnss-owner-authorized && echo AUTHORIZED || echo NO-AUTH-MARKER; \
   python3 - <<PY
for p in ("/sys/class/sensors/accelerometer_sensor/raw_data", "/sys/class/sensors/gyro_sensor/raw_data"):
    print(p, open(p).read().strip())
PY'
```

Do **not** read factory/reset sysfs attributes (`mcu_reset`, `mcu_test`,
`mcu_sleep_test`), do not open `/dev/ttyBCM`, do not touch the rail.

## Authorization procedure (for the eventual outdoor session — NOT now)

- The gate is `/run/nuxel/ssp-06_01/gnss-owner-authorized` (must exist for
  acquisition).  It is ABSENT now; **do not create it in the preparation
  session**.
- Creating it is the owner's explicit act for a bounded outdoor acquisition
  window after G1–G7 are closed.

## Safe cancellation / stop / cleanup (design — must be implemented in G5)

- Stop = send the acquisition-stop transaction through the shared owner, wait
  for ACK, then release the GNSS lease (`nuxel_mcu_owner.set_gnss_lease("idle")`)
  and verify no `/run/nuxel-mcu` gnss lease remains and `fuser /dev/ttyBCM` still
  shows only `nuxel-ssp-bridge`.
- On any partial failure: cancel queue slot (`gnss_cancel`), release lease,
  re-check sensor samples.

## Next gates for the next agent (in order)

1. G1: construct the real `GlMeRxParams` graph (follow `rRxIfc`, 0x475924, and
   the `GlMeRxParamStd` getters at 0x475f2c..0x477b5c) and re-run 0x54ade8.
2. G2: CNTIN (0x509090, 0x4a88b4).
3. G3: remaining serializers.
4. G4: ordering + start/stop.
5. G5: ACK/NACK/cancel.
6. G6: deployment (needs explicit owner approval).
7. G7: write and test the outdoor runner; then and only then request
   authorization for the outdoor acquisition.

## Do not repeat

- Do not re-derive the RF 0x23 → 0x22 normalization (done: this doc).
- Do not re-run the `SetRfType` switch probe to "discover" 0x23 is unhandled
  (done: Session XX/XXI).
- Do not treat the 10 Add() calls as a complete acquisition transaction.
- Do not claim BAM-A/BAM-B/BAM-RUNNER/BAM-DEPLOY/ULTIMATE yet.
