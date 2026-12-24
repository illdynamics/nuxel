# Operation XL-B — handover reconcile (Flash, 2026-12-21 ~09:20 CET)

Inherited from Onyx (branch cs/pwn-gnss-final, HEAD e312214e, PR #127).

## Boot / live state at handover
- boot_id 25f346df-7bc4-4b4a-b511-b4f7c117e7c7 (booted 2026-12-20 16:50 CET), uptime 16h22m.
- kernel 4.14.253-g73727632c863-dirty #17 (the 0034 demux image), CMA256.
- `nuxel-ssp-bridge` **inactive (dead)** since 08:27:25; supervisor exited cleanly after the
  E8h/E8i/E8j experiments stopped it. /run/nuxel-mcu/state.json: firmware_loaded=false,
  "rail powered off by release".
- Kernel SSP state after the experiments: `mcu_probe=1 shutdown=1 resetting=1
  sensor_state=0xf773f07f6bf enable=0x3 shub_irq=443` (nuxel_hub_diag).
  `enable=0x3` sticky; accel+gyro raw still nonzero (bypass frames from the hub).
- No Onyx experiment processes alive (opxl-deathwatch, opxl-snapshot, opxl-touchd are
  passive monitors; no sweep/probe running).
- E8i did **not** reach its completion criterion: probe B (t+8.5s) and probe C (t+18.9s)
  were RPC-3-absent; `nuxel_bringup=1` returned EBUSY both times. E8j (last experiment,
  ~09:02) likewise: probe B t+9s OK, C/D/E/F absent, reset_mcu x2.

## Key structural finding (kernel/userspace transport ownership conflict)
With a native peer attached, the kernel SSP state machine (`ssp_bbd.c`) still drives its own
`bbd_do_transfer()` sensor polling (initialize_mcu -> get_chipid, sync_sensor_state,
sync_sensor_state re-adds, the periodic `MSG2SSP_INST_CURRENT_TIMESTAMP` etc.).
Those AP->MCU `ssp_msg` frames are *not sent* directly; they are queued to /dev/bbd_sensor
(`nuxel_bbd_peer_send`) and only reach the hub when the userspace bridge relays them as
TL/RPC-32 SensorRequest. The bridge's relay loop ALSO writes the periodic
`MSG2SSP_INST_CURRENT_TIMESTAMP` to /dev/ttyBCM from its own `tx_seq` -- a second,
unrelated TL sequence space interleaved with the relayed kernel frames on the same ttyBCM
SSI stream. Every kernel poll times out the completion (its expected RPC-33 reply never
matched) -> `bbd_do_transfer(): completion is timeout!` -> `schedule_delayed_work(
work_ssp_reset)` -> `ssp_reset_work_func` -> `reset_mcu(data)` -> `ssp_enable(false)` +
`bbd_mcu_reset` -> `callback_bbd_on_mcu_reset` sets `data->resetting = true`, `clean_pending_list`.
That is the repeated reset cycle and the corpse state of the freshly flashed GNSS app.

`nuxel_ssp_bringup_hw()` refuses with -EBUSY while `data->resetting` is true; the reset
flag is only cleared by a successful `initialize_mcu()` after a WHOAMI reply, which cannot
happen while the SSP state machine is in timeout→reset loop. That is the chicken-and-egg
seen in E8i/E8j: the bringup sysfs returns EBUSY and the only escape was a full rail cycle
+ reflesh (which loses the GNSS app again).

The IRQ path: `ssp_shub_int_handler` is a stub only (timestamp stacking); the real receive
path is the SPI `bcm_rxtx_work_func` on host_req; its reads are delivered to bbd_rpc_lh TL
parse -> BbdBridge_OnRpcReceived (RPC-33) -> bbd_sensor_write -> the SSP state machine,
and non-sensor records are kept in ttyBCM's queue for the native peer (0034).
So the *receive* demux is correct, the conflict is on *transmit ownership and completion
signalling*: the kernel's own SSP transaction stream and the userspace GNSS stream share
one ttyBCM SSI/sequence domain, and the kernel's completion waits are not satisfied by a
peer relay that interleaves its own TL seq numbers (or relays at all).
