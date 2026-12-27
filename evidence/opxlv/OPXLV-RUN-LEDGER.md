# Operation XLVI (Solarflare) — run ledger

## Recovery checkpoint (2026-12-22)
- HEAD 7dc9ec23 (cs/pwn-gnss-final, ahead of origin 2218a1b0 by 1). Uncommitted tested:
  nuxel_gnss_runner.py, nuxel_gnss_transport.py, nuxel_mcu_owner.py, nuxel_ssp_bridge.py,
  test_mcu_owner.py, test_ssp_bridge_gnss.py. Onyx's validated E19 work preserved.
- Deployed handset: boot acc5a30a-2d49-4a83-9819-2b08867fb0f9, kernel #18,
  MCU serial 2, firmware loaded, enable=0x3, 0 resets, 0 SSI-zero storms (healthy).
- Deployed nuxel-ssp-bridge sha256 63b23a56 (self-contained; differs from split
  working-tree source 19e59960). Deployed nuxel_mcu_owner.py 0e5257d9 == working tree.
- Deployed runner e9d2f588, transport e3db1c36 (matches checkpoint summary).

## E19 (Onyx) completed — recovered results
- 53 probes / 157.6s. RPC-0->3, 1->4, 58->59 all correlated.
- id=5 write verified: wrote DEADBEEF to 0x8FA800, RPC-7 read confirmed efbeadde.
  => id=5 is MemoryWrite (flag u8&1 + addr u32 + len u16).
- RPC-36 (ReadDataRecord) WORKS: type 0/1/2 -> RPC-38 263B (256B dump @0x8FAE78,
  header [addr u32][len u16=256][type u8]); type 3/5 -> RPC-25 "incorrect access_size";
  type 4 chunk=1024 -> RPC-25 "failed to send header".
- RPC-24: assert records decoded. :222 rpc_engine.cpp / cmd.c:226 / cmd.c:276 (0x114).
  id=48/49 -> cmd.c:276. id=6 -> HW_HARD_FAULT. ids 34/35 silent (logging candidates).
- Reset(01) -> engine re-init, version value changes (0x0004527c vs 0x0006431f).
- init RPC-30 ×7 -> ZERO application reply (RPC-31 never arrives). THE BLOCKER.

## Root-cause refinement (this session)
- RPC-30 (SetPe2MeData, GnssSetData) frames correct: u16(len)+chunk, 1000B chunks,
  reliable. MEIF 0x8002 triple envelope (0xe0 inner -> 0x8002 middle -> a5 93/68 outer)
  applied by nuxel_meif_8002.build_full_meif_8002.
- Blocker is APPLICATION-layer: receiver app (ME/ESW) never activated. Firmware
  strings "ME is reseting" / "SetPe2MeData IGNORED as ME is reseting" @0x81343c.
- gps.xml: PortName=lhd, RfType=GL_RF_4755_BRCM_EXT_LNA, FRQ_PLAN_26MHZ_2PPM,
  MultiCarrRFMode=GL_MULTI_CARR_RF_MODE_L1. ASIC family = 4755.
- Vendor lifecycle (GlMeSrdAsicinit QHsm): initial -> bri_startup_asic -> ... ->
  LoadAsicEswFw -> bri_startup_asic states 2-12 -> esw_wait4initasic -> completion.
  BRI layer (flow control, hw version, patch load, clock) NOT executed natively
  (op39 ledger confirms: only transport ACKs, payload_size 0).
- Bri_SendAsicData @0x48e330: escape-enable flag [this+0x2e2]==0 initially -> RAW
  bytes -> [this+0x88].vtable[0x28] Send = GnssSetData = RPC-30. BRI records are RAW.
- bri_startup_asic_record() (nuxel_gnss_lifecycle): 16×0x80 + nested BBD frame
  (3× RPC-6 register writes + 1× RPC-55 ServiceStart). RPC-6 addresses 0x4050F058/
  0x4050F0C8/0x4050F040 are CarP/Pike family — MUST verify against 4755 family
  before sending (bare id=6 caused HW_HARD_FAULT).

## Next executable step (E20)
1. Determine correct 4755-family register addresses / startup record from
   bri_startup_asic 0x488368 + GlMeSrdAsicConfig ctor (family-aware).
2. Send BRI startup + hw version + NVRAM word7 + flow control in vendor order via
   kind=bri (RAW, nested BBD frame), then LoadAsicEswFw patch via bri load.
3. Then re-probe RPC-30 init and expect RPC-31 application reply.

## DECISIVE FINDING (this session): real bri_startup_asic record extracted
- Read gpsd .rodata 0x155689 (89B) and 0x1556e2 (148B) = GlMeSrdAsicinit::bri_startup_asic
  startup records. v94 (config+0x3b4 != 2) parses to:
    RPC-6 len12: 0x4050F058=0x2/mask2, 0x4050F0C8=0/mask1, 0x4050F040=0x80/mask0x80
    RPC-55 len20: ServiceStart value 0x000142EF (NOT 0x1491B in my reconstruction)
    16x RPC-52(0x34) len2: 0003,0103,0203,...,2c05  (ASIC config records!)
- My reconstruction's register addresses were CORRECT; ServiceStart value was WRONG
  (0x1491B vs 0x142EF). MISSING: 16x RPC-52 config records entirely.
- Frame: 16x0x80 autobaud + BBD frame(seq=3, flags=0, payload) ... non-reliable.
- HW_HARD_FAULT (E17 bare id=6) was from bare RPC-6 without nested BBD frame + config.
- RPC-52 (0x34) is the ASIC-config channel; 16 records drive RF/geometry config.

## E20 BREAKTHROUGH (this session): receiver app WAKES after BRI startup
- E20 sent bri_startup_asic (v94 148B + v59 89B exact rodata records), hwver,
  NVRAM word7 ×3 — all via kind=bri RPC-30 (get no reply, transport-timeout).
- BUT the final init0_reprobe (RPC-30 init txn0) returned a GENUINE MEIF NACK:
    error="MEIF NACK 0x0600 (unexpected serial)", meif_msg_id=1,
    rpc31=0e00 a593 0100 0800 0502 0006 1600 a568.
- Decoded: msg_id 0x0001 (NACK), rx_serial=0x0205(517), body=0006, checksum ok.
  NACK code 0x0600 = reason 0x00 (unexpected serial) detail 0x06.
- Meaning: the receiver application (ME) is NOW responding to RPC-30/31 MEIF
  traffic (it did not before the BRI startup). The remaining blocker is MEIF
  serial alignment, NOT receiver activation.
- gnss-meif-seq.json next=6 after E20's 7 init + 1 reprobe; gnss_rx_rpcs=5
  (RPC-3/4/59 + NACK). The receiver expects a different MEIF serial (rx_serial 0x205).

## Next: MEIF serial alignment
- Determine correct MEIF next_meif/tx_seq/packet_sequence the receiver expects.
- The receiver NACKs serial=6 with "unexpected serial" (detail 6). Need to map
  the receiver's expected serial from the rx_serial echo / vendor meif_nack_msg.

## E21 (serial sweep) — FAILED but diagnostic
- Swept MEIF serial 0..7, 0x205, 0x206, 0xffff, 0x100, 0x101 after unlock only.
  NO RPC-31 replies. The unlock (RPC-0) re-triggered rpc_engine.cpp:222 assert
  (de000000...), putting receiver back in failure state BEFORE the sweep.
- KEY: correct order is unlock -> BRI startup -> THEN probe (E20's order).
  BRI startup is what activates/re-recovers the receiver after the assert.
  E21 skipped BRI startup -> receiver never re-activated.

## Next (E22): unlock -> BRI startup(v94) -> serial sweep
- Repeat E20's successful activation, then sweep serial immediately while
  receiver is alive (before any RPC-0 that re-triggers :222).

## MEIF serial validation decoded (SetInputPacket 0x486584)
- Checksum: byte-sum over body compared to received checksum (0x4865c8..0x486654);
  mismatch -> NACK checksum error (our checksum was correct).
- Serial: global [0x76056c] = receiver expected-serial counter, INITIALIZED to
  0x100 (256). First packet: expected==0x100 -> validation SKIPPED (accept any).
  Then our next_meif LOW byte stored to [0x76056c] (0x486668,0x4866ec).
  Next packet: valid if our_low_byte == (expected+1)&0xff (0x486678..0x486684);
  mismatch only increments NACK counter [0x9ab0b08], does NOT emit "unexpected
  serial" NACK by itself.
- The "unexpected serial" (reason 0, detail 6) NACK we received is from a
  DIFFERENT serial check (likely the INNER e0-frame tx_seq, or the 0x8002
  envelope next_meif vs receiver rx_serial echo).

## E22 + MCU recovery
- E21 left MCU in reset storm (6 resets, 2048 SSI-zero storms). E22 ran on the
  degraded MCU (unlock got no RPC-3), confirming experiments must run on a
  fresh healthy MCU. Recovered via rail cycle + bridge restart: flash rc=0
  50.7s, WHOAMI 0x55, gen acc5a30a:1:1797937318.93, firmware_loaded, enable=3.
- Handset LEFT HEALTHY. Next experiment must: (1) rail-cycle fresh MCU,
  (2) unlock, (3) BRI startup v94, (4) init txn0 -> observe NACK, and determine
  whether the "unexpected serial" is the INNER e0 tx_seq vs 0x8002 next_meif.

## E23 (wide serial sweep) — order-of-operations insight
- Fresh MCU (gen :1), unlock0 -> RPC-3 + IMMEDIATE :222 assert storm
  (de000000... rpc_engine.cpp, ptr=0x8FAE78, ts 9699bbd3). BRI startup then
  did NOT restore response; alive0 + all serial sweeps silent.
- Contrast E20 (gen :2, prior unlock cycles): unlock was CLEAN (no assert),
  BRI startup activated receiver, init -> MEIF NACK.
- KEY: :222 assert fires on the ASIC-app RPCs (0/1/30) when the receiver app
  is NOT yet initialized. Correct vendor order is BRI startup FIRST (ASIC
  register init via RPC-6/55/52), then unlock/GetVersion/GetState/SetPe2MeData.
- E20's success was partly accidental (prior state left receiver semi-init);
  E20/E22/E23 all did unlock-first (wrong order).

## Next (E24): BRI startup FIRST, then probe
- Fresh MCU -> bri_startup_asic v94 (RPC-6/55/2/52) FIRST -> then RPC-0/1/58
  -> then init RPC-30, observe whether receiver answers without :222 assert.

## E24 (BRI-first full sequence) — NEGATIVE, isolates transport path
- Full BRI sequence (v94+v59+hwver+nvram×3) sent via kind=bri (RPC-30) BEFORE
  unlock: no reply, and unlock (RPC-0) then got NO RPC-3 (no assert either —
  the transport was occupied/superseded). init0 silent.
- Combined with E20/E23: the BRI records do NOT reach the receiver app via the
  RPC-30 wrapper (kind=bri rpc_id=30). The BRI byte protocol (16x0x80 + BBD
  frame [RPC-6/55/2/52]) is sent by gpsd via Bri_SendAsicData 0x48e330 ->
  [this+0x88].vtable[0x28] Send = raw transport, NOT an RPC-30 record.
- Remaining blocker: determine the exact lhd RPC/wire framing for the BRI
  layer. Candidates: rpc_id=None (bare TL payload via request_bri), or a
  distinct RPC id, or raw TL frame without any RPC record header.
- E20's MEIF NACK (receiver wake) was the ONE instance the receiver answered;
  its exact preconditions (gen :2 warm state) remain to be reproduced.

## Handset state
- Healthy after E23/E24 (firmware_loaded true, no collapse). 13 resets total.

## Navigation transaction RPC family decoded (lhd RpcTxNavigationEncoder)
- Start @0x3dae4 -> RPC-28 (0x1c), bool arg (StartTransaction).
- BurstMode @0x3db34 -> RPC-31 (0x1f), (bool,bool,u16,u16).
- Data @0x3dbd4 -> RPC-30 (0x1e), u16 id + blob (the chunked MEIF/BRI payload).
- The AP must send RPC-28 Start BEFORE RPC-30 Data to establish the navigation
  transaction; RPC-24 is the MCU's StartTransactionNotification that grants the
  window. Our RPC-30 sends skipped the RPC-28 Start handshake.
- This is the likely missing framing for the BRI/ESW payload: the 16x0x80+BBD
  frame must ride inside RPC-30 Data, but only AFTER RPC-28 Start establishes
  the transaction and the MCU returns RPC-24 notification.

## E25 (RPC-28 Nav Start handshake) — INCONCLUSIVE (MCU degraded)
- E25 sent RPC-28 Start(bool=1) then RPC-30 Data(v94) after unlock, but the MCU
  was already degraded from E24 (unlock returned "shared-owner response timeout").
  No new causal evidence on the RPC-28 Start handshake.
- MCU collapsed (19 resets); recovered via rail cycle (flash rc=0 50.5s, WHOAMI
  0x55, firmware_loaded true, serial 2).

## Key operational learning
- Each experiment MUST start from a fresh rail cycle (the MCU degrades after
  ~1-2 failed probe sequences and requires recovery). The "device busy" on the
  first flash attempt is the old bridge holding /dev/ttyBCM; the supervisor's
  second attempt succeeds (~50s).

## FINAL STATUS (this session)
- Committed + pushed 6 commits (14d34a17..da0ac48a): byte-exact bri_startup_asic
  4755 variant, E20-E25 findings, RPC navigation transaction family decode.
- 345 tests pass. Handset healthy (firmware_loaded true, serial 2, enable=3,
  sensors streaming, no storm/reset after recovery).
- Remaining blocker (precisely characterized): the receiver app wakes after the
  BRI startup records (E20 MEIF NACK proof) but the navigation-data transaction
  framing (RPC-28 Start -> RPC-30 Data vs raw BRI byte path) and MEIF serial
  alignment remain. Next experiment: on a FRESH rail cycle, send RPC-28 Start
  (bool) then RPC-30 Data(BRI v94) WITHOUT a preceding RPC-0 unlock, and observe
  RPC-24 StartTransactionNotification / RPC-31 response.


## Operation XLVII session 1 (2026-12-22) — E26 recovered + executed, wire-space isolation
- Recovered local uncommitted work (16 tracked files + .tmp-xlv-re + pwn-gps.md) in commit
  39e31d2a. Handset verified reachable: SM-G975F/beyond2lte, kernel #18
  (4.14.253-g73727632c863-dirty), boot acc5a30a…, MCU state firmware_loaded=true,
  serial 2, updated_at 1797938051.9461231, shared bridge active (same gen as E20).
- E26 editing defect found and corrected: `def main():` had been inserted after
  `record()` with the probe helpers indented under `record`, so `main()` raised
  NameError and no script ran. Fixed `.tmp-xlv-re/e26_clean.py`
  (sha256 524a826d…), py_compile OK, deployed to the same evidence path.
- E26 executed on the healthy handset: nav_start RPC-28(0x01) sent at TL seq 240
  rel 1 (transport ACK, no application reply); nav_data_v94 RPC-30 at TL seq 242
  rel 2 (transport ACK, no application reply); state RPC-1 at TL seq 244 rel 3
  got a GENUINE correlated RPC-4 + three RPC-24 rpc_engine.cpp:222 assertions
  (seq_id 128/0). Result: E26 genuinely executed but did not change the
  application-layer state (receiver app not woken by raw RPC-28/30 without BRI).
- E27 (post-sync RPC-28 without unlock) sent at rel 4..6: no application reply
  and no RPC-24; the prev-gen receiver had already gone silent. No unlock-first.
- E28 (raw BRI v94 as RPC-30 payload both bare and u16-prefixed) got transport
  ACKs only, zero app replies; state afterward also silent (no assert).
- E29 read-only MemoryRead RPC-7 diagnostics on 0x8FAE78/0x8FAB00/0x8FAE00:
  no reply (receiver application RPC surface silent), then kernel log
  `reset_mcu` at 74064.3s. MCU still boots/streams after the reset.
- Key wire-level finding from recovered LHD encoder (`RpcTxNavigationEncoder`):
  a 3-byte navigation record is `0x1e` RPC id, 1-byte RPC length, u16 LE
  Data-id. `Start` via `0x3dae4` is actually a 2-byte payload RPC whose header
  is `1e 02 <u16>`, whereas our E26 sent `1c 01 01` (RPC-28). The 0x1c was
  never proven by emulation; treat RPC-28 as unverified and test the proven
  0x1e Data encoding through NavigationWireHarness for start/abort and
  chunked transactions.


## Operation XLVII session 1b — physical transport requalification (2026-12-22 13:04 CET)
- After E29/E31/E32 experiments the MCU was recovered by a supervised bridge restart
  (supervisor rail-cycle + 50s RAM firmware reload; fresh gen `acc5a30a…:2:1797939805.3032632`,
  firmware_loaded=true, serial 2, sensors enable=3).
- `mt2_transport.py` ran 20 cycles x 6 RPCs = 120 correlated application exchanges:
  RPC-0 -> RPC-3 (GetVersion), RPC-1 -> RPC-4 (GetState), RPC-58 -> RPC-59
  (GetVersionExt), 306.4 s wall time, single firmware generation throughout,
  zero RPC-24 assertions, zero SSI RX-zero storm, zero resets, shared owner
  lease/ownership conflict-free. Accel raw data changed at all 20 checks
  (20/20); gyro changed at 15/20 checks (the unchanged checks were while the
  handset lay still; samples remained fresh, interface live).
- This re-establishes the mandatory sustained-transport BAM on the physical
  handset, but it was small-RPC-only: receiver initialization / navigation
  traffic has NOT yet passed transport acceptance.


## Operation XLVII session 2 (2026-12-22 13:36 CET) — activation chain REPRODUCED + MEIF serial NACK decoded

### Reproduced activation (after controlled bridge reload on fresh gen :2:1797940446.5570521)
- `e39.py` reproduced the XLV activation chain exactly, with no RPC-0/1 in between:
  1. `start28` (RPC-28, payload 0x01, bare) -> 3 correlated RPC-31 replies:
     MEIF ACK (msg 0x0000), MEIF NACK (msg 0x0001 body `0x016c`),
     MEIF STATE_REPORT (msg 0x0004 body `00000a0000000000000000000000`).
  2. `passctrl` (RPC-30 Data, MEIF_CONTROL frame `a593 0300080003000a001800 a568`,
     carried with u16 length prefix) -> 2 correlated RPC-31 replies (ACK 0x0000, STATE 0x0004).
  3. `nvram_outer` (RPC-30 Data, MEIF frame `a593 fe00fd436c0000c007000000fc a568`) ->
     RPC-31 NACK (msg 0x0001, body `0x016c`).
- Repeated the chain twice (E42): after each start28, passctrl and nvram_outer both
  produced the same MEIF responses (ACK+STATE / NACK `0x016c`). After the chain,
  RPC-1 state (RPC-4) still answers. So the receiver app is genuinely alive and
  the passctrl control frame is the outer trigger.
- Confirmed the E39 chain requires the start28 FIRST (E38 sent passctrl with no
  preceding start28 and got zero responses; E40/E42 with start28 first -> responses).

### MEIF 0x8002 version/init remains NACK unexpected serial
- After the chain, `request_version` (get_version, 0x8002, 24-byte MEIF) gives
  genuine NACK msg 0x0001 body `0x0600`..`0x0c00` with the MEIF sequence we sent
  (E43/E45/E46/E48/E50/E51/E53): the NACK reason=0 (unexpected serial), and the
  detail equals the low byte of our envelope next_meif. Every sequential value
  tried (0..16) was rejected. Re-arming with passctrl (ack) does not reset it.
- Static re-check of `GlMe_MeIfImpl::meif_nack_msg` (0x47ed7c): NACK body low byte
  is reason (0..2 names); high byte is detail; on reason 0 the handler stores
  `[x19+5]` (the request's MEIF seq high byte) into the codec TX seq `[this+0x26]`.
  This shows the receiver tracks our serial in the envelope seq field, and the
  NACK detail carries our sent value. The exact producer of the "unexpected
  serial" NACK after SetInputPacket's own check (which only counts mismatches at
  0x486688) is still not reduced; treat MEIF serial acceptance as UNRESOLVED.
- E44/E47/E49/E52 tried inner packet_seq (0..2) and envelope seq offsets; all silent
  (no reply at all) vs the NACKs for the bridge-allocated serial. No acceptance.
- E43 init0 (full 1072B receiver params tx) via request_init -> NACK 0x0200 with
  tx=2/rx=3. E40 chain + init0 -> timeout (no reply). E44 seq sweep 0,1,3,4,5 -> silent.

### MCU state during the session
- Multiple supervised reloads (each ~50.5s, WHOAMI 0x55); E35 RPC-26 Reset(01) on a
  clean gen left the transport alive (post-1 state RPC-4 answers, RPC-0 timed out once).
- Final handset state: firmware_loaded=true, gen `:2:1797940446.5570521`, active
  shared owner, no failed units; no fix, no satellite observation.

## Operation XLVIII session 1 (2026-12-22 14:05 CET) — MEIF serial reframed:
## retry-on-0x0100 proceeds, while large init0 is silent

Physical re-test on the live handset (kernel #18, boot acc5a30a…, fresh
generation `:2:1797943959.8372161` after one supervised bridge reload) found
the following:

1. **First 0x8002 frame in a generation: NACK 0x0100, then accepted at 1.**
   After RPC-28 Start(1) → MEIF control chain, a `version_meif`-style 0x8002
   frame sent with `next_meif` low byte 0 got `MEIF NACK 0x0100` (unexpected
   serial, detail 1); the SAME frame retried with `next_meif` low byte 1 was
   accepted (genuine RPC-31 reply, msg family no longer NACK). Consecutive
   `next_meif` 2, 3 accepted. This matches the bridge's existing NACK report
   (reason/detail) rather than requiring a different serializer.
2. **Repeated accepted version exchanges.** In one generation `version_meif`
   frames at `next_meif` values 1,2,3, then 4,5,6,7, then 8..14, then 16, 0x100,
   0x200, 0x300 were accepted at the receiver. The firmware's RPC-31
   `rx_serial` (e.g. 0x0108, 0x0309) is firmware-generated and independent of
   the host value; it is not a request echo.
3. **Large init0 (1072 B receiver-parameter wire → 1094 B MEIF, chunked
   1000+94 by the bridge) is silent, then the receiver goes quiet ~20–30 s.**
   Reproduced on the same generation (init0 at next_meif 5, 7, 12, 13, 14, 15,
   16, 17 silent; a following version at 10/12/13 accepted only after the
   pause/control). Kernel reset_mcu was NOT observed in this session
   (`dmesg` reset_mcu count 0). State RPC-1 returns after the pause.
4. **`nvram_outer` NACK `0x016c` is illegal length, not unexpected serial.**
   The wire body bytes are `01 6c` = little-endian 0x6c01 → reason 1 (illegal
   length), detail 0x6c (108). The frame is a raw BRI record in an `a593`
   outer frame, not a 0x8002 MEIF envelope (compare the control frame
   `03 00 08 00 03 00 0a 00 18 00`). The earlier ledger's "reason 0 detail 1"
   for `0x016c` misread the byte order.
5. **Production serializer agreement.** `version_meif` / `build_full_meif_8002`
   bytes were not changed or contradicted; the failures are state/sequence
   (first-serial NACK retry and large-frame acceptance), not byte layout.

### Disassembly reconciliation (matched DTK9 gpsd)
- `meif_nack_msg` 0x47ed7c stores `req[+5]` (envelope low-byte sequence) into
  codec TX seq `[this+0x26]` when reason 0; `SetInputPacket` 0x486584 counts
  serial mismatches at 0x486688 and does not itself synthesize the peer NACK.
  `EncodeData` 0x48637c uses the same `[this+0x26]` low-byte-increment rule.
- This is consistent with the observed peer NACK detail 1 → accepted retry at 1;
  the exact firmware-side predicate remains unavailable in the closed ROM.

### Conclusion
- The "MEIF serial unresolved" description from XLVII is superseded: serial
  acceptance is demonstrated for repeated small 0x8002 frames once the host
  uses the receiver-reported next value (NACK detail). No serializer patch is
  justified by this evidence.
- The remaining real blocker is receiver receipt of the full 1072-byte
  receiver-parameter init0 (and its ~20–30 s quiet period), which is an ESW/
  startup-prerequisite problem, not a serial-width problem.

### Handset state at end of session
- boot acc5a30a-2d49-4a83-9819-2b08867fb0f9, kernel #18, firmware_loaded=true,
  generation `:2:1797943959.8372161`, serial 2; no reset_mcu since reload; no
  failed units; owner active. No source patch deployed; 345 Python tests pass.

## Operation XLVIII session 1b — corrective note (serial NACK classification)

On re-reading the captures, the reply to a host `next_meif` value `X` has body
bytes `00 X` on the wire (u16 LE 0xXX00 = reason 0, detail X), and the
receiver's `rx_serial` in the same reply is its own firmware counter (e.g.
0x0108). The "-1" observation is the bridge's existing rule: a NACK reports
reason 0 + the low byte the host sent, while the next accepted small frame is
the one carrying the receiver's next value seen in the RPC-31 header. This
note supersedes any wording that implied a one-shot "detail 1 → accepted at 1"
proof; the exact firmware acceptance predicate is still to be reduced.


## Operation XLIX — init0 wire update + physical correction attempt (2026-12-22)

- Corrected the bridge's handling of a full receiver-parameter transaction:
  the 1072-byte init0 wire is now validated as 12 complete Add() records
  (11 + 907 + 55 bytes), wrapped as the matched 1094-byte MEIF 0x8002 frame,
  and carried as two lhd-compatible 1000 + 94-byte RPC-30 pieces.  The 0x400
  lhd RpcEngine limit applies to each RPC record (1005/98 bytes here), not to
  the 0x8002 MEIF byte stream.  Unparseable or over-limit record streams fail
  closed.
- Added regression coverage for record-stream validation, exact 1094-byte
  frame/chunk sizes, full local suite: 404 passed.
- Deployed bridge/init validation was executed and the physical activation
  chain (RPC-28 Start, MEIF pass-control, NVRAM outer) was reproduced on the
  live handset.  The 1072-byte receiver-parameter transaction accepted both
  reliable transport pieces; the receiver returned genuine MEIF NACK
  `0x0100` (unexpected serial) on the final 94-byte piece (`rpc31_hex` at
  12.43 s).  This is transport acceptance, not receiver initialization;
  serial alignment and the 20-30 s silence remain the next blocker.
- The handset remains on kernel #18, boot `acc5a30a...`, firmware generation
  `:2:1797943959.8372161`, shared owner active and healthy.  No satellite
  observations, autonomous fix, provider/application acceptance, or reboot
  acceptance is claimed.


## Operation XLIX resume — X22–X25 recovery and the rpc_engine.cpp:222 cause

### Exact X22–X25 state recovered from the interrupted Flashbang run

Recovered from the deepseek-think XLIX thread (thread_history) after the previous
run was interrupted by insufficient balance.  HEAD at resume was 38daa6e4
(MEIF NACK-driven serial sync) with pwn-gps.md uncommitted; deployed bridge
sha256 59a24be9 == HEAD.

- **X22** (fresh gen after supervised reload): `start28` -> no reply;
  `passctrl` -> RPC-31 ACK + STATE; `nvram` -> RPC-31 NACK 0x016c (illegal
  length); then version MEIF at meif seq 4 and 5 (wire next_meif 5 and 6)
  -> NACK detail = our wire value (5, 6).  Zero RPC-24.  This is the
  activation chain working cleanly on a generation that had NOT yet been
  hit by a prefixed probe.
- **X23**: after `start28` + `passctrl`, a `state` probe RPC-1 sent with
  `u16_prefix=True` (payload `0000`) returned RPC-4 **and one RPC-24
  rpc_engine.cpp:222 assertion**; the following version MEIF returned two
  more assertions.  From here the application was wedged.
- **X24**: after the assertion, every probe (state, start28, passctrl,
  nvram, version) was silent with no app reply (assertions only).
- **X25** (after a supervised MCU firmware reload, fresh generation): the
  `state` probe again carried `u16_prefix=True`; `state` -> RPC-4 + RPC-24,
  `start28` -> RPC-24, `passctrl` -> RPC-24 x3, `nvram` -> RPC-24 x2.
  The assertion reproduced immediately on the fresh generation because the
  first probe after the reload was again the prefixed `state`.

### Causal isolation (physical, three independent reproductions)

The recurring `rpc_engine.cpp:222` assertion is triggered by the **u16 length
prefix on the bare query RPCs (0 GetVersion, 1 GetState, 58 GetVersionExt)**,
not by receiver startup ordering, the reliable sequence, or the MEIF serial:

1. Fresh generation: zero-length records (no u16 prefix) -> RPC-0 -> RPC-3,
   RPC-1 -> RPC-4, RPC-58 -> RPC-59 all correlated, **0 RPC-24**.
2. Same generation, immediately after: RPC-1 with `u16_prefix=True` (payload
   `0000`) -> RPC-4 + **2 RPC-24**; RPC-1 with a prefixed non-empty payload
   (`01 00 01`) -> RPC-4 + 2 RPC-24.  So any u16-prefixed payload on those
   query ids asserts.
3. After the assertion the MCU application is wedged: no further RPC
   answers, the sensor stream stops, `bcm_rxtx_work_func TX WORK timeout`
   storm, and only a supervised firmware reload recovers it.
4. RPC-30 navigation traffic keeps its vendor u16 prefix; the activation
   chain (RPC-28 Start -> MEIF pass-control -> NVRAM outer) is clean with it
   (0 RPC-24, ACK/STATE/NACK replies all genuine).
5. Sustained transport re-qualified with the zero-length form: 30/30
   correlated exchanges across RPC-0/1/58 over 37.8 s, one firmware
   generation, zero RPC-24, zero resets.

The 120-exchange XLVII success used exactly this zero-length form
(`u16_prefix=False, payload=b""`); the failing experiments all sent the
prefixed empty payload on the `state` probe first.

### Correction implemented

- `SharedOwnerVersionClient.request_probe` default is now `u16_prefix=False`
  (the safe zero-length record form).
- The bridge probe path defaults `u16_prefix=False` and **fails closed** (no
  wire emit) when a caller asks for a u16 prefix on the query ids 0/1/58 or
  on an empty payload, with an explicit `rpc_engine.cpp:222` error.  rpc-30
  navigation probes keep the vendor prefix.
- `nuxel_gnss_runner.rpc_probe` default is now `u16_prefix=False`; the CLI
  gained `--probe-u16` (opt-in unsafe) while `--probe-no-u16` stays.
- Regression tests: prefixed query probe refused, zero-length probe emits
  the bare record, rpc-30 prefixed probe still allowed.
- Deployed: bridge sha256 25a429c5…, transport 3628b3e4…, runner 051c6bb1…;
  rollback at /root/*.bak-opxlix2-20261222.  351 GNSS+orientation tests pass
  plus 87 location-provider/Maps/completion tests.

### Remaining blocker (unchanged, and now cleanly observable)

Receiver init0 acceptance is still not obtained.  With the assertion
eliminated the activation chain is reliable and the MEIF 0x8002 path is the
only open question: after activation, every 0x8002 version/init frame at
wire next_meif = our seq+1 is either NACKed (detail = our wire value, empty
reply body) or silently dropped; a single earlier ("solar") trial saw a
genuine MEIF ERROR 0x1007 (sub-block 0x8002, byte offset 0) instead of a
NACK, i.e. the receiver parsed the 0x8002 frame.  No satellite, fix, provider
or reboot gate is claimed.

### Follow-up: MEIF 0x8002 serial predicate still not reducible (X39–X44)

After the fix the handset was reloaded (fresh gen `:2:1797974421.018223`) and the
activation chain reproduced cleanly (start28 -> passctrl ACK+STATE).  Bounded
sweeps then drove every wire `next_meif` value 0..19 (and inner packet seq
0..3) as a version 0x8002 frame:

- what 0x8002 frame we send is irrelevant to the NACK detail: the receiver
  answers NACK reason 0 with detail == **our on-wire next_meif low byte**
  for 0..8, then goes silent for 9..19;
- retrying the same wire value (1) repeatedly always NACKs (detail 1), so the
  ledger's earlier "retry at 1 accepted" observation does not reproduce;
- the reply's `rx_serial` field increments by 1 per NACK (it is the
  receiver's own counter, not an expectation hint);
- the u16 high byte is ignored (wire 0x0707 gave detail 0x07).

So the receiver's serial-acceptance predicate is not the simple
"detail == expected" rule; the NACK only echoes our value.  The receiver
apparently only accepts a specific serial state that is not derived from the
NACK.  This remains the blocker for init0 acceptance, and is NOT caused by
the RPC-24 assertion (eliminated) or by reliable transport (clean).

## Operation L session 1 (2026-12-22 23:30–24:10 CET) — vendor NACK sync rule recovered from gpsd machine code

### Breakthrough: exact vendor host reaction to a reason-0 MEIF NACK

Disassembly of the hash-matched DTK9 ``gpsd`` ``GlMeMeifCodec::SetInputPacket``
(0x486584) shows the host's complete reaction to an "unexpected serial" NACK
at 0x486a80..0x486ac0:

    ldrb w21, [x19, #6]      ; body[0] = NACK reason
    tst  w21, #0xff
    b.ne done                ; non-zero reason: no codec change
    ldrb w8, [x19, #5]       ; MEIF buffer byte 5 (high byte of u16 @4)
    strb w8, [x20, #0xc20]   ; GlMeMeifCodec transmit-sequence LOW byte

The received MEIF header is ``u16 msg_id | u16 length | u16 seq | body`` so
buffer byte 5 is the high byte of the reply's sequence field (the u16 the
bridge calls ``rx_serial``).  The same byte is logged by ``SetInputPacket`` as
``ME2PESEQ ... chip rcvd seq: %02X`` — the receiver's "chip received host
sequence" byte.

Consequences (supersedes the "rewind to NACK detail" rule from 38daa6e4):

- the NACK ``detail`` byte (body[1]) only echoes the **rejected** host low
  byte; it is NOT the value to retry;
- the vendor host does **not** derive the 0x8002 codec sequence from the
  NACK detail at all; it sets codec+0xc20 (low byte) to the "chip rcvd seq"
  byte and ``EncodeData`` then advances that byte by one, i.e. the next wire
  value is ``chip_rcvd_seq + 1``;
- the ``GlPe_MeIfImpl`` ``+0x26`` field (``GetSerial`` 0x47b808 and
  ``meif_nack_msg`` 0x47ed7c) is a *separate* PeMeIf-originated serial domain
  and does not drive ``EncodeData``.

### Correction implemented and deployed

- ``nuxel_ssp_bridge._gnss_sync_meif_serial`` now mirrors the vendor:
  on reason 0 it sets the pre-send codec low byte to ``(rx_serial >> 8) & 0xff``
  (the reply's ``chip rcvd seq`` byte), not to the NACK detail.
- ``SharedOwnerVersionClient.request_version``/``request_init`` accept an
  optional ``wait`` (bounded 1..60 s) so a long receiver response window can
  be observed; the bridge honours it for version/init.
- Regression tests updated to the matched-vendor rule; full GNSS+orientation
  suite: 353 passed.
- Deployed bridge sha256 4888feef…; transport ce163847…

### Physical observations (same handset, kernel #18, boot acc5a30a…)

- Fresh generation after supervised reload `:2:1797979886.2055376`: activation
  chain reproduced (state -> RPC-4; passctrl -> ACK+STATE; nvram_outer ->
  NACK 0x016c); version 0x8002 at wire next_meif 1..4 got NO reply (silence,
  no NACK) within 7 s each.
- Fresh generation `:2:1797980083.9711938`: same activation; version 0x8002
  with 30 s receive window: no reply at all (timeout after 10 s bridge cap
  then, after `wait` plumbing: 30 s window, still silent).
- In the earlier "solar" 0x1007 trial the receiver had returned
  MEIF ERROR 0x1007 (sub_block 0x8002, byte offset 0) for a host wire 3 that
  matched "chip rcvd seq" 3, i.e. a serial-passing frame reached the MEIF
  application layer there.  With the activation passctrl chain the receiver
  instead NACKs or stays silent.

### Current blocker (unchanged classification)

Genuine MEIF 0x8002 application acceptance after the activation chain is still
not obtained: the receiver either NACKs reason 0 (echo of our wire value,
chip rcvd seq 0) or is silent on 0x8002 frames.  The vendor sync rule is now
correct in production code and deployed.  Receiver initialization, satellite
first light, fix, provider/app/privacy/reboot gates all remain unclaimed.

## Operation L session 1b — MEIF ERROR 0x1007 decoded: "Unsupported message 0x8002"

- Host-side `GlPe_MeIfImpl::meif_error_msg` (0x47fd10) dispatches error codes
  0x1001..0x1008 through a jump table; index for **0x1007** is 0x47ff08 whose
  log format string (0x77f32) is ``Unsupported message 0x%04x received``
  with the argument read from message offset 8 (the u16 sub-block).
  Our captured replies carry 0x1007 + sub_block 0x8002 + u32 byte offset 0,
  i.e. the receiver's application layer reports "**Unsupported message 0x8002**".
- Physical reproduction on a fresh generation `:2:1797980313.2679148`:
  - `start28` (RPC-28, payload 0x01) -> no reply (as before);
  - then `request_version` (0x8002 get_version) at wire next_meif 1, 2, 3
    returned genuine MEIF ERROR replies (msg 0x0002) for all three
    consecutively, with reply seq/chip-rcvd-seq both incrementing
    (0x0101, 0x0202, 0x0303) — i.e. the receiver's "chip rcvd seq"
    serial gate ACCEPTED wire 1, 2 then 3 in turn, and each 0x8002 frame
    reached the MEIF application layer, which answered
    `0x1007 sub_block=0x8002 offset=0` ("Unsupported message 0x8002").
  - Therefore after `start28` only (WITHOUT the passctrl/nvram chain),
    the 0x8002 envelope passes the serial gate and is parsed; the
    previously observed passctrl chain causes 0x8002 to be NACKed or
    ignored instead.
- No accepted (application) response yet: the MEIF application does not
  recognize message id 0x8002 as a supported request — the outer 0x8002
  "EncodeData" envelope type may not be a supported receiver message id,
  or the receiver expects a different wrapper/id for a supported request.
  No fix, satellite, provider or reboot gate is claimed.

### MEIF STATE_REPORT decoded (matched gpsd meif_state_report_msg 0x47e420)

The recurring RPC-31 STATE_REPORT (id 0x0004, body
`00 00 0a 00 00 ...`) decodes against the host's `meif_state_report_msg`:

- u16 at buffer offset 6 = MEIF state enum (0=MEIF_STATE_RESET, 1=SETUP,
  2=OFF, 3=SLEEP, 4=IDLE, 5=ON, 6=POWER_SAVE, 7=TEST, 8=SHUTDOWN,
  9=ERROR, 10=PASSTHROUGH) -> our replies show **state = 0 (MEIF_STATE_RESET)**;
- u16 at buffer offset 8 = second enum (same name table + PASSTHROUGH) ->
  our replies show **0x0a = PASSTHROUGH** (the state the passctrl CONTROL msg
  requested: control body 0x000a = state 10).

All recorded STATE_REPORTs in the physical evidence are identical
(`0400 1400 0100 0000 0a00 ...`): the receiver reports current state RESET
with requested PASSTHROUGH.  So the receiver's MEIF state machine is still in
RESET; this is consistent with the "unsupported message 0x8002" error seen
after start28-only (in RESET state the application does not accept the 0x8002
envelope as a supported request).  The MEIF state must be moved out of RESET
by the receiver's own initialization (ESW/BRI startup / MEIF state control)
before 0x8002 transactions can be accepted.
