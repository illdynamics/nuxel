# Native client validation + init-order reconciliation (2026-12-14)

Branch cs/pwn-finger-breakthrough (HEAD cd0d3b70). No device storage mutation,
no reboot, no flash, no vendor mount, no live TA load. The production EFS
(/mnt/vendor/efs, /dev/sda3 ro) and its GATEKEEPER/VLTKDV srt remain unmodified.

## Device state observed (read-only this session)

- SSH over ZeroTier (10.11.12.99) OK; kernel 4.14.253-g73727632c863-dirty #6
  aarch64; glibc 2.42; gcc 15.3.1 present.
- /dev/tzdev (247,0) and /dev/tziwsock (246,0) present, root-only 0600.
- QBT2000 present and ACTIVE: /dev/qbt2000_fd (237,0), /dev/qbt2000_ipc (237,1).
  dmesg fps_qbt2000_work_func_debug reports tz:1 (sensor in Secure-World/TEE
  mode, polling) — runtime confirmation the ultrasonic scanner is controlled by
  Secure World, not Normal World.
- Vendor partition NOT mounted (/vendor only has firmware/); no tzdaemon or
  tzts_daemon running (only qbt kernel IRQ threads).

## Priority zero — native client defect fixes (validated)

Three real defects were found and fixed in teegris-client.c:

1. Double registration: tg_register_shared_memory accepted an already-imp'd
   region and overwrote the prior handle (regionHandle leak). Now rejects with
   TG_ERROR_BAD_STATE before touching the device.
2. Size validation ran AFTER open("/dev/tzdev"), so a size overflow could not
   be detected without a device and could wrap after the open on a live run.
   Now validates the page-round-up and +offset round-up against UINT64_MAX
   BEFORE any device I/O.
3. tg_allocate_shared_memory did not guard SIZE_MAX-sized mappings. Now rejects
   size >= SIZE_MAX/2 before mmap.

Additionally verified (no change required): conn_data marshalling in
tg_open_session_img exactly mirrors the Samsung kernel
tzdev_teec_prepare_connection_data() in drivers/misc/tzdev/teec/session.c —
GROUP/GROUP_APPLICATION copy 4 bytes, all other login methods ignore conn_data.
The client's `conn_data &&` guard is strictly safer than the kernel (which would
memcpy from NULL for an absent GROUP connectionData).

Build/test results (all green):
- -std=c11 -O2 -Wall -Wextra -Werror: client.o, loader.o, fixture/ABI/UUID/
  context-lifecycle/rejection tests all compile and run clean.
- ASan+UBSan: ABI, fixture, rejection, UUID all pass.
- Native aarch64 glibc 2.42 on-device rebuild: tzts-loader NEEDED libc.so.6
  only (zero Bionic/Android deps), confirmed with readelf.
- Extended test_teegris_client_rejections.c now locks in the two new guards.

## Section 7 — initialization-order contradiction RESOLVED

Primary-source evidence: the version-matched teegris_v3.rc, byte-identical in the
EFUL1 vendor image (build fingerprint G975FXXSEFUL1, Android 11/SDK 30) and the
nuxel-pwn-fp-work recovery. Authoritative order:

  start tz_service (tzdaemon, storage relay) -> wait vendor.tzdaemon Ready
  -> setprop vendor.TEEGRIS.loaded true -> write /proc/iccc_ready 1
  -> start tzts_service (tzts_daemon, driver loader) -> wait vendor.tzts_daemon Ready

So storage readiness (tzdaemon) PRECEDES the secure-driver loader (tzts_daemon).
The later "driver loader before storage" note was an unsupported guess and has
been corrected in route-b-dependency-inventory.md, architecture.md,
current-state.md, and route-matrix.md. See
20261214-teegris-init-order-resolution.md.

## Honest remaining blockers (unchanged)

The exact SST TS_CMD command IDs, live storage framing semantics, and service
authorization/recovery contract remain unqualified — no legitimate first-party
source has supplied them. No native tzdaemon relay was fabricated against the
live store. No secure-world operation, no enrollment, no unlock. Provider stays
fail-closed; PIN fallback authoritative. 0 verified physical unlocks.
