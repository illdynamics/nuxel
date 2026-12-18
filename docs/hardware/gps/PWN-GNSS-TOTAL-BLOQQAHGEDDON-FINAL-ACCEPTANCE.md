# Native GNSS acceptance — Session XXIII checkpoint

Status: INCOMPLETE. No acquisition ACK, satellite observation or handset fix.
This document is an execution ledger, not a final acceptance certificate.

## Reconciliation and live baseline

Local/remote/PR #127 started at 0a65b8b2e5e597dbec6b2ff190f69df85eb5ac54.
No newer Session XXIII commit was present. Owner-local mission files preserved.
Owner confirmed no competing hardware agent. Read-only handset checks observed
kernel 4.14.253-g73727632c863-dirty build #16, a new boot since Session XXII,
firmware_loaded=true, serial 2, one ttyBCM/bbd_sensor owner (PID 12827),
fresh accel and gyro samples on repeat preflight, active orientation service,
zero failed systemd units, and absent diagnostic authorization. No hardware
mutation, acquisition, firmware load, rail write or reboot performed here.

## Implemented and independently checked

- Fixed the analysis harness math hook: the broad 0x2fa000..0x2fbc00 range
  intercepted ordinary instructions, including fcvtzu at 0x2fa014, and raised
  KeyError. Only explicitly modelled entry points are now intercepted.
- Executed real rRxIfc at 0x475924 against normalized Pike config. The outer
  interface header is supplied explicitly; the vendor function constructs its
  entire inline adapter and uses relocated parameter tables. This is a bounded
  function slice, not proof of complete production initialization.
- Corrected Session XXII: the adapter address point is 0x791570, whose +0x78
  slot is GetAllCnstlTrkParams at 0x476cdc. It returns the array base directly.
  0x476da8 is GetAllModesTrkParamsFromCnstl, a DIFFERENT accessor. The earlier
  0x791580 address point was off by 16 bytes.
- ProgramReceiverParameters now completes with 271 genuine Add calls:
  JD tm 1x8B, sm 9x8B, mc_gp 1x904B, band_noise 1x52B,
  search 114x16B and binning 145x8B. Duplicate rows remain in captured order.
  Canonical digest (LE u32 method/submethod/length then payload per record):
  b5d6ddfed6d3c9dcd41c2806e3ebd31bc10cfaf5a663f4f9f661b637d41153cb.
- Added native search and binning serializers. All 259 outputs match actual
  reference encoder outputs using actual input structs captured at encoder
  entry, with no reference buffers committed. Scalar halfwords are big-endian
  in this reference walk; bit fields are MSB-first. Search input is 20 bytes;
  binning input is six bytes with two mandatory zero wire pads.
- Fixed a missing zero byte in the ninth sm record of the existing native
  prefix (08000000000001 -> 0800000000000001). All ten prefix records now
  match the real reference walk, rather than only local synthetic tests.
- Fixed construct_real_programmer ignoring its receiver-interface argument.
  Instruction-budget exhaustion now reports failure rather than apparent success.
- Corrected 0x54d560 identification: ProgramBinningSteps, not tracking.
- Runner now returns failure with authorization present because it still lacks
  a complete transaction and acquisition loop. Previously it wrote a manifest
  and returned success labelled PREPARED. Nonfinite durations are rejected.

Matched reference gpsd SHA256:
502447386fbf55b7174827d61bb8f5b32d53dcbddba860ab9c79b489e98133fd.
No vendor artifact, parameter table, private location or raw capture committed.

## Exact remaining protocol work

A: common/native 904B and 52B serializers, full initialized production config,
tracking requirements and transaction placement remain unqualified. The new
271-record capture does not establish a complete acquisition transaction.

B: SetCntinConfiguration 0x4a88b4 stores u32/+0x38, u16/+0x3c, u16/+0x3e;
GlDineCtrl::SetCntInClockParams 0x48157c tail-calls it on this+0x171c0.
Constructor defaults include zero frequency and 0xffff at +0x3c. These are
uninitialized/default state, NOT production timing values. The actual caller
arguments and timing RPC still require recovery. bri_wait4asic_ready 0x4896f4
handles events, response selectors 0x0d/0x0c, returned bytes 0x95/0x4d and
readiness flags before state transitions; this is not evidence that 70/3
resource capacities depend on firmware.

C: ProgramRfFrequencyPlanPike 0x48d33c selects RF tables using config subtype
+0x14 and reference-clock accessor slot +0x58, and consults calibration
accessors. Current constructor/identity/RF/XML slice leaves +0x14 at 0xff and
reference-clock fields uninitialized. Executing it stops at 0x48d828 with
zero RF Add calls. No mode, clock or calibration value has been substituted.
Recover upstream initialization and supported response inputs before RF use.

## Acceptance matrix

| Gate group | Result |
|---|---|
| Production parameters/CNTIN/RF calibration | FAIL: partial reference reduction only |
| Complete transaction and independent mandatory serializers | FAIL: incomplete |
| Receiver ACK, acquisition start/stop | NOT RUN |
| Satellite/navdata, pseudoranges, ephemeris, genuine fixes/accuracy | NOT RUN |
| Provider/GeoClue, both Maps, real GPS tile/source transitions | NOT QUALIFIED |
| Single owner, firmware, fresh accel/gyro, orientation service | PASS read-only baseline only |
| Repeated lifecycle, loss/recovery, suspend/resume | NOT RUN |
| Normal reboot and post-reboot reacquisition | NOT RUN |
| Full-stack deployment and running parity | NOT QUALIFIED |
| Android-free new serializers/runner | PASS (Python standard library) |

No numerical engineering percentage can establish acceptance. Zero genuine
fixes have been observed. No BAM readiness or completion marker is justified.

## Validation and delivery ledger

Baseline requested pytest: 266 passed. Baseline runtime and native make checks
passed; native guard skips requiring host boot_id remain explicit. New reference
harness tests and updated regression results are recorded in the PR checkpoint.
No full native-stack deployment is claimed. Existing handset rollback files at
/var/lib/nuxel/live-deploy/rollback-pre-gnss-xxii remain present. Do not deploy
271-record captures as production commands or authorize reception until all
mandatory production initialization and lifecycle gates genuinely pass.

### Qualified correction deployment

277 pytest cases passed (267 requested regression cases plus ten reference
harness cases). Updated ssp-runtime check passed; ssp-native all/check passed
with the documented host boot-id skips. No unchanged C component was deployed.

Two standard-library Python files installed at /usr/lib/nuxel/nuxel-gnss/:

| File | Installed SHA256 (matches local) |
|---|---|
| nuxel_gnss_runner.py | 8483c27b57dbef2c3f2761ca7ccf998281bc871c1b822542898525342855e314 |
| nuxel_gnss_transaction.py | 75c1a45fd69403bcac04e5e1cc3cb1d0c9f40450f084b5bddc9f4355b1f8f560 |

Executed the installed runner dry-run and preflight: both passed. The corrected
prefix DAC is 111 bytes, SHA256
c38942adbc4a802b1b4826bd216d2b0f5d17b1bfd62c5ba12177eb46c56d5e43.
This remains a prefix rehearsal, not complete acquisition qualification.
Firmware serial, boot, single owner and fresh accel/gyro remained unchanged.
No service restart was necessary; these diagnostic modules are invoked on demand.

Backup: /var/lib/nuxel/live-deploy/gnss-xxiii-corrections/ with SHA256SUMS
verified before installation. Rollback: verify SHA256SUMS in that directory,
then copy its nuxel_gnss_runner.py and nuxel_gnss_transaction.py back into
/usr/lib/nuxel/nuxel-gnss/, preserving modes. No shared-owner replacement or
firmware operation is needed. Diagnostic authorization remains absent.
