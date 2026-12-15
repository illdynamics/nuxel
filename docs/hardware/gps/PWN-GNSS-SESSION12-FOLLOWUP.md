# PWN GNSS — Session XII follow-up (2026-12-15, Europe/Amsterdam)

Checkpoint: `eb17d77c` on `cs/pwn-gnss-final` (merge of `origin/main`
`9cdf9990`, v0.9.80-beta, plus offline transaction edge contract tests).
No merge to main, no version bump, no flash, no hardware command sent.

## Live handset re-verification

`root@10.11.12.99` over ZeroTier, key `~/.ssh/wicked_wqn_id_rsa`. Host
spoofs Windows (hotel "WIN-CLIENT"), kernel
`4.14.253-gf7194c1d15ed-dirty` (newer than the previous checkpoint's
`g73727632c863-dirty`), machine-id `b8ad6098c76847d181f06e221ca43e0f`.
`nuxel-ssp-bridge.service` active: supervisor pid 8358 + bridge pid 12164,
single holder of `/dev/ttyBCM` and `/dev/bbd_sensor` (fd 3, fd 4), MCU
`WHOAMI 0x55` (`BCM47752KUB1G`, rev `BR0121080900`), `enable=0x3`,
`nuxel_hub_diag` `mcu_probe=1 shutdown=0 resetting=0 sensor_state=0xf773f07f6bf`,
rail `1`, zero failed units. Wake sensors exposed (`accelerometer_sensor`,
`gyro_sensor`), no factory reset-on-read attributes invoked during this check.
The device rebooted twice earlier in the day (boot list shows 23:03, 23:05,
23:41 boots after user-driven restarts); each boot reloaded volatile RAM
firmware via the owner, not a boot image flash.

## Phase 2 — decoder verification

`make -C tools/s10plus/ssp-runtime OUT=/tmp/nuxel-ssp-helpers check`:
all 9 suites PASS (including `test_meif_measurement_layout.py` 4 tests and
`test_reference_harness.py` 7 tests). `test_meif_measurement_layout.py` run
explicitly: 4/4 OK. Decoder facts preserved (0x000B, block count +0x10,
blocks +0x14, block types 0x2001/0x2002/0x2003, satellite stride 40 bytes at
block +8, vendor interior pointer +0x18, unsigned time words, 2^-13 and
2^-16/c signed scales, unsigned 0x2002 word * 2^-16, +6 completion word = 1).
The trailer/length convention is still NOT verified against an independent
reference capture; no claim on it.

## Phase 3 — transaction reference harness progress

Added two Unicorn edge-contract tests in `test_reference_harness.py` pinning
machine-code facts from the hash-matched DTK9 `gpsd`:

* `GlMeSrdTransaction` ctor `0x4953e8` stores `(x2,x3)` at +0/+8, flags at
  +0x10, sets the 3-byte `{flag, 1, 0}` field at +0x10..+0x12, stores the
  interface at +0x18, zeroes +0x20, and tail-calls `[iface vtable+16]` with
  `x1 = 1`.
* `Complete` `0x495674`: byte +0x12 == 0 flows to 0x4956a8, checks the u16
  counters at +0x20/+0x22, then dispatches through `[iface vtable +32]` and
  sets +0x12 = 1.
* destructor `0x495718`: byte +0x12 == 1 returns plainly; 0 takes the
  logging/error tail (0x495724 -> 0x2fd008).

The full standalone `CreateMeJob` (`0x3a5a64`) / `ProgramCommon*`
(`0x54aff8`, `0x54b2c8`) / `ProgramTrackParameters` (`0x54d190`)/
`ProgramBinningSteps` (`0x54d560`) state machines still require the vendor's
live interface objects; the first indirect call in `ProgramCommonJobManagers`
(`[x2 vtable +0x40]`) dereferences a non-synthetic graph. Whole-graph emulation
remains blocked on those objects; no configuration value or command order was
guessed.

## What is genuinely next (hardware-independent)

1. Recover the interface object graph for `ProgramCommonJobManagers` (x2 is a
   `GlMeSrdReceiverParametersProgrammer`-adjacent object whose vtable entry
   +0x40 is called first) from constructor call sites in `gpsd` that pass a
   real object, rather than inventing one. Then re-run the same slice.
2. Independently confirm the 0x000B length/trailer convention against a real
   capture once the acquisition sequence is verified; the parser stays
   diagnostic-only.
3. The handset is in a stable sensor-owner state (single owner, MCU out of
   reset, accel+gyro active, rail 1). The next physical step remains a bounded,
   supervised acquisition trial through the shared owner after the standalone
   command ordering and 0x0B/0x0C semantics are verified — not before.
