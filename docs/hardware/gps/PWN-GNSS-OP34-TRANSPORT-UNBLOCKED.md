# Operation XXXIV — GNSS transport unblocked (reliable sequence + 1000-byte MEIF chunking)

Date: 2026-12-20 (Europe/Amsterdam)
Branch: cs/pwn-gnss-final
Device: SM-G975F beyond2lte, kernel 4.14.253-g73727632c863-dirty #17,
boot 6d9d40be (same boot as Op. XXXIII session 2).

All facts below are live evidence from the handset (root SSH) and the
hash-matched DTK9 `gpsd`/`lhd` machine code. No application-layer response was
fabricated or claimed.

## 1. Root cause 1 — the TL reliable sequence is one shared session counter

First live `--version-query` of the session returned a TL packet with
`flags=9` (`F_ACK | F_REL_NACK`) and reliable-NACK detail 0
(`ack_seq=170`). Decoded against the vendor reliable receive logic
(`lhd 0x403dc..0x40490`: accept iff incoming == last_accepted+1 else send
`F_ACK|F_REL_NACK` whose detail is the last accepted sequence) and the
NACK handler (`lhd 0x40674`: retire prefix through reported base, resend
suffix), the detail is the peer's **last accepted reliable sequence**.

The MCU transport-layer reliable receive state is **one session counter shared
by every RPC on /dev/ttyBCM**. The firmware loader (`nuxel_bbd_flash --flash`)
ends with the post-start GetVersion at reliable sequence 0 (it resets
`rel_seq = 0xFF` then `++`), so the next reliable sequence the MCU accepts is
**1**. The bridge had been sending reliable sequence 0 (per-boot default
`stats['gnss_requests']` = 0), which the MCU NACKed forever (detail 0).

Fix (bridge): `gnss-reliable-seq.json` in `/run/nuxel-mcu` tracks the next
sequence across bridge restarts in the same boot; a reliable ACK detail `d`
sets next=`d+1`; a reliable NACK detail `d` sets next=`d+1` and retries the
same pending request exactly once at that sequence (no unbounded loop).
First live result after the fix: reliable sequence 1 accepted with
`flags=5` (`F_ACK|F_REL_ACK`, reliable_ack_seq=1).

## 2. Root cause 2 — the lhd RPC-30 path rejects any RPC record >= 0x400 bytes

The first init-transaction send produced reliable ACKs for the transactions
whose TL payload was <= ~1109 bytes but **no ACK and no NACK** for the
101-record transaction (TL payload 1141). Vendor machine code:

* `lhd GlReqSm::SendRpc` (0x3e474) at 0x3e514: `cmp w10,#0x400; b.lo` —
  an assembled RPC record >= 1024 bytes is logged and **dropped**.
* `lhd RpcTxNavigationEncoder` send path (0x36068..0x36178): the MEIF byte
  stream (a5 93 ... a5 68) is cut into chunks of at most `0x3e8` = 1000 bytes
  (`cmp w8,#0x3e8; csel`), each emitted as its own RPC-30 message
  (`RpcTxNavigationEncoder::Data` 0x3dbd4 -> `u16(len) + chunk`).

Fix (bridge): an `init` transaction's MEIF frame is split into <= 1000-byte
chunks; each chunk is sent as an RPC-30 reliable request after the previous
chunk's reliable ACK. Live result: all 7 transactions / 9 chunks accepted
(reliable ACKs 1..9), including the 101-record transaction.

## 3. Current live state (after the fixes)

* `nuxel-ssp-bridge` (sha256 6a814d38.. was the pre-chunking build; the live
  build is the chunking build) running, firmware fresh-loaded (serial 2),
  sensors healthy.
* 271-record receiver-parameter walk (7 vendor `GlMeSrdTransaction`s at
  `Complete()` boundaries [12,41,70,99,126,227,271]; total digest
  `b5d6ddfe...` identical to the verified vendor walk) emitted through the
  shared owner: **9/9 chunks reliable-ACKed**.
* `gcm_get_version` (RPC-30) reliable-ACKed.
* **No RPC-31 application payload**: `gnss_rx_rpcs=0`, `gnss_rpcs=0`.
  Transport acknowledgement is not application acceptance.

## 4. Remaining blocker (unchanged, now precise)

No application-layer response / receiver initialization: RF frequency plan
(needs the multi-carr rf_init production values, 3 of 13 u32 firmware/NV-gated)
and `esw_sat_rpc_init` payloads are not yet sent; the GNSS receiver core has
not answered any ESW RPC yet. `SetAsicParams` is local-only.

## 5. Native code touched

* `services/nuxel-orientation/nuxel_ssp_bridge.py` — reliable-seq tracking,
  NACK retry, 1000-byte MEIF chunking, bounded `gnss_events` timeline,
  `kind=init` IPC.
* `services/nuxel-gnss/src/nuxel_gnss_transport.py` — `request_document`,
  `request_init`.
* `services/nuxel-gnss/src/nuxel_gnss_runner.py` — `--init-send`,
  owner-path import fix for `/usr/libexec/nuxel`.
* `services/nuxel-gnss/src/nuxel_gnss_init_transactions.json` — the 7
  verified transactions (digest pinned).
* Tests: 123 nuxel-gnss, 151 nuxel-orientation, 259 ssp-runtime passing.
