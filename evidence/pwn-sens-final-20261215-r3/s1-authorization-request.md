# S1 ROM-Identity Trial — Bounded Authorization Request (R3 requalified)

Date: 2026-12-15 (Europe/Amsterdam)
Requesting agent: PWN-SENS-FINAL R3
Owner decision required: YES (each box below)

## What is requested (ONE sentence)

Authorize **one** bounded, supervised, single-shot **boot-ROM identification** attempt
(`nuxel_bbd_flash --rom-probe`) on the SM-G975F, launched under the requalified host
watchdog, energizing the GNSS RF domain (`GPS_PWR_EN=1`) for seconds, with the exact
scope, criteria and restrictions below.

## Prerequisites — ALL VERIFIED this session (R3)

| # | Precondition | Verified value |
|---|---|---|
| P1 | nuxel-gnss-lhd.service cannot assert rail | disabled + inactive |
| P2 | nuxel-ssp-bridge.service | masked + inactive |
| P3 | No holder on /dev/ttyBCM / bbd_control / bbd_sensor / bbd_patch | none (fuser) |
| P4 | GPS_PWR_EN (gpio145) | out lo, value 0 |
| P5 | vdd_mcu_1p8 | enabled, use_count 0 (never touched by tool/watchdog) |
| P6 | Firmware identity on device | /dev/bbd_patch SHA 0b53f3b0…, 479 F1 records, BCM47752, entry 0x00800161 |
| P7 | Native tools deployed | /usr/libexec/nuxel/{flash,download,host} = a3e47e9f/b5ff92f5/75867281 |
| P8 | Watchdog requalified | 7/7 test properties pass (see below) |
| P9 | Current MCU state | mcu_test=NG,NG,NG, enable=0, no app firmware ("MCU Bin is crashed") |

## Watchdog (requalified, NOT the historical example)

New script: tools/s10plus/ssp-native/nuxel_bbd_trial_watchdog.sh
Test: tools/s10plus/ssp-native/tests/test_trial_watchdog.py (7/7 PASS)

| Property | Result |
|---|---|
| W1 normal child exit (0/non-zero) | rail restored to 0 |
| W2 SIGTERM to child (forwarded, terminal loss) | rail 0, rc 143 |
| W3 SIGINT to wrapper (operator Ctrl-C) | rail 0, rc 130 |
| W4 hard deadline exceeded | child SIGKILLed, rail 0, rc 124 |
| W5 child SIGKILL -9 (crash, skips own cleanup) | WATCHDOG restores rail 0, rc 137 |
| W6b rail precondition guard | refuses non-zero initial rail |

Honest limitation (unchanged): if the WRAPPER is SIGKILL -9, no trap runs and the
rail stays 1; the ONLY recovery is an operator reboot (A5). This is inherent and
cannot be solved in userspace.

The watchdog writes "0" to the rail ONLY after the child exits/deadline fires;
writes "1" exactly once to energize the RF domain; never touches vdd_mcu_1p8 /
mcu_power / MCU_REQ / boot / DTB / DTBO / recovery.

## Exact S1 scope

`nuxel_bbd_flash --rom-probe`:
- opens /dev/ttyBCM (exclusive flock), SSI:PassThru=1
- autobaud 32 x 0x80, 20ms gap, GetVersion (RPC 0), 2500ms window
- if no reply: autobaud 36 x 0x80, 20ms gap, GetVersion, 2500ms window
- NO MemoryWrite, NO StartScratch, NO ServiceStart, NO ESW:READY
- Exit codes: 10 = ROM_IDENTIFIED (success), 3 = ROM_HANDSHAKE_TIMEOUT,
  5 = TRANSFER_REJECTED (NACK), 2 = TRANSPORT_UNAVAILABLE, 70 = CANCELLED

S2 (firmware download + app start) is a SEPARATE grant, only after S1 success.

## Success criterion

CRC-valid TL frame, RPC id 3, first word w0 == 0x004775b0 (ASIC), observed while
a GetVersion request was outstanding. Exit code 10 (ROM_IDENTIFIED).
Exit code 0 from offline verification is NOT first light.

## What will NOT happen

No persistent firmware writes. No regulator cycling (vdd_mcu_1p8 never touched).
No synthetic ESW:READY. No boot/DTB/DTBO/recovery/partition writes.
No speculative retries — one attempt, no blind loops.

## Owner approvals required (tick each)

- [ ] A1: GNSS RF energization (GPS_PWR_EN=1 for seconds, supervised)
- [ ] A2: Accept unresolved readiness (autobaud is a bounded blind attempt, not gated by ROM-ready proof)
- [ ] A3: Grant exactly ONE S1 run (ROM identity only)
- [ ] A5: Accept recovery = host-side restore + operator reboot; NO software rail-cycle
- [ ] A6: Supervising operator present with manual power-off authority

S2 remains separately gated (A4) and is NOT requested here.
