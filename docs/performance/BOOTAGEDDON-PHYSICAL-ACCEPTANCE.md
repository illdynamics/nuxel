# BOOTAGEDDON R3 physical acceptance · 31 December 2026

**Blocked before baseline.** PR #147 stays draft. No deployment, reboot,
flash, release, version change, M18B, SMOOTHAGEDDON or M24B occurred.
[Evidence](../../evidence/bootageddon/physical/886b6632-diagnostic/README.md)
and [resumption procedure](BOOTAGEDDON-PHYSICAL-FINISHER.md).

## Recovery and live identity

The known SSH endpoint reached SM-G975F, BEYOND2LTE EUR OPEN 26,
Exynos9820, boot `886b6632-40cd-4a06-84fb-1e3fad83e558`. The route was
through feth2088. The 120-second owner window ended without USB enumeration.
The handset UDC reported `not attached`. Recovery boot, TWRP data access
and Heimdall transport remain unverified. No partition writes were made.

The private host directory is
`~/x/nuxel-recovery/beyond2lte/bootageddon-r3/886b6632/`.
The full readback BOOT.img matches the independently preserved camera-qualified
R9D image. Both BOOT files below are 57,671,680 bytes. The first is the
rollback image. A physical restore has not been tested this round.

| Object | SHA-256 |
| --- | --- |
| Live sda14 / BOOT.img | `a9697b31c8feb7110eec4882ea50fdf434dc851379db13d6f116ede7d229d4ad` |
| Live kernel Image | `b82f4a96077c4656c18c24aa6090e5f9a54147add786cfc3bb4e9ce56f1a190a` |
| Candidate Image | `459317e30578954e2a149d0092047c220d2a6cb93513212ccbe0a0b649b5069c` |
| Candidate BOOT, unflashed | `d3cc82f78779d103921fcd16e0e515455a5ac4269558c51d5e7b795ab61c3ad0` |
| Unchanged compressed initramfs | `69a232d15392b4a40d5283d1c04dea664a8e031407acb0fa10e4ecd1ed167aae` |

See partitions.txt for recovery sda15 and DTB/DTBO sda12/sda13. The full DT
partition hashes match the R9D copies. Verification used overlay index 9 for
revision 26 and the live merged FDT. Header, addresses, device name, command
line, ramdisk and padding compare byte for byte. No appended DTB. The v1
packer produced the board name beyond2lte. The offline pack step restored
the original nuxel-s10plus name and verified every byte outside the raw Image.

## Build and compatibility

* Merge 022448bc integrated main 988f4c1b9893f2a02e8eb67cdb674ae904dc41f9.
  EFS dependency change 36bf5511 and profiler/DECON instrumentation 487abf8e
  do not change the kernel. R1/R2 evidence remains historical.
* Fresh Linux4 source f7194c1d15eded1c2a1a4dc63825b26103435cc0 in the
  ba-r2 ARM64 guest under ~/ba3. Applied 32 patches, four already present,
  excluded documentation stub 0001 and superseded optional 0027. Required
  SSP 0035 now applies both hunks. NFC 0037 compiled after camera 0036.
* Staged the native camera source with camera-stage-kernel.py and used the
  unmodified live /proc/config.gz contents. GCC 15.2, build-kernel.sh KCFLAGS,
  kernel-relax-werror.sh, olddefconfig, Image.gz dtbs modules with six jobs.
  The first link appended a plus to the release. Incremental relink with
  LOCALVERSION explicitly empty restored `4.14.253-g73727632c863-dirty`.
  Ten board overlays built. Config, NFC, USB network and user namespace
  checks passed. All nine installed and nine compiled modules match vermagic
  and imported symbol CRCs. Keep the hardware-proven installed set.
* **Camera deployment gate remains closed.** Live version is
  `#2 SMP PREEMPT Tue Dec 29 11:34:37 CET 2026`. Candidate version is
  `#2 SMP PREEMPT Thu Dec 31 16:08:49 CET 2026`. The installed camera
  runtime and approval pin the former exactly. The installed script also
  contains additional recovery logic absent from main. Both files are in
  camera-rollback.tar. Requalify the exact candidate pairing before use.
  Do not substitute main's script, weaken checks or copy the old timestamp.
* 91 focused pytest cases passed across BOOTAGEDDON, NFC service/HCE,
  handoff and live rollback. Five driver harness cases and the native DECON
  mock passed. Systemd 258.11 verified 23 staged units with no diagnostics.
  The separate fingerprint and lock security pytest group passed 65 cases.

## One diagnostic boot

The current boot predates observation and is excluded. Device monotonic
seconds show local-fs-pre.target at 7.156511 and local-fs.target at
52.062991, a **44.906480 s interval**. Masked udev, a never-active
dev-sda3.device with a 45 s job timeout and the enabled fingerprint mount
ordered before local-fs.target identify a likely wait. The modem's oneshot
started at 53.491572 and the mount became active at 53.718893. The
fingerprint runtime had no exec start. The early timeout message was no
longer retained. Verify causality on fresh boots. The source change shares
the existing checked read-only modem mount and removes the redundant
device dependency. No savings have been measured.

Systemd reported 4.549 s kernel including early userspace, 77.350 s
userspace and 81.899 s total. The Wayland wrapper exec started at
53.918360 s. Interface restoration took 21.357 s, with persisted NFC off.
An enabled on-device WebKit build ran for 13.683 s. These overlap other
work and cannot be summed or attributed to lockscreen latency.

Native DECON reported 7,768 completed buffers, no fence timeouts or failed
commits at sample time. Phoc and the PWA host were running. Early painters
stop before fb0 acquisition and the GTK window is shown before the WebKit
load request. These are investigation points. No retained frame trace proves
the origin or duration of either color transition. First content submission
and retire timestamps were added to backend stats and mock-tested only.
A content buffer can itself be black or white.

Battery was 71% at preflight, health Good, 24.8°C, highest zone 34°C.
The later diagnostic sampled 70%, 25.4°C and highest zone 53°C. Root ext4
was mounted rw with 9.7 GiB available and both reported ext4 error counts
zero. No failed units were listed. Observed restarts were callaudio bridge
twice and consent agent once. NetworkManager was connected and ZeroTier
online. Radio and incoming-call units were active but ModemManager listed
no modems. Registration and actual calls remain unverified. Read-only
camera verification matched loaded module identities, overlay, config and
all five firmware hashes. No capture, privacy or orientation test was run.

## Physical matrix and certification

Zero valid baseline cold (0/5), baseline warm (0/3), candidate cold (0/5)
or candidate warm (0/3) boots. No matrix IDs exist. Dashes mean unmeasured.

| Metric | Baseline median / worst | Candidate median / worst |
| --- | --- | --- |
| Physical power to touch-responsive lockscreen | — | — |
| Kernel / initramfs / userspace | — | — |
| Visible splash / compositor ready | — | — |
| First presented lock frame / input ready | — | — |
| Black / white durations | — | — |
| Home after unlock / essential service readiness | — | — |
| NFC reset and init per device-up / failed units | — | — |

Cold maximum 20 s, median 17 s, preferred 15 s, stretch 12 s, comparative
gate and secure splash handover are **unevaluated**. No absolute or
percentage savings, ranked reductions or firmware limitation can be
established. Physical NFC operation, tag discovery, controller absence,
suspend, calls, audio, mobile data, Wi-Fi, camera, GPU, GNSS, fingerprint,
security, idle and final health remain unqualified. The 16-boot matrix
is 0% complete. There is no qualified R3 kernel for handover.
