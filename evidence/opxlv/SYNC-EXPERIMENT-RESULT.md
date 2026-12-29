# Operation XLV: TL internal-sync experiment — sync works, assertion remains

Commit 2c5bbab0/1264b7a3 deployed the matched-lhd TL internal sync handshake
to the handset (bridge sha256 51bbe74d…, tl 76981873…; rollback
/var/lib/nuxel/pwn-gnss-final/rollback-20261221T183210Z). One bounded RPC-0
probe was run against a freshly re-flashed healthy MCU.

## Genuine new result: the sync handshake is REAL and completes

Bridge events (bounded, /run/nuxel-ssp-bridge/stats.json):

1. tl_sync_tx  token=1 tl=146  wire b0009202800300000001b1b001
   (internal TL message opcode 0 [0,1], flags EXTENDED|INTERNAL|IGNORE_SEQID)
2. tl_sync_rx  token=1 next_packet_minus_one=146 reliable_send_base=0
              received_packet_base=213 next_reliable_receive=0
   (opcode 1, 8 bytes — the firmware synchronizes its reliable/sequence bases)
3. tx          kind=probe rpc_id=0 tl=147 rel=1
4. rel_ack     seq=1 ack_seq=147  (firmware accepted reliable RPC-0)
5. raw_rx      seq_id=216 flags=0 payload 030c b07547001f43060000000000
               (the genuine RPC-3 version reply, asic id 0x004775B0, 4 ms)
6. raw_rx x11  seq_id=0 flags=640 (0x280) payload 1824 de00 … rpc_engine.cpp
               (the rpc_engine.cpp:222 assertion diagnostic loop, ~1/s)
7. timeout     replies=12  (probe concluded; the RPC-3 was not correlated)

Then the usual SSI RX-zero storm (2061 msgs) -> check_wait_event -> reset_mcu.

## What this proves and disproves

- PROVES the matched lhd internal sync is a real firmware handshake: the MCU
  answers opcode 0 with opcode 1 and reports next_packet_minus_one=146,
  received_packet_base=213, reliable_send_base=0, next_reliable_receive=0.
- DISPROVES that the missing sync alone causes rpc_engine.cpp:222: the
  assertion still fires after an acknowledged, synchronized RPC-0.

## The remaining defect this experiment exposes

The sync response's sequence/reliable bases were RECORDED but NOT APPLIED to
the shared owner's TransportLayerSession / reliable sequence state. The bridge
sent RPC-0 at reliable seq 1 (its own post-load assumption), while the sync
response reported the firmware's received_packet_base=213. The RPC-3 reply
arrived at packet seq_id=216 — far from the bridge parser's expected packet
seq (~147) — so the probe's correlation did not match the reply and reported
"no reply" despite the genuine RPC-3 bytes arriving 4 ms after the request.

Two distinct findings therefore remain open:
  A. The bridge must SEED its TransportLayerSession packet-seq / reliable-seq
     from the sync response (received_packet_base / next_packet_minus_one /
     reliable_send_base / next_reliable_receive) instead of assuming seq 1.
  B. Even with a synchronized session, the firmware still asserts
     rpc_engine.cpp:222. Whether the assertion is a consequence of the
     unsynced sequence (A) or an independent firmware invariant is not yet
     established; the next experiment must test A before concluding B.

No fix claim. The MCU was re-flashed healthy after the experiment.
