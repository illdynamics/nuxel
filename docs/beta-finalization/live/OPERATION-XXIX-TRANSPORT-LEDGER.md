# OPERATION XXIX — GNSS BAMAGEDDON FINAL FIX — execution ledger

## Scope and baseline

- Worktree `~/x/nuxel-pwn-gnss-final`, branch `cs/pwn-gnss-final`, baseline
  local/upstream `042dcd8d20d2d62b444b489ddbca03a51b7aafed` (origin unchanged).
- Existing untracked mission notes preserved (`bam-gnss*.md`, `gnss-final*.md`).
- Live handset verified over SSH `root@10.11.12.99`:
  SM-G975F beyond2lte, Exynos 9820, kernel
  `4.14.253-g73727632c863-dirty #16`, build #16, aarch64, current boot
  `d9293f06-36d2-4498-9929-24ce7d2badbe`.
- Kernel source on handset: `/root/kbuild-clean` (baseline HEAD
  `73727632c863`, 4.14.253). `/root/usbc-kernel-candidate` is the newer
  CMA256 candidate but does not contain the GNSS receive-routing fix; it was
  not used to overwrite the active build tree.
- BOOT partition mapping checked from sysfs:
  `/sys/class/block/sda14/uevent` reports `PARTNAME=boot`,
  device `8:14`, size 56 MiB (55M). Partition is `ANDROID!` boot image.
- Live BOOT SHA256 (`dd if=/dev/sda14 bs=1M count=56`):
  `7d25e1ff6efae58a29f6b3249259225eaf1e11e304d1ae6fcc8693f45070ba96`.
- Verified rollback image on handset
  `/root/cam-m06-cma256/boot-rollback.img`
  SHA256 `7565422bf0a454f2385a04d0cdaeac7020e8fd472bdc19afdd1050d0df9f7c20`
  (same image also at `/root/cam-m06-cma128/boot-rollback.img`).
- Effective CMA checked live: `CONFIG_CMA_SIZE_MBYTES=64` in the running
  kernel source `.config`; `/proc/meminfo` reports `CmaTotal: 360448 kB`
  (3 CMA areas: crypto_heap 24576 kB, reserved 262144 kB, vstream 73728 kB).
  The `usbc-kernel-candidate` tree has `CONFIG_CMA_SIZE_MBYTES=256` but is a
  different kernel candidate and was not used for this session's boot.
- Other agents' camera work observed in `/root/cam-m09-*`; no concurrent
  kernel flashing or ttyBCM ownership conflict was observed. No camera,
  fingerprint or sensor configuration was overwritten.

## Phase B — kernel receive path observed (real source, no guessing)

The running kernel source and live `dmesg` show exactly the two paths that
matter:

1. `drivers/sensorhub/brcm/bbdpl/bbd_rpc_lh.c::TransportLayer_PacketReceived`
   validates TL CRC/flags/reliable sequence and calls
   `BbdBridge_OnPacketReceived()`.
2. `BbdBridge_OnPacketReceived()` sends RPC 33 (sensor response) to
   `bbd_sensor_write()` (kernel SSP state machine) and returns `sensor > 0`.
   Every non-sensor RPC (including RPC-30/31 GNSS and firmware RPC-3) falls
   through to `bcm_on_packet_received(priv, raw_TL, escaped_len)`.
3. `drivers/sensorhub/brcm/bbdpl/bcm_gps_spi.c::bcm_on_packet_received()` in
   the running kernel has:
   ```
   if (bbd_nuxel_peer_active()) {
       bbd_nuxel_peer_rx(data, size);
       return;
   }
   ```
   and therefore routes all non-sensor TL replies to
   `ssp_bbd.c::bbd_nuxel_peer_rx()` → `callback_bbd_on_packet()` (the SSP
   `ssp_msg` parser). That parser is not a TL/RPC GNSS parser; the GNSS
   reply disappears instead of reaching ttyBCM.
4. The source has not been rebuilt/flashed in this run: the live kernel
   still reports `tx>20000 rx=0` and zero `Nuxel peer rx` lines, confirming
   the blocker is the kernel transport rather than missing userspace logic.
   No unverified kernel write or boot flash was performed.

## Implemented in this run (userspace, fail-closed, single owner)

- `services/nuxel-orientation/nuxel_ssp_bridge.py`:
  - replaced the old signature-scanning TL scanner with the shared
    `nuxel_bbd_tl.TransportLayerParser` receive path (`_drain_gnss_tty_rx`),
    which handles arbitrary chunk boundaries, concatenated packets and
    multi-RPC packets with CRC/flag validation.
  - dispatches only RPC-30/31 to the GNSS version transaction by RPC id; other
    RPCs remain observation-only; sensor RPC-33 remains kernel-owned.
  - added bounded, payload-free RX diagnostics (`tl_packets`, `tl_bad`,
    `gnss_rpcs`, `other_packets`, recent packet metadata) and status file
    `/run/nuxel-ssp-bridge/stats.json`.
  - added non-blocking `poll` wakeups for both `bbd_sensor` and `ttyBCM` so
    the shared owner services receive traffic promptly.
  - removed the old one-shot TL scanner and duplicate response loop.
- `services/nuxel-gnss/src/nuxel_gnss_transport.py`:
  - added `SharedOwnerVersionClient` (bounded file-IPC request/result
    round-trip) and strict `version_result()` conversion. It never opens
    `ttyBCM`; the bridge remains the sole owner.
- `services/nuxel-gnss/src/nuxel_gnss_runner.py`:
  - added gated `--version-query` command that asks the shared owner for one
    genuine RPC-30 version transaction and only reports a correlated response.
  - no firmware-load RPC-0/RPC-3 response is substituted for an application
    response.
- `services/nuxel-orientation/nuxel_mcu_supervisor.py`:
  - hardens `dmesg` capture subprocess with `close_fds=True`, bounded timeout
    and `SIGPIPE` ignore; no behavior change to normal startup.
- Regression tests added/updated:
  - bridge RX demux across every fragment boundary with an extra non-GNSS RPC
    in the same TL packet; stale response rejection;
  - shared-owner version client success/timeout.
  - Offline suites: `212 passed` for
    `services/nuxel-gnss/tests` + `services/nuxel-orientation/tests`;
    `make -C tools/s10plus/ssp-runtime OUT=/tmp/nuxel-ssp-helpers check` passes
    including all reference harness tests.

## Live verification limitations

This run did not obtain a correlated RPC-30 GNSS application response. The
running kernel still sends non-sensor frames into the SSP callback and has no
TL reply delivery to `ttyBCM` (`rx=0`). No kernel patch was applied, no BOOT
image was built/flashed, and no TWRP recovery operation was possible (no boot
image was produced or verified for flashing). No genuine satellite
observations, position fix, RF/CNTIN acceptance, provider/Maps/Settings,
suspend/resume or reboot qualification was claimed.

The handshake logic in the bridge is ready for the kernel fix: once
`bcm_on_packet_received()` queues non-sensor TL frames to `ttyBCM` (or the
kernel demux invokes the userspace owner with non-sensor TL), the bridge's
bounded parser and RPC-id demultiplexer will route RPC-30 replies to
`_decode_gnss_version_response`, correlate the MEIF sequence, and publish the
result without stealing RPC-33 sensor traffic.

## Safety / rollback

- No destructive partition operation, factory reset, calibration mutation,
  bootloader modification or unrelated firmware replacement was performed.
- Rollback remains the verified BOOT image
  `/root/cam-m06-cma256/boot-rollback.img`
  SHA256 `7565422bf0a454f2385a04d0cdaeac7020e8fd472bdc19afdd1050d0df9f7c20`
  (only for any future authorized BOOT flash; not flashed here).
- Source-level rollback is the parent commits of the changed files; untracked
  mission notes were not modified.
