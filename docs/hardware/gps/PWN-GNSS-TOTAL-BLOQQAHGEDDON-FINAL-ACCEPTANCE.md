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


## Session XXIV — common serializers and timing caller recovery (2026-12-18)

Reconciled local and remote HEAD at d7912fbd; preserved the pre-existing
frequency-plan test edit and owner-local mission/log files. Owner confirmed
exclusive hardware coordination. Read-only handset baseline: boot
f33e7f18-8c34-4953-a52c-cbfb8e909cff, kernel build #16, firmware loaded/serial 2,
sole ttyBCM and bbd_sensor owner PID 12827, fresh accel/gyro, orientation active,
no failed units, diagnostic authorization absent.

Implemented native Pike common (JD 4/15, 904 wire bytes from 876 ABI bytes)
and band-noise (JD 4/14, 52 bytes) serializers. Field order, widths, unsigned
bit patterns, endian selection and zero padding follow reference functions
0x4a0458 and 0x4a0a6c plus helpers 0x49add8/0x49ae44. Both match real input/output
from the bounded receiver walk. Sixteen additional differential cases execute
the actual encoders with original/zero/all-ones/seeded-random structs in both
byte orders. These synthetic cases test encoding, NOT production values.
No vendor payload buffers or tables were committed.

Timing correction: completed the actual GlSettingsImpl constructor 0x386e6c
by modelling bounded __strncpy_chk2, then executed SetFrequencyPlan 0x387300
with plan 0x2f. Settings +0x50=26000000, +0x58=2e-6,
+0x60=49152000, +0x68=300e-9, +0x70=1, +0x72=1000.
Bounded execution of GlReqSm::SetAsicParams 0x3a460c..0x3a46d0 and
0x3a482c..0x3a4870 captures real caller arguments:
- SetRefClockParams 0x4814d4: (26000000, 2000, 300).
- SetCntInClockParams 0x48157c: (49152000, 300, 1000).
The receiver interface is a capture boundary; full engine initialization is
not claimed. Earlier setter/getter tests passing 49152000 to SetClockFrequency
were NOT propagation evidence: GetClockFrequencyHz reads the reference-clock
field, which this caller supplies as 26 MHz. Preserve both clocks distinctly.
CNTIN wire encoding, overrides, and mandatory acquisition placement remain open.

Remaining blocking gates: full production configuration (including RF subtype,
calibration inputs and tracking requirements), CNTIN wire serialization,
complete start/stop ordering and owner IPC acquisition loop. The common
serializer gap is closed; the complete production-parameter gate is not.
No acquisition ACK, satellite/navdata, absolute pseudoranges, genuine fix,
provider/Maps/UI acceptance or reboot qualification exists. No BAM gate emitted.
An exact-device stock startup capture/runtime-config backup was requested as
additional evidence; offline caller recovery continued without waiting for it.


### Session XXIV validation, deployment and next boundary

Final requested regressions plus both reference suites: **287 passed**.
Runtime make check passed after the final harness changes. Native all/check
passed; host-only boot-id omissions remain explicit (one Python skip and shell
T3–T10 skipped). No new C code required cross-building.

Only nuxel_gnss_transaction.py was deployed, atomically after checksummed backup
and compilation. Installed/source SHA256:
`9ac4330e7722dc9f935a6922a04b57d83da4d2e8fd37a02228f1e69281d143d9`.
Installed dry-run passed (ten-record prefix only, never transmits). Initial
post-install preflight returned CHECK because two gyro values were identical;
one repeat showed fresh accel and gyro and PASS. Firmware serial 2, boot ID,
sole owner PID and service activity remained unchanged. No service restart,
acquisition authorization, acquisition command, firmware write or reboot.
Rollback: verify SHA256SUMS in
`/var/lib/nuxel/live-deploy/gnss-xxiv-common-serializers`, then restore its
`nuxel_gnss_transaction.py` to `/usr/lib/nuxel/nuxel-gnss/` preserving mode.
Previous module SHA256:
`75c1a45fd69403bcac04e5e1cc3cb1d0c9f40450f084b5bddc9f4355b1f8f560`.
This is serializer-module deployment, not complete-stack qualification.

Further exact RF provenance: response handler
`GlMeSrdRpcMiscAsicInit::gll_misc_rpc_version_number` at 0x48f0f4 stores
argument w2 to config +0x15 at 0x48f220 and argument w3 to config +0x14 at
0x48f22c. These bytes come from a receiver response; do not substitute a
constructor default or derive them from RF enum 0x22. The handler also validates
the returned image identity before publishing event 0x308.
Next implementation step: recover the version-query/response envelope and
initialization ordering, implement bounded request/reply transport through the
existing sole owner, and capture this genuine response before RF selection.
The current `_drain_gnss_ipc` only observes state and `send_verified_meif`
unconditionally refuses transmit; queue-slot bookkeeping is not working IPC.
Neither an ACK nor a version response has been obtained in this session.
The owner-local stock capture/configuration request remains supplementary;
no additional dangerous operation is authorized or proposed.


## Session XXVII checkpoint (2026-12-19)

Baseline local/remote/PR #127 HEAD verified as
`2bd6324c58e8c10da044b7608249c0d04f275f5c`. Existing untracked mission
notes preserved. `_drain_gnss_ipc` observes leases only;
`send_verified_meif` still refuses transmission. No transport implementation
or live acceptance is claimed by this checkpoint. The documented RPC/MEIF
envelope remains unresolved; the refusal gate is retained.

Runner now exposes reception-independent `--acquire`, retaining `--outdoor`
as a compatibility alias with identical behavior. Neither requires relocation.
The active plan uses the current indoor placement and distinguishes recorded
movement regression from physical verification. Runner regression: 7 passed
(`python3 -m pytest -q services/nuxel-gnss/tests/test_nuxel_gnss_runner.py`).
No handset mutation or deployment occurred; runtime and rollback state were
not revalidated. Next executable work: recover and independently validate the
version-request RPC/MEIF/TL envelope, implement correlated shared-owner IPC,
and exercise negative-response and firmware-generation tests before deployment.
All live GNSS, four-source, application and persistence gates remain unverified.
# Operation XLII gate update (2026-12-21)

PR #127 remains **blocked** at sustained transport. A single genuine RPC-3
reply is established, but no two consecutive correlated exchanges without a
sensor-hub reset have been observed. Consequently satellite visibility,
receiver-derived fix, Nuxel Maps, independent Maps and Weather live acceptance
remain unverified. The post-ACK result-file absence in XLI was an 8-second
client wait against a 10-second bridge deadline, not a zero-byte receiver
response. Current handset firmware and sensor streaming are healthy; this
checkpoint did not flash or restart the shared owner. Exact follow-up and
rollback conditions are in `evidence/opxli/LEDGER.md`.


## Operation XLV correction (2026-12-21)

The matched owner-local DTK9 lhd receive path proves RPC-24 is an assertion
record. `0xde` is firmware source line 222 in `rpc_engine.cpp`; the following
words are diagnostic arguments and timestamp. The distinct AP send-path log
string `ReliableAvailableSize` does not describe this RPC-24 payload. The
pre-existing source correction in `nuxel_ssp_bridge.py` now decodes that
record, and malformed records without a source name fail closed. No credit,
next-chunk or reliable-queue action is justified by RPC-24 itself.

The observed TL flags 0x280 are EXTENDED|IGNORE_SEQID, without INTERNAL.
An earlier regression constructed 0x380 and checked only a 0x280 bitmask;
the regression now constructs and asserts the exact observed 0x280 flags.
The XLIV ACK suppression is preserved. Its live test did not prevent the
SSI zero-length storm; no transport BAM follows from ACK policy alone.

Current read-only handset state: boot acc5a30a-2d49-4a83-9819-2b08867fb0f9,
kernel #18, firmware loaded serial 2, active SSP/Nuxel/orientation services,
MCU test BCM47752KUB1G,NG,OK, deployed bridge hash b9aafd740680c1bae54b16df6f55c2afab7fdafdcc35d4a3807aaeef0590b952.
No pending GNSS request in status. No GNSS request, service restart, firmware
reload, kernel flash or reboot was performed in this correction pass.

Actual remaining root cause: firmware assert at rpc_engine.cpp:222 is genuine,
but its source predicate is unavailable; the matched lhd confirms only how
the AP receives the diagnostic. Kernel bcm_ssi_rx reads a zero SSI length,
substitutes 254, and repeats while HOST_REQ remains high. Evidence does not
establish whether firmware asserted HOST_REQ due to its internal error,
malformed AP startup state, or an independent SSI flow-control fault.
Do not send a guessed navigation chunk or claim a corrected transaction.
Shared-hardware coordination was requested before any physical experiment.

XLV additional verification: exact /dev/bbd_patch export and decoded blob
matched pinned hashes. The blob contains `patch_rpc_engine.cpp`, not the
base firmware's rpc_engine.cpp:222 assertion predicate. Read-only phone
check found sole ttyBCM/bbd_sensor owner PID 319106, zero SSI-zero storm and
zero reset_mcu journal entries over five minutes. `mcu_test` said
BCM47752KUB1G,NG,OK. The source diagnostic correction is not deployed;
shared-hardware coordination remains pending. Current requested regression
suite: 407 passed; focused bridge/TL cases: 61 passed.

Kernel journal causality: first reset at 18:18:37 preceded impossible FC
`Bwritten 65535 of 30` at 18:19:16; RX-zero storm began 18:19:29 and a
second reset followed 18:19:37. The FC path has a false-success return
bug, but chronology rules it out as the initial trigger in this trial.
See `evidence/opxlv/RPC24-CONTRACT.md`.
