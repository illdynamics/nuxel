# PWN-SENS-FINAL R6 — offline correction after S1 failure & remaining gate

Date: 2026-12-15 (Europe/Amsterdam)
Branch: cs/pwn-sens-final (PR #128), HEAD 5ce62114 + local diagnostic change.

## Why the S1 failure was at the ROM response layer (summary)
The single bounded S1 attempt returned exit 3 with `packets=2 crc_err=0 malformed=0
rpc=0` and kernel `tx=40 rx=0` / `DBG SPI @ RX <255B = 2`.  The two CRC-valid TL
frames carried NO RPC record (a bare reliable-ACK-like control frame).  The
lhd-style reliable GetVersion request (RPC id 0, empty payload, F_RELIABLE) was
therefore accepted at TL level but produced no GetVersion response (RPC id 3,
3×LE32).

## Relevant offline correction applied
1. `tools/s10plus/ssp-native/nuxel_bbd_flash.c` `on_pkt()` now logs, under
   `--verbose`, each received TL frame's seq/flags/size/rel_seq/rel_ack/rel_nack/
   internal plus the first up-to-16 payload bytes.  Before this, a valid CRC
   frame carrying no RPC was invisible in the log (only counted in `packets=N`),
   which prevented distinguishing "ACK-only reply" from "silence" without a
   second hardware run.  Pure logging; no state/behaviour change.
2. Rebuilt aarch64 binary (not deployed; the qualified `eb836cc4…` binary stays
   on the handset until a corrected S1 is authorized):
   sha256 b84f6322b4a31e496eac68cb2e26157dfacedd614b366ef6fab3a346ba83b196
3. `make -C tools/s10plus/ssp-native clean check` remains green.

## Concrete technical prerequisite before another S1
The vendor boot-ROM GetVersion is `bcm477x_rpc_get_version()` (bcm_gps_regs.c:48):
raw SSI debug autobaud (`cmd 0x80`, 32×0x80) then a 14-byte transaction with
`cmd 0x00` and TL body `seq=0, size=2, flags=0x0380 (F_EXT|F_INTERNAL|F_IGN_SEQ),
payload 00 01, crc 0xB1`.  It is orphaned kernel code (zero callers).  The
userspace `/dev/ttyBCM` stream is hardwired by `bcm_spi_open()` to full-duplex
stream mode ctrl `0x58` (2-byte length + 2-byte flow control + cmd 1), so a
userspace tool cannot emit the raw-SSI `0x80`/`0x00` transaction through it.

Options for a future owner-authorized step (not done here; no kernel build/flash,
no partition write):
- A. Kernel-side: expose a bounded native interface (e.g. sysfs/debugfs or an
  ioctl) that invokes the existing `bcm477x_rpc_get_version()` raw-SSI path, or
  add a minimal `--rom-probe` raw-SSI path in `bcm_gps_spi.c`; requires a kernel
  change and normal reboot.
- B. Protocol-side: if the boot-ROM actually accepts the stream-mode TL frame,
  correct the request shape (`00 01` internal/ign_seq frame) in `--rom-probe`,
  then a single bounded S1 re-run under the same containment.

Both need owner authorization for a further physical S1 attempt; per the R6 rule
no blind retry was performed and S2/S3/S4/S5/S6 were not attempted.

## State restored after the trial
- nuxel-http-bridge.service: unmasked (runtime) and started; active/enabled
  (original state).
- GPS_PWR_EN = 0, no trial lease, no transport holders, 0 failed units, SSH active.
- /run/nuxel-exclusivity-r6/ and /run/nuxel-s1-r6/ hold the rollback/saved state.

## Follow-up — correction applied and S1 succeeded
The concrete correction identified here (boot-ROM internal sync handshake
`{0x00, token}` token 1..6, extended-flag parsing, reliable seqId starting at
0, flag-presence ACK/NACK classification, verbose TL evidence) was implemented
and verified offline (make check green), deployed as tool sha256
dae23aaf6095456df6aa2e89f88b7848a0e737faadcb30da9ef5c39b938fd78f, and the
bounded S1 retry returned exit 10 ROM_IDENTIFIED with w0=0x004775b0.
See `phase2-s1-success.md` / `phase2-s1-success-journal.txt`.
