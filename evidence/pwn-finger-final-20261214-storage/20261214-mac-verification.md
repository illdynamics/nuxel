# 2026-12-14 Mac workstation verification — external dependency confirmation

## Purpose
Fresh, independent verification of the trusted-storage blocker on the operator's
Mac workstation (cwd /Users/wicked/x/nuxel-pwn-finger-final, branch
cs/pwn-finger-final @ 6a17d0b2), directly against the live device over the
authorized ZeroTier SSH `root@10.11.12.99`. No storage write, no credential
submission, no reboot, no flash, no service restart.

## Live device state (boot b275012f-42e3-42fc-98f7-716c686fd274, ~10 min uptime)
- Kernel 4.14.253-g73727632c863-dirty; CONFIG_TZDEV=y, CONFIG_TZDEV_DEPLOY_TZAR=y,
  CONFIG_TZ_NWFS unset, upstream CONFIG_TEE unset, CONFIG_SENSORS_QBT2000=y.
- Devices: /dev/tzdev 247:0, /dev/tziwsock 246:0, /dev/qbt2000_fd 237:0,
  /dev/qbt2000_ipc 237:1 (all root 0600).
- ZeroTier + NetworkManager active; default route via wlan0, wlan1 hotspot UP,
  usb0 net up. Bridge/web/http services active. Artwork HTTP 200 with SHA-256
  1ab88d25fd56ef34c586e5dfed7f8ceb14d03d709c92b37202e2c7a88dc53ecd.

## New decisive observations (this session)
1. Vendor partition /dev/sda26 (label "vendor") is NOT mounted; therefore
   `/tee` and `/vendor/tee` are empty on the live rootfs. The prior "SEC3
   trustlet present under /tee" observation required a read-only debugfs mount
   of sda26 during an earlier session; it is not a live mount.
2. The live trusted-storage backing store EXISTS at /mnt/vendor/efs/tee/srt/:
   - 00000000-0000-0000-0000-474154454b45  ("GATEKE" gatekeeper TA) with 4 objects
   - 00000000-0000-0000-0000-564c544b5052  ("VLTKPR" vaultkeeper TA) with 1 object
   Each object is <ta-uuid>/2147483648/<hash>/{data_chunk,obj_info}. These are
   stock-Android lock-credential objects (not fingerprint templates). Dates span
   2019-07 through 2024-02.
3. No TEE client library present on the live rootfs (`ldconfig -p` shows no
   teecl/teec/optee/tz; `find /usr/lib -iname '*tee*'` returns only unrelated
   yt_dlp extractor). No tzdaemon/tzts_daemon binaries installed.
4. Storage-driver TA manifest recovered from ~/x/nuxel/packs/fp-fw/stock-tee/driver
   lists: SST 00000000-0000-0000-0000-00535453540b, MSTmst 4d53546d7374,
   Sboxdv 53626f786476, VLTKDV 564c544b4456. These are SEC2/SEC3-signed TA
   images that must be loaded by tzts_daemon/libiwt before secure storage is
   "ready".

## Conclusion (unchanged, now independently re-verified)
The "Trusted storage is not ready" (TEEC_ERROR_BUSY 0xffff000d) is the expected
consequence of the absent normal-world storage service chain. That chain requires
Bionic/Android-linked proprietary binaries (libteecl.so/liblog/libc(Bionic)/
libiwt + Android property APIs) and the undocumented TEEGris 3.1 storage-daemon
ABI + driver-TA command set + srt metadata layout. Neither is obtainable as an
authorized native aarch64/glibc integration. No legitimate re-implementation is
possible without (a) the vendor ABI/SDK, or (b) Android userspace (forbidden).

Status: BLOCKED_STORAGE_ABI (external dependency). Device left PIN-only,
unlocked, network intact. No biometric attempt. Zero enrollment/match/unlock.
