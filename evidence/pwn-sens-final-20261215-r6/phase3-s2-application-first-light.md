# PWN-SENS-FINAL R6 — S2 APPLICATION FIRST LIGHT (exit 0, ESW:READY)

Date: 2026-12-15 (Europe/Amsterdam)
Branch: cs/pwn-sens-final (PR #128)
Authorization: owner-approved S2 (A4) conditionally after S1 success; prerequisites
verified: S1 exit 10 + clean recovery, firmware identity re-verified in-tool at S2
start, exclusivity enforced (bridge stopped+runtime-masked), S2-specific deadline.

## Path
1. First S2 attempt (tool dae23aaf…, no post-start sync): 479/479 MemoryWrite
   ACKed, StartScratch+ServiceStart sent, then the confirmation GetVersion got
   `TL seq=0 flags=0x0019 (F_ACK|F_REL_NACK|F_MSG_LOST) rel_nack=255` -> exit 7
   APP_START_MISSING (the freshly-started application restarts its TL reliable
   sequence and expects the autobaud+sync handshake first, like vendor lhd
   state 13 FD_WAIT4APP -> state 2 FD_WAIT4AUTOBAUD).
2. Offline correction: after ServiceStart+wait, reset session seq (rel_seq =
   0xFF -> first reliable seqId 0), resend autobaud (32x0x80), run
   rom_sync_handshake(), then the reliable confirmation GetVersion.
   Rebuilt tool sha256 cd97169767587dee106f1bc1192b9ef4972bedbbac36dd14b5f7559c5c2f5a5c
   deployed to /usr/libexec/nuxel/nuxel_bbd_flash.

## S2 result — genuine application first light
Transient unit `nuxel-bbd-s2b-r6.service`: Type=exec, KillMode=control-group,
RuntimeMaxSec=180 (independent hard deadline), supervisor DEADLINE_SECS=120
(appropriate for the complete 479-record transfer; measured runtime 50.9 s),
ExecStopPost ownership-gated guard, bridge stopped+runtime-masked.
`nuxel_bbd_flash --flash --verbose` -> exit 0 GENUINE_VERIFIED_SUCCESS.

Key journal lines (verbatim):
```
bbd-flash: control: SSI:PassThru=1
bbd-flash: autobaud sent (32 x 0x80)
bbd-flash: rom sync: sent internal token 1
bbd-flash:   TL seq=0 flags=0x0180 size=8 ... internal=1
bbd-flash:     payload[8]: 01 01 00 00 ff 00 00 ff
bbd-flash: rom sync: reply token 1 accepted
bbd-flash: GetVersion RESPONSE (id=3): w0=0x004775b0 (payload 12 bytes)
bbd-flash: boot ROM identified: GetVersion reply w0=0x004775b0
bbd-flash: MemoryWrite #0 ACKed dest=0x00800000
...
bbd-flash: MemoryWrite #478 ACKed dest=0x0086a54c
bbd-flash: firmware transfer confirmed: 479/479 writes ACKed
bbd-flash: StartScratchApp (RPC 46, entry=0x00800161) sent
bbd-flash: ServiceStart (RPC 55, entry=0x00800161) sent
bbd-flash: post-start autobaud sent (32 x 0x80)
bbd-flash: rom sync: sent internal token 1
bbd-flash:   TL seq=0 flags=0x0180 size=8 ... internal=1
bbd-flash:     payload[8]: 01 01 00 00 ff 00 00 ff
bbd-flash: rom sync: reply token 1 accepted
bbd-flash:   TL seq=2 flags=0x0000 size=14 ...
bbd-flash:     payload[14]: 03 0c b0 75 47 00 1f 43 06 00 00 00 00 00
bbd-flash: GetVersion RESPONSE (id=3): w0=0x004775b0 (payload 12 bytes)
bbd-flash: application confirmed: post-download GetVersion w0=0x004775b0
bbd-flash: control: BBD:PassThru=0
bbd-flash: control: ESW:READY
bbd-flash: READY (firmware verified + app confirmed)
bbd-flash: exit 0 (GENUINE_VERIFIED_SUCCESS)
watchdog: rail restored and read back as 0
guard: NO_ACTION: no lease at /run/lock/nuxel-bbd-trial.lease (nothing claimed)
nuxel-bbd-s2b-r6.service: Deactivated successfully.
```

## Proof the application (not the boot ROM) answered the confirmation
- Post-download GetVersion payload `03 0c b0 75 47 00 1f 43 06 00 00 00 00 00`
  has w0=0x004775b0 (ASIC) but w1=0x0006431f vs the ROM reply's w1=0x0004527c
  (different build/version word) — the reply came from the downloaded app.
- Kernel after app start: `[SSPBBD] Sensors of MCU are ready!`,
  `ssp_enable, new enable = 1, old enable = 0`; factory test changed from
  `mcu_test=NG,NG,NG` (app absent) to `mcu_test=BCM47752KUB1G,NG,OK` (part OK).
- `ESW:READY` was emitted by the tool only after the verified app confirmation.
- Cleanup: rail restored 0, lease removed, guard NO_ACTION, unit deactivated,
  sshd active, 0 failed units.

========================================
BAM! BCM47752 APPLICATION FIRST LIGHT
========================================
