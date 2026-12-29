# Op XL-B root-cause analysis — kernel/userspace SSP transport conflict

## Evidence chain (matched source + live)

### Live (boot 25f346df, kernel #17, 08:25–09:02)
- Fresh flash (`nuxel_bbd_flash --flash` rc=0 confirmed) -> raw `--rom-probe` RPC-3 OK at
  t+3-5s (probeA/probeB), absent by t+8-9s (probeB/C of E8i/E8j ~ t+9..21s).
- `bbd_do_transfer(): completion is timeout!` every ~1s after the flash, each queuing
  `work to sensorhub reset`.
- `[SSP]: reset_mcu` fires; subsequently `nuxel_hub_diag` = shutdown=1 resetting=1 (or
  resetting=1 after ESW:NOTREADY set shutdown=0).
- `echo 1 > nuxel_bringup` -> `Nuxel bring-up: MCU is already resetting` -> `-EBUSY`.
- `reset_mcu` count ×2 in 90s; timestamps in the log show reset work fires 100 ms after
  the timeout schedules it.
- Acceleration/gyro debug lines continue (the bypass layer keeps delivering HUB2AP_WRITE
  data), while the SSP request/completion channel is dead.

### Kernel source (device `/root/usbc-kernel-candidate`, == repo patches 0023+0034)
- `ssp_bbd.c::bbd_do_transfer()` — after sending the request via `nuxel_bbd_peer_send()`
  it blocks in `wait_for_completion_timeout(done, timeout)`; on timeout:
  `schedule_delayed_work(&data->work_ssp_reset, 100ms)`.
- `ssp_dev.c::ssp_reset_work_func()` -> `reset_mcu(data)` -> `ssp_enable(data,false)`,
  `clean_pending_list()`, `bbd_mcu_reset(false)` -> `callback_bbd_on_mcu_reset()` sets
  `data->resetting = true`.
- `ssp_bbd.c::nuxel_ssp_bringup_hw()` returns `-EBUSY` if `data->resetting` (line 104).
- `ssp_bbd.c::bbd_do_transfer()` is what sends the SSP instruction stream:
  initialize_mcu (WHOAMI), sync_sensor_state (ADD_SENSOR), the timestamp instruction,
  etc. Completion (RPC-33) is delivered ONLY by `bcm_on_packet_received` ->
  `BbdBridge_OnRpcReceived(RPC 33)` -> `bbd_sensor_write()` -> the SSP parser ->
  `bbd_complete_ssp_msg()`. `bcm_rxtx_work_func` calls `bcm_ssi_rx` -> `bbd_parse_asic_data`
  -> that path.
- Therefore a completion is only reached when the MCU's RPC-33 reply traverses the TL
  parser in `bbd_rpc_lh.c` AND the SSP msg parser in `ssp_bbd.c`.
- `ssp_dev.c` probe `disable_irq(irq_shub_int)`; `bbd_nuxel_peer_open()` re-enables it once.

### Userspace (repo services/nuxel-orientation/nuxel_ssp_bridge.py)
- With the native peer attached (`/dev/bbd_sensor` open), kernel `bbd_do_transfer` does NOT
  write to the SSI: `nuxel_bbd_peer_send()` frames `[u16 total][9B ssp_msg][payload]` into
  the bbd_sensor circ buffer; the bridge's `relay_peer_frames()` reads them and builds
  `RPC-32 SensorRequest` TL packets on /dev/ttyBCM.
- The bridge ALSO emits its own TL frames (timestamp instruction `MSG2SSP_INST_CURRENT_TIMESTAMP`
  every 0.5s, MSG2SSP_AP_MCU_SET_TIME, GNSS RPC-30/31) from the same `self.tx_seq`.
- So three TL streams share the MCU's one TL sequence domain: the relayed kernel SSP
  frames (whose TL seq is whatever the bridge's tx_seq is), the bridge's own timestamp
  frames, and the GNSS RPC frames.
- The kernel's own TL parser state (`bbd_rpc_lh.c` `m_ucLastRxSeqId`, reliable counters) is
  independent of the bridge's parser — and the MCU's TL seq is single-domain.

### Consequence (the "conflict")
1. The SSP completion (RPC-33) can only be completed if the reply arrives AND its
   ssp_msg options exactly match a pending msg (`bbd_find_ssp_msg` compares `msg->options`
   == `ssp_pkt.opts`). The opt bytes include the SSP msg option word (e.g. 0x0000 for a
   READ), which is derived from the *kernel's* `msg->options` — relayed verbatim by the
   bridge in the ssp_msg header, so matching is possible in principle.
2. BUT the kernel-side `usLen`-tied `usPayloadSize` sanity and the TL-seq continuity
   checks belong to the kernel's own parser, which never sees the bridge's own TL frames.
   The MCU, however, sees one interleaved seq stream. Whenever the bridge emits its own
   TL frame between kernel-relayed frames, the MCU seq advances; the kernel side is
   unaware and its next expected seq (from the bbd_rpc_lh parser state) may diverge from
   what the MCU sends back. Any divergence → `ulRxPacketLost`, but the parser accepts with
   `bIgnoreSeqId` only if flagged; the reply still needs to reach `bbd_complete_ssp_msg`.
3. Empirically: probes ~seconds after flash succeed (the SSP request/completion sequence
   has not drifted yet and the MCU has not been reset); then the ~1 Hz timeout loop begins,
   each timeout queues `reset_mcu`, resetting `data->resetting=true`, which (a) freezes
   `nuxel_bringup` (EBUSY), (b) `ssp_enable(false)`, (c) wipes the pending list; and the
   MCU is now down until a full rail cycle + reflesh re-establishes the GEN.

## The concrete corrections to investigate (in priority order)
1. **Do not interleave bridge-owned TL frames with the kernel's SSP TL stream while the
   kernel SSP state machine has pending transfers.** Either (a) stop the bridge's own
   periodic timestamp (kernel expects to send `MSG2SSP_INST_CURRENT_TIMESTAMP` itself via
   `bbd_send_timestamp` on every 3rd HUB2AP_WRITE — but under peer mode that
   `bbd_send_packet` is short-circuited; the bridge sends it instead), or (b) let the
   bridge relay the kernel's `MSG2SSP_INST_CURRENT_TIMESTAMP` ssp_msg verbatim (the kernel
   did queue it to bbd_sensor? No — `bbd_send_timestamp` uses `bbd_send_packet` which is
   short-circuited to `return size;` under peer mode, so the kernel's timestamp frame is
   dropped and the bridge substitutes its own).
2. **Sequence-domain unification**: use ONE TL seq counter on the wire, regardless of
   producer (relay + GNSS + timestamp all increment the same `self.tx_seq` — this is
   already so in the bridge). The kernel's own receive parser has a stale seq state and
   yet the reply must still match its pending list — so the key is whether the RPC-33
   reply reaches bbd_sensor_write.
3. **Trace the earliest discard** for a reply: the bridge's `_drain_gnss_tty_rx` and
   `relay_peer_frames` both call `os.read(tty_fd)` and there are TWO TL parsers for the
   same fd: `self._gnss_tl_parser` (bridge) and the kernel `bbd_rpc_lh` (in-kernel, via
   `bcm_rxtx_work_func` -> `bbd_parse_asic_data`). The kernel sees the SPI bytes directly
   (bcm_ssi_rx), and the bridge sees the ttyBCM bytes the kernel forwards via
   `bcm_on_packet_received` (non-sensor only per 0034). Sensor RPC-33 is dispatched to
   `bbd_sensor_write` inside the kernel and never reaches the bridge. So the bridge's
   `_drain_gnss_tty_rx` parser is a *second* parse of non-sensor TL bytes only — no
   double-consumption of sensor replies.
