# Operation XLV: TL internal-sync deployment + bounded experiment plan

Commit 2c5bbab0 implements the missing TL internal sync handshake (matched
DTK9 lhd 0x3f0fc/0x3f3d8 send, 0x407f0 internal-message decoder). This
documents the exact next physical step and rollback, to be executed in a
coordinated hardware window (the camera agent must not be mid-capture).

## Deployed files

| file | purpose |
|---|---|
| services/nuxel-orientation/nuxel_ssp_bridge.py | shared transport owner; sync send/parse + gate |
| services/nuxel-gnss/src/nuxel_bbd_tl.py | TL codec; sync request/response helpers |

Install locations on the handset:
- `/usr/libexec/nuxel/nuxel-ssp-bridge` (copy of nuxel_ssp_bridge.py)
- `/usr/lib/nuxel/nuxel-gnss/nuxel_bbd_tl.py` (copy of nuxel_bbd_tl.py)

## Rollback

Before deploy, snapshot both live files; the previous deployed bridge was
sha256 b9aafd740680c1bae54b16df6f55c2afab7fdafdcc35d4a3807aaeef0590b952
(rollback at /var/lib/nuxel/pwn-gnss-final/rollback-20261221T173848Z/).

## Experiment (bounded, one request)

1. Verify MCU healthy (shutdown=0 resetting=0, sensors streaming, no storm).
2. Deploy files, verify sha256, `systemctl restart nuxel-ssp-bridge`
   (supervisor flash-reloads firmware, ~50s).
3. Send one RPC-0 probe with `--rpc-probe --probe-ids 0` (or version-query).
4. Observe the brige journal: expect `tl_sync_tx` (opcode-0 send) followed by
   `tl_sync_rx` (opcode-1 reply) BEFORE the RPC-0 transmit, and then the RPC-3
   reply WITHOUT the RPC-24 assertion loop or SSI RX-zero storm.
5. Abort at the first RX-zero storm; let the supervisor recover.

Success = at least two consecutive correlated exchanges, no RPC-24 loop, no
storm, no reset. A single version reply is NOT transport BAM.

## Falsification paths

If the firmware does not answer opcode 0 with opcode 1 (sync response absent),
the hypothesis is wrong and the next step is to capture the actual internal
opcode the firmware emits (the bounded `tl_internal` event records it).
Do NOT send a guessed navigation chunk in that case.
