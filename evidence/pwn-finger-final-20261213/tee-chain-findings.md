> HISTORICAL REPORT — categorical loader/signing conclusions below are superseded.
> See [2026-12-14 native-client evidence](../pwn-finger-final-20261214/native-teegris-findings.md): startup deployment and native context communication succeed; fingerprint preparation reports trusted storage not ready.

# PWN FINGER FINAL — live TEE chain findings (2026-12-13, PROVED_LIVE unless tagged)

Device: SM-G975F beyond2lte, kernel 4.14.253-g73727632c863-dirty #6 (Dec 5 2026), userspace "Windows 10" (Nuxel disguised), bootloader G975FXXSEFUL1, vbmeta orange, product partition UUID 5289adcf-… (name "product").

## Kernel / driver
- /proc/config.gz: CONFIG_TZDEV=y (TZDev NWd driver), CONFIG_TZDEV_DEPLOY_TZAR=y, CONFIG_TZDEV_SK_MULTICORE=y, CONFIG_SENSORS_QBT2000=y.
- /dev/tzdev (247:0), /dev/tziwsock (246:0) exist, root 0600. /sys/class/tzdev/tzdev present.
- /dev/qbt2000_fd, /dev/qbt2000_ipc (237:0/1) present. /sys/class/fingerprint/fingerprint name=QBT2000 vendor=QCOM type_check=7.
- DT: /proc/device-tree/qbt2000 (no compatible linux, only qcom,* GPIO/pinctrl/modelinfo/position) and /proc/device-tree/spi@10450000/qbtspi@0. DT node has no IRQ/regulator/clock binding in DT; driver is a platform driver with its own GPIO handling.
- qbt2000 driver source in /root/usbc-kernel-candidate/drivers/fingerprint (qbt2000_common.c 1604 lines, qbt2000_spidev.c 759 lines, qbt2000_platform.c 141 lines).
- Driver debug prints `fps_qbt2000_work_func_debug: ldo:0,ipc:0,wuhb:0,tz:1,...` every ~11 s with every polled state 0.

## Trusted OS boundary — the TPP/TEEGris problem, root cause
- The QBT2000 driver does NOT speak SPI in normal world. qbt2000_platform.c includes ../drivers/misc/tzdev/tz_boost.h. All acquisition/matching runs inside a TEEGris trustlet reached through TZDev.
- TZDev kernel driver needs `/startup.tzar` (+ `/etc/`, per startup module symbol) deployed into the secure bootloader's TEE memory by S-Boot/bootloader. That loader magic is guarded by Samsung integrity (sborem) and `androidboot.wb.hs`, `androidboot.wb.snapQB` etc.
- TEEGRIS trustlets (e.g. the fingerprint one) are authenticated by Samsung key material (`keystorage.bin` in BL, rollback protection `androidboot.rp=14`, vbmeta/orange). The fingerprint service `vendor/bin/hw/vendor.samsung.hardware.biometrics.fingerprint@2.1-service`, `vendor/lib64/vendor.samsung.hardware.biometrics.fingerprint@2.1.so`, `libbauthtzcommon.so`, `libbauthserver.so` are OEM-signed against the Samsung platform keys *in addition to* stock SELinux; they cannot execute on a Nuxel/Fedora rootfs (Bionic `/system/bin/linker64`, SELinux contexts like `qbt_device`, `bauthserver_service`, Samsung platform keys).
- Firmware artifacts present: stock SM-G975F AP/BL/CP/CSC for G975FXXS9DTK9 (November 2020), which is multi-version behind this unit's bootloader G975FXXSEFUL1. Extracting the stock vendor image confirms the expected trustlet binary set (libtzld64.so, libteecl.so, libbauthtzcommon.so etc.) exists on the vendor partition; trustlets are loaded into TEE from `vendor/tee/<UUID>` where the fingerprint UUID is `00000000-0000-0000-0000-46494e474502` from the Lineage `proprietary-files.txt`.
- TPP/TEEGris does not exist as an independently addressable problem we can install around: secure-world signature verification, rollback counter and production-line anti-rollback are bootloader (S-Boot) enforced, keys are inside Samsung secure storage (`keystorage.bin`, RPMB, `sec_sto`), and the fingerprint security provider is a Samsung TEEGris trustlet reachable only through TZDev/`libtzld64`, which is only loadable by the secure loader.

## Live state check
- The last 3 hours of dmesg show no TZDev error text (debug level is 4, most TZDev logs are `dev_dbg`), no trustlet load, no `tzdaemon`, no `mcDriverDaemon`, no `teegris` userspace binary. `fps_qbt2000_work_func_debug` runs a per-poll hardware read that requires a live TEEGris TA (ldo/ipc/wuhb all 0). A working secure provider would not report all-zero for a fingers-on-glass acquisition, but this line is a status poll, not a match. Treat as *transport up, no secure session proven*.
- There is no `/dev/mcd*`, `/dev/mobicore*`; this is TZDev, not Trustonic — so the Trustonic/`mcDriverDaemon` route in stock `sborem` is a red herring for this unit.

## Live fingerprint trustlet — authentic and present (PROVED_LIVE)
`/dev/sda26` (vendor) contains `/tee/00000000-0000-0000-0000-46494e474502`:
- 2,844,141 bytes, sha256 `6dde50a963812a230d1d0f11abfa98d960b523461eb6bacd7fd55402d6d028ca`
- Header `SEC3` (signed trustlet format) followed by an embedded AArch64 ELF64.
- Imports `libtzld64.so`, `libteesl.so`, `libtzsl.so` — these are **TEE-side** runtime libraries, not Linux userspace libraries.
- Imports `TEES_SPIInit/SPIRead/SPIWrite/SPIWriteRead/SPISetClockSpeed` — the TA drives the QBT2000 SPI link from *inside* the trustlet.
- Imports `TEES_IsREESharedMemory` — RE (Rich Execution) shared-memory inspection.
- Exports `TA_CreateEntryPoint`, `TA_OpenSessionEntryPoint`, `TA_InvokeCommandEntryPoint` — the TEEGris TA ABI.
- Strings: `init_enroll_stub`, `tl_do_enroll_stub`, `final_enroll_stub`, `Pre enroll rand_bytes error`, `ctx->preEnrollChallenge.challenge != hat->challenge`, `Sensor QBT2000`.
- The trustlet is loaded via `/tee/` staging, loaded into the TEE by the TEEGris loader (deployed as `startup.tzar` at boot, plus `tzdaemon` / `libtzld` userspace).

Other `/tee/` members: `PROCA` (`SEC2` AArch32), `mst_TA` (`SEC2` AArch32), `DEAD` etc. The authenticated fingerprint TA is `SEC3` (AArch64) and already integrates with the live TZDev transport.

## The actual reachable trust boundary
To call this trustlet from native Linux we would have to act as the TEEGris **Rich Execution Environment loader**: allocate WSM, load the TA's signed image into the TEE via the Samsung REE-FS / `tzdaemon` protocol, present the correct UUID, and validate the loader signed with Samsung secure-storage keys. That loader is `tzdaemon.tzar` (110,037 bytes; sha256 `51485b6d1c5a34653d01fa90f0af9d3638d5962c6020951009313a831385b924`), plus `libtzld` and the `sborem` binary. They do not exist as Linux ELF binaries. They are *Android Bionic / SELinux* native binaries of an older Samsung vendor image, and they depend on:
- Samsung `keystorage.bin` (verified by S-Boot against `androidboot.wb.hs`),
- `/proc/<pid>/integrity/value` (Samsung security profile — Linux equivalent does not exist),
- `/vendor/tee/...` staging with SELinux `bauthserver_service` / `qbt_device` contexts,
- A Samsung `TEEGris` REE filesystem `tze` mount.

The four versions of some of these libraries embedded in this image (`libtzld64.so`, `libteecl.so` etc. appear multiple times, e.g. `0x22a5000`, `0x2468000`, `0x24fd000`, `0x250c000`, `0x3251b000` in the extracted vendor) may *look* like several loader variants, but they are all Android binaries depending on
`libc.so`/Android's `liblog.so` and the Samsung secure environment. There is no Linux-usable form.

## Practical conclusions
1. The sensor and kernel driver work and the TZDev transport device exists.
2. A genuine fingerprint enrollment/match requires the fingerprint TEEGris trustlet to be available and accepted by this bootloader/firmware combo. This depends on Samsung-signed secure components and loader keys we cannot synthesize or extract from the (older) stock firmware.
3. Software matchers are explicitly out of scope and would violate the mission. No amount of userspace engineering creates a secure provider.
4. Therefore the only legitimately reachable states are: (a) work with the already-live TZDev transport to initialize the fingerprint trustlet using *matching* G975F OEM secure artifacts, or (b) safe PIN-only.

See pwn-finger-final-current-state.md for decisions and next steps.

## Attempted legitimate options, and why each is blocked
1. **Run the stock OEM userspace HAL** (`vendor.samsung.hardware.biometrics.fingerprint@2.1-service`, `libbauthtzcommon`, `libbauthserver`, `sborem`, `tzdaemon`) directly on Nuxel. Blocked: these are Android ELF binaries linked against `liblog`, `libc++`, `libc` (Bionic), and depend on SELinux `bauthserver_service` domain, `SecBoot` `keystorage.bin`, `/proc/self/integrity/value`, and the vendor `/vendor/tee` mount with a Samsung RCT context. Nuxel has none of these and adding the Samsung secure-storage keys is exactly the bypass forbidden by the contract.
2. **Re-implement the TEEGris native REE loader in C** against `/dev/tzdev`. Blocked twice: (a) the `tzdev` ABI is not documented publicly for the WSM/REE-FS trustlet-load/execute handshake; (b) in all observed vendor builds the loader (`libtzld64.so`) is itself a proprietary binary deployed under `/vendor/tee/00000000-0000-0000-0000-000000534b4d` **as a TEE-side trustlet (`SEC3`)**, i.e., the loader runs *inside* TrustZone, and the normal-world side is only the signed `sborem` / `tzdaemon` pair whose signature and `/proc/self/integrity/value` we do not have.
3. **Run an Android compatibility container (Bionic/AIDL HAL)**. Blocked: explicitly excluded by the mission contract ("zero Android userspace dependency") and creating a HAL that simply forwards biometric results from a fresh process is the fake-HAL path.
4. **Forge a good sborem signature**, patch the trustlet, or substitute a trustlet from another device. Blocked: explicit contract violation and would undermine the secure world.

## Therefore
External dependency: **a legitimate, OEM-signed native-Linux or static-Android-compatible TEEGris loader that can be driven on this kernel, or an owner-provided matching/updated secure bootloader+OEM userspace set that this bootloader will still verify.** Until then the correct production state is:
- pin fallback authoritative;
- fingerprint status `BLOCKED_TEEGRIS_LOADER` (truthful);
- no enrollment/match/delete advertised.
