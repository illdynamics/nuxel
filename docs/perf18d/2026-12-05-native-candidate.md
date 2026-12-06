# Native DECON candidate: physical qualification blocked

This candidate is **not FULL_SUCCESS**. No kernel flash, reboot, TWRP recovery,
native RGB presentation, native endurance gate or final Stremio demonstration
was performed in this execution. Physical screen observation was requested
and remained unanswered. The owner's mandatory pre-reboot agreement prevents
booting the corrected kernel until the live screen, animation and controls are
physically confirmed healthy. Screenshots are evidence of compositor pixels,
not evidence of AMOLED scanout.

## Runtime and recovery identities

- Running: `4.14.253-gf7194c1d15ed-dirty #2`, built 2026-12-05 15:31:19 CET.
- Boot ID: `26ded4a9-dd3b-4454-acc1-e4b16bc3846d` (unchanged).
- BOOT: `/dev/sda14`, independently checked uevent `PARTNAME=boot`, 57,671,680 bytes.
- Running BOOT SHA-256: `3990b8df57ad4c98c40df87023225fde0d826c7f50c9a79775b773d837b57f8c`.
- Kernel #5 recovery image, verified on both device and host:
  `36b4241173ee059451a16f8199da61e66025a0a950b8e3e7a8cd59a7e5d2f3f5`.
- Existing graphics recovery archive:
  `358470c1d789fffbfe0e7c3c5ee12137880974b5a784132affcb1e2c430f36f3`.
- SSH used the existing trusted host key with `StrictHostKeyChecking=yes`.

The initial runtime was Pixman/headless with the CPU bridge. Guarded live
experiments temporarily used GLES2/headless plus that bridge. No external
DMA-BUF presenter was started. Known-good backups and the recovery latch were
preserved. Device evidence and private snapshots remain under `/root/perf18i`;
neither those snapshots nor device backups belong in git.

## Findings and corrections

1. **Previous native counters did not prove physical presentation.** The
   existing kernel journal contains repeated `decon-0 skip win_config(state:OFF,
   bypass:off)` during the earlier native attempt. That branch returned success
   and a synthetic signalled retire fence without any hardware update. Its
   `remained_frames` is zero. The actual queued path increments the count under
   the update lock before returning. Patch 0032 returns `-EHOSTDOWN` for skipped
   submissions; the backend also rejects zero queued frames. It now unblanks
   DECON explicitly before submitting, powers down after black retirement and
   uses the panel's real brightness scale (maximum 48600), rather than treating
   128 as half brightness. A read-only kernel capability check prevents this
   backend from activating on older, unsafe kernels.

2. **Patch 0031 did not establish complete non-ION mapping or safe cleanup.**
   It selected the first DMA address without validating full coverage or the
   DPP domain. Both cleanup paths still used `ion_iovmm_unmap`, which interprets
   exporter-private data as an ION object. The udmabuf exporter discarded the
   mapped entry count and omitted `dma_unmap_sg` entirely. Patch 0032 uses the
   Samsung IOVMM associated with the actual attachment device (DSIM for this
   output), checks complete original SG coverage, maps the entire allocation,
   and pairs non-ION mappings with `iovmm_unmap`. DMA API mappings retain the
   returned mapped count and unmap with the original count. Partial imports
   unwind attachment, SG table and caller-owned references. A bounded root-only
   trace parameter reports exporter, device/domain, every SG entry and the full
   IOVA range. **Runtime SG traces and visible pixel correctness are pending.**

3. **Synchronous completion violates the pinned wlroots transaction order.**
   `impl->commit()` runs before `output_apply_commit()` sets `commit_seq` and
   `frame_pending`. Presenting from inside `submit()` can therefore notify
   listeners against old commit state. An event-loop idle callback now checks
   immediately ready fences after the transaction. Tests exercise 2,000 actual
   wlroots commit transactions with two alternating mock buffers and 1,998
   reuses, asserting commit-before-present ordering. Tests also cover stale
   generations during black retirement and screen-off/wake. This identifies a
   real race, but **does not establish that it alone caused the observed
   eight-frame halt**. Hardware animation has not qualified the correction.

4. **Home white content also reproduces without native DECON.** With GLES2,
   headless output and the CPU bridge, Home was white except for navigation.
   WebKit aborted in `AcceleratedSurface` during accelerated compositor setup;
   its apparent high CPU included core-dump work, not successful rendering.
   VGEM/GBM discovery selected the stock rendering path. WebKit's supported
   `WEBKIT_DMABUF_RENDERER_DISABLE_GBM=1` and
   `WEBKIT_WEBGL_DISABLE_GBM=1` select surfaceless EGL without disabling
   acceleration. Home then produced correct screenshot pixels, and the
   WebProcess opened `/dev/mali0` with Mali memory contexts. Application
   DMA-BUF versus SHM transport still needs independent tracing.

5. **GTK client allocation requires the WSI setting too.** A GTK GLArea client
   stalled in `get_back_bo -> wl_display_roundtrip_queue` without
   `NUXEL_KBASE_WSI=1`. Moving this setting into the common accelerated client
   environment allowed it to map using Mali GLES 3.2 and exportable udmabufs.
   A 65.468-second run rendered only 179 application frames (2.734/s), and
   screenshot pixels showed artifacts in the moving rectangle. This is a
   **failed workload**, not a 20 FPS display baseline or a successful native
   GTK gate. Producer synchronization and application transport remain open.

## Built artifacts

The kernel was built natively on the S10+ with GCC 15.3.1, the existing working
warning compatibility flags, and `make ARCH=arm64 CROSS_COMPILE= -j2 Image`.
The running configuration was compared before and after the build:
`cc91d335a485019f9b18ff328ac16bd3f9f19e5ded9cbf63b25e71405b36bdf6`.
Existing kernel changes were backed up, not reset.

| Artifact | Identity / SHA-256 |
|---|---|
| Kernel | `4.14.253-g73727632c863-dirty #6`, 2026-12-05 17:06:22 CET |
| Raw Image | `ad774ca6e2b804d5a78a61774c6467fa0a977ae4ec6df51777d0d5c3f0cbeeb6` |
| BOOT candidate | `c14943d7b450d9a502b1846fc0f53c13170c940ccf6489426d8fbf4e8ee392b3` |
| Native wlroots candidate | `2b5b222044c298d4f5bed055512123a88cf60974d4207ae0053227e18322b725` |
| Phoc candidate | `5415e74d72889a22f3823e2290013b8b016709180901a05333b361cfe92159db` |

`scripts/s10plus-replace-boot-kernel.py` verified the source BOOT hash and replaced
only the equal-sized raw ARM64 Image. Every byte outside that payload, including
the compressed ramdisk, DTB, header and partition padding, is unchanged. The
candidate is `/root/perf18i/boot-kernel6.img`, also backed up privately on the
host. **It has not been written to BOOT.**

`build-phoc-native.sh` builds pinned Phoc 0.54.0 from a hash-verified archive,
preserving the keyboard/OSK patches and applying a corrected native-output
patch. The former native patch did not apply to the pinned source. Rejected
output commits now retain damage for redraw. The build stages artifacts without
restarting services. The rootfs and live installer now include the actual Phoc
binary; the GPU manifest records its source, patches, build ID and checksum.
Release wrapper/session/profile copies are synchronized with canonical sources.

The a34 and a67 framebuffer bridges and native/external presenters share a
lifetime-held flock. PID contents are diagnostic metadata. The lock inode is
never unlinked by these writers. Boot-animation handover and all deployed
writer identities still need integrated hardware qualification.

Validation: 56 focused Python tests passed; the native backend and ownership
tests passed on the phone; the rebuilt a67 bridge passed color and damage
self-tests. These are build/unit results, not physical acceptance.

## Required continuation

After the physical pre-reboot checks pass, verify BOOT identity and backups
again, deploy/read-back the corrected BOOT, then run the native RGB diagnostic
with the real wlroots udmabuf allocator and opt-in SG tracing. Inspect both its
GPU readback pixels and the physical AMOLED. Continue with native GTK, all four
WebKit comparison configurations, and full Home only after that gate succeeds.

Remaining requirements include the complete lock/authentication generation
protocol, native button/wake integration, boot writer coordination, framebuffer
backing transitions, application producer synchronization, performance and leak
measurements, all endurance/regression gates, three consecutive successful
native boots and the owner's final Stremio playback. No improvement percentage,
successful native boot ID or final playback state is available yet.
