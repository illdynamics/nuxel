# OPERATION PWN CAM FINAL — Run Ledger (evidence)

Agent run start: 2026-12-15 (Europe/Amsterdam). Branch cs/pwn-cam-final.

## Verified status markers
- SOURCE_VERIFIED / OFFLINE_TESTED / BUILT / LIVE_VERIFIED / OWNER_VERIFIED / FAILED / BLOCKED

## 0. Environment & connectivity (measured)
- Host: macOS, cwd /Users/wicked/x/nuxel-cam-final. git branch cs/pwn-cam-final (3381e716), up to date with origin. main=122f48d1 (v0.9.73-beta).
- ZeroTier: ONLINE, network 0cccb752f72ecf52 (WickedNet), host IP 10.11.12.88.
- Target SSH 10.11.12.99: NOT reachable (host down) — expected: device is in TWRP recovery (no SSH/network).
- ADB: device R58M75KDB2X present, state=recovery (TWRP/Omni, omni_beyond2lte). LIVE_VERIFIED.
- Device identity: model Galaxy_S10, product beyond2lte, serial R58M75KDB2X. Bootloader G975FXXSEFUL1, revision=26, dtbo_idx=9.

## 1. Partition map (TWRP by-name, measured 2026-12-15)
- boot -> sda14 (57,671,680 B)
- dtb -> sda12 (8,388,608 B)
- dtbo -> sda13 (8,388,608 B)
- recovery -> sda15, system -> sda25, vendor -> sda26, userdata -> sda31 (Nuxel rootfs)
- Protected (never touch): efs(sda3) sec_efs(sda7) param(sda4) up_param(sda5) steady(sda9) vbmeta(sda23) etc.

## 2. Current flash state (measured readback + SHA-256)
- sda12 dtb  = abc9d45d3745866346fd94c7c04028cc2c62ade4dd274b400dbbfec0c2ef4780  (== perf18b dtb-sda12.img, KNOWN-GOOD base DTB)
- sda13 dtbo = de3bc02526c66647992a744608fdf61548823866e822a7400619d74126095c23 (== perf18b dtbo-sda13.img, KNOWN-GOOD 10-entry DTBO, entry[9]=eur_open_26)
- sda14 boot = c14943d7b450d9a502b1846fc0f53c13170c940ccf6489426d8fbf4e8ee392b3 (== perf18d boot-kernel6-c14943d7.img, kernel Image 45,848,584 B = running kernel)

VERDICT: current flash set is the KNOWN-GOOD, BOOTING set (perf18b/perf18d). Device is healthy.

## 3. Running kernel (from nuxel-boot-diag.log, Dec 15 18:41, LIVE)
- Linux 4.14.253-g73727632c863-dirty #6 SMP PREEMPT Sat Dec 5 17:06:22 CET 2026, GCC 15.3.1.
- Rootfs /dev/sda31 mounted ext4 rw (ROOTFS_MOUNTED). Clean orderly Samsung TZ shutdown (pmsg ts_daemon "finished").
- CONCERN: dt-model/dt-compat EMPTY, chosen initrd-start/end "unreadable" in diag log (DT detection path anomaly to investigate).
- OS-release spoofed to "Windows 10 / WIN-CLIENT" (confirmed; real userspace is Fedora/Nuxel).

## 4. Camera driver status (source inventory)
- Repo drivers/s10-camera-v4l2/ present (exynos9820-csis.c, s5k-cis.c, ak7374.c, s10-isppre-hold.c, s10-compat.h, Kconfig, Makefile, s5k-fw*.h). SOURCE_VERIFIED.
- On-device kernel tree /root/usbc-kernel-candidate/ = running #6 kernel, but does NOT contain s10-camera-v4l2 (NOT integrated). FAILED (not yet integrated).
- kernel/s10plus/dts/nuxel-camera-v4l2.dtso present (4 CSIS + sensor links). SOURCE_VERIFIED.
- kernel/s10plus/configs/nuxel-camera-v4l2.fragment present.

## 5. Stale/dangerous on-device artifacts (NOT to be flashed)
- /nuxel/tmp/camwork/nuxel-boot-camera-v2.img = kernel #2 (Nov 20), 48,007,168 B. OLD, would regress Dec 2-5 PERF18 work.
- /nuxel/tmp/camwork/dtbo-new-8mb.img = no-op entry[9] DTBO (caused Session-7 hang). DANGEROUS.
- /nuxel/tmp/camwork/dtb-sda12.img = merged base+camera DTB (caused hang). DANGEROUS for sda12.
- Known-good backups present: boot-before.img, dtbo-before.img (md5 8695055a == known-good).

## 6. Decision (no unsafe flash available)
- No current, safe, camera-enabled kernel image exists. Old camwork camera-v2 kernel is #2 (regression).
- Action: reboot device to Nuxel, re-establish SSH, then integrate+rebuild camera drivers against CURRENT #6 kernel tree on-device.

## 7. LIVE baseline (SSH root@10.11.12.99, 2026-12-15)
- Kernel 4.14.253-g73727632c863-dirty #6 aarch64. Board: "Samsung BEYOND2LTE EUR OPEN 26 board based on EXYNOS9820" (LIVE_VERIFIED).
- Rootfs /dev/sda31 ext4 rw. 111G total, 9.4G free (92% used — DISK WATCH REQUIRED).
- RAM 7.2G. uptime fresh (rebooted to Nuxel).

### Camera hardware (vendor FIMC-IS2, LIVE_VERIFIED probe)
- ISP HW probe: 3AA0/3AA1/VPP/ISP0/ISP1/MCS0/MCS1/VRA all "probe done".
- SecCAM SMC: SECCAM_SETENV/SECCAM_INIT/SECCAM_INIT_NSBUF complete; 4x sysmmu fault handlers (17210000/17450000/17470000/17750000).
- 4x MIPI CSIS PHY probed: csis0(m4s4), csis1/csis2/csis3 (0x19160b00, 0x19162300, 0x19162b00, 0x19163300, 0x19163600).
- Sensors (chip ID read OK): cis_3m3_probe id=2 (S5K3M3 tele), cis_3p9_probe id=4 (S5K3P9 UW), cis_4ha_probe id=3 (4HA front depth/aux — confirms vendor name "4HA", NOT s5k4h7).
- Actuators: 3x AK737x (OIS/AF) probed id 0,1,2.
- Camera EEPROMs: i2c 1-0051[2], 3-0050[0], 8-0051[1] probed.
- MCU (dual sync) probed id 0,2. ION camera heaps: secure_camera_heap, camera_contig_heap, camera_heap.
- NOTE: rear_tof_sensor_id & front_tof_sensor_id read=-22 (DT missing ToF IDs). Rear-main S5K2L4 and front S5K3J1 chip-ID lines not yet matched in dmesg grep (investigate).
- /dev/video*: many nodes (fimc_is @170e0000, fimc_is_sensor @17030000/17040000/17050000(x2)/17060000/17090000, mfc, smfc, scaler, gdc). /dev/media* ABSENT (no MEDIA_CONTROLLER).

### Userspace camera stack (LIVE)
- libcamera: NOT installed. v4l2-ctl/media-ctl: NOT installed.
- ffmpeg + gst-launch-1.0: present. pipewire/wireplumber/wpctl/pw-cli: present.
- xdg-desktop-portal (custom Apr 9 build, w/ rewrite-launchers) + wlr + gtk + flatpak-portal.
- .config (running kernel usbc-kernel-candidate): CONFIG_VIDEO_EXYNOS_FIMC_IS2=y (vendor), CONFIG_VIDEO_V4L2=y, CONFIG_MEDIA_CONTROLLER=n (NOT set), DMA_SG=y (not DMA_CONTIG), MEDIA_EXYNOS=y.
- Native s10-camera-v4l2 drivers NOT integrated into running kernel tree.

## 8. Chosen forward path (safe, incremental)
1. (done) Reboot to Nuxel, re-establish SSH.
2. Vendor FIMC first-light: attempt safe bounded native capture via existing FIMC /dev/video nodes (NO STREAMON watchdog replay — start with S_FMT/QBUF/DQBUF only, low res, bounded).
3. Parallel: integrate native s10-camera-v4l2 into kernel, enable MEDIA_CONTROLLER, build camera kernel, build DTBO, flash safely.
4. libcamera/ISP/PipeWire, permissions, GTK + PWA + independent app.

## 9. LIVE sensor/DT inventory (authoritative, 2026-12-15)
From /proc/device-tree (flat Samsung DT) + dmesg:
- S5K2L4  rear-main     fimc-is_sensor_2l4@20  (i2c 0x20)
- S5K3M3  tele          fimc-is_sensor_3m3@5A  (i2c 0x5A)  -> cis_3m3_probe id=2
- S5K3P9  ultrawide     fimc-is_sensor_3p9@2D  (i2c 0x2D)  -> cis_3p9_probe id=4
- S5K3J1  front-main    fimc-is_sensor_3j1@10  (i2c 0x10)
- 4HA     front depth   fimc-is_sensor_4ha@10  (i2c 0x10)  -> cis_4ha_probe id=3
  => RESOLVED: depth sensor is "4HA", NOT s5k4h7. (LIVE_VERIFIED)
- MIPI DPHY: dphy_m4s4_csis0@17020500, dphy_m0s4s4s4_csis1/2/3/3_1@17020500.
- FIMC-IS core fimc_is@17190000 + fimc_is_sensor@{17030000,17040000,17050000x2,17060000,17090000}.
- CAMIF WDMA (CSIS DMA): 170A0000..17130000 + tops 170E0000/17140000.
- Note: Samsung DT is FLAT (no /soc container), explaining empty dt-model in old diag script.

## 10. Kernel driver integration (IN PROGRESS)
- Copied drivers/s10-camera-v4l2/* into on-device tree /root/usbc-kernel-candidate/drivers/media/platform/s10-camera-v4l2/ (11 files).
- Wired Kconfig (source line inside V4L_PLATFORM_DRIVERS) + Makefile (obj-$(CONFIG_VIDEO_S10_CAMERA)).
- Config: enabled MEDIA_CONTROLLER=y, VIDEO_V4L2_SUBDEV_API=y (bool), V4L2_FWNODE=m, VIDEOBUF2_DMA_CONTIG=m, VIDEO_S10_CAMERA=m (preserving all other config).
- BACKUPS created: .config.pre-s10cam-config, Kconfig.pre-s10cam, Makefile.pre-s10cam.
- Build launched: make ARCH=arm64 CROSS_COMPILE= -j8 Image modules (native GCC 15.3.1). CROSS_COMPILE empty required to override Samsung hardcoded toolchain default (Makefile:316).
- Build log /tmp/s10cam-kbuild.log. 0 errors so far.

## 11. Native driver binding gap (CRITICAL, evidence-backed)
- Native drivers match compatibles: exynos9820-csis -> "samsung,exynos9820-csis"; sensors -> "samsung,s5k{2l4,3m3,3p9,3j1}"; ak7374 -> "asahi-kasei,ak7374".
- Live DT uses VENDOR names (fimc_is@17190000, camif-wdma@*, fimc-is_sensor_2l4@20 ...). NO "samsung,exynos9820-csis" / "samsung,s5k*" compatibles present => native drivers CANNOT bind without a DTBO overlay.
- Vendor sensor I2C routing (from beyond2lte_eur_open_26.dtbo.reverse.dts, authoritative):
   2L4 rear  sensor_i2c_ch=0x0, reset=gpg2
   3M3 tele  sensor_i2c_ch=0x2, reset=gpg3, subcam_sel=gpg4
   3P9 UW    sensor_i2c_ch=0x4
   3J1 front sensor_i2c_ch=0x4, reset=gpg2, subcam_sel=gpg4
   4HA depth sensor_i2c_ch=0x2, reset=gpg2
   FIMC sensor buses are hsi2c_45/hsi2c_46 (fragment@10/@5), NOT hsi2c_0/1/2/19.
- DEFECT in repo kernel/s10plus/dts/nuxel-camera-v4l2.dtso: sensor nodes reference &hsi2c_0/&hsi2c_1/&hsi2c_2/&hsi2c_19 and wrong I2C addrs:
   2L4 overlay=0x10 vs vendor=0x20; 3M3 overlay=0x2D vs vendor=0x5A; 3P9=0x2D OK; 3J1=0x10 OK.
   => native overlay I2C bus+address topology does NOT match physical/vendor reality. Must be reconciled before any native flash.

## 12. Kernel build RESULT = BUILT (native GCC 15.3.1, 2026-12-15)
- Image 45,850,632 B, SHA256 1e6ee31ea886c1c519ecdc0a79c82b9b63ff93eed1bbee60e0f02a3dd574590b
  Linux 4.14.253-g73727632c863-dirty #7 SMP PREEMPT Dec 15 20:15 CET 2026 (same git base, +MEDIA_CONTROLLER/V4L2_SUBDEV_API built-in)
- Modules built (vermagic 4.14.253-g73727632c863-dirty SMP preempt mod_unload modversions aarch64 = matches Image):
  exynos9820-csis.ko 425,424 B  sha256 ae75baa76940...
  s5k-cis.ko         320,976 B  sha256 fc5711018a26...
  ak7374.ko          249,800 B  sha256 6cccce433a84...
  s10-isppre-hold.ko 173,568 B  sha256 5525e97b69a1...
  mux-core.ko        194,920 B  sha256 89d284efa710...
- s5k-cis.ko depends: mux-core, v4l2-fwnode (correct).
- Config delta (intentional allowlist, only 5 camera additions + MULTIPLEXER via select):
  MEDIA_CONTROLLER=y, VIDEO_V4L2_SUBDEV_API=y, V4L2_FWNODE=m, VIDEOBUF2_DMA_CONTIG=m, VIDEO_S10_CAMERA=m, MULTIPLEXER=m.
  Vendor FIMC-IS2 stays =y (rollback preserved).
- Root-cause fixes applied during build:
  (a) Samsung Makefile CROSS_COMPILE hardcoded -> pass CROSS_COMPILE= empty.
  (b) dangling symlink /drivers/misc/tzdev/startup.tzar (-> deleted /root/kbuild/...) -> repointed to current tree. (NOT a camera change)
  (c) drivers/s10-camera-v4l2/Kconfig MISSING "select MULTIPLEXER" -> added (s5k-cis.c uses mux_control_* which 4.14 mux-core provides). This is a real repo fix to commit.

## 13. Remaining blockers (native path) — precise, evidence-backed
1. New #7 Image (with MEDIA_CONTROLLER) + modules built, but NOT flashed. Flash requires: reload into TWRP, pack boot image, dd sda14 only (keep known-good sda12/sda13), verify readback, reboot. Safe but needs owner-authorized boot-critical flash.
2. DT overlay REQUIRED for native drivers to bind (current DT has vendor compatibles only). Repo dts/nuxel-camera-v4l2.dtso has WRONG I2C bus labels (&hsi2c_0/1/2/19 vs vendor hsi2c_45/46) and wrong sensor addrs (2L4 0x10 vs 0x20; 3M3 0x2D vs 0x5A). MUST fix + prove S-Boot accepts before flash.
3. libcamera/ISP, PipeWire, permissions, GTK+PWA+independent app, physical acceptance: NOT STARTED (downstream of #1/#2).

## 14. Vendor FIMC live probe (safe, no STREAMON) 2026-12-15
- /dev/video131 exynos-fimc-is-i0c (ISP0 capture): VERDICT FORMAT_UNCOMMITTED.
  S_FMT(1440x1080 YUYV) accepted but G_FMT zero => vendor ISP needs the
  Samsung "leader" userspace/firmware to commit format. Confirms vendor FIMC
  ISP is a rollback path needing the vendor state machine, NOT a zero-dep
  native path. (LIVE_VERIFIED, no streaming => no watchdog risk)
- /dev/video101 exynos-fimc-is-ss0 (sensor0=rear 2L4, VIDEO_OUTPUT_MPLANE):
  VERDICT SENSOR_BOUND. S_INPUT packed rear position accepted => vendor sensor
  init/EEPROM read OK. (LIVE_VERIFIED)
- Conclusion: native strategy-B driver remains the correct primary path; the
  Kconfig fix + kernel/module build (section 12) is the enabling step. Still
  blocked on DT overlay correctness (section 13.2) + safe boot flash.

## 15. ARCHITECTURAL FINDING — sensor I2C is behind FIMC-IS internal mux
- Vendor sensor nodes use compatible "samsung,sensor-module-{2l4,3m3,3p9,3j1,4ha}",
  NO standard i2c reg, addressed via sensor_i2c_ch (0..4) + mclk_ch. Sensors are
  wired to the FIMC-IS block's DEDICATED internal I2C (muxed), NOT an Exynos
  hsi2c_{0..46} standard bus. (hsi2c_45/46 in the DT are the max77705 charger/USBC
  buses, unrelated.)
- Implication: native s5k-cis.c (mainline-style, expects sensor on standard
  hsi2c bus with reg) cannot bind just via a DT overlay. The overlay's
  &hsi2c_0/1/2/19 references don't exist for cameras on this SoC variant.
- This is the true root blocker for strategy-B "native, zero FIMC": the sensor
  I2C front-end is inside FIMC-IS. Native CSIS+DMA could still be used for the
  data path, but sensor control I2C must go through a FIMC-independent hsi2c
  controller IF the board exposes one (unproven), or via a FIMC-IS sensor-I2C
  abstraction port.
- Next concrete step for this blocker: verify whether the sensors are ALSO
  reachable on a standard Exynos hsi2c bus (check beyond2lte board dts for a
  second i2c alias to the sensor bus), else port s5k-cis.c to the 4.14 FIMC
  sensor-i2c interface. High-effort, needs careful reasoning before any flash.


## 16. Source audit correction (continuation)
## 2026-12-15 continuation — authoritative correction and next gates

**Status: BUILT, not booted; zero physical frames.** Agent log and run ledger record a healthy #6 kernel `4.14.253-g73727632c863-dirty`, readback-matched BOOT/DTB/DTBO, and a successful #7 Image build (45,850,632 bytes; SHA256 `1e6ee31ea886c1c519ecdc0a79c82b9b63ff93eed1bbee60e0f02a3dd574590b`) with native modules CSIS, S5K, AK7374, ISP-pre hold and mux-core. Effective additions: MEDIA_CONTROLLER=y, VIDEO_V4L2_SUBDEV_API=y, V4L2_FWNODE=m, VIDEOBUF2_DMA_CONTIG=m, VIDEO_S10_CAMERA=m, MULTIPLEXER=m. Kconfig select MULTIPLEXER fixed by 9e2a8a7a. #7 is NOT flashed and is NOT first light; source tree dirty provenance and package/signature/readback gates are still required. 9.4 GiB free at last check. Probe /dev/video101 returned SENSOR_BOUND (frames=0); /dev/video131 returned FORMAT_UNCOMMITTED (frames=0), so no STREAMON. Vendor probe logs show 3M3/3P9/4HA probe messages, not proof of all chip IDs or frames.

**Major root-cause correction:** the previous ledger confused Samsung root-level sensor-module platform nodes (logical channel and historical unit-address names, no reg) with the actual CIS I2C device nodes. The exact rev-26 board source at Linux4/android_kernel_samsung_exynos9820 pinned commit f7194c1d15eded1c2a1a4dc63825b26103435cc0, arch/arm64/boot/dts/samsung/exynos9820-beyond2lte_eur_open_26.dts, lines 3487–3730 and fixups 8192–8204, explicitly contains the following standard I2C children:

| Sensor | Role | Vendor fragment / target | Actual I2C child and 7-bit reg | Logical sensor_i2c_ch |
|---|---|---|---|---|
| 2L4 | rear main | 18 / hsi2c_0 | fimc-is-2l4@10 / 0x10 | 0 |
| 3P9 | ultrawide | 20 / hsi2c_1 | fimc-is-3p9@2D / 0x2d | 4 |
| 3J1 | front main | 21 / hsi2c_2 | fimc-is-3j1@10 / 0x10 | 4 |
| 3M3 | tele | 23 / hsi2c_19 | fimc-is-3m3@2D / 0x2d | 2 |
| 4HA | front auxiliary | 23 / hsi2c_19 | fimc-is-4ha@10 / 0x10 | 2 |

Source: https://github.com/Linux4/android_kernel_samsung_exynos9820/blob/f7194c1d15eded1c2a1a4dc63825b26103435cc0/arch/arm64/boot/dts/samsung/exynos9820-beyond2lte_eur_open_26.dts#L3487-L3730 ; target fixups same file #L8192-L8204. Each of five vendor drivers under drivers/media/platform/exynos/fimc-is2/sensor/module_framework/cis/fimc-is-cis-{2l4,3m3,3p9,3j1,4ha}.c registers a struct i2c_driver; CIS stores struct i2c_client. Example 2L4 lines 3720,3797,3984,3995,4010. This source proves the software model is standard Linux I2C; verify actual sysfs parent and bound driver on this handset. Do not equate root-level @20/@5A with 7-bit reg, or substitute charger buses hsi2c_45/46. No evidence currently justifies a new proprietary FIMC I2C transport.

**Actual defects and new offline fixes:** staged native DTS originally created differently named sensor@ nodes at addresses already occupied by vendor CIS nodes. Retarget those four nodes by exact vendor child name, so board-overlay composition updates existing nodes rather than creating duplicate I2C clients. Requires applying to the exact board overlay/merged tree, not standalone base-only overlay. No native 4HA driver yet; do not advertise IR, do not claim physical depth functionality. A new read-only camera-i2c-handoff.py checks the vendor baseline/candidate path, reg, compatible and exclusivity, explicit required supply phandles, reset and mux resource presence, and parent pinctrl contract. This is a supplemental gate, not hardware proof or a replacement for existing binary DT and signed flash checks. Existing candidate is expected to FAIL because supply phandles, mux-controls and adapter pin states are still missing. Resolve those from vendor sensor-module power sequences and exact-board regulator/clock topology, not guesses or dummy supplies. Native driver currently asks pinctrl on adapter parent for default/camera-on; vendor bus has default/on_i2c/off_i2c and child MCLK pin states are a separate contract. Audit native driver ownership/clock/reset polarity (vendor gpio_reset is a legacy integer GPIO property, not standard descriptor polarity). Vendor sensor modules, CIS and actuator clients must not own native resources concurrently. Stock FIMC-only baseline remains rollback.

**Boot plan:** qualify the new camera-enabled kernel with stock DT and native modules inactive first. Reconcile all source/config differences including current main sensor changes and preserve GPU/USB/NFC/SSP/audio; rebuild after changes. Then design and qualify minimal active board-overlay changes, preserving DT_TABLE metadata and all other entries. Prefer BOOT-only first and separately qualified DT activation; no old no-op DTBO, raw replacement base DTB, or blind combined flash. 1–2 planned TWRP sessions, more if hardware debugging demands, not a promise. No flash until current rollback backup, exact readback, signed manifests and owner gate are satisfied.

**End-to-end gate remains open:** libcamera/soft ISP, PipeWire policy, portal, GTK/PWA app, independent Snapshot via Software, physical photo plus synchronized intelligible mic audio video, and reboot/endurance/regression remain unverified. Treat any percentage as engineering estimate only; no physical camera capture has passed.

Historical sections 11, 13.2 and 15 retain the agent's original hypothesis for traceability; the exact board source and vendor CIS registrations above supersede the alleged FIMC-exclusive sensor I2C transport and mistaken 7-bit address changes. Readback of the live sysfs clients is still pending.

## 17. TWRP session 2026-12-15 (BOOT-only camera kernel + authoritative evidence)

- LIVE_VERIFIED: sda14 BOOT flashed with camera kernel Image #7 (SHA256 1e6ee31e..., embedded in boot image 1c7899a1...), readback matched. sda12 dtb (abc9d45d...) and sda13 dtbo (de3bc025...) UNCHANGED known-good.
- LIVE_VERIFIED: reboot -> Linux 4.14.253-g73727632c863-dirty #7, bootloader G975FXXSEFUL1 rev 26, ZeroTier SSH restored. All existing Nuxel preserved (phoc, pipewire, pipewire-pulse, wireplumber, flatpak-portal, GPU card0/renderD128, DRM, SSP, USB-C typec, no failed units, no panic/oops/IOMMU fault at 7+ min).
- LIVE_VERIFIED: modules rebuilt natively (s5k-cis.c fixed, sha 79bfd60d...), installed to /lib/modules/$KVER, depmod clean. All 5 load with correct deps. Native drivers do NOT bind (live DT still vendor sensor-module/FIMC compatibles) -> overlay activation remains the gate.
- LIVE_VERIFIED (read-only): GPIO phandle->controller map 0x96=gpg2, 0x2f4=gpg0, 0x1a3=gpc1, 0x8b=gpg3, 0x17b=gpg4. 3P9 reset=gpg0/3 (was wrongly gpg4/3). OIS reset gpg0/6 (2L4,3M3). subcam mux gpg4/3 (3M3,3J1). 4HA reset gpg2/3.
- SOURCE_VERIFIED: DTBO symbol/regulator map. 2L4 six supplies correct (s2mpb03 __ldo{1..6}). 3P9 vtio=s2mpb02-ldo6=VDDIO_1.8V_VT (was missing, now added). 2L4 retention VDDD_RET_1.0V_CAM=1,025,000 uV per vendor SET_PIN_VOLTAGE. Shared rail: 3P9 vtio == 3J1 iovdd == VDDIO_1.8V_VT (needs shared refcount/exclusivity).
- OFFLINE_TESTED: 51 camera offline gates pass, 3 handoff tests pass, overlay compiles (dtc exit 0, no errors).
- Commits 5f85060f, a8bfa8cb, b333623a pushed to cs/pwn-cam-final.
- BLOCKED/remaining (NOT first light): DT overlay merge against entry[9] + S-Boot acceptance (historical hard-hang), program 2L4 retention voltage in driver, shared rail ownership, OIS/AF rails + AK7374, then libcamera/ISP/PipeWire/portal/apps/physical A/V/endurance/reboots. CAMERA_FULLY_FUNCTIONAL remains NOT reached this session.

## 18. 2026-12-16 01:40 CET — live revalidation (measured)

- LIVE_VERIFIED: running kernel is `4.14.253-gf7194c1d15ed-dirty #5` (GCC 15.2, Dec 15 22:34), NOT #7/#9. `/proc/config.gz` has `CONFIG_MEDIA_CONTROLLER` not set; `lsmod` empty. Native camera drivers cannot load on this kernel.
- LIVE_VERIFIED: `/root/usbc-kernel-candidate` has a newer full build: Image 45,850,632 B SHA256 `14092ead…` banner `#9 SMP PREEMPT Dec 15 23:54:58 CET 2026`; config MEDIA_CONTROLLER=y VIDEO_V4L2_SUBDEV_API=y V4L2_FWNODE=m VIDEOBUF2_DMA_CONTIG=m VIDEO_S10_CAMERA=m MULTIPLEXER=m MUX_GPIO=m; Module.symvers 588,691 B; modules s5k-cis/exynos9820-csis/ak7374/s10-isppre-hold (vermagic g73727632c863-dirty) + mux-core/mux-gpio. Not flashed.
- LIVE_VERIFIED readback: sda12 `abc9d45d…` (1-entry DTH, 239,644 B FDT), sda13 `de3bc025…` (10-entry DTBO, entry[9] vendor rev26 181,684 B), sda14 `429386ff…` (booted #5, kernel 45,848,584 B). Matches known-good set; disk 9.0 GiB free (92% used).
- LIVE_VERIFIED: i2c `0-0010` 2L4, `1-002d` 3P9, `2-0010` 3J1, `6-002d` 3M3, `6-0010` 4HA bound to vendor CIS drivers; eeproms 3-0050/1-0051/8-0051. Live DT `/sys/firmware/fdt` 372,657 B = fdtoverlay(boot-appended DTB 376,101 B, entry9) + bootloader fstab/memory nodes.
- SOURCE_VERIFIED: 3P9 link-freq root cause: vendor mipi_speed=2054 Mbps/lane → link 1027000000 Hz = native s5k3p9_modes[0].link_freq; DT 676/596 MHz was stale beyond1lte data. Fixed dtso 3P9 endpoint link-frequencies to 1027000000.
- OFFLINE_TESTED: dtso compiles (dtc exit 0); camera overlay applies over merged boot-appended DTB (fdtoverlay exit 0, 4 CSIS, then vendor entry9 re-applies exit 0) but NOT over sda12 base FDT alone (FDT_ERR_NOTFOUND for regulator fixup labels that only exist after entry9). Vendor entry9 itself uses target-path="/" in 9 fragments (Session-7 diagnosis wrong).
- OPEN: overlay clocks point at non-existent `isppre_clock`/`exynos_dm`; s5k-cis.c pinctrl contract ("default"/"camera-on" on adapter) vs vendor adapter states (default/on_i2c/off_i2c) + child sensor-mclk states; CSIS reg/irq/phy cross-check vs live vendor nodes; 4HA native driver absent. No flash, no probe, no frame.
- BUILT (module): patched s5k-cis.c + ak7374.c pinctrl selection (sensor node first, adapter fallback, pin0/pin1 aliases) compiled on device with `make M=... modules` against #9 tree; s5k-cis.ko 326,128 B, ak7374.ko 250,480 B, vermagic g73727632c863-dirty. Commit f6dc4feb.
