# PWN-SENS-FINAL R6 — S1 ROM FIRST LIGHT CONFIRMED (ROM_IDENTIFIED, exit 10)

Date: 2026-12-15 (Europe/Amsterdam)
Branch: cs/pwn-sens-final (PR #128)
Authorization: owner-approved S1 (A1 A2 A3 A5 A6), physically present.

## Path from the honest failed S1 to confirmation
1. R6 first S1 attempt (tool `eb836cc4…`, no boot-ROM sync step): exit 3, 2
   CRC-valid TL frames with no RPC. Diagnosed as the ROM response layer.
2. Offline analysis against the matched vendor lhd (hash 6362e80d…) and the
   kernel GPL `bbd_rpc_lh.c`/`bcm_gps_regs.c` showed the missing pieces:
   a. Boot-ROM sync handshake: the host must send an INTERNAL+IGN_SEQ TL frame
      seq=0, payload {0x00, token} (token 1..6, ~100 ms cadence) and accept the
      device's internal reply {0x01, token, ...} BEFORE the version request.
      (`bcm477x_rpc_get_version()` transaction_2nd == this exact frame:
       b0 00 00 02 80 03 00 00 00 01 b1 b0 01, crc 0xB1.)
   b. tl_parse dropped the F_EXT high byte from the exposed flags, so
      F_INTERNAL/F_IGN_SEQ were invisible and internal frames misclassified.
   c. Reliable sequence: the remote reliable receiver expects seqId 0 first
      (0xFF init): sending seqId 2 produced exactly the observed
      F_ACK|F_REL_NACK (flags 0x0009) with detail 0xFF.  The tool started at 2.
   d. rel_ack/rel_nack/reliable were derived from detail != 0, which would
      misclassify the ACK for seqId 0 (detail 0 is legitimate).
3. Offline fixes implemented + regressions:
   - rom_sync_handshake(): internal token 1..6 sync before GetVersion
   - tl_parse: keep full 16-bit flags; flag-presence-based classification
   - reliable seqId counter starts at 0xFF -> first reliable packet seqId 0
   - verbose TL frame logging (seq/flags/size/details/payload bytes)
   - tests: vendor sync frame bytes, internal sync reply classification,
     first-rel-seq-0 + detail-0 ACK classification, NACK 0xFF classification,
     success-path with sync+GetVersion (only GetVersion RPCs emitted)
4. Rebuilt aarch64 tool sha256
   dae23aaf6095456df6aa2e89f88b7848a0e737faadcb30da9ef5c39b938fd78f
   deployed to /usr/libexec/nuxel/nuxel_bbd_flash (prior builds preserved as
   .bak-r6-pre-syncfix / .bak-r6-pre-seqfix).

## S1 result — genuine ROM first light
Transient unit `nuxel-bbd-s1-r6c.service`: Type=exec, KillMode=control-group,
RuntimeMaxSec=30 (independent deadline), supervisor DEADLINE_SECS=20,
ExecStopPost ownership-gated guard, bridge stopped+runtime-masked for exclusivity.
`nuxel_bbd_flash --rom-probe --verbose` -> exit 10 ROM_IDENTIFIED.

Journal (verbatim):
```
watchdog: rail energized
bbd-flash: control: SSI:PassThru=1
bbd-flash: autobaud sent (32 x 0x80)
bbd-flash: rom sync: sent internal token 1
bbd-flash:   TL seq=0 flags=0x0180 size=8 rel_seq=0 rel_ack=0 rel_nack=0 internal=1
bbd-flash:     payload[8]: 01 01 00 00 ff 00 00 ff
bbd-flash: rom sync: reply token 1 accepted
bbd-flash:   TL seq=1 flags=0x0005 size=0 rel_seq=0 rel_ack=0 rel_nack=0 internal=0
bbd-flash:   TL seq=2 flags=0x0000 size=14 rel_seq=0 rel_ack=0 rel_nack=0 internal=0
bbd-flash:     payload[14]: 03 0c b0 75 47 00 7c 52 04 00 00 00 00 00
bbd-flash: GetVersion RESPONSE (id=3): w0=0x004775b0 (payload 12 bytes)
bbd-flash:   RPC id=3 len=12
bbd-flash: boot ROM identified (autobaud=32): GetVersion w0=0x004775b0
bbd-flash: boot ROM identified: GetVersion reply w0=0x004775b0
bbd-flash: control: BBD:PassThru=0
bbd-flash: exit 10 (ROM_IDENTIFIED)
watchdog: rail restored and read back as 0
guard: NO_ACTION: no lease at /run/lock/nuxel-bbd-trial.lease (nothing claimed)
```

Success criteria check:
- Genuine CRC-valid GetVersion response: TL seq=2 flags=0 size=14, payload
  = RPC id 3, len 12 (CRC validated by the parser; crc_err=0 malformed=0).
- Matching BCM47752 ASIC identity: w0=0x004775b0 == EXPECT_ASIC 0x004775B0.
- Correlated with an outstanding request: the GetVersion request was sent
  reliably as rel_seq 0, ACKed by TL seq=1 flags=0x0005 (F_ACK|F_REL_ACK), then
  the response arrived in seq=2. rom_identity_exit_for_w0() single production
  decision path returned EXIT_ROM_IDENTIFIED.
- Exit code 10 ROM_IDENTIFIED.
- Raw RX/TX evidence: verbose TL frames with payload bytes + kernel SPI log
  (bcm_spi_open/release, DBG SPI TX/RX, nuxel diag tx=134, irq_cnt=8).
- Recovery/cleanup verified: GPS_PWR_EN back to 0 (readback), lease removed,
  guard NO_ACTION, unit collected, sshd active, 0 failed units.

========================================
BAM! BCM47752 ROM FIRST LIGHT CONFIRMED
========================================
