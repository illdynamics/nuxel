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

## 2026-12-19 16:10 CET — bootloop recovery in TWRP (verified)

The handset was found in TWRP recovery after the prior session's BOOT flash
(`boot-cma256-gnssrx.img`, SHA256 `49e9caa82383ecbf74a3ae88aa5725a3b1a41382798cacf9f5aa2eb6e0dc7470`).
The image had booted sufficiently to reach the initramfs (post-handoff report
15:39) but not a stable display: the native Wayland/decon session lost the
framebuffer lock to a lingering `phoc` process (`FB_OWNER_BUSY`), and the
kernel's compiled-in `CONFIG_CMA_SIZE_MBYTES=64` / effective 24576+262144+73728
kB CMA layout differed from the required CMA256 configuration.

Recovery evidence:
- ADB recovery connected as `R58M75KDB2X`, device `beyond2lte`, TWRP 3.7.0_9-2.
- BOOT mapping rechecked from `/sys/class/block/sda14/uevent`: `PARTNAME=boot`,
  `DEVNAME=sda14`, 57671680 bytes (55 MiB).
- Before-flash BOOT SHA256 re-read as `49e9caa8...` (same as prior candidate).
- Verified rollback image `/mnt/root/gnss-op29/boot-live-before.img` (also
  `cam-m06-cma256/boot-cma256.img`, `release/s10plus/nuxel-installed-s10plus-boot.img.gz`
  decompressed) SHA256 `7d25e1ff6efae58a29f6b3249259225eaf1e11e304d1ae6fcc8693f45070ba96`.
- ADB `exec-out` pulled and re-pushed the image to `/tmp/boot-to-flash-push.img`,
  SHA256 re-verified; flashed only `/dev/block/by-name/boot` (sda14) with
  `dd bs=1M conv=fsync`, synced, read back the partition and byte-compared it
  against the image: exact match. No other partition, Download Mode, or
  persistent state was touched.

Post-recovery boot (Nuxel kernel `4.14.253-g73727632c863-dirty #16`, CMA
`CONFIG_CMA_SIZE_MBYTES=256`, effective CMA `CmaTotal: 360448 kB` and
`cma-reserved` size 65536 pages) then exposed a display-only issue: the
graphics-safe latch was absent and the boot-time Wayland GPU wrapper selected
the native-decon path while a stale `phoc`/foreign lock state made the
`nuxel-wl-fb` bridge exit `FB_OWNER_BUSY`; the resulting panel was not usable.
Targeted recovery: stop/restart `nuxel-wayland`, remove the transient
`/run/nuxel-gpu-fallback` marker and `/run/nuxel-fb-owner.lock` (run/
temporary), reset-failed, and restart `nuxel-wayland`. The live state now
reports: kernel #16, CMA256/360448 kB, one framebuffer writer (`phoc`,
native-decon), `/run/nuxel-zc-present.json` `completed` increasing,
`display_on=true`, `secure_authorized=true`, `failed_commits=0`,
`fence_timeouts=0`, `/run/nuxel-gpu-session-probe.json` `ready:true`
`renderer: Mali-G76 MC12 (Panfrost)`, launcher `NUXEL_HOME_READY`, backlight
`brightness=24300`, and SSH active on `10.11.12.99`. Sensors stream through
the single `nuxel-ssp-bridge` owner PID 12682 (fds `/dev/bbd_sensor` and
`/dev/ttyBCM`), `firmware_loaded=true`, `nuxel_stream accepted (enable=3)`.
The camera, telephony, networking and fingerprint services were not modified
by this recovery.

Live GNSS attempt after recovery (single ttyBCM owner preserved, no second
transport opened): the installed bridge (`nuxel-ssp-bridge`, SHA256
`fe9ff377...`) has the file-IPC RPC-30 version path and was given a one-shot
`gnss-version-request.json` token `op29-version-7-1` after adding the
temporary `/run/nuxel/ssp-06_01/gnss-owner-authorized` gate and an active
shared-owner GNSS lease (firmware generation
`47115874-53f3-419e-be38-d3d9d191d7e6:1:2:1797692384288295`). Result:
`{"token":"op29-version-7-1","ok":false,"error":"version response timeout"}`.
The controlled RPC-30 request was sent on the owner fd, but /dev/ttyBCM
remained `rx=0` and `[SSPBBD] peer_rx_packets` was absent from the live diag
line, proving the running #16 kernel does not yet carry the non-sensor TL
receive demultiplexing patch (the source patch exists only in
`/root/kbuild-clean` and the non-booting `gnss-op29` candidate). No RPC-30
application response is claimed; the GNSS application transport gate remains
OPEN.

Immediate next executable work: reconcile the non-booting `gnss-op29` kernel
candidate (fix its decompression/header or module ABI mismatch), rebuild the
BOOT image with the verified receive demux and CMA256 source config, and
repeat the TWRP-only BOOT verification/flash and post-boot #16-style health
checks before retrying the RPC-30 handshake.

## 2026-12-19 18:20 CET — OPERATION XXX post-TWRP flash live continuation

### Flashed BOOT and booted verification (completed)
- TWRP ADB verified device `R58M75KDB2X` (`beyond2lte`, TWRP `3.7.0_9-2`,
  UID 0); BOOT mapping `/dev/block/by-name/boot -> sda14`,
  `PARTNAME=boot`, 57671680 bytes.
- Candidate `/root/gnss-op29/boot-to-flash.img` SHA256
  `d3430cb7f84b1cb01cfb0cfa0f2de053d64210387782b22556d1f55191abce1f`
  and rollback `/root/gnss-op29/boot-restore.img` SHA256
  `7d25e1ff6efae58a29f6b3249259225eaf1e11e304d1ae6fcc8693f45070ba96`
  were hash-verified in TWRP before writing.
- Only `/dev/block/by-name/boot` was written with `dd bs=1M conv=fsync`.
  Full partition readback SHA256 was
  `bf716751890ef20ea5ab0445d36389ab2de63e3442bb1bd19552f1dcbb4a5ded`;
  its first 46325761 bytes hash to the exact candidate, and all trailing
  partition bytes are zero.
- Normal Nuxel boot succeeded with kernel
  `4.14.253-g73727632c863-dirty #17`, `CONFIG_CMA_SIZE_MBYTES=256`,
  `/proc/meminfo` `CmaTotal: 360448 kB`, and patched dmesg lines
  `[SSPBBD] nuxel diag: ... peer_rx_packets=... peer_rx_bytes=...`.
- SSH/ZeroTier and Wi-Fi/USB networking up; camera runtime + provider active
  and producing verified real frames (2016x1512 `grbg10le`, frame hash
  changing); GPU Panfrost `Mali-G76 MC12` ready with display commits healthy;
  accelerometer and gyro streaming fresh samples; orientation service active;
  no failed systemd units. Camera baseline was corrected only for the
  approved kernel build tag `#17` after confirming component hashes unchanged.
- Rollback image remained untouched and accessible during recovery.

### GNSS application transport result (still blocked)
- The patched kernel receive demux is live. Shared-owner RPC-30 requests are
  emitted on `/dev/ttyBCM` by the sole bridge; MCU returns TL reliable ACKs
  but **no RPC-30/31 application payload**. Repeated post-flash queries
  (tokens `opxxx-vq-41`, `opxxx-vq-42`) timed out; bridge stats show
  `gnss_rx_packets` and `gnss_rx_rpcs=0`, `last_rx_rpc=null`, with only
  empty ACK frames in `recent_packets`.
- `GPSD:CORE_ON` (manual control) makes the kernel report `GPS: true`, but
  does not produce an application response. The RF/CNTIN blockers remain:
  the real object-graph walk (`271` Add calls with the adapter) is a bounded
  production-parameter slice only; CNTIN caller values `(49152000, 300, 1000)`
  and RF calibration/plan transaction placement remain unrecovered, and the
  normal measurement/navigation-data decode is not yet qualified against live
  receiver output.
- Therefore no satellite acquisition, genuine native fix, provider/GeoClue
  outcome, Nuxel/GNOME Maps or Settings acceptance, or reboot lifecycle
  acceptance is claimed. No fake fix, ACK, or READY was emitted.

### Deployed fix and validation
- Synced the deployment-side GNSS pending-timeout fix into tracked bridge
  source: `_expire_gnss_pending()` publishes a bounded timeout and clears
  `_gnss_pending` even when no payload-bearing RPC arrives; called each event
  loop and before RX dispatch. Added regression test. Installed bridge
  SHA256 `9a0724f0f0abe0ee0f1e4e91b80d8e8beab28ed39aec33d7f0cf222b7559a8b8`
  with backup at
  `/root/opxxx-rollback-20261219T174357Z/after-gnss-sync/nuxel-ssp-bridge.pre-sync`.
- Targeted bridge restart reloaded firmware (serial 2, fresh
  `initialize_mcu ok`); single `/dev/ttyBCM`+`/dev/bbd_sensor` owner retained.
- Validation: **213 passed** (`services/nuxel-gnss/tests` +
  `services/nuxel-orientation/tests`); `ssp-runtime make check` all suites OK.
