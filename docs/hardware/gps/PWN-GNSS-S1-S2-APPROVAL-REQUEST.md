# PWN GNSS — S1/S2 owner-approval request (2026-12-15)

Plain-output approval request. `request_user_input` is unavailable in this
bridge, so the exact scoped authorization required is stated here.

## Background (verified this session)

- Handset `root@10.11.12.99` is reachable, SM-G975F/beyond2lte, kernel
  `4.14.253-g73727632c863-dirty #6`.
- Live MCU state: `mcu_name=BCM47752KUB1G`, `nuxel_hub_diag` =
  `mcu_probe=1 shutdown=1 resetting=1 sensor_state=0x3feff enable=0x0
  shub_irq=443`; SSP transfer counters `tx=0 rx=0`, `mcu_resp=1 irq_en=0`.
- Running kernel EXPORTS `bcm477x_rpc_get_version`, `bcm_get_bcm_gps`,
  `nuxel_ssp_bringup_hw` — the phase-1 ROM-sync and bring-up symbols are
  present (patch 0026 + 0020/0023 are at least partially built in).
- `GPS_PWR_EN=0`, no `/dev/ttyBCM` holder, `nuxel-gnss-lhd.service` inactive.
- Vendor GNSS artifacts recovered + hash-verified (see
  PWN-GNSS-MEIF-PROTOCOL-RECOVERY.md); position is host-side GlPe.

## S1 — bounded supervised ROM-identity probe

SCOPE (exactly this, nothing more):

1. Verify transport ownership: confirm no process holds `/dev/ttyBCM` /
   `/dev/bbd_*`; confirm the sensor agent has no active SSI session.
2. Without cold-cycling any regulator, open `/dev/ttyBCM`, send the bounded
   autobaud sequence, submit ONE `GetVersion` (RPC id 0, empty body), and
   decode any CRC-valid `GetVersion` RESPONSE (RPC id 3, 3x LE32).
3. Capture attributable physical response evidence (rail state, IRQ count,
   tx/rx counters, kernel journal) before/after.
4. On timeout/NACK/silence: close transport, restore `/dev/bbd_*` to the
   pre-trial state, and STOP (single trial, no retry of an unchanged
   sequence).

EXPECTED result: a CRC-valid `GetVersion` reply with a documented ROM
identity, OR a documented honest `ROM_HANDSHAKE_TIMEOUT` / NACK.

Note: if the kernel's `bcm477x_hello()` gate blocks SSI RX because the MCU is
in `shutdown=1 resetting=1` (IRQ disabled), the S1 probe through `/dev/ttyBCM`
may be impossible without first re-entering the boot-ROM window — which is
explicitly OUT of scope for S1 and requires the separate S0 kernel decision
below.

## S2 — firmware download / application start trial

SEPARATE authorization, only after S1 succeeds and its ROM identity is
reviewed. SCOPE:

1. Assert `GPS_PWR_EN`/hub rail per the reviewed sequencing (no speculative
   cold-cycle; use the reviewed single-owner enable path).
2. Download the hash-verified embedded patch (SHA-256 `0b53f3b0…`, 897113 B;
   decoded 438895 B; 479 F1 records; ASIC `0x004775B0`; entry `0x00800161`)
   via `MemoryWrite` (RPC 5) per record, 479 records.
3. `StartScratch` (RPC 46) then `ServiceStart` (RPC 55) with the reviewed entry.
4. Post-download `GetVersion` must return `w0 == 0x004775B0` (matching).
5. Only on verified success emit `ESW:READY`; otherwise restore safe state and
   report the precise failure.

## Explicit authorization needed from the owner

Reply in normal conversation with something like:

> "I authorize the S1 ROM-identity probe on the handset as scoped above
> (single bounded trial, no firmware write, no regulator cold-cycle), with
> rollback to the current fail-closed state on any failure."

and, separately, after S1 is reviewed:

> "I authorize the S2 firmware download and application start on the handset
> as scoped above, with the verified patch, on the condition that any
> non-matching post-download identity triggers immediate safe-state restore."

## S0 — kernel decision (may be required before S1)

The live hub is `shutdown=1 resetting=1` with `irq_en=0`. If the phase-1 ROM
sync cannot reach the boot ROM through the current SSI path because the hub is
still in its post-probe reset/shutdown state, then either:

(a) the already-built `nuxel_bringup` path must be invoked once — BUT this
    performs a regulator cold-cycle (patch 0025), which is explicitly
    forbidden for speculative use; or
(b) a minimal evidence-supported kernel correction is required to expose the
    raw-SSI phase-1 sync without the cold-cycle side effect.

This decision requires explicit owner approval before any boot-image flash.
No boot image has been modified this session.

## Independent work completed this session (no approval required)

- Recovered + hash-verified all vendor GNSS artifacts.
- Deep-analyzed ME2PE/MEIF/GlPe architecture (new protocol-recovery doc).
- Verified full `dfcbf77a` regression suite (Python, Node, native SSP).
