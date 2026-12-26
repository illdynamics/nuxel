# Mission 22B — physical handover (deployment package)

This package makes M22B executable without repeating the offline investigation.
Handset connections in M22A: 0. Reboots: 0. TWRP flashes: 0. Nothing here has
been installed or physically qualified except the five preserved baselines.

## 1. Exact source

- Branch: `cs/pwn-cam-m22` (integration PR #126 untouched; no force-push, no merge).
- Implementation tip at handover authoring: `0c943d0a` (acceptance doc update);
  subsequent commits are documentation-only. The authoritative branch tip is the
  commit pushed to `origin/cs/pwn-cam-m22` for this session, recorded in
  `pwn-cam-final-run-ledger.md`.
- Kernel tree pin: `Linux4/android_kernel_samsung_exynos9820@f7194c1d15eded1c2a1a4dc63825b26103435cc0`
  staged by `tools/s10plus/camera-stage-kernel.py` (fails closed on divergence).
- Setfile source pin: `LineageOS/android_kernel_samsung_exynos9820@4bcfb0263b21b553760a3bdce542452db3184820`;
  vendored byte-identical copies in `pwn/camera-tables-src/`.
- Forensic evidence: append-only `camageddon-modes.md` (SherloNQ worktree, read-only);
  local stable snapshot copy retained with source and local SHA-256 recorded in the run ledger.

## 2. Build commands (reproducible)

```sh
# Kernel + camera modules (forced vermagic = exact handset release string):
NUXEL_DEVICE=s10plus NUXEL_LOCALVERSION=-g73727632c863-dirty \
  bash kernel/s10plus/build-kernel.sh --camera

# Firmware containers (source-converted, manifest-hashed):
python3 scripts/mission22-build-s5k-firmware.py
python3 scripts/mission22-s5k-source.py        # source extraction/conversion

# Capability matrix + timing doc regeneration:
python3 tools/s10plus/mission22-register-equivalence.py   # persistent audit output
python3 scripts/mission22-generate-matrix.py
python3 scripts/mission22-gen-timing-doc.py

# Staging into the kernel tree (byte-identical, fail-closed):
python3 tools/s10plus/camera-stage-kernel.py
```

## 3. Artifacts and hashes

| Artifact | SHA-256 |
| --- | --- |
| `pwn/s5k-firmware-out/s5k2l4.s5k` | `4293e0b9f1f66833368e30739be468509e300882a74479f68aad354a94185f62` |
| `pwn/s5k-firmware-out/s5k3p9.s5k` | `496c10f6e4c6b6e85c8b9f3a68212a3244a57d3aca3a8e4019c83b0a29fd9ec7` |
| `pwn/s5k-firmware-out/s5k3m3.s5k` | `a81850194e95b5e9f072f16d500a174ad305585af418e1bca00c26dd92422814` |
| `pwn/s5k-firmware-out/s5k3j1.s5k` | `882507b778ab9361301e2a45b848c9aef515f0fd5e5db6c11f0560b099eac910` |
| `pwn/s5k-firmware-out/s5k4ha.s5k` | `07cb8b887dd8bef20594874d7e37b2ffd07869d5911694978b839536720ac48d` |
| `s5k-cis.ko` | `b5e810c44502cee8913be5f323bc68c0797ef0718bece47d39b572823f7d6462` |
| `exynos9820-csis.ko` | `80076b42b059bccc31a2152abca8ec8ba900af8bb102160cfcbbef694a15942b` |
| `ak7374.ko` | `9ce8c165480f40109d6e68f6a47d8557b47447cb24c182085087b9b4815ebf98` |
| `s10-isppre-hold.ko` | `1f3cedaeaad7bf03a05bd133a257a0d505a014a5f5760c94b7c55d0f4948a930` |
| `Image.gz` (contingency boot candidate only) | `e7a1d76ae01bda0e8ff27d8760150280a3a7356c5769b173ff65a98789f68886` |
| `Module.symvers` | `5906fb3b2b9fe40410a5c7c39abfe599c41b9d74d2b674155b3d06b9212b1fe2` |
| Forced-build log | `12e6ee1af63f4d43cd9e1878b77aeeb75a23f5414801344547d16348d13cee61` |

All four modules carry vermagic `4.14.253-g73727632c863-dirty SMP preempt
mod_unload modversions aarch64`. CRC harness: `python3 -m pytest
tools/s10plus/tests/test-camera-module-crc.py -q` → 2 passed; re-run after any rebuild.

## 4. Firmware provenance

- Containers converted from the pinned stock setA headers (five sensors), byte-equivalence
  audited three ways (source parse / container / driver array) in
  `docs/camera/mission22-ordered-register-audit.{md,json}`.
- All five globals byte-exact. One preserved stock conflict: 2L4-A00 container table is
  ADDITIVE vs the 294-op source (first 294 ops identical + 4 trailing); kept enumeration-only.
- Two documented §55 discrepancies where pinned source governs: 3J1-A20 op count (433 not 326),
  3J1-A21 NO_ARRAY claim wrong (source has sensor_3j1_setfile_A_3216x2208_30fps, 326 ops).
- setB NOT_APPLICABLE on rev26. 2L4 SSM rows A12..A17 and DRAM factory rows A18/A19 stay hidden.

## 5. Kernel compatibility requirements

- Required release string: `4.14.253-g73727632c863-dirty` (historical read-only inspection).
- The running-kernel commit is absent from retained object stores; exact-tree rebuild against
  the true live kernel needs M22B retrieval. Procedure:
  1. Read `/proc/version`; confirm release string.
  2. Dump installed .ko SHA-256 + `modinfo -F vermagic` + full `__versions` CRC dump.
  3. Rebuild from pinned f7194 tree with forced LOCALVERSION (command above).
  4. Compare every imported symbol CRC; load modules only if all shared symbols match.
  5. On divergence: single consolidated camera-only boot image fallback (`Image.gz` above),
     owner flash action; never fabricate compatibility.
- Module-vs-boot classification: ALL M22 camera changes are loadable-module + firmware-table
  deliverables. TWRP is NOT required unless live CRCs diverge (contingency only).

## 6. Installation order (after exclusive handset handover)

1. Confirm ownership release, boot ID, and read live rollback identities (known-good snapshot at
   boot ID `d824eff0-fff9-4a04-bbbc-b7c4b26b097e`: CIS `55c3b031…`, CSIS `854db7db…`,
   2L4 fw `b9a47b96…`, 3P9 fw `23632888…`; confirm actual files at handover).
2. Run the kernel ABI check (§5). Do not load on vermagic/CRC mismatch.
3. Stage firmware: install the five `.s5k` containers to the vendor firmware path; verify SHA-256
   against §3 before first probe.
4. Load modules (no inter-dependencies among ak7374/exynos9820-csis/s10-isppre-hold; s5k-cis
   requires `mux-core` present): `insmod ak7374.ko`, `insmod exynos9820-csis.ko`,
   `insmod s10-isppre-hold.ko`, then `insmod s5k-cis.ko`.
5. Runtime config: defaults keep production on qualified baselines. Arm candidates explicitly:
   - `rear_main_60=1` → 2L4-A01 4032×2268@60.06 stream.
   - `maximum_modes=1` → gated maximum-resolution stills (3P9-A00, 3J1-A12/A00, 2L4-A00 enum)
     and ENUM_ARMED 4HA A01..A05.
6. Approval manifest: fill `tools/s10plus/camera-00-artifact-manifest.NOT_SIGNED.template.json`
   with device readback values (boot/dtb/dtbo hashes, partition sizes), sign it, and feed
   `tools/s10plus/nuxel-camera-release-gate.sh` / `camera-release-gate.py --manifest … --signature …`
   plus `--candidate-approval` for module loads. Fail-closed: unsigned or missing evidence aborts.

## 7. Per-mode qualification matrix (61 modes)

Stream states: ORDINARY = normal selection; ENUM_ONLY/ARMED and GATED need the gates above.
Every IMPLEMENTED_OFFLINE row requires M22B physical qualification before promotion.

| Mode | Resolution @ FPS | Class | Stream state | M22B action |
| --- | --- | --- | --- | --- |
| 4HA-A00 | 3104×2326 @ 24 | BASELINE | STREAM_ORDINARY | regression re-check only (preserved; already physically verified) |
| 4HA-A01 | 2744×2056 @ 30.01 | NEW | ENUM_ARMED(maximum_modes) | arm maximum_modes=1; stream 30/120/300-frame cadence, DQBUF sequence + timestamps, unique content, receiver/DMA error count |
| 4HA-A02 | 3104×1746 @ 24.07 | NEW | ENUM_ARMED(maximum_modes) | arm maximum_modes=1; stream 30/120/300-frame cadence, DQBUF sequence + timestamps, unique content, receiver/DMA error count |
| 4HA-A03 | 3104×1746 @ 30.04 | NEW | ENUM_ARMED(maximum_modes) | arm maximum_modes=1; stream 30/120/300-frame cadence, DQBUF sequence + timestamps, unique content, receiver/DMA error count |
| 4HA-A04 | 3104×1472 @ 24.07 | NEW | ENUM_ARMED(maximum_modes) | arm maximum_modes=1; stream 30/120/300-frame cadence, DQBUF sequence + timestamps, unique content, receiver/DMA error count |
| 4HA-A05 | 2328×2328 @ 24.07 | NEW | ENUM_ARMED(maximum_modes) | arm maximum_modes=1; stream 30/120/300-frame cadence, DQBUF sequence + timestamps, unique content, receiver/DMA error count |
| 4HA-A06 | 768×576 @ 120.12 | NEW | STREAM_GATED(maximum_modes) | arm maximum_modes=1; stream 30/120/300-frame cadence, DQBUF sequence + timestamps, unique content, receiver/DMA error count |
| 3J1-A12 | 3648×2736 @ 30.05 | NEW | STREAM_GATED(maximum_modes) | arm maximum_modes=1; stream 30/120/300-frame cadence, DQBUF sequence + timestamps, unique content, receiver/DMA error count |
| 3J1-A14 | 1824×1368 @ 30.04 | BASELINE | STREAM_ORDINARY | regression re-check only (preserved; already physically verified) |
| 3J1-A00 | 3648×2736 @ 30.05 | NEW | STREAM_ORDINARY | stream 30/120/300-frame cadence, DQBUF sequence + timestamps, unique content, receiver/DMA error count |
| 3J1-A01 | 2736×2736 @ 30.05 | NEW | STREAM_ORDINARY | stream 30/120/300-frame cadence, DQBUF sequence + timestamps, unique content, receiver/DMA error count |
| 3J1-A02 | 3968×2232 @ 30.06 | NEW | STREAM_ORDINARY | stream 30/120/300-frame cadence, DQBUF sequence + timestamps, unique content, receiver/DMA error count |
| 3J1-A03 | 3968×1880 @ 30.06 | NEW | STREAM_ORDINARY | stream 30/120/300-frame cadence, DQBUF sequence + timestamps, unique content, receiver/DMA error count |
| 3J1-A04 | 2944×2208 @ 30.05 | NEW | STREAM_ORDINARY | stream 30/120/300-frame cadence, DQBUF sequence + timestamps, unique content, receiver/DMA error count |
| 3J1-A05 | 3216×1808 @ 30.06 | NEW | STREAM_ORDINARY | stream 30/120/300-frame cadence, DQBUF sequence + timestamps, unique content, receiver/DMA error count |
| 3J1-A06 | 3216×1528 @ 30.06 | NEW | STREAM_ORDINARY | stream 30/120/300-frame cadence, DQBUF sequence + timestamps, unique content, receiver/DMA error count |
| 3J1-A07 | 2208×2208 @ 30.05 | NEW | STREAM_ORDINARY | stream 30/120/300-frame cadence, DQBUF sequence + timestamps, unique content, receiver/DMA error count |
| 3J1-A08 | 1824×1368 @ 30.04 | NEW | STREAM_ORDINARY | stream 30/120/300-frame cadence, DQBUF sequence + timestamps, unique content, receiver/DMA error count |
| 3J1-A13 | 3968×2232 @ 30.06 | NEW | STREAM_ORDINARY | stream 30/120/300-frame cadence, DQBUF sequence + timestamps, unique content, receiver/DMA error count |
| 3J1-A15 | 1472×1104 @ 30.04 | NEW | STREAM_ORDINARY | stream 30/120/300-frame cadence, DQBUF sequence + timestamps, unique content, receiver/DMA error count |
| 3J1-A16 | 1616×904 @ 30.04 | NEW | STREAM_ORDINARY | stream 30/120/300-frame cadence, DQBUF sequence + timestamps, unique content, receiver/DMA error count |
| 3J1-A17 | 1616×768 @ 30.04 | NEW | STREAM_ORDINARY | stream 30/120/300-frame cadence, DQBUF sequence + timestamps, unique content, receiver/DMA error count |
| 3J1-A18 | 1104×1104 @ 30.04 | NEW | STREAM_ORDINARY | stream 30/120/300-frame cadence, DQBUF sequence + timestamps, unique content, receiver/DMA error count |
| 3J1-A19 | 3648×2736 @ 60.03 | NEW | STREAM_ORDINARY | stream 30/120/300-frame cadence, DQBUF sequence + timestamps, unique content, receiver/DMA error count |
| 3J1-A20 | 3968×2232 @ 60.03 | NEW | STREAM_ORDINARY | stream 30/120/300-frame cadence, DQBUF sequence + timestamps, unique content, receiver/DMA error count |
| 3J1-A21 | 3216×2208 @ 30.05 | NEW | STREAM_ORDINARY | stream 30/120/300-frame cadence, DQBUF sequence + timestamps, unique content, receiver/DMA error count |
| 2L4-A00 | 4032×3024 @ 30.01 | NEW | ENUM_ONLY | enum check via V4L2 enumeration; stream deferred (stock conflict / §39 TABLE_PRESENT_STREAM_DISABLED) |
| 2L4-A05 | 2016×1512 @ 30.01 | BASELINE | STREAM_ORDINARY | regression re-check only (preserved; already physically verified) |
| 2L4-A01 | 4032×2268 @ 60.06 | NEW | STREAM_GATED(rear_main_60) | arm rear_main_60=1; stream 30/120/300-frame cadence, DQBUF sequence + timestamps, unique content, receiver/DMA error count |
| 2L4-A02 | 4032×2268 @ 30.05 | NEW | STREAM_ORDINARY | stream 30/120/300-frame cadence, DQBUF sequence + timestamps, unique content, receiver/DMA error count |
| 2L4-A08 | 4032×3024 @ 24.01 | NEW | STREAM_ORDINARY | stream 30/120/300-frame cadence, DQBUF sequence + timestamps, unique content, receiver/DMA error count |
| 2L4-A04 | 3024×3024 @ 30.01 | NEW | STREAM_ORDINARY | stream 30/120/300-frame cadence, DQBUF sequence + timestamps, unique content, receiver/DMA error count |
| 2L4-A11 | 3024×3024 @ 24.01 | NEW | STREAM_ORDINARY | stream 30/120/300-frame cadence, DQBUF sequence + timestamps, unique content, receiver/DMA error count |
| 2L4-A03 | 4032×1908 @ 30.05 | NEW | STREAM_ORDINARY | stream 30/120/300-frame cadence, DQBUF sequence + timestamps, unique content, receiver/DMA error count |
| 2L4-A10 | 4032×1908 @ 24.01 | NEW | STREAM_ORDINARY | stream 30/120/300-frame cadence, DQBUF sequence + timestamps, unique content, receiver/DMA error count |
| 2L4-A09 | 4032×2268 @ 24.01 | NEW | STREAM_ORDINARY | stream 30/120/300-frame cadence, DQBUF sequence + timestamps, unique content, receiver/DMA error count |
| 2L4-A06 | 2016×1134 @ 30.01 | NEW | STREAM_ORDINARY | stream 30/120/300-frame cadence, DQBUF sequence + timestamps, unique content, receiver/DMA error count |
| 2L4-A07 | 1504×1504 @ 30.01 | NEW | STREAM_ORDINARY | stream 30/120/300-frame cadence, DQBUF sequence + timestamps, unique content, receiver/DMA error count |
| 3M3-A00 | 4032×3024 @ 30.02 | NEW | STREAM_GATED(maximum_modes) | arm maximum_modes=1; stream 30/120/300-frame cadence, DQBUF sequence + timestamps, unique content, receiver/DMA error count |
| 3M3-A05 | 2016×1512 @ 30.04 | BASELINE | STREAM_ORDINARY | regression re-check only (preserved; already physically verified) |
| 3M3-A01 | 4032×2268 @ 30.02 | NEW | STREAM_ORDINARY | stream 30/120/300-frame cadence, DQBUF sequence + timestamps, unique content, receiver/DMA error count |
| 3M3-A02 | 4032×1960 @ 30.02 | NEW | STREAM_ORDINARY | stream 30/120/300-frame cadence, DQBUF sequence + timestamps, unique content, receiver/DMA error count |
| 3M3-A03 | 4032×1908 @ 30.02 | NEW | STREAM_ORDINARY | stream 30/120/300-frame cadence, DQBUF sequence + timestamps, unique content, receiver/DMA error count |
| 3M3-A04 | 3024×3024 @ 30.02 | NEW | STREAM_ORDINARY | stream 30/120/300-frame cadence, DQBUF sequence + timestamps, unique content, receiver/DMA error count |
| 3M3-A06 | 1504×1504 @ 30.03 | NEW | STREAM_ORDINARY | stream 30/120/300-frame cadence, DQBUF sequence + timestamps, unique content, receiver/DMA error count |
| 3M3-A07 | 1920×1080 @ 60.26 | NEW | STREAM_ORDINARY | stream 30/120/300-frame cadence, DQBUF sequence + timestamps, unique content, receiver/DMA error count |
| 3M3-A09 | 2016×1134 @ 30.03 | NEW | STREAM_ORDINARY | stream 30/120/300-frame cadence, DQBUF sequence + timestamps, unique content, receiver/DMA error count |
| 3P9-A10 | 2304×1728 @ 60.04 | BASELINE | STREAM_ORDINARY | regression re-check only (preserved; already physically verified) |
| 3P9-A00 | 4608×3456 @ 30 | NEW | STREAM_GATED(maximum_modes) | arm maximum_modes=1; stream 30/120/300-frame cadence, DQBUF sequence + timestamps, unique content, receiver/DMA error count |
| 3P9-A01 | 4608×2592 @ 30 | NEW | STREAM_ORDINARY | stream 30/120/300-frame cadence, DQBUF sequence + timestamps, unique content, receiver/DMA error count |
| 3P9-A02 | 4608×2240 @ 30 | NEW | STREAM_ORDINARY | stream 30/120/300-frame cadence, DQBUF sequence + timestamps, unique content, receiver/DMA error count |
| 3P9-A03 | 4608×2184 @ 30 | NEW | STREAM_ORDINARY | stream 30/120/300-frame cadence, DQBUF sequence + timestamps, unique content, receiver/DMA error count |
| 3P9-A04 | 3456×3456 @ 30 | NEW | STREAM_ORDINARY | stream 30/120/300-frame cadence, DQBUF sequence + timestamps, unique content, receiver/DMA error count |
| 3P9-A05 | 4608×3456 @ 24 | NEW | STREAM_ORDINARY | stream 30/120/300-frame cadence, DQBUF sequence + timestamps, unique content, receiver/DMA error count |
| 3P9-A06 | 4608×2592 @ 24 | NEW | STREAM_ORDINARY | stream 30/120/300-frame cadence, DQBUF sequence + timestamps, unique content, receiver/DMA error count |
| 3P9-A07 | 4608×2240 @ 24 | NEW | STREAM_ORDINARY | stream 30/120/300-frame cadence, DQBUF sequence + timestamps, unique content, receiver/DMA error count |
| 3P9-A08 | 4608×2184 @ 24 | NEW | STREAM_ORDINARY | stream 30/120/300-frame cadence, DQBUF sequence + timestamps, unique content, receiver/DMA error count |
| 3P9-A09 | 3456×3456 @ 24 | NEW | STREAM_ORDINARY | stream 30/120/300-frame cadence, DQBUF sequence + timestamps, unique content, receiver/DMA error count |
| 3P9-A11 | 2304×1296 @ 60.04 | NEW | STREAM_ORDINARY | stream 30/120/300-frame cadence, DQBUF sequence + timestamps, unique content, receiver/DMA error count |
| 3P9-A12 | 1728×1728 @ 60.04 | NEW | STREAM_ORDINARY | stream 30/120/300-frame cadence, DQBUF sequence + timestamps, unique content, receiver/DMA error count |
| 3P9-A13 | 1152×864 @ 112 | NEW | STREAM_ORDINARY | stream 30/120/300-frame cadence, DQBUF sequence + timestamps, unique content, receiver/DMA error count |

## 8. Hardware control qualification matrix

| Control | Sensors | M22B procedure | Threshold |
| --- | --- | --- | --- |
| Manual focus (ak7374 FOCUS_ABSOLUTE 0..511, default 120) | 2L4, 3M3, 3J1 | Set 0/128/256/511 + readback via G_CTRL; focus change visible in capture | Readback exact; actuator current within vendor limits; no stall |
| Manual exposure (V4L2_CID_EXPOSURE → reg 0x0202) | all five | Sweep min..max per sensor exposure_min/margin; readback | Frames brighten/darken monotonically; no overexposure clipping beyond expectation |
| Manual gain (V4L2_CID_ANALOGUE_GAIN → reg 0x0204) | all five | Sweep range; readback | Noise increases with gain; no frame drops |
| PD_TAIL readback (USER_BASE+16/17, RO) | 2L4 QUAD, 3M3 DUAL, 3J1 QUAD | Read tail geometry per mode; compare to audited table | Exact match to mission22-sensor-mode-timing.md |
| Bursts (driver-consumed at probe) | 2L4 ×2, 3P9/3M3/3J1 ×1 each | Trigger burst paths; count frames | No buffer leak; unwind clean on abort |
| OIS route (3M3 only, MCU 0x01@0x51, gpio_ois_reset gpg0-6) | 3M3 | Probe-only: write MCU reg, observe lens behavior | Route-only unproven — qualify or mark PROVEN_UNSUPPORTED |
| AE/AWB closed loop | — | BLOCKED offline: no source-backed loop implementation | Not qualified; absent from UI |
| Flash/torch | — | BLOCKED: no native torch; S2MPB02 route declared 0x0b rear | Absent from UI |
| HDR multi-frame | — | BLOCKED offline | Absent from UI |

## 9. Still photography qualification

- `camera-rawcap` device path: S_FMT fail-closed + G_FMT readback verify, MIPI-packed RAW10
  unpack (SGRBG10 family), PGM/DNG/RAW16+JSON sidecar with exposure/gain from G_CTRL.
- DNG encoding validated byte-for-byte against exiftool canonical output offline; re-verify on
  device-captured data at M22B (Bayer-phase alignment on 3J1 halved crops is the known risk).
- Preview→maximum-resolution still transition: exercise MODE_SELECT transactional switch and
  rollback (switch back to baseline, verify no leak/stall).
- Full-res targets: 2L4 4032×3024 (enum), 3P9 4608×3456@30, 3M3 4032×3024@30, 3J1 3648×2736@30.
- Never upscale; native resolution only. Mission 12 calibration infrastructure preserved read-only.

## 10. Recording qualification (software path only)

- M15 baseline preserved: pipewiresrc→VP8/Opus webm ≤32 MB base64, or staged MP4 filesink +
  CameraCaptureFile atomic publish; STAGING_DIR=/var/lib/nuxel/media/.staging, MAX_STAGED_CLIP 512 MiB.
- MFC hardware codec: DEFERRED_OUTSIDE_CAMAGEDDON (owner ruling R4). No hardware encode claims.
- Profiles to qualify at new geometries: 1080p30 (all sensors), 1080p60 where software pipeline
  measures ≥60 processed FPS, 4K30 where measured. 4K60 stays HIDDEN unless the software pipeline
  actually qualifies it — record the measured limit.
- Distinguish sensor FPS / processed FPS / preview FPS / encoded FPS; no frame duplication.
- Frame-count and decoded-output verification: decode the produced file, count frames, compare to
  capture duration × negotiated FPS within tolerance.

## 11. Lifecycle regression gates (known issues)

| Issue | M22B procedure |
| --- | --- |
| 60 FPS STREAMOFF/restart failures | 20 start/stop cycles + 10 immediate restarts at rear_main_60; record DQBUF seq gaps |
| Rear ultrawide post-boot clock/mux starvation | Cold-boot then stream 3P9-A10 first; verify mux acquire within timeout, no silent FPS reduction |
| Front auxiliary post-boot capture failure | Cold-boot then open 4HA-A00; verify probe + first frame |
| Rear telephoto initialization stalls | Stream 3M3-A05 after boot; time-to-first-frame bounded |
| Stale media graph ownership / leaked buffers | Media graph teardown inspection; vb2 buffer count returns to zero after close |
| GPU fence / DMA lifetime errors | Fence wait timeouts logged; no dangling dma-buf exports after streamoff |
| PipeWire starvation / idle camera activity | Idle CPU/power draw returns to baseline after close; no phantom streaming |

## 12. Benchmark harnesses

- `tools/s10plus/mission22-qualify-rear-main-60.sh` — guarded first-pass (explicit handover flag +
  armed module); does not substitute for full gates.
- `camera-rawcap <frames> <buffers> /dev/videoN --size WxH` — frame-count/cadence still runs.
- csis-irq live variant: IRQ storm bounds, W1C ownership, starvation counters on device.
- 10-minute high-load run per sensor after all per-mode passes; record errors, PM, idle state.

## 13. Failure and recovery

- Any module load failure: `dmesg` tail + vermagic/CRC diff against §5; do not retry blindly.
- Rollback: restore known-good CIS/CSIS modules + firmware from boot ID `d824eff0…` snapshot after
  confirming actual files; guarded runtime enforces the approved hash manifest.
- Boot-image contingency (only on CRC divergence): single consolidated camera-only image, owner flash.
- No arbitrary sleeps, infinite retries, permanent streaming or silently reduced FPS to mask failures.

## 14. Explicitly gated / unavailable capabilities

- Hardware MFC encode/decode: DEFERRED_OUTSIDE_CAMAGEDDON (future codec missions).
- AE/AWB closed loop, flash/torch, HDR, EIS-as-sensor-control, optical/digital zoom native:
  BLOCKED with measured reasons; absent from ordinary UI.
- setB deployment, DRAM factory rows, SSM promotion: no rev26 evidence/approval — hidden.
- 4K60 recording: hidden until software pipeline measures it.
- Physical PASS for any of the 56 new modes: pending M22B; source authorization ≠ qualification.

## 15. Owner actions required at M22B

1. Exclusive handset handover (ownership release + boot ID confirmation).
2. Read-only live kernel/module/CRC retrieval (§5 steps 1–2).
3. Module load approval via signed manifest if CRCs match; otherwise authorize the one boot-image flash.
4. Run §7–§11 qualification in order; record results in the run ledger.
