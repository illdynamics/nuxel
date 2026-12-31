# Operation XL-B — Flash session 1 (2026-12-21 ~10:44–11:10 CET)

## Identity / live state at start
- boot_id a731a89b-2236-4b69-b39e-dccccf27fcdf (booted ~09:50 CET); kernel
  `4.14.253-g73727632c863-dirty #18` (kernel #18 = #17 + patch 0035
  nuxel-ssp-reset-peer-ownership, built by Onyx 09:48, booted 09:50).
- `nuxel-ssp-bridge` active; supervisor-driven fresh flash (09:51:27 ->
  09:52:18 rc=0, WHOAMI ok); shutdown=0 resetting=0 enable=0x3; stable.
- Onyx E8i did NOT complete (probeB t+8.5s / probeC t+18.9s RPC-3 absent,
  nuxel_bringup EBUSY). E8j likewise. No Onyx experiment processes alive.
- Deployed bridge before this session: a4072652...; 0035 patch untracked in
  repo (now tracked below).

## Experiment E9a — reproduce probe-induced desync on kernel #18 (10:51)
- Sent ONE shared-owner probe via bridge IPC (kind=probe, rpc_id=0,
  u16_prefix, wait 5s) on the healthy instance.
- Result: RPC-3 reply `b07547001f43060000000000` @1ms, reliable ACK @1ms
  (rel=1). Then autonomous RPC-24 notifications (36B, `rpc_engine.cpp`,
  flags=640 F_EXT|F_IGNORE_SEQID, seq 0) every ~0.6s.
- Within ~1s after the probe: kernel `bcm_ssi_rx @ RX length is still read
  to 0. Set 254` storm starts (bursts of ~10-60 0-length SSI reads every
  ~0.5s, host_req stuck high). `MSG2AP_INST_BYPASS_DATA` (0x37) stops
  (LastSensorTimeforReset[ACCEL] frozen at 3685.54).
- 7s later `check_wait_event` fires -> `reset_mcu` -> ssp_enable(false) ->
  shutdown=1 resetting=1 (sticky). Kernel *did not* SIGKILL the bridge
  (0035 works). Bypass data resumed later (accel values change again in
  `debug_work_func`); state stays resetting=1 (debug_work skips when
  resetting).
- Conclusion: on kernel #18 the conflict reproduces identically to #17. The
  reset is not caused by the bridge timestamp scheduling (the bridge was
  live and healthy for 4+ minutes before the probe, timestamps every 0.5s).

## Code change (deployed 10:48, tested): timestamp ordering/gating
`services/nuxel-orientation/nuxel_ssp_bridge.py`:
- `should_send_timestamp()`: the synthetic AP clock (MSG2SSP_INST_CURRENT_
  TIMESTAMP) is only emitted when no GNSS request is pending and no kernel
  SSP peer frame has been relayed for `NUXEL_SSP_TIMESTAMP_MIN_QUIET_S`
  (default 1.0s).
- run loop: relay (`relay_peer_frames`) now happens BEFORE the periodic
  timestamp; `_last_peer_frame_t` refreshed on each relayed kernel frame.
- Tests: test_periodic_timestamp_waits_for_quiet_kernel_stream,
  test_timestamp_gating_blocks_interleave_after_relay (42 passed in
  test_ssp_bridge_gnss/framing; 168 orientation tests pass).
- Deployed to /usr/libexec/nuxel/nuxel-ssp-bridge
  sha256 ca7b6d4994c374d7ab66f1ffc3e78e86089ad2da340c1ba4800f0dd391090def;
  backup /usr/libexec/nuxel/nuxel-ssp-bridge.bak-opxlb-1048 (old a4072652).
- NOTE: this ordering is a safety/ownership improvement; it did NOT prevent
  the probe-induced desync (see E9a).

## Precise probe timeline (kernel ring capture /tmp/opxlb-dmesg.log, 10:44→)
- 3685.560 probe tx (tl seq 101, rel 1); 3685.563 RPC-3 reply.
- 3686.589 first `RX length ... 0` storm line; bursts every ~0.5s there.
- 3696.872 debug_work_func: check_wait_event sensor(0) last=3685.542;
  reset_mcu; ssp_enable(false).
- No `completion is timeout` lines in this session's log at all (the
  1/s timeout loop Onyx saw belongs to the E8i/E8j states where the STREAM
  was not up yet and the kernel re-sent WHOAMI (0x0F) reads: `Nuxel peer
  tx hdr=0f len=1 opt=0000` every second -> timeouts, E8d log 07:55:38).
- Mystery reset 3886.576 (10:55:22) on the 10:53:12 instance: no preceding
  debug_work/check_wait/set_enable_irq/uTimeOutCnt log line in the captured
  kernel log; bypass data kept flowing after it (accel values change in
  debug_work_func). Cause not yet identified (candidate: read of
  mcu_test/mcu_factorytest_show right after = `MCU Bin is crashed` line
  appears 6ms later). State stays resetting=1 but stream alive.

## Transport-trust findings (matched source)
- With peer active, kernel `bbd_do_transfer()` does NOT write to SSI; it
  queues `[u16 total][9B ssp_msg][payload]` to /dev/bbd_sensor
  (`nuxel_bbd_peer_send`), the bridge relays each as TL/RPC-32
  (`sensor_request_tl`, flags=0) on /dev/ttyBCM.
- Kernel `bbd_rpc_lh.c::TransportLayer_PacketReceived()` parses the MCU->AP
  TL stream. It computes `usAckFlags` (FLAG_PACKET_ACK, FLAG_RELIABLE_ACK,
  FLAG_RELIABLE_NACK) but NEVER transmits an ACK/NACK frame: the vendor
  lhd TransportLayer had a Tx half; the kernel port is parse-only. The
  bridge also never emits TL ACK frames (it only *reads* MCU ACKs for its
  own reliable RPC-30 probes).
  => For every TL packet the MCU sends (RPC-3 replies, RPC-24 notifications,
  RPC-33 sensor responses, ...) the AP never sends back the TL-level ACK
  (or reliable ACK). Vendor `ReliableAvailableSize` in the RPC-24 payload
  is 0 in every observed notification.
- Kernel TL parser ACK policy (vendor original): payload packets get
  delayed F_PACKET_ACK after >200 packets; reliable packets get
  F_PACKET_ACK|F_RELIABLE_ACK immediately; duplicate reliable = re-ACK;
  wrong reliable seq = F_PACKET_ACK|F_RELIABLE_NACK with last accepted seq.
- Kernel TL parser sees ACK flag details from MCU: m_ucLastAckSeqId;
  duplicates dropped; `m_ucReliableSeqId` tracks the MCU->AP reliable seq.
- TL header: seq(1) | size(1..2 w/ FLAG_SIZE_EXTENDED) | flags(1..2 w/
  FLAG_EXTENDED) | details in bit order | payload | crc8 (nibble-swapped
  over body[1:]).
- RPC-24 (0x18) payload observed: 36 bytes = 5 LE u16 (size=0x00de=222,
  filled=0, remain=0, ReliableAvailableSize=0, x=0) + u8 0 + 9 bytes
  (0x219edefb008fae78-ish) + u8 len 0x0f + "rpc_engine.cpp\0". pvt_api
  variant: 4a00 (=74) + ... + "pvt_api_internal.cpp\0". Vendor lhd dispatcher
  0x3d364 (id 0x18) reads 5 u16 (vtable+112), u8 (+72), bytes (+120) and
  calls a 6-arg callback; vendor `OnRpcTxNavigationDataTransactionNotification`
  string is used in the AP->MCU navigation-data chunk sender (0x36198 /
  0x35ef4, chunk 1000 = 0x3e8) which reads a u16 size (0x3e3f8), bail if
  < 0xdee (3566), then memcpy 1000 and send.

## Next executable steps
1. E9b: bridge sends TL ACK for every non-sensor MCU packet it decodes
   (F_PACKET_ACK detail=seq_id; reliable: +F_REL_ACK detail=rel_seq).
   Verify MCU reaction (RPC-24 ReliableAvailableSize, storm, bypass).
2. Kernel patch 0036: TransportLayer ACK/NACK transmit in bbd_rpc_lh.c
   (or let the bridge do all ACKs once it also sees RPC-33 — not the case).
3. Re-test probe on fresh instance after ACK fix.

## E9b — bridge TL-ACK experiment (deployed 11:07, bridge cd1ad636…)
- Added `_gnss_send_tl_ack()`: for every decoded MCU packet the bridge now
  sends the TL-level ACK the vendor TransportLayer would (F_PACKET_ACK detail
  = seq_id; reliable packets also F_REL_ACK detail = rel_seq; bare ACKs not
  acked).  Stats `tl_acks_sent`, event `tl_ack`.  Tests added (33 gnss bridge
  tests pass).
- Deployed + service restart -> supervisor re-flashed (11:07:24->11:08:15,
  WHOAMI ok, stream accepted) -> healthy instance.
- Probe (kind=probe rpc_id=0, gen a731a89b:1:1797847695) -> RPC-3 @? + 7×RPC-24
  (identical payload, ReliableAvailableSize still 0) -> bridge ACKed 12-13
  packets -> storm + `check_wait_event` (4725.59→4734.95) + reset_mcu STILL.
  => TL ACK of non-sensor packets alone does NOT prevent the probe stall.
- Kernel 0035 bring-up on a resetting instance: `echo 1 > nuxel_bringup`
  now clears resetting (no EBUSY) but `initialize_mcu` -> MCU device ID=85,
  reading ID=-1 (0xffffffff) -> retry after vdd_mcu_1p8 power-cycle -> still
  -1 -> sysfs failed -5 (EIO).  After this the MCU no longer answers
  MCU_REQ/RESP (mcu_resp=0).  The power-cycle in the bringup retry kills the
  RAM firmware: recovery from the probe-stall state is not possible without
  re-flashing.

## E9c plan — non-reliable probe (discriminates reliable-vs-any RPC-30)
- restart service (fresh flash) -> send kind=probe with a flag that makes the
  TL frame non-reliable (needs a small bridge option, e.g. "reliable": false
  in the probe request) -> observe whether the hub still stalls.
- if non-reliable probe does NOT stall -> the stall is in the MCU reliable
  transaction bookkeeping for the RPC-30 channel.
- also test RPC-1 (reliable) and RPC-58 on a fresh instance.

## E9c — non-reliable probe (same stall)
- Deployed bridge e88fa740… (adds `reliable:false` probe option) and restarted
  service -> fresh flash 11:10:06→11:10:57 (WHOAMI ok, stream accepted).
- Probe kind=probe rpc_id=0, **reliable:false** (plain TL frame, flags=0):
  RPC-3 @54ms, then the same RPC-24 (rpc_engine.cpp, ReliableAvailableSize 0)
  loop → `RX length ... 0` storm at 4890.04 → check_wait_event 4890.859 →
  reset_mcu. Identical to the reliable probe.
- => the stall is not tied to the reliable transaction bookkeeping: ANY RPC-30
  navigation request (empty) parks the MCU in the RPC-24 transaction
  announcement loop (size=0xde/222, filled=0, remain=0, avail=0) and the
  sensor bypass stream stops.
- After the probe-induced reset, bypass data stays frozen (same accel vector
  for >30s) — the MCU never resumes bypass on its own. Lane: the MCU needs
  the AP to act on RPC-24 (or the transaction to be completed/aborted).

## Final state at checkpoint (11:16 CET)
- Healthy instance restored: `systemctl restart nuxel-ssp-bridge` -> fresh
  flash 11:14:19→11:15:09 (rc=0, WHOAMI 0x55, nuxel_stream accepted),
  shutdown=0 resetting=0, enable=0x3, accel/gyro live, firmware gen
  `a731a89b...:1:1797848109.96`, bridge b206a501… (repo HEAD 5ec9da87).
- No RPC-30 probe sent after this restart (instance clean, ready for the
  next experiment).
- Deployed bridge sha256 b206a5013c94fa2ee007f27da9758fc0266b2e7a653b7bdfde8375b8a1a219c8
  (== repo services/nuxel-orientation/nuxel_ssp_bridge.py). Backups:
  .bak-opxlb-1048 (a4072652), .bak-opxlb-1107 (timestamp-gating), .bak-opxlb-1113 (TL-ACK+e88fa740).
- Repo: commits 741d57cb (bridge: timestamp gating + TL ACK + non-reliable
  probe option + tests) and 5ec9da87 (docs/ledger + patch 0035 tracked).

## Open question / next experiments (for the next session)
1. E9d: with a fresh instance, send RPC-1 (id 1 -> RPC-4 known) / RPC-58
   first: do those ALSO stall the bypass stream, or only RPC-30?  (RPC-1/58
   were reached in Onyx's sweeps before the probe? sweep2 saw id1 -> rpc-4.)
2. E9e: implement the kernel-side TL ACK/NACK transmit (bbd_rpc_lh.c) so the
   RPC-33 sensor responses are ACKed too (bridge-side ACK of non-sensor
   packets alone did not prevent the stall).  Needs kernel rebuild + boot
   flash (verify flash path first).
3. E9f: decode vendor lhd's RPC-24 receive callback (0x3d364 id 0x18 ->
   callback via [this+0x10].vtable[+24] with (ptr, size, filled, remain,
   avail, x)) to learn the AP action that completes the 222-byte navigation
   data transaction (size=0xde, filled=0, remain=0, avail=0).

## E9d — RPC-1 probe also stalls the hub (11:16)
- On the fresh 11:15:11 instance: kind=probe rpc_id=1 (reliable):
  RPC-4 (4B zeros) @56ms, then the same RPC-24 `de00…` loop → storm at
  5152.28 → check_wait_event 5154.79 → reset_mcu.
- => any TL RPC request that the MCU answers (id 0 or id 1) puts the MCU
  into the RPC-24 "rpc_engine.cpp size=222" announcement loop and the
  sensor bypass stream stops.  The stall is a property of the MCU's
  navigation-data transaction handshake with the AP, not of a specific id.

## Checkpoint 2 (11:18 CET) — healthy instance restored after E9d
- `systemctl restart nuxel-ssp-bridge` 11:16:29→11:17:20 (flash rc=0, WHOAMI
  0x55, stream accepted) -> shutdown=0 resetting=0 enable=0x3, accel live,
  gen a731a89b:1:1797848240.24, bridge b206a501…, no probe sent.
- E9d recorded: RPC-1 probe (→RPC-4) stalls the hub the same way as RPC-0.
- Chain for next session: reproduce on fresh instance -> test RPC-58
  (GetVersionExt, still works?) -> kernel TL ACK transmit (0036) ->
  vendor RPC-24 callback decode.
