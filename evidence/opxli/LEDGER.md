# Operation XLI execution ledger

Branch: cs/pwn-gnss-final @ 4ba56148 (origin equal). Handset 10.11.12.99,
SM-G975F beyond2lte, kernel 4.14.253-g73727632c863-dirty #18. At start:
healthy flash instance, camera pipeline concurrently active (nuxel-isp,
camera, gst-count). Pre-existing untracked evidence/notes kept untouched.

| ID | Track | Status | Evidence |
|----|-------|--------|----------|
| XLI-0 | Reconcile repo/handset | DONE | this run, HEAD/origin equal, #18 |
| XLI-1 | 0036 TL contract + tests | IN PROGRESS | bbd_rpc_lh.c, nuxel_bbd_tl.py, nuxel_ssp_bridge.py |
| XLI-2 | RPC-24 transaction semantics | IN PROGRESS | vendor lhd RE + hardware |
| XLI-3 | SSI RX-zero deadlock fix | PENDING | bounded instrumentation |
| XLI-4 | BAM1 sustained transport | PENDING | hardware |
| XLI-5 | BAM2 BRI/MEIF init | PENDING | hardware |
| XLI-6..A36 | acquisition/fix/apps/36 gates | PENDING | see final matrix |

## Operation XLII checkpoint (2026-12-21, continuation)

Current handset was checked before any transmission: boot
`a1f27aaa-596c-4e5f-9879-a151ba3b46e2`, kernel #18, MCU firmware serial 2,
`nuxel-ssp-bridge` active, `nuxel-gnss-lhd` inactive. The deployed bridge and TL
hashes are `7ceb07cb...8a0a10` and `d599ed36...36790172`. The current boot's
bridge stats had zero GNSS requests and zero TL packets, and the kernel log had
zero `RX length is still read to 0` lines. The firmware remains loaded and the
sensor bridge is healthy. This continuation did not restart or reload it.

The final XLI post-ACK scripts polled for only 8 seconds, while the bridge's
default probe deadline is 10 seconds. Their absent result files are therefore
**not** zero-byte firmware responses. The XLI log shows the first request's
RPC-3 and repeated RPC-24 notifications, but does not prove a successful
second exchange. Earlier RPC-24 frames have TL flags `0x280` (internal and
ignore-sequence), sequence zero, and no reliable bit. ACKing every such frame
was not justified. The latest `TransportLayerSession` only emits ACK intents
for reliable frames or its delayed ACK threshold; whether the MCU consumed a
specific ACK remains unproved because the XLI capture omitted actual ACK wire
bytes and receiver state.

The repo now records exact outbound request and ACK wire bytes in bounded
GNSS events. A probe result distinguishes any observed RPC from an explicitly
expected RPC ID, marks expiry, and carries actual firmware generation and
sequence IDs. RPC-24 alone can no longer be called a correlated reply. The
new code is committed for packaging but was **not deployed** in this checkpoint:
restarting the healthy shared sensor owner solely for diagnostics would force
a firmware reload without a transport fix.

Offline verification: 379 relevant Python tests passed; the requested Maps
master-policy Node test passed after fixing its loader for the existing
`type: module` package boundary. No physical GNSS fix, acquisition, Maps,
Weather or third-party application success is claimed.

Next executable experiment: first finish matched-lhd RPC-24 field and
transaction-state recovery, and instrument kernel SSI `host_req`, both header
reads, decoded length, readback length, RX ring occupancy, IRQ count and
reset count. Then deploy the bounded bridge instrumentation with rollback,
send a **single** RPC-0 request carrying `expected_rpc_id=3`, the current
firmware generation and a 10-second bridge window, and wait at least 12
seconds for its result. Compare actual ACK wire bytes with the MCU's next TL
frame and SSI transition. Continue to request two only if bypass streaming
and SSI lengths remain healthy. Abort on the first zero-length storm and let
the supervisor recover; never infer a firmware reply from a missing file.
