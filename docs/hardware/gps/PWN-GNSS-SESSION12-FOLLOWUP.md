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

## Recovery update — the real transaction driver (`0x54ade8`)

Direct-BL scan of the matched `gpsd` found the actual driver that composes
the standalone transaction; it is the function entered at **`0x54ade8`**
(previous 4-byte aligned `ret` at `0x54ade0`, no direct `bl` callers — it is
reached indirectly, consistent with a state-machine callback), not one of the
individually exported Program* subroutines:

```
54ae1c  stp x3,x4,[x0,#104]        ; ctor args stored on owner object
54ae20  str x1,[x0,#120]           ; iface pointer
54ae24  strb wzr,[x0,#100]         ; per-transaction transaction index
54ae28  [x1 vtable+72]             ; -> next transaction id (w0)
54ae58  bl 0x4953e8                ; GlMeSrdTransaction ctor
54ae68  bl 0x54aff8                ; ProgramCommonJobManagers
54ae74  bl 0x54b2c8                ; ProgramCommonParameters
54ae7c  bl 0x495674                ; Complete  (first transaction)
54ae88  [x20+8 vtable+184]         ; transaction count (byte)
54ae90..54af1c                     ; loop start/end over per-count
                                   ;   ProgramTrackParameters (0x54d190)
                                   ;   ctor/Complete/destructor per chunk
                                   ;   (max 28 per chunk from 54aee4)
54af28  [x20+8 vtable+192]         ; second count (byte)
54af30..54afbc                     ; loop over ProgramBinningSteps (0x54d560)
                                   ;   max 100 per chunk (54af4c)
54afc4  bl 0x495718                ; destructor for the outer transaction
```

So the acquisition order is built from the vtable of `[x20+8]`:
`+184` = tracking chunk count, `+192` = binning count, and the per-transaction
`[iface vtable+72]` returns a sequential id that is passed to the ctor. The
`Program*` routines receive `(this, transaction*, start_byte, end_byte)`, i.e.
they serialize [start,end) byte ranges of the transaction buffer — the
exact chunk sizes observed are 28 bytes (`0x1c`) and 100 bytes (`0x64`).

This is real progress on the ORDER, but the *contents* still require the
vtable graphs of the owner object (`x20`) and the two count providers, which
are constructed by vendor code we have not yet reconstructed. No command
bytes are claimed; the slice above is pinned by source addresses only.

## Session XII follow-up B — driver slice executed under Unicorn (`0x54ade8`)

The function at `0x54ade8` is recovered from the `gpsd` `.gnu_debugdata`
symbol table as:

```
_ZN35GlMeSrdReceiverParametersProgrammer25ProgramReceiverParametersER19GlMeSrdTransportIfcRK20GlMeSrdAsicConfigIfcPFvPvES5_
GlMeSrdReceiverParametersProgrammer::ProgramReceiverParameters(
    GlMeSrdTransportIfc&, GlMeSrdAsicConfigIfc const&, void(*)(void*), void*)
```

Its two interface arguments are now named: `x1 = GlMeSrdTransportIfc*`,
`x2 = GlMeSrdAsicConfigIfc const*`.  The related symbols in the same file are:

| address | symbol |
|---|---|
| `0x54ade8` | `GlMeSrdReceiverParametersProgrammer::ProgramReceiverParameters` |
| `0x54aff8` | `::ProgramCommonJobManagers(GlMeSrdTransaction*, GlMeSrdAsicConfigIfc const&)` |
| `0x54b2c8` | `::ProgramCommonParameters(GlMeSrdTransaction*)` (0x1ec8 bytes) |
| `0x54d190` | `::ProgramSearchParameters(GlMeSrdTransaction*, u8, u8)` |
| `0x54d560` | `::ProgramBinningSteps(GlMeSrdTransaction*, u8, u8)` |

Because the transaction's serialization interface is a pointer the driver
fills from the transport (`[txn+0x18]`), the driver can be executed end-to-end
with **all-stub synthetic interfaces** under Unicorn.  New
`ReceiverParametersDriverSlice` in `reference_harness.py` does that; it
records every indirect call (`lr, x1..x4`) made by the vendor machine code
and stops at an address of the caller's choice (default: the entry of
`ProgramCommonParameters`, `0x54b2c8`).  `test_reference_harness.py` pins:

1. the call order of the first 10 interface calls — transport `vtable+72`
   (next transaction id/interface), the transaction constructor's
   `vtable+16` begin, three `GlMeSrdAsicConfigIfc` byte getters
   (`vtable+64`, `+72`, `+64`) which fill a descriptor whose first u16 is
   `0x4001`, then the txn/builder emit (`vtable+48` / `+48` / `+32`),
   the `.rodata` table select (`vtable+32`), and the `owner+16 vtable+712`
   override;
2. the `ProgramCommonJobManagers` loop emits **nine** 7-byte rows with
   `x2 = owner + 0x25 + 7*i` (i = 0..8), i.e. the 9×7 table it copied from
   vendor `.rodata` at `0x1e2523` (or the variant at `0x1e2562`);
3. the two `.rodata` tables are 63 bytes each and differ only in bytes
   17/18 of row 2 (`0x2d` vs `0x0f`), i.e. the driver chooses between two
   variants of the same nine manager rows;
4. the driver reaches `0x54b2c8` (ProgramCommonParameters) and stops there.

The table itself (63 bytes, read from vendor `.rodata`, not invented):

```
0x1e2523: 00 02 07 6e 6e 02 00 | 01 01 06 32 32 00 00 | 02 01 05 2d 2d 01 00
          03 01 04 55 55 00 00 | 04 00 03 6e 6e 00 00 | 05 00 02 69 69 01 00
          06 00 01 6e 6e 02 00 | 07 00 00 00 00 00 00 | 08 00 00 00 00 00 01
```

Row 0..8: `{index, a, b, c, c, d, e}` (identical repeated byte pairs `6e 6e`,
`32 32`, `2d 2d`, `55 55`, `69 69`).  The meaning of the columns is not
claimed.

### What is still needed for the actual acquisition wire bytes

`ProgramCommonParameters` (0x54b2c8) is a 0x1ec8-byte configuration serializer
that reads the *receiver state* through `GlMeSrdAsicConfigIfc` /
`GlMeSrdReceiverParametersIfc` virtual accessors (vtable slots +16, +32, +80,
+120, +136, +168, +224, +304, +528, +712, +768, +784 observed) and emits
each field through the transaction builder.  Running it under Unicorn with
the all-stub interfaces reaches the first accessors and then a debug-log
helper (`GlDbgMath::Log10` 0x2fb0e4 / `GlDbgMath::Logf` 0x2faf90) which is
not available in the harness (it dereferences the process-global log object,
which is relocation-filled and unpopulated in the mapped image).  To go
further one must model the accessor results (a receiver-configuration data
model) *or* stub the debug-log functions and let the serializer walk with
zero-filled accessor structures — the next concrete step.

Separately, the vendor GPS XML was recovered from the owner-local DTK9
`vendor.raw.img` at `/etc/gnss/gps.xml` (1,847-byte config): `FrqPlan=
"FRQ_PLAN_26MHZ_2PPM_49_152MHZ_300PPB"`, `RfType="GL_RF_4755_BRCM_EXT_LNA"`,
`LPmode="false"`, `EnableBeidou="true"`, `EnableGalileo="true"`,
`WarmStandbyTimeout1Seconds="10"`.  These are the vendor defaults that the
Program* serializers would consume — not a protocol claim, a configuration
fact.

### Reachability check past ProgramCommonParameters (exploratory)

A scratch run (not part of `make check`) added three harness-side shims:
`_silence_debug_log()` (point the vendor `GlDbgMath` global proxy at an empty
object), `ret` patches at the `GlDbgMath`/log emit entries (`0x2fd008`,
`0x2fd15c`), and math PLT leaves (`log10`, `pow`, ...) implemented in Python.
With those, and an accessor-return page whose first word is a valid vtable
pointer, the driver walks the whole of `ProgramCommonParameters` and enters
`ProgramSearchParameters` (0x54d190): ~116k recorded interface calls with
`x1 = arg index`, and the per-SV loop reaching 0x54d214 / 0x54d41c / 0x54d514
with chunk arguments `(start=0, end=0xff, sel=0xa)`.

That run is **degenerate**: the accessor answers are a zero page (no receiver
state), the count providers return large values from that page, and the
resulting chunk count is not the vendor's. It therefore proves reachability
of the ProgramSearchParameters loop, not any payload or count. Stop it at the
first landing after the desired function.  No acquisition byte is claimed.
