# BOOTAGEDDON R4 physical acceptance · 31 December 2026

## R9 stable configuration

The owner froze the working kernel and restored graphics. Earlier deployment and flash steps below are historical. Install the EFS gate and ZeroTier helper through the image builder. Keep main's native graphics binaries. Do not deploy R7 archives or flash BOOT. For rollback use the matching pre-change backup and check every restored file against its manifest before restarting the session.

Systemd fell from 81.707 s to a best observed 19.366 s (62.341 s saved, 76.3%, 4.22×). That boot failed graphical handover. Neither touch nor physical power-button timing follows from it. R7 recorded 86 focused passes and both previous CI gates passed.

R9 readback on rev26 confirmed kernel 4.14.253-g73727632c863-dirty, all nine restored hashes, read-only EFS before CP and fingerprint, LTE home and IMS registration, active audio, camera provider and Wayland, and zero failed units. USB recovery was reported by the owner. Original BOOT and R7 rollback checksums verified off-device. Installed graphics hashes differ from main. Preserve the running stack pending M18B reconciliation.

Owner deferrals cover NFC deployment (NFCAGEDDON), initramfs and seamless handover (graphical polish), three consecutive sub-20 s boots, cold boot and touch (M18B). Candidate source and tests remain at 09bdf9f9.


See [R7 interrupted qualification and rollback](#r7-interrupted-qualification-and-rollback) for current status.

**Baseline in progress.** Three normal R3 warm profiles are reusable.
Five cold baselines remain. The handset still runs the original kernel and
userspace. No R4 reboot, deployment or flash. PR #147 stays draft.

[Timing evidence](../../evidence/bootageddon/physical/r4-preflight/observations.json)
· [Deployment inventory](../../evidence/bootageddon/physical/r4-preflight/stage.json)
· [Resumption procedure](BOOTAGEDDON-PHYSICAL-FINISHER.md)

**R4 offline handover:** ordered R5 sequence, EFS userspace payload, graphical
handover analysis and camera requalification are in
[BOOTAGEDDON-R5-HANDOVER](BOOTAGEDDON-R5-HANDOVER.md). R4 changed no handset.

## Timing comparison

Seconds from the device kernel clock. The kernel phase includes initramfs.
Lock means the first positive display and boot-lock sample in the observation
log. Sampling began after SSH became available. No physical touch endpoint
can be inferred from these captures. All three profiles reported NORMAL,
registered touch, persisted NFC off and zero failed units at final sampling.

| Warm baseline | Kernel | Initramfs marker | Root mounted | sda3 wait | Wayland | Lock sample | Userspace | Total |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [610b7ff9](../../evidence/bootageddon/physical/r3-baseline-warm-1/manifest.json) | 4.547 | 2.269 | 2.369 | 44.560 | 55.247 | 66.533 | 93.320 | 97.868 |
| [d0fc1526](../../evidence/bootageddon/physical/r3-baseline-warm-2/manifest.json) | 4.565 | 2.281 | 2.382 | 44.591 | 55.832 | 66.630 | 77.142 | 81.707 |
| [69de0a44](../../evidence/bootageddon/physical/r3-baseline-warm-3/manifest.json) | 4.558 | 2.285 | 2.385 | 44.585 | 55.413 | 66.672 | 76.936 | 81.494 |
| Median | 4.558 | 2.281 | 2.382 | 44.585 | 55.413 | 66.630 | 77.142 | 81.707 |
| Worst | 4.565 | 2.285 | 2.385 | 44.591 | 55.832 | 66.672 | 93.320 | 97.868 |
| Candidate median / worst | — | — | — | — | — | — | — | — |

The [cold attempt](../../evidence/bootageddon/physical/r3-baseline-cold-1/manifest.json)
returned in CHARGER_LPM with touch registered. The host observed USB
connected 39.053 s after detach. The exact reconnect instant is unknown.
The earlier 30 s claim was unsupported. No verified off interval or T0.
The recovery reboot into 0383304d-e329-4013-8247-570a58ff647a also stays
excluded. R4 captured that same boot again. It reported 4.489 s kernel,
93.745 s userspace and 98.234 s total. The sda3 job waited from 7.535780
to 52.228746 s, local-fs became active at 52.229738 s and Wayland at
55.490335 s. These fresh logs confirm the timeout preceded local-fs on
the Wayland dependency chain. Its removal has no measured result yet.

## Graphical handover

| Warm run | Animation first commit | Player stopped | Phoc output added | First pending configure timeout |
| --- | ---: | ---: | ---: | ---: |
| 1 | 3.815 | 54.951 | 55.621 | 63.634 |
| 2 | 3.780 | 55.447 | 56.310 | 63.439 |
| 3 | 4.080 | 55.081 | 55.897 | 63.271 |

Original dmesg timestamps show that init observed ttyGS0 readiness
0.949–0.950 s after the console reported ready. Init observed the first
animation frame 0.450–0.755 s after the player committed it. Both waits
use one-second polls. The verified BOOT contains the unchanged live
ramdisk. A different initramfs would require separate qualification.

Phoc logged a 3000 ms configure timeout in every warm run. The records
do not identify the pending surface or its effect on presentation.
The player-stop to lock-sample interval includes startup and observation
lag. Neither screen color, secure frame visibility nor input response is
known. Keep exclusive framebuffer ownership and lock enforcement intact.

## Service behavior

* All three Wi-Fi jobs started twice. The installed stage36000 apply
  script unconditionally restarts the oneshot during boot. Warm 1 received
  SIGTERM at 59.918 s and timed out stopping at 75.007 s. The diagnostic
  repeated this from 60.217 to 75.229 s. Warm 2 and 3 had already finished
  the first job. Change 14b110d1 uses start to join the existing job.
  RemainAfterExit preserves a completed radio policy.
* Interface restore took 21.310–21.323 s. On warm 1 it began at 75.656 s,
  after the lock sample. On warm 2 and 3 it ran through that sample and
  delayed multi-user via the SSP and display services. The enabled WebKit
  build took 10.913–13.763 s concurrently. Neither duration represents
  guaranteed lockscreen savings.
* Call audio and consent restarted during startup. Warm 1 also had an HTTP
  bridge SIGSEGV. ZeroTier trust failed transiently. Recheck all on the
  candidate. Zero NFC responses with stored OFF give no storm verdict.

## Live preflight and staging

Pinned SSH over ZeroTier and USB port 2022 reached the same SM-G975F
rev26 and boot ID. The UDC was configured. Battery rose from 96% to 100%
during preflight, outside 40–80%. No disconnect was verified during the
120 s owner window. Initial battery temperature was 26.1°C, highest zone
47°C. Root ext4 was rw with 9.8 GiB available and both error counters zero.
The camera provider and runtime were active. The installed verify_loaded
check passed for configuration, modules, overlay and all five firmware
identities. This does not qualify capture or the new kernel.

All four partition sizes and hashes matched the R3 snapshot. BOOT matches
the R9D copy byte for byte. Only bootargs differed in the decoded merged
device tree. Both R3 checksum lists passed. The rollback files and EFS
link matched the handset. The integrated kernel inputs have not changed.
The candidate still fails the installed camera version prerequisite.
The recovery partition readback and normal USB connection leave current
independent TWRP or Heimdall transport unverified.

The private online/r4-preflight directory holds proposed-r4.tgz and
rollback-r4.tgz. These combine the five unit changes and four session
changes with the actual boot apply script. The rollback preserves the live
0755 bootmode unit mode. The proposed unit is 0644. Both directions passed
the normal installer in a temporary root, with all ten modes and hashes
checked. EFS legacy unit retirement and link restoration remain separate.
The payload excludes kernel, camera approval and native DECON binaries.
[Private checksums](../../evidence/bootageddon/physical/r4-preflight/private-files.sha256)
are relative to the original 886b6632 recovery directory.

## Original R3 preflight

The following records the first diagnostic before the later USB session.
[Original evidence](../../evidence/bootageddon/physical/886b6632-diagnostic/README.md)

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

## Current physical matrix and certification

Baseline cold 0/5, warm profiles 3/3, candidate cold 0/5 and warm 0/3.
One excluded charger boot and one excluded recovery reboot. The matrix has
3/16 profiles (18.75%). Physical endpoint qualification is still open.
Dashes mean unmeasured.

| Metric | Baseline median / worst | Candidate median / worst |
| --- | --- | --- |
| Physical power to touch-responsive lockscreen | — | — |
| Cold kernel / initramfs / userspace | — | — |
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
security, idle and final health remain unqualified. No candidate kernel is qualified for handover.

## R5 online run (2026-12-31, warm boots only)

Deployed live on `nuxel-s10` (kernel unchanged, camera-qualified
`4.14.253-g73727632c863-dirty #2 SMP PREEMPT Tue Dec 29 11:34:37 CET 2026`):

1. **EFS userspace payload** (`evidence/bootageddon/payloads/r4-efs/efs-standalone.tgz`,
   SHA-256 `9146460e…`): helper, oneshot, fixed drop-in installed; legacy
   `mnt-vendor-efs.mount` disabled and moved to
   `/var/lib/nuxel/retired-units/` without stopping the active mount.
   `findmnt` still shows `/dev/sda3 ro,nosuid,nodev,noexec,relatime,seclabel,norecovery`;
   `nuxel-fp-ree-runtime.service` now requires only `nuxel-efs-readonly.service`.
2. **R4 ten-file userspace payload** (`proposed-r4.tgz` from the R4 preflight
   stage): 10/10 target hashes verified live (bridge, notifications, bootmode
   oneshot, nfcd, EFS ordering drop-in, callaudio bridge, consent agent,
   session script, hw_providers.py, stage36000 apply).
3. **`location_source_policy.py`** live copy replaced with the branch HEAD
   (`--no-block try-restart`, SHA-256 `452ff892…`); the pre-change file is kept
   at `/var/lib/nuxel/live-deploy/location_source_policy.py.pre-r5`. The old
   live file blocked 15 s on `systemctl try-restart geoclue` at boot.
4. **`nuxel-perf18s-webkit-build.service`** removed from `multi-user.target.wants`
   (the boot-time run was an ~8 s no-op ninja glob re-check); unit kept in
   `/var/lib/nuxel/live-deploy/r5-webkit/`.

Measured warm reboots (same kernel, new boot IDs; `systemd-analyze`):

| Boot | Boot ID | Kernel | Userspace | Total | Wayland active | multi-user reached |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| after EFS + 10-file payload | `d23d1f5e…` | 4.509 | 23.722 | 28.231 | 9.03 | 28.23 |
| after `--no-block` geoclue fix | `ae782a2c…` | 4.549 | 15.384 | 19.934 | 8.98 | 19.55 |
| after WebKit deferred | `8c69df48…` | 4.529 | 15.795 | 20.325 | 9.01 | 19.61 |
| R3 baseline warm median (before changes) | — | 4.558 | 77.142 | 81.707 | 55.413 | 81.707 |

* `dev-sda3.device` 44.6 s job timeout is **gone**: `local-fs.target` reached
  at 7.40 s (was ~52 s), `nuxel-efs-readonly` finished at 8.88 s.
* No failed units; `nuxel-efs-readonly`, `nuxel-fp-ree-runtime`, wayland,
  bridge, portal, nfcd, callaudio, consent all active; `BOOTMODE=NORMAL`,
  touchscreen registered, battery Full/100 %, thermals 27–28 °C.
* **Remaining visible gap (owner's white/black screen):** the initramfs MP4
  animation stops at 10.07 s (`ANIMATION_STOPPED`) when the DECON backend
  takes the framebuffer, but the first mapped launcher window (`WIN title`)
  is logged at 29.64 s. That ~19.6 s interval is the GTK/WebKit first-frame
  latency of `nuxel-pwa-host` after its state epoch 17 s; DECON already shows
  the launcher surface (639/639 dmabuf frames completed, 0 failures).
* Not measured: physical power-on timing, cold boots, touch responsiveness,
  lock-frame colour/duration. Candidate kernel not flashed.

Artifacts: `evidence/bootageddon/physical/r5-run/` (warm timeline, gates).

### Black/white gap root cause (confirmed timelines, boot 0 = `50789f33…`)

* The initramfs MP4 animation player stops at 10.16 s (`ANIMATION_STOPPED`);
  closing `/dev/fb0` puts the panel to `PANEL_IOC_SLEEP_IN` and power OFF at
  10.05 s. DECON's backend wake/unblank happens immediately (10.34 s,
  `PANEL_IOC_SLEEP_OUT`, `decon-0 UNBLANK`), so the panel is on but has no
  launcher content yet.
* The launcher window/surface appears only at ~21.7 s (boots -1/-2) or
  29.6 s (boot 0) — a ~11–19 s blank interval. The surface itself then
  renders cleanly (83–639 dmabuf commits, 0 failures, 12–17 ms fence p50).
* So the owner's black/white screen is the DECON backend taking the panel
  when it starts (10 s) while `nuxel-pwa-host`'s GTK/WebKit first commit
  lands much later. The DECON `boot_panel_handoff()` writes `anim-stop`
  as soon as the backend is created (wlroots `start()`), not when a launcher
  frame is ready; fixing that needs the wlroots/Phoc native-DECON source
  rebuild (device tree `/work/perf18q/wlroots` differs from branch HEAD) and
  is left to the next session with a verified build.


## R6 live checkpoint (2026-12-31, warm systemd + native DECON)

* Reconciled `origin/main` `ddeb94cf` (`cs/pwn-ear-final`) into the branch;
  no handset call, camera or EFS changes were overwritten. Existing kernel
  remains the camera-qualified `4.14.253-g73727632c863-dirty #2 SMP PREEMPT
  Tue Dec 29 11:34:37 CET 2026`; candidate BOOT was not flashed.
* Source fix `a3672872`: native DECON now performs only the stop-request half
  of the boot handover (`boot_panel_stop_painters`) before opening `fb0`; the
  full native takeover remains open. The source-derived native wlroots build
  was compiled on the handset and the matching Phoc v0.54.0 binary was built
  with the repository patches. Native ABI symbols (`wlr_nuxel_decon_authorize`,
  `wlr_linux_dmabuf_v1_create_with_formats`) and dependencies were verified.
* Live payload hashes now match the source-derived native build:
  `/usr/lib64/libwlroots-0.19.so` `9ce699dd2fbb93544c9e13a4ec114ef57135d409bcfea9cd170522d4d2742a3c`,
  `/usr/sbin/phoc` `c640f3f97acacde82b951d32d1423f9d877a5935cd53323ec293148401c38935`.
  Previous independently preserved images are in
  `~/x/nuxel-recovery/beyond2lte/r6-handoff/` (`libwlroots-0.19.so.prev`,
  `phoc.prev`, source snapshots and `SHA256SUMS`).
* Warm reboots with the unchanged camera-qualified kernel and the new native
  payloads produced the following `systemd-analyze` totals (kernel-relative,
  **not** a physical power-on measurement):
  `603af1da` 20.329 s (4.531 + 15.797), `6151f23d` 19.517 s
  (4.530 + 14.987), `afc96657` 19.706 s (4.542 + 15.163), `d7b4a522`
  20.574 s (4.523 + 16.051), `ec504bd3` 20.653 s (4.539 + 16.114), and
  `ae88ccf3` 20.453 s (4.497 + 15.956). Latest boot had zero failed units,
  `/mnt/vendor/efs` read-only, `nuxel-wayland`, NFC, camera, bridge, portal,
  HTTP bridge, audio and radio services active, and native DECON
  `display_on=true`, `secure_authorized=true`, zero fence timeouts or failed
  commits. The three compliant samples are not a consecutive certified
  sub-20 matrix (one 19.517 s and two ≥20.329 s in sequence), so
  `SUB20_PASS` remains **NO**.
* The frame telemetry shows the same hardware transition as R5: the init
  animation stops at ~10.1 s, `PANEL_IOC_SLEEP_IN` is followed by
  `PANEL_IOC_SLEEP_OUT` at ~10.3 s, and native DECON's first secure buffer
  retires at ~11.2–12.1 s. No arbitrary delay, authentication bypass or
  desktop exposure was added. Complete physical black/white, touch-ready,
  cold power-on and NFC-tag measurements remain **owner-required / pending**;
  a normal warm boot cannot establish the required cold off interval.
* The source branch is pushed and required PR checks pass, but the mission
  forbids merging as a fully qualified bootageddon before the remaining
  physical gates and secure first-frame handover are complete. PR #147 and the
  worktree are intentionally preserved rather than claiming false completion.

## R7 interrupted qualification and rollback

**Hold PR #147.** Main 7e274d2b is incorporated in 38baa5ae. Source
defb8d47 includes the shield correction. [Physical observations and
manifests](../../evidence/bootageddon/physical/r7/) distinguish the rejected
build, restored handset and staged candidate.

| Observation | Result |
| --- | --- |
| Previous warm baseline median | 81.707 s systemd |
| R6 totals under 20 seconds | 2 of 6, best 19.517 s |
| Initial R7 boot f41ec8b8 | 4.490 s kernel, 14.875 s userspace, 19.366 s reported total |
| Final integrated R7 warm and cold observations | 0/3 warm, 0/1 cold |
| Final median, worst, power to touch, black and white durations | Unmeasured |

The R6 list contains two sub-20 observations, correcting the count in
the previous section. The 19.366 s result fails graphical acceptance.
Phoc added the output at 10.482 s and the launcher requested a locked
repaint at 19.399 s. Home imported 565 DMA-BUF commits with no import
failures, drew twice and completed zero. DECON submitted nothing.
The old initramfs lacked descriptor transfer. Panel acquisition at
316.446 s did not present a lock frame. Do not treat systemd completion
or the repaint request as input readiness.

Phoc creates its unmapped shield with alpha one. The initial gate consulted
opacity even outside rendering. The new gate inspects mapping on render,
including fades. Client executable, lock provider, current buffer, generation
and fence checks remain required. This correction was compiled on the
handset and checked for link errors. It has no physical boot result yet.
The nine original files were restored and checked. Restarting Wayland
restored secure output with 374 completed frames and no failed commits or
fence timeouts at sampling. The new ZeroTier helper alone was reinstalled
and run successfully. All nine current hashes were read back. NetworkManager
wait-online took 6.528 s on the critical chain before ZeroTier and SSH.
The helper wakes on address events and rechecks the expected assignment.
Network readiness remains mandatory.

EFS was sda3, read-only with norecovery, nosuid, nodev and noexec.
The shared gate completed at 9.265415 s before CP at 9.380711 s and
fingerprint at 9.384562 s. Both consumers require the gate. No EFS writes.
Radio1 owned umts_ipc0 and umts_rfs0. SIM ready, LTE home registration,
packet attachment, native SIP 200 OK, IMS registered and VoLTE available
were observed before and after restoration. ModemManager enumeration is
insufficient for this native transport. No calls were placed. The voice
route was unverified. Audio services were active. The running camera
kernel passed verify_loaded. Wi-Fi was connected, Bluetooth requested off,
NFC off with one IRQ at both samples, zero failed units.

The 57,671,680-byte R7 image passed structural checks using revision 26
and DTBO index 9. Its SHA-256 is
`f35bf1189e797896449ce1aa521dbeba890906315282468d135b28b01d8bf0c8`.
The original R9D BOOT still matches the R3 backup above. No flash.
The 120-second window ended with UDC addressed and no Mac enumeration.
Recovery access, camera approval for the new build, NFC hardware, secure
presentation, touch and final timings remain open. The focused run passed
86 tests including packaging, manifest validation and rollback. The five
NFC harness checks are offline evidence only.
