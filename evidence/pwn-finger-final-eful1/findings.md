# PWN FINGER FINAL — EFUL1 firmware archaeology findings

Date: 2026-12-14. Offline firmware acquisition and artifact analysis. No flashing, no
on-device execution, no secure-state mutation. This file is sanitized evidence — it
contains no proprietary firmware binaries, credentials or device key material.

## 1. Executive summary

- G975FXXSEFUL1 (AP/BL) firmware cohort was resolved against the official Samsung
  Firmware Update Server (FUS) and downloaded. EFUL1 is Android 11 (One UI 3.1),
  Changeling CL22340597, opened 2021-12-22.
- The AP/BL build is EFUL1; the CP build is EFUJ2 and the CSC build is ODXEFUJ2
  (CP and CSC follow separate release trains and lag the AP).
- The existing repo firmware G975FXXS9DTK9 is Android 10 (older generation, opened
  2020-12-21). The live phone bootloader `G975FXXSEFUL1` matches the EFUL1 AP, so
  EFUL1 is the correct matching firmware generation, not DTK9.
- The daemon naming question is resolved from three independent sources: the actual
  extracted binary inventory, the init config, and a public beyond1lte boot log with
  identical TEEGris build identifiers. `tsdaemon` is NOT a separate executable or
  service; `ts` is the internal trusted-storage subsystem label inside `tzdaemon`.
- The trusted-storage blocker is re-characterized with new decisive evidence:
  tzdaemon exports a visible `TS_CMD_*` backing-store command set and the normal-world
  transport is portable, but the exact version-specific storage ABI (metadata layout,
  framing, rollback) remains an external dependency.

## 2. Firmware provenance and acquisition

### 2.1 Source

- Infrastructure: Samsung FUS (Firmware Update Server), the official delivery
  infrastructure (not a third-party mirror or repack):
  - Control plane: `https://neofussvr.sslcs.cdngc.net` (NF_SmartDownload* SMART 2.0)
  - Download: `http://cloud-neofussvr.samsungmobile.com`
- Protocol: reimplemented from topjohnwu/samloader-rs and zacharee/Bifrost (both
  Apache-2.0 licensed), with the auth key attributed in samloader-rs to
  @henr1kas and @ducthoe.
- No account, payment or IMEI was required. Metadata (SMART 2.0 nonce + AES-128-ECB
  auth) required deriving a session signature from the server-provided nonce.

### 2.2 Exact target cohort (all verified against FUS BinaryInform, Status S00)

| Field | Value |
| --- | --- |
| Model | SM-G975F (beyond2lte, Exynos 9820) |
| Region/CSC | TNL (Netherlands), buyer XX |
| Full version | `G975FXXSEFUL1/G975FODXEFUJ2/G975FXXSEFUJ2/G975FXXSEFUL1` |
| AP / BL | G975FXXSEFUL1 |
| CP | G975FXXSEFUJ2 |
| CSC | G975FODXEFUJ2 |
| Android | 11 (R) |
| Changelist | 22340597 |
| Binary open date | 2021/12/22 |
| Package | `SM-G975F_3_20211203131131_321s4dbyja_fac.zip.enc4` |
| Package size | 5,247,588,000 bytes |
| Package CRC32 | 1203068406 (0x47b55df6) |
| Model path | /neofus/910/ |
| Component files | AP/BL/CP/CSC/HOME_CSC tar.md5 (see firmware-provenance.json) |

### 2.3 Why EFUL1 (not DTK9) is the matching generation

- DTK9 = G975FXXS9DTK9, Android 10 (Q), opened 2020-12-21.
- EFUL1 = G975FXXSEFUL1, Android 11 (R), opened 2021-12-22.
- The live Nuxel device reports bootloader `G975FXXSEFUL1` = Android 11 bootloader
  revision E. The DTK9 vendor image is androidboot.bootloader=G975FXXS9DTK9 (rev D).
- The target TEEGris identifiers (Secure OS 3.1.0.0, build 22355051, binary 6b39a86d,
  2021-08-12) belong to the Android 11 (EFUL1) generation.

## 3. TEEGris normal-world component roles (independent of the exact build)

### 3.1 tzdaemon — trusted-storage initialization service

- `/vendor/bin/tzdaemon`, ELF64 AArch64 DYN, interpreter `/system/bin/linker64`.
- Imports ONLY the portable surface: TEEC_* (GP API), TEECS_GetSessionId/
  TEECS_SetCryptoClk, uuid_parse/uuid_unparse, ordinary libc (open/mkdir/fsync/mmap/
  ioctl/connect/eventfd), plus `liblog` (Android logging) and `libdl`.
- Owns trusted-storage: strings include "Failed to initialize trusted storage",
  "init secure userland", "Success to create ts_server", "unblock and stopping ts
  thread", "/data/vendor/tee/srt", "/mnt/vendor/efs/tee/srt", "UUID of the Storage
  owner", "Storage metadata offset is".
- Runs the two-sided GP loop: `TEEC_InvokeCommand(CMD_WAIT_TEE_REQUEST)` /
  `TEEC_InvokeCommand(CMD_SEND_TEE_RESPONSE)`.
- Backing-store command vocabulary (visible in strings, NOT an authorization grant):
  TS_CMD_WRITE_DATA, TS_CMD_OVERWRITE_DATA, TS_CMD_READ_DATA, TS_CMD_TRUNCATE_DATA,
  TS_CMD_READ_OBJ_LIST, TS_CMD_DELETE_OBJECT, TS_CMD_DELETE_STORAGE,
  TS_CMD_WRITE_OBJ_LIST.
- TUI requests: CMD_TZDAEMON_REQUEST_TUI_RESOURCE/START/GET_RESOLUTION/STOP.

### 3.2 tzts_daemon — secure-driver loader

- `/vendor/bin/tzts_daemon`, ELF64 AArch64 DYN, Bionic.
- Opens `/vendor/tee/driver`, loads each signed driver TA via TEECS_OpenSession with
  the driver UUID parsed from the filename, waits via TEECS_WaitTADeathExt, signals
  `vendor.tzts_daemon=Ready` via the Android property service.
- Storage driver TAs (SEC2/SEC3-signed) in /vendor/tee/driver:
  Sboxdv (53626f786476), VLTKDV (564c544b4456), SST (00535453540b), MSTmst (4d53546d7374).
- This is a DIFFERENT responsibility from tzdaemon; it loads signed secure drivers,
  it does not initialize trusted storage.

### 3.3 tz_message_receiver — debug-only

- `/vendor/bin/tz_message_receiver`, `tz_msg_recv` service, "used only for DEBUG
  builds" (core dump / profiling requests from the secure world). Not part of the
  production trusted-storage path.

### 3.4 libteecl.so / libiwt.so — normal-world TEE client libraries

- `libteecl.so`: non-signed GP TEE client; exports TEEC_* plus Samsung extensions
  TEECS_OpenSession/OpenSession1/GetSessionId/SetCryptoClk/WaitTADeath(Ext), and the
  `iwd_*` socket transport. Opens `/dev/tzdev`; transport strings `socket://root_task_
  iwd_sock`, `/dev/tziwsock`, `/dev/socket/tz`, `SOCK_SEQPACKET`, `/dev/socket/dlm`.
- `libiwt.so`: the `iwd_*` secure-driver IPC helper used by tzts_daemon.

## 4. Resolved: the `tsdaemon` question

Three independent lines of evidence agree:

1. DTK9 extracted vendor `/bin` contains `tzdaemon` and `tzts_daemon` only; there is
   no `tsdaemon` binary.
2. `teegris_v3.rc` defines exactly three TEEGris services: `tz_service`
   (/vendor/bin/tzdaemon), `tz_msg_recv` (/vendor/bin/tz_message_receiver, debug only),
   and `tzts_service` (/vendor/bin/tzts_daemon). No `tsdaemon` service.
3. The public beyond1lte reference (gist/kreatoo, beyond1lte Sailfish/Halium) with the
   SAME TEEGris build identifiers logs: `tz_service` -> `/vendor/bin/tzdaemon`,
   `tzts_service` -> `/vendor/bin/tzts_daemon`, and internal tzdaemon log labels
   `Success to create ts_server`, `ts thread`, `ts_daemon finished`, plus the
   `[ts]` log prefix (`Failed to make directory '/data/vendor/tee/srt'`).

Conclusion: `tsdaemon` is NOT a separate executable. `ts` is the internal
trusted-storage (`ts_server` / `ts thread`) subsystem label inside `tzdaemon`.
`tzdaemon` OWNS trusted-storage initialization; `tzts_daemon` loads secure drivers;
historical `tsdaemon` references describe the tzdaemon `ts` subsystem, not a
distinct service. This confirms (does not contradict) the strongest prior research.

## 5. Provenance against target secure OS

The target identifiers (Secure OS 3.1.0.0, build 22355051, binary 6b39a86d, 2021-08-12)
cannot yet be established FROM THE FIRMWARE FILES alone. The secure OS binary is inside
the bootloader/AP and is not directly labeled in the vendor partition. The public
beyond1lte reference logs the IDENTICAL identifiers with a kernel built 2022-08-20 for
the same Exynos 9820 family, which corroborates the platform generation but does not
prove the EFUL1 AP embeds the exact same secure image. Classification to be updated
after AP extraction: NOT_ESTABLISHED pending AP bootloader metadata; STRONG_GENERATION_MATCH
from the public reference.

## 6. LineageOS reimplementation review (change 501326)

- https://review.lineageos.org/c/LineageOS/android_hardware_samsung/+/501326
- Subject "teegris: Reimplement 'tzts_daemon'" by Robert Anitei (Secondarian).
- STATUS: ABANDONED (2026-10-27). Work-in-progress. Apache-2.0.
- Got and read the full patch (125 insertions): a ~114-line C reimplementation of
  tzts_daemon that opens /vendor/tee/driver, spawns one thread per driver TA, calls
  TEEC_InitializeContext + TEECS_OpenSession per driver, then signals
  `vendor.tzts_daemon=Ready` and pauses.
- Dependencies: libcutils (property), libteecl. It is the DRIVER-LOADER service, NOT
  the trusted-storage initialization service (that is tzdaemon).
- Reviewer comment (unresolved, decisive): "Currently only confirmed to be working on
  9945 and broken on 9925". The 9925 family is the Exynos 9825/9820 generation — our
  device. It was abandoned.
- Conclusion: it does not resolve our trusted-storage blocker (wrong service), and it
  is not a supported/working path on the 9820 generation.

## 7. Public runtime reference (gist/kreatoo c6d9d805...)

- beyond1lte (S10e) Sailfish/Halium; kernel 4.14.253-g289767feb56e built clang 11.
- Logs the IDENTICAL TEEGris identifiers (3.1.0.0 / 22355051 / 6b39a86d / 2021-08-12 /
  SCrypto 2.4 FIPS approved).
- Positive init: tz_service (tzdaemon) starts, "Probe for TZ successful", "Success to
  create ts_server"; tzts_service (tzts_daemon) starts, all four storage driver TAs +
  MST driver load, `vendor.tzts_daemon=Ready`.
- Storage failure: `[ts] Failed to make directory '/data/vendor/tee/srt': No such file
  or directory` — the visible-world backing-store directory creation failed. This is
  the same class of failure as our TEEC_ERROR_BUSY "Trusted storage is not ready".
- Later: servicemanager crash -> tzdaemon stop -> `tsserv TA_InvokeCommandEntryPoint
  Error receiving request from TEE` / `Failed to send reply to Client`.
- Interpretation: service naming and dependencies CORRESPOND to stock; component
  responsibilities are CONSISTENT with our model; the initial readiness evidence is
  meaningful for tzts_daemon (driver loading) but the trusted-storage backing path was
  NOT ready in that reference either. What it does NOT establish: an authorized
  secure session, TA acceptance, or successful trusted-storage init in a glibc
  (non-Halium) environment.

## 8. Native portability findings

- tzdaemon's dependency surface is: libteecl (portable, non-signed), libuuid
  (util-linux, portable), liblog (Android logging, small shim possible), libc/libdl
  (glibc provides equivalents). The ONLY non-trivial Android dependencies are
  `liblog` logging calls and the Bionic link.
- libteecl.so is alreaady proven reimplementable: the existing
  tools/fingerprint/teegris-context-probe.c implements the direct /dev/tziwsock +
  root_task_iwd_sock transport and achieved native glibc context init/finalize
  result 0x00000000 origin 3.
- The trusted-storage backing protocol (TS_CMD_*) is visible in tzdaemon strings, but
  the EXACT framing, metadata layout, interleaving and rollback semantics are
  version-specific and undocumented. This is the remaining external dependency:
  BLOCKED_STORAGE_ABI (official TEEgris 3.1 SDK/contract or owner-provided native
  storage-service specification).
- The biometric server libbauthserver.so carries heavy Android dependencies
  (libbinder, libutils, libcutils, libcrypto) and sensor-test libraries; it is NOT a
  realistic native-glbc port target and is therefore kept out of the Nuxel dependencies.

## 9. Storage safety posture (unchanged)

Offline only. No live protected credential store access, no storage init/reset, no
rollback mutation, no trustlet modification, no identity spoofing, no forged
hardware auth tokens, no secure-world access-control circumvention, no integrity
check disabling. A fresh backing directory is NOT secure-world isolation.
