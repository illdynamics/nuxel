# Operation XLV: TL internal sync contract — the missing handshake

Matched owner-local DTK9 `lhd` (SHA-256 `6362e80d…`), disassembled on 2026-12-21
against the exact ELF. Offsets are only valid for this binary; no vendor object
is committed. This recovers the firmware-facing transaction the AP must
perform BEFORE any RPC, and therefore explains the `rpc_engine.cpp:222`
assertion diagnostic that fires after every answered navigation RPC.

## The assertion is a symptom of an unsynchronized RpcEngine session

RPC-24 is the firmware's `<Assert=%s line=%04u Arg2=%08X …>` diagnostic
(previous analysis). It fires after RPC-0/RPC-1/RPC-58 are answered. The
matched `lhd` shows the AP never sends a bare navigation/loader RPC as the
first action. `lhd` first performs a transport-layer **internal sync** that
establishes the reliable receive/send bases. The firmware's RpcEngine
(`rpc_engine.cpp`) asserts when it receives a normal RPC while its
internal session state was never synchronized.

## Recovered sync request (lhd 0x3f0fc -> 0x3f3d8)

At 0x3f1c0..0x3f1e4 the compiler builds the request that is passed to the
transport send at 0x3f3d8:

    0x3f1c4  orr w1, wzr, #0x300       ; TL flags = INTERNAL(0x100)|IGNORE_SEQID(0x200)
    0x3f1c0  add x2, sp, #0x4          ; payload pointer
    0x3f1cc  orr w3, wzr, #0x2         ; payload length = 2
    0x3f1dc  strb wzr, [sp, #0x4]      ; payload[0] = 0x00  (opcode = sync)
    0x3f1e0  strb w8,  [sp, #0x5]      ; payload[1] = token (u8, increments)

So the AP->MCU sync request is a TL packet with flags 0x300 and a two-byte
payload `[opcode=0x00, token]`. It is an **internal** TL message (routed by the
TL INTERNAL flag), NOT an RPC record. `w3` (length) is checked `> 0x401` at
0x3f3fc, confirming the 2-byte payload is a normal internal message.

The TX packet sequence used is `this+0xc56` (incremented at 0x3f420 from the
value loaded at 0x3f40c), i.e. the ordinary outbound TL sequence domain.

## Recovered sync response (lhd 0x407f0 internal-message decoder)

0x40824..0x40848 reads opcode byte `x1[0]` and dispatches through the table at
`0xe0dd` (base 0x4084c, six opcode targets). Opcode 0 falls through to 0x4084c:
it requires `w2 == 2` (two payload bytes) and reads `x1[0+1]` (the token byte)
into `w1` before calling 0x40b10. Opcode 1 is the sync response:

    response = {
      'opcode': 1, 'exact_length': 8,
      'fields': ['opcode', 'token', 'next_packet_minus_one', 'discarded',
                 'reliable_send_base', 'received_packet_base',
                 'next_reliable_receive', 'discarded'],
    }

The eight bytes establish: the next expected packet sequence, the number of
discarded bytes, and the reliable send/receive bases for the session. The
mutation map from the reviewed path:

    0xc56  = next_packet_minus_one + 1   (next inbound packet seq for the AP)
    0x34f0 = reliable_send_base
    0x34f1 = next_reliable_receive
    0x350d = sync active -> False

## Why the bridge stalls the MCU

The shared owner (nuxel_ssp_bridge / nuxel_bbd_tl TransportLayerSession) has
no internal sync send and no internal-message response decoder. It sends the
RPC-0 version probe as its first payload. The firmware's RpcEngine receives a
normal RPC with no prior sync, allocates a response on its reliable/navigation
path, and asserts `rpc_engine.cpp:222`. The assertion leaves HOST_REQ asserted,
the kernel `bcm_ssi_rx` reads a zero SSI length and substitutes 254 in a loop
(the RX-zero storm), and the SSP watchdog resets the MCU.

This is the "initialization/subscription step is missing" root cause. It is
NOT an ACK-policy, framing, reliable-sequence, or sequence-allocation defect;
E9b (TL ACK), E9c (non-reliable probe) and the XLIV ACK suppression already
ruled those out. The correction is to perform the internal sync first, verify
the sync response, and only then send the version/application RPCs that the
firmware answers.

## Field-layout correction (from the 0x40b10 send path)

The sync response is 8 bytes built by lhd 0x40b10 in this exact order:

    [opcode=1, token, +0x428, +0x430, +0x431, +0xc56 (packet seq),
     +0x34f0 (reliable send base), +0x34f1 (next reliable receive)]

The receive path (0x408c0 opcode 1) applies them with:
    +0xc56 = packet_seq_byte + 1
    +0x34f0 = reliable_send_base_byte + 1
    +0x34f1 = reliable_send_base_byte
    +0x428 = the +0x428 byte, +0x431 = the +0x431 byte - 1

The live experiment returned packet_seq_byte=213 and
reliable_send_base_byte=0. With the corrected layout this means the firmware's
next inbound packet sequence is 214 and its next reliable send base is 1.
The bridge already sent RPC-0 with reliable seq 1 (correct), but its
TransportLayerSession receive sequence was unseeded (expected 1), so the
RPC-3 reply that arrived at packet seq 216 was a 69-packet gap and was not
correlated. The remaining correction is to seed the receive packet sequence
from packet_seq_byte so the owner accepts the reply. See SYNC-EXPERIMENT-RESULT.md.
