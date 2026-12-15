# PWN-SENS-FINAL R6 — Phase 2: S1 ROM-identity trial (single bounded attempt)

Date: 2026-12-15 (Europe/Amsterdam)
Branch: cs/pwn-sens-final (PR #128), HEAD 5ce62114
Authorization: owner-approved S1 (A1 A2 A3 A5 A6), physically present.

## Invocation (single, bounded, independent systemd containment)
Transient unit `nuxel-bbd-s1-r6.service` via `systemd-run --wait --collect`:
- Type=exec, KillMode=control-group, RuntimeMaxSec=30 (independent systemd hard
  deadline), TimeoutStartSec=30, TimeoutStopSec=15, SendSIGKILL=yes, Restart=no
- supervisor DEADLINE_SECS=20 (< systemd 30 so supervisor normally restores first;
  the independent deadline remains the authority if the supervisor is stuck)
- RAIL = /sys/devices/virtual/sec/gps/GPS_PWR_EN/value
- lease/lock = /run/lock/nuxel-bbd-trial.{lease,lock}
- ExecStopPost = /usr/libexec/nuxel/nuxel_bbd_trial_guard.sh
- command = `/usr/libexec/nuxel/nuxel_bbd_trial_watchdog.sh /usr/libexec/nuxel/nuxel_bbd_flash --rom-probe --verbose`
- Executed 2026-12-15T14:36:29+01:00, runtime 5.44 s, exit 3.

## Result — HONEST FAILURE at the ROM handshake/response layer
Service result: exit-code status=3/ROM_HANDSHAKE_TIMEOUT (unit failed as expected;
not a crash).

Trial log (verbatim, redacted only for host banner):
```
watchdog: rail energized
bbd-flash: container 897113 B asic=0x004775b0 blobLen=438895 entry=0x00800161 crc_hdr=0x000000c1 decoded=438895
bbd-flash: patch verified: 479 records (BCM47752, entry=0x00800161)
bbd-flash: first memory-write dest=0x00800000 (entry=0x00800161)
bbd-flash: control: SSI:PassThru=1
bbd-flash: autobaud sent (32 x 0x80)
bbd-flash: reliable_rpc id=0: no reliable ACK for seq 2 within 2500 ms (retries=0)
bbd-flash: autobaud=32: no valid GetVersion reply (packets=1 crc_err=0 malformed=0 rpc=0)
bbd-flash: autobaud sent (36 x 0x80)
bbd-flash: reliable_rpc id=0: no reliable ACK for seq 3 within 2500 ms (retries=0)
bbd-flash: autobaud=36: no valid GetVersion reply (packets=2 crc_err=0 malformed=0 rpc=0)
bbd-flash: boot ROM handshake: no valid GetVersion reply (packets=2 crc_err=0 malformed=0 rpc=0)
bbd-flash: control: BBD:PassThru=0
bbd-flash: exit 3 (ROM_HANDSHAKE_TIMEOUT)
watchdog: rail restored and read back as 0
guard: NO_ACTION: no lease at /run/lock/nuxel-bbd-trial.lease (nothing claimed)
```

## Kernel transport evidence (captured for the window)
- `bcm_spi_open++` / `bcm_spi_release++` (ttyBCM session opened and closed)
- tx ctrl 58, rx ctrl 70: Full Duplex Strm mode, 2B Len, with FC
- DBG SPI @ TX <255B = 4 (four TX frames: autobaud32, GetVersion, autobaud36, GetVersion)
- DBG SPI @ RX <255B = 2 (two RX frames returned during full-duplex TX)
- `[SSPBBD] nuxel diag: ... irq_cnt=2 tx=40 rx=0` (tx counter advanced 32→40;
  bcm_ssi_rx path (rx counter) was never invoked — host_req never went high;
  the RX bytes arrived inside the full-duplex TX transfer via bcm_ssi_tx)
- IRQ 441 ttyBCM count = 2 (incremented 0→2), IRQ 443 ssp-shub-int = 1 (unchanged)

## Cleanup / recovery verification
- GPS_PWR_EN before=0, after=0 (readback verified by watchdog)
- /run/lock/nuxel-bbd-trial.lease ABSENT (guard NO_ACTION; no lease left behind)
- unit collected, cgroup gone
- nuxel-http-bridge temporarily stopped+masked during the trial; restored afterwards
  (unmask --runtime + start; is-active=active, is-enabled=enabled)
- sshd active throughout; 0 failed systemd units

## Failure-layer determination
Observed facts:
1. TX reached the SPI controller (tx 32→40; 4 <255B TX frames logged).
2. The MCU drove MISO: 2 CRC-valid TL frames were parsed (crc_err=0 malformed=0),
   one per autobaud/GetVersion attempt.
3. Neither frame contained an RPC record (`rpc=0`, got_version=false), so the
   `reliable_rpc(RPC_GET_VERSION=0, empty)` loop never satisfied its
   `(rpc_id != RPC_GET_VERSION || s->got_version)` completion condition and
   timed out after 2500 ms each time.
4. Therefore the frames were valid TL control frames (size=0, e.g. reliable-ACK)
   — no GetVersion RPC id-3 (3×LE32) response was ever emitted by the device.
   (If the frames had been an echo of the tool's own reliable GetVersion packet,
   payload `00 00` would decode as RPC id 0 len 0 and rpc would be 1; it is 0.)

Layer verdict: **transport/TL framing/CRC and autobaud reached the device; the
failure is at the ROM GetVersion request/response semantics** — the device
(ACK-only response, no version RPC payload) did not answer the lhd-style
reliable RPC (RPC id 0, empty payload, flags F_RELIABLE) with a GetVersion
response (RPC id 3, 12-byte payload).

Corroborating source evidence for the mismatch (offline, no hardware):
- Vendor kernel helper `bcm477x_rpc_get_version()` (bcm_gps_regs.c:48) sends a
  DIFFERENT boot-ROM GetVersion request: raw SSI debug autobaud (cmd 0x80), then
  `transaction_2nd` = TL frame seq=0, size=2, flags=0x0380
  (F_EXT|F_INTERNAL|F_IGN_SEQ), payload `00 01` (RPC id 0, len 1, byte 0x01),
  CRC 0xB1 — NOT the lhd-style reliable RPC (flags F_RELIABLE, empty payload).
- That helper is orphaned (zero callers) and emits SSI cmd 0x80/0x00 (raw
  debug/half-duplex mode), while `/dev/ttyBCM` writes are fixed to full-duplex
  stream mode ctrl 0x58 (2B len + FC) by bcm_spi_open().
- The vendor's commented `transaction_3rd` response template also decodes as a
  valid TL frame with F_EXT and an 8-byte payload, unlike the lhd app-layer
  12-byte id-3 response.

## Conclusion
S1 did NOT achieve genuine ROM first light. Per the mission rule, no S2 was
attempted and no blind retry was made. The concrete technical prerequisite for
a successful S1 is a userspace-addressable boot-ROM path that can emit the
vendor raw-SSI GetVersion transaction (cmd 0x80 / 0x00, internal/ign_seq frame)
or a correction of the ROM request semantics; the current fixed stream-mode
`/dev/ttyBCM` interface cannot emit the vendor raw-SSI autobaud/GetVersion form.

## Follow-up (same session)
After offline corrections (boot-ROM internal sync handshake, extended-flag
parsing, reliable seqId starting at 0, flag-presence ACK/NACK classification),
a bounded S1 retry succeeded: exit 10 ROM_IDENTIFIED with w0=0x004775b0.
See `phase2-s1-success.md`.
