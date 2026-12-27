# PWN FINGER FINAL — EFUL1 firmware analysis (G975FXXSEFUL1)

Date: 2026-12-14. Offline firmware acquisition and static artifact analysis on the Mac
workstation. No flashing, no on-device execution, no secure-state mutation. This document
is the maximum-detail analysis of the acquired firmware cohort, its provenance, component
inventory, architecture, and findings.

Companion files: pwn-finger-final-eful1-compatibility-matrix.md,
pwn-finger-final-native-integration-next.md, and evidence/pwn-finger-final-eful1/*.

## 1. Acquisition result

PASS. G975FXXSEFUL1 was resolved and downloaded from the official Samsung Firmware
Update Server (FUS) — the original delivery infrastructure, not a mirror or repack.
A locally auth'd SMART 2.0 client was reimplemented from Apache-2.0 references
(topjohnwu/samloader-rs, zacharee/Bifrost); no account, payment or IMEI was required.

The exact matching cohort (verified via NF_SmartDownloadBinaryInform.do Status S00):

- Full version: `G975FXXSEFUL1/G975FODXEFUJ2/G975FXXSEFUJ2/G975FXXSEFUL1`
- AP = G975FXXSEFUL1, BL = G975FXXSEFUL1, CP = G975FXXSEFUJ2, CSC = G975FODXEFUJ2
- Android 11 (R), Changelist 22340597, opened 2021-12-22
- Package: SM-G975F_3_20211203131131_321s4dbyja_fac.zip.enc4 (5,247,588,000 bytes)

Critical correction to prior assumption: EFUL1 (Android 11) is the matching generation;
the repo's existing G975FXXS9DTK9 is Android 10 (older). The live bootloader
`G975FXXSEFUL1` matches the EFUL1 AP, and the target TEEGris identifiers (Secure OS
3.1.0.0 / 22355051 / 6b39a86d / 2021-08-12) belong to the Android 11 generation.

## 2. Firmware cohort structure

The FUS package is a single `.enc4` (AES-128-ECB encrypted, key = md5(logic_check(version,
logic_value_factory))) that decrypts to a fac zip containing, per the FUS metadata:

- AP_G975FXXSEFUL1_CL22340597_QB46766494_REV01_user_low_ship_meta_OS11.tar.md5
- BL_G975FXXSEFUL1_CL22340597_QB46766494_REV01_user_low_ship.tar.md5
- CP_G975FXXSEFUJ2_CP20745891_CL22340597_QB45033320_REV01_user_low_ship.tar.md5
- CSC_OMC_ODX_G975FODXEFUJ2_CL22344568_QB45269789_REV01_user_low_ship.tar.md5
- HOME_CSC_OMC_ODX_G975FODXEFUJ2_CL22344568_QB45269789_REV01_user_low_ship.tar.md5

The AP tar carries the ordinary Android 11 images: boot.img.lz4, recovery.img.lz4,
system.img.lz4, vendor.img.lz4, dt.img.lz4, dtbo.img.lz4, vbmeta.img.lz4, etc. The
vendor partition holds the TEEGris normal-world components and signed trustlets.

## 3. Component roles (independent of exact build, confirmed from DTK9 + public reference)

### tzdaemon — trusted-storage initialization service

- `/vendor/bin/tzdaemon` owns trusted-storage initialization and the storage backing
  I/O loop. It is a two-sided GP service: secure world issues
  `CMD_WAIT_TEE_REQUEST`, normal world performs backing-store file I/O on
  `/data/vendor/tee/srt` (runtime) and `/mnt/vendor/efs/tee/srt` (persistent EFS), then
  returns `CMD_SEND_TEE_RESPONSE`.
- Its visible backing-store command vocabulary: TS_CMD_WRITE_DATA, TS_CMD_OVERWRITE_DATA,
  TS_CMD_READ_DATA, TS_CMD_TRUNCATE_DATA, TS_CMD_READ_OBJ_LIST, TS_CMD_DELETE_OBJECT,
  TS_CMD_DELETE_STORAGE, TS_CMD_WRITE_OBJ_LIST. Plus TUI requests
  (CMD_TZDAEMON_REQUEST_TUI_*).
- Strings: "Failed to initialize trusted storage", "init secure userland", "Success to
  create ts_server", "unblock and stopping ts thread", "UUID of the Storage owner",
  "Storage metadata offset".

### tzts_daemon — secure-driver loader

- `/vendor/bin/tzts_daemon` loads the signed secure drivers from `/vendor/tee/driver`
  (Sboxdv, VLTKDV, SST, MSTmst) via TEECS_OpenSession, waits via TEECS_WaitTADeathExt,
  and signals `vendor.tzts_daemon=Ready`. It is a DIFFERENT responsibility from
  tzdaemon (drivers vs. storage backing).

### tz_message_receiver — debug-only

- `/vendor/bin/tz_message_receiver` (service tz_msg_recv) handles core dump/profiling
  requests from the secure world, "used only for DEBUG builds".

### libteecl.so / libiwt.so — normal-world TEE client

- libteecl.so: non-signed GP TEE client with Samsung storage extensions
  (TEECS_OpenSession/OpenSession1/GetSessionId/SetCryptoClk/WaitTADeath(Ext)) and the
  iwd_* socket transport over `/dev/tzdev` + `/dev/tziwsock` +
  `socket://root_task_iwd_sock`.

## 4. Resolved: the `tsdaemon` question

`tsdaemon` is NOT a separate executable or init service. Three independent sources agree:

1. Extracted DTK9 vendor `/bin` contains only `tzdaemon` and `tzts_daemon`.
2. `teegris_v3.rc` defines exactly tz_service (/vendor/bin/tzdaemon), tz_msg_recv
   (/vendor/bin/tz_message_receiver), and tzts_service (/vendor/bin/tzts_daemon).
3. The public beyond1lte reference (gist/kreatoo c6d9d805...) with the IDENTICAL TEEGris
   identifiers logs internal tzdaemon labels `Success to create ts_server`, `ts thread`,
   `ts_daemon finished`, and the `[ts]` log prefix.

The `ts` prefix denotes the internal trusted-storage subsystem (`ts_server` /
`ts thread`) inside tzdaemon. `tzdaemon` OWNS trusted-storage initialization;
`tzts_daemon` loads secure drivers. Historical `tsdaemon` references describe the
tzdaemon `ts` subsystem, not a distinct service.

## 5. Provenance vs. target secure OS

The target identifiers (Secure OS 3.1.0.0, build 22355051, binary 6b39a86d, 2021-08-12)
are corroborated as the platform generation by the public beyond1lte reference, but are
NOT yet independently established from the firmware files alone (the secure OS binary is
embedded in the bootloader/AP, which is not directly labeled in the vendor partition).
Classification: STRONG_GENERATION_MATCH from the public reference; EXACT_COMPONENT_MATCH
requires AP bootloader metadata to be confirmed post-extraction.

## 5b. Decisive DTK9-vs-EFUL1 comparison (new)

Direct extraction + hashing of both vendor trees produced the decisive result:

- **BYTE-IDENTICAL across Android 10 -> 11**: tzdaemon, tzts_daemon, libteecl.so,
  libiwt.so, and teegris_v3.rc. The normal-world trusted-storage service and the
  secure-driver loader did NOT change between generations.
- **SEC3 trustlets changed**: fingerprint TA (2.84 MB -> 3.48 MB) and the storage driver
  TAs SST (~4x larger), Sboxdv, VLTKDV changed; MSTmst is byte-identical.
- **Debug-only tz_message_receiver is absent from both** production vendor bins.

Implication: the trusted-storage backing ABI (normal-world side) is STABLE across
generations; the SST secure-world storage driver was updated. A native service targeting
the stable tzdaemon/libteecl interface is therefore version-consistent between DTK9 and
EFUL1, but the secure-world storage semantics (SST) are the changed side.

## 6. LineageOS reimplementation (change 501326)

- Subject "teegris: Reimplement 'tzts_daemon'", author Robert Anitei (Secondarian),
  Apache-2.0. STATUS: ABANDONED (2026-10-27).
- Read the full patch (125 insertions, ~114-line C file): opens /vendor/tee/driver,
  one thread per driver TA, TEEC_InitializeContext + TEECS_OpenSession per driver,
  signals vendor.tzts_daemon=Ready, pauses.
- Dependencies: libcutils (property) + libteecl. It addresses the DRIVER-LOADER service,
  NOT trusted-storage initialization (that is tzdaemon).
- Reviewer comment (unresolved, decisive): "Currently only confirmed to be working on
  9945 and broken on 9925". 9925 = Exynos 9825/9820 family = our device. Abandoned.

Conclusion: it is legitimate Apache-2.0 code, but it does NOT relieve the trusted-storage
blocker (wrong service) and is not a working path on the 9820 family.

## 7. Public runtime reference (gist/kreatoo)

- beyond1lte (S10e) Sailfish/Halium, kernel 4.14.253, logs IDENTICAL TEEGris identifiers.
- Positive: tz_service (tzdaemon) starts ("Probe for TZ successful", "Success to create
  ts_server"); tzts_service (tzts_daemon) loads all four storage drivers + MST driver and
  reports Ready.
- Storage failure: `[ts] Failed to make directory '/data/vendor/tee/srt'` — same class of
  failure as our TEEC_ERROR_BUSY "Trusted storage is not ready".
- Later: servicemanager crash -> tzdaemon stop -> tsserv "Error receiving request from
  TEE" / "Failed to send reply to Client".
- Interpretation: service names/dependencies/roles CONSISTENT with our model; the
  driver-loader readiness is real, but trusted-storage backing was NOT ready there either.
  It does NOT establish an authorized secure session or TA acceptance in glibc.

## 8. Native compatibility findings

- tzdaemon's dependency surface: libteecl (portable), libuuid (util-linux), liblog
  (Android logging), libc/libdl (glibc equivalents). Android-only: liblog logging calls,
  property service, Bionic libc entry/assert. The TEE transport and file/thread APIs are
  ordinary POSIX.
- libteecl transport is already reimplemented natively (tools/fingerprint/
  teegris-context-probe.c proves glibc context init/finalize = 0x00000000 origin 3).
- The biometric server libbauthserver.so carries libbinder/libutils/libcutils/libcrypto
  + sensor-test libs and is NOT a native-glbc port target; it is excluded from Nuxel.
- Security-critical remainder: the exact version-specific storage backing ABI
  (TS_CMD_* framing, metadata layout, interleaving, rollback) and TA authorization are
  NOT derived from ELF/strings observation and remain the external dependency.

## 9. Storage safety (unchanged)

Offline only. No live protected credential store access, no storage init/reset/rollback
mutation, no trustlet modification, no identity spoofing, no forged HAT, no secure-world
access-control circumvention, no integrity-check disabling. A new backing directory is
NOT secure-world isolation.

## 10. Net classification

- Acquisition: PASS (FUS, CRC32-verified, extracted)
- Complete cohort extracted: PASS (AP/BL/CP/CSC/HOME_CSC; AP vendor.img read-only)
- Exact matching firmware generation identified: PASS (EFUL1 = Android 11 vs DTK9 = Android 10)
- Secure OS EXACT_COMPONENT_MATCH from firmware files alone: NOT_ESTABLISHED (STRONG_GENERATION_MATCH from public reference)
- tsdaemon = separate executable: FAIL (it is tzdaemon's internal `ts` subsystem)
- Normal-world storage service unchanged DTK9->EFUL1: PASS (byte-identical)
- Secure-world fingerprint/storage TAs changed: PASS (observed)
- Native glibc transport/context: PROVEN (offline tooling)
- Trusted-storage backing ABI: PARTIAL (normal-world service stable + visible TS_CMD_* set; framing/layout/rollback still undocumented)
- Fingerprint session + enrollment issuer: BLOCKED (follows storage readiness)
- Zero Android userspace dependency requirement: UNCHANGED
