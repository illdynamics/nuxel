# Operation LII execution ledger (cs/pwn-gnss-final)

## Resume state (2026-12-23, ~23:40 CET)
- Branch cs/pwn-gnss-final, HEAD 05687b3b == origin. Owner change pwn-gps.md preserved.
- Handset 10.11.12.99 boot_id 1bef27f4-7082-432f-bf22-0ccf4bd46220, kernel
  4.14.253-g73727632c863-dirty, uptime 10:30h. nuxel-ssp-bridge active,
  /dev/ttyBCM owner pid 739794 (bridge). nuxel-gnss-lhd inactive.
- Firmware generation at resume: `...:3:1798046023.9977758` (serial 3, LI end).
- Deployed hashes == HEAD (verified sha256): bridge 8f88eac5..., meif_8002
  77e983b2..., transport d0aba311....
- Offline: opflii_preflight 3/3 (incl --image ram_image.bin sha 49bfe26d...),
  test_nuxel_meif_8002 14/14.

## State-machine reverse-engineering (matched ram_image, base 0x800000)
Outer `GlMe_PeIfImpl` MEIF CONTEXT dispatch (tbh 0x81c41a, 8 halfwords):
  requested state (index = state-1):
    SETUP(1)      -> 0x81c42e (log; -> 0x81c7f8 -> emit ERROR 0x1001, trans=-1)
    OFF(2)        -> 0x81c680
    SLEEP(3)      -> 0x81c5a4
    IDLE(4)       -> 0x81c446
    ON(5)         -> 0x81c6a6
    POWER_SAVE(6) -> 0x81c6e6
    TEST(7)       -> 0x81c746
    SHUTDOWN(8)   -> 0x81c78c
  Same-state shortcut at 0x81c3ca: requested == current -> 0x81c76e echo
  (STATE_REPORT via vtable+0x114), matching E3 ctrl_setup report current=1
  requested=1.
Secondary TBB at 0x81c464 (index = CURRENT-1, states 1..7) inside the
  IDLE(4) handler 0x81c446:
    current SETUP(1)      -> 0x81c470  (the 0x8006 path)
    current OFF(2)        -> 0x81c47e
    current SLEEP(3)      -> 0x81c48c
    current IDLE(4)       -> 0x81c598  (default -> 0x81c7f8 -> 0x1001)
    current ON(5)         -> 0x81c550
    current POWER_SAVE(6) -> 0x81c542
    current TEST(7)       -> 0x81c504
  The SETUP(1)-current branch 0x81c470..0x81c4d4 calls vtable+0x8c
  (r1=sp+6 out, r2=sp+4 status byte); status byte 0 -> vtable+0x118 with
  r1=0x8006 (error), then both paths converge at 0x81c4d4 (vtable+0xe8).
- Firmware string "MEIF:Trans in progress(%d->%d),control_msg(%d) rejected!"
  (ram_image 0x81c83a) and ctrl_msg handler 0x81c164: [r4+8] is the
  transition-in-progress flag/target; a control while it is set (and != -1
  and != requested) is rejected with ERROR 0x1001.

## Physical experiments (generation unchanged throughout:
## 1bef27f4-7082-432f-bf22-0ccf4bd46220:3:1798046023.9977758)
- E-opli-4 (`.tmp-opli/e4_setup_idle.py`, results on handset
  /var/lib/nuxel/evidence/opli/e4-results.json):
    health RPC-1 -> RPC-4 (correlated, 16 ms)
    start28 RPC-28(01) -> transport ACK only (no app reply)
    ctrl_setup_confirm CONTROL(1) -> ACK (msg 0, rx_serial 0x0104, tx 2)
        => SETUP transition ACCEPTED (real transition; E3's same-state
           report current=1 was an echo)
    ctrl_idle CONTROL(4) -> ERROR msg 2, code 0x8000 (rx_serial 0x0205, tx 3)
        arrived ~4.3 s after send => genuine correlated rejection of IDLE
    version_8002 -> timeout
- E-opli-5 (`.tmp-opli/e5_state_probe.py`): after E4 the same-state CONTROL(1)
  times out (state no longer SETUP); RPC-1/RPC-4 healthy (19 ms); version
  timeout.
- E-opli-6 (`.tmp-opli/e6_idle_echo.py`): CONTROL(4) x2 timeout, version
  timeout.
- Transport health throughout: RPC-1->RPC-4 correlated; zero
  "RX length is still read to 0"; zero reset_mcu; generation stable.

## Falsified / corrected
- LI's secondary-TBB mapping (index = current-1) is right only for the
  IDLE-request handler 0x81c446; the OUTER dispatch (tbh 0x81c41a) maps
  requested state directly. IDLE(4) from SETUP reaches 0x81c470 (the
  0x8006 path) — NOT the default 0x81c598.
- "IDLE from SETUP is legal" — falsified: physical E4 control IDLE(4)
  returned ERROR 0x8000 (correlated), and the static path for
  IDLE-from-SETUP is the 0x8006 error branch (status byte 0).
- "Silence settles transport choice" — not used.

## Open
- Exact meaning of ERROR 0x8000 vs the static 0x8006 of the SETUP-current
  branch. Need the raw rpc31_hex (slimmed out of E4) to confirm code bytes.
- Whether the operational state must be reached via PASSTHROUGH(10) then
  IDLE(4) (E1 showed PASSTHROUGH accepted from RESET).
- First unresolved transition: from whatever state E4 left the receiver in
  (non-SETUP, control-silent), to a state that admits 0x8002.

## E-opli-8 (fresh gen `...:2:1798059136.8773541`, deployed bridge 1905b9e3…)
Raw ERROR frame captured (rpc31_hex 3400a593…):
  body = 00 80 00000000 00000000 00000000 "GPS BB not responding -- ERR\n"
  => meif_error_code 0x8000 has a TEXT payload: **GPS BB not responding**.
  The firmware's GlMe_PeIFImpl::CommunicationBreakdown emits this
  (ram_image 0x8146e0; companion AsicMismatch "GPS Asic mismatch -- ERR").
  It is NOT the 0x8006 static branch of 0x81c470.
Order: health RPC-1->RPC-4 (9 ms); start28 (transport ACK only);
ctrl_setup_probe -> same-state STATE_REPORT current=1 requested=1 (serial 1;
a *provisional* result — the terminal reply never came and the client now
correctly times out with provisional=true and the reports);
ctrl_idle -> ERROR 0x8000 "GPS BB not responding"; version -> timeout.

## State-transition table (matched ram_image, base 0x800000)
Outer tbh 0x81c41a (index requested-1, states 1..8):
  SETUP(1)  -> 0x81c42e -> 0x81c7f8 ALWAYS ERROR 0x1001 (illegal transition)
  OFF(2)    -> 0x81c680 : allowed only from current IDLE(4) (0x81c7a6)
  SLEEP(3)  -> 0x81c5a4 : allowed only from current IDLE(4)
  IDLE(4)   -> 0x81c446 : allowed from SETUP/OFF/SLEEP/ON/POWER_SAVE/TEST;
               IDLE->0x81c598 -> 0x1001; others (RESET etc) -> 0x1001
  ON(5)     -> 0x81c6a6 : from IDLE(4) (0x81c6c6) or POWER_SAVE(6)->0x81c760
  POWER_SAVE(6) -> 0x81c6e6 : from current ON(5) only
  TEST(7)   -> 0x81c746 : from IDLE(4)
  SHUTDOWN(8)-> 0x81c78c : from IDLE(4)
  PASSTHROUGH(10) has a dedicated path (0x81c35e..0x81c3c8) that does NOT
  go through the outer tbh (vtable+0x7c/+0x28 with r1=10).
ACK semantics (corrected): the handler emits MEIF ACK (msg 0) at
0x81c2fe-0x81c302 (vtable+0x24, r1=requested) for EVERY control message
BEFORE the transition dispatch.  An ACK therefore only acknowledges receipt;
it is NOT transition acceptance.  (E4's "ctrl_setup_confirm ACK" was this
generic ack; the subsequent 0x1001 was dropped by the bridge because the
pending slot was cleared on the msg-0 ack — a bridge contract issue.)

## Client/bridge fixes deployed (rollback /var/backups/nuxel/oplii-20261223T215116Z)
- bridge 1905b9e32bff... : MEIF ERROR 0x1001 operands decoded as u32
  (state_from body[2:6], state_to body[6:10]) per vendor ldp w3,w4,[x19,#8];
  old u16 decode read the high half of "from" as "to" (e9 ctrl_off 1->0).
- transport e848f9e8... : SharedOwnerVersionClient.request_document now
  skips a `provisional: true` STATE_REPORT interim document and keeps
  waiting for the terminal reply; on deadline it fails with provisional=true
  and the accumulated state_reports (previously returned the interim view
  as if it were the outcome).
- Regression tests: test_ssp_bridge_gnss (64), test_nuxel_gnss_transport (25),
  GNSS+orientation 222 passed.
- Deployed hash == local hash; service restarted; fresh generation serial 2;
  zero RX-zero storm; one reset_mcu at the reload (expected).

## E-opli-9 (same fresh gen `...:2:1798059136.8773541`)
Order: health -> BRI startup stream (vendor 148 B, RPC-30 + u16 prefix,
TL reliable ACK only, no MEIF reply) -> RPC-28 Start(1) (TL ACK only) ->
CONTROL SETUP(1) -> timeout (no STATE_REPORT) -> CONTROL IDLE(4) -> timeout.
Follow-up 15 s later: CONTROL IDLE(4) and CONTROL SETUP(1) again timeout.
Transport stays healthy (RPC-1->RPC-4 12 ms, zero RX-zero storm, generation
unchanged).  So `bri_startup_asic` (RPC-6 masked writes / RPC-55 ServiceStart /
RPC-2 / RPC-52 config) silences the MEIF control app (previously in E-opli-8
SETUP was echoed via STATE_REPORT and IDLE gave ERROR 0x8000).
Next: the BRI/ESW bring-up does not run as a raw RPC-30 record in the vendor
stack (gpsd<->lhd is a pipe; lhd chooses the wire RPC id), so this framing
must be re-derived before it can be used to bring the GPS BB up.

## E-opli-9 follow-up
- 15 s after E9: CONTROL IDLE(4) and CONTROL SETUP(1) both time out.
- Re-issuing vendor Start(1) (RPC-28) -> TL ACK only; CONTROL SETUP(1) still
  times out.  MEIF control app stays silent; transport healthy (RPC-1->RPC-4).
- Shared MCU healthy after the session: nuxel-ssp-bridge active,
  nuxel-orientationd active, sensor hub accelerometer_enabled=true,
  enable_bits=3, raw_live=true, accel/gyro fresh; nuxel-ssp-bridge owner
  sensors only; firmware_loaded=true serial 2;
  generation 1bef27f4-7082-432f-bf22-0ccf4bd46220:2:1798059136.8773541;
  zero RX-zero storm.
- To return the receiver to a clean MEIF-responsive state a supervised
  bridge restart (firmware reload) is required (new generation).

## Next justified experiment (not yet run)
Bring the GPS baseband (ESW) up *before* asking the ME to leave SETUP.
The vendor gpsd/lhd split means `bri_startup_asic` goes to lhd over a pipe and
lhd chooses the wire RPC id; the raw RPC-30-wrapped 148 B stream (E-opli-9)
silenced the MEIF app instead.  Trace lhd's RPC-id selection for the BRI
records (which id `lhd` emits for gpsd's BRI traffic) and repeat E-opli-8 with
that id, or find the vendor "measurement-engine load"/"passthrough
activation" stimulus.

## E-opli-10 (fresh gen `...:2:1798059873.940091`, bridge 698226ea…)
Verifies the control-ACK contract on hardware. health -> start28 ->
CONTROL SETUP(1): the MEIF ACK (msg 0) is now reported as provisional
(`provisional=true`, ok=false), the same-state STATE_REPORT current=1
requested=1 arrives, terminal timeout (no fake init_accepted).
CONTROL IDLE(4): terminal ERROR 0x8000 with raw rpc31_hex
"GPS BB not responding -- ERR\n" (unchanged).
Bridge now treats a msg-0 ACK for a CONTROL (meif_msg_id 3) as an interim
receipt, not acceptance; pending stays armed for STATE_REPORT/ERROR/NACK.
Tests: 223 GNSS+orientation pass.  Deployed bridge 698226ea…
(rollback /var/backups/nuxel/oplii-20261223T220336Z).
