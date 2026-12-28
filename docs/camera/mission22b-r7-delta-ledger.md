# M22B R7 execution ledger

## Recovery and disposition

- Start: local/remote/PR #148 head `f2216648a5bc9db8119542e396c7021e4fa44445`, branch `cs/camageddon-m22b-final`; PR open, two R6 checks successful.
- Pre-existing unrelated worktree changes: deleted `22b-onyx-maximum-overdrive-online-finisher.md`, modified `mission22-ordered-register-audit.{json,md}`, untracked owner prompts and `pwn/mfc-fw-out/mfc_fw.bin`. Do not stage or modify them.
- R6 installed baseline was boot `7e55a02b-a982-493d-a48b-a32976b4ed99`, kernel `4.14.253-g73727632c863-dirty`, CIS `c329e07d…`, CSIS `29bd4fcd…`, ISP `216c862d…`. These are **last observed**, not R7 live measurements.
- Continuation physically reached ZeroTier `10.11.12.99:22` after the prior offline checkpoint. The handset boot ID changed during guarded high-load windows (`7e55a02b...` -> `de7985ac...` -> `dd3d0812...` -> `c4bcc91e...`), i.e. three unexpected resets after the initial R7 boot. The R6 baseline module/firmware files were restored after each window; no TWRP flash occurred. USB endpoint remained unavailable. Final live recovery read boot `c4bcc91e-3323-4bed-a2a1-3fc748b4a965`, CIS `c329e07d...`, CSIS `29bd4fcd...`, ISP `8e3626b4...`, `rear_main_60=N`, `maximum_modes=N`, `rear_tele=Y`, provider and runtime active, no high-load worker. The deployed native recorder script `/usr/lib/nuxel/nuxel-camera-native/nuxel_camera_native.py` now has VP8 graph SHA-256 `9e243ccbd538163f383259ba7e8515e00372f851bfbafe1a2919ec8cc5fa6bcc`. Host worktree free space was not rechecked during this continuation.
- Offline artifacts: current ISP source SHA-256 `1c8965d6032617ad416aadf6d8acaa30c28fd36b7fe6bd28e80edf63dacb8388`; AArch64 rawcap binary `/root/m22b-r7-private-evidence/rawcap3-r7` SHA-256 `8ed093a4dc4966c1d121a328bff6738e5c2436b467d6067883b66a36ab9a8a55`; matrix runner SHA-256 `0c0856e86a3c1f7984d84013abf7986caecd4b8cfe4493f35edcec0fb390f47b`; R7 CSIS candidate `06833864f276f9ab0b77d5c386016c13a28d75e83342db725658ba256a4920df` (with receiver handoff fix) and SIS handoff candidate `4d3c3bc33f6f109c756e3274a70962e8ec3ae4066b8d05f6f5b8163ab59ef0f9`.

## Implemented offline, pending physical gates

| Work | Source | Verification | Remaining physical gate |
| --- | --- | --- | --- |
| Opt-in GPU to MemFd NV12 readback using a dedicated private render target, GPU completion wait, DMA-BUF CPU sync, pitched-plane copy, and existing bounded V4L2 ownership | `shell/nuxel-camera-portal/nuxel-isp.c`; `NUXEL_GPU_MEMFD=1` with `--dmabuf` | Native handset build `d3b2e2dd6efe310141261caa8b74f22303a4e8a2f01b5c60a0705f28f007bdc4`; 60.1 FPS / 897 frames / 0.870 ms readback in 14.919 s; OpenH264 614 unique / 14.886 s; VP8 492 / 14.735 s | 30 fps regression, 1080p60 stage and actual encoding, encoder failure, disconnect/reconnect, endurance; retain 30 fps guard |
| RAW uniqueness counter for first 64 sampled frame hashes | `tools/s10plus/camera-rawcap.c` | AArch64 cross compile passed | Deploy rawcap and compare distinct physical frames |
| Resumable per-mode RAW gate runner; imports R5 historical gates only when exact CIS/CSIS and five firmware hashes match, records compact JSONL results and live resources | `tools/s10plus/mission22-raw-matrix.py` | Python syntax check, offline plan and artifact reuse checks passed | Run on handset under exclusive handover, explicit live nodes and authorized module gates; transitions remain separately controlled |
| Native recorder moved from 1080p OpenH264 to the measured realtime VP8 software graph (`vp8enc deadline=1 cpu-used=8 threads=4`) with WebM muxing; tracked sample test asserts the codec and verifies the VP8/Opus graph | `shell/nuxel-camera-native/nuxel_camera_native.py`, `tools/s10plus/tests/test-camera-native.py` | Host sample test passed (GStreamer skip where absent); deployed on handset `/usr/lib/nuxel/nuxel-camera-native/nuxel_camera_native.py` | Physical A/V recording lifecycle and cadence remain unqualified |

Offline verification: AArch64 `camera-rawcap.c` cross compile passed; seven existing synthetic still-output tests passed; matrix parser/identity smoke checks passed; `git diff --check` passed. Native ISP compilation is pending device access because PipeWire/EGL development headers are installed on the handset, not the host.

## Telephoto

3M3-A06 candidate was compiled with the source-correlated A06-only receiver CH1 height candidate `96x736` (the matching working A05 row is 736 lines). The guarded handoff restored the shared receiver and physically delivered the candidate at `1504x1504` with 1, 8, 30, 120 and 300 frames, zero `gaps_steady`, zero timeouts/bad/error buffers, 30.05–30.67 FPS measured, and zero receiver/DMA errors; 64/64 sampled hashes were distinct on the 120/300-frame gates. A05 control also passed 8/30.39 FPS. The 60-second sustain and 10-cycle tail were interrupted by a host/transport disconnect and later resets, so A06 is **PARTIAL**, not promoted; `exynos9820-csis.c` retains the candidate behind the existing guarded 3M3 policy and still requires the remaining endurance/lifecycle/regression gates.

## Matrix

The R5 ledger lists five baseline modes, 54 partial candidates, one failed A06 and one source-gated enumeration-only A00. Most ordinary candidate RAW 1/8/30/120/300, ten cycles, and 60 s gates are cited from R4 §10.7. The runner credits those only after live CIS/CSIS hash match. It does not credit application reopen, lens/30↔60 transitions, or unsupported burst contracts. R5's clean 2L4-A01 600 s RAW gate is reusable only with matching artifacts.

## Resume sequence

1. Reestablish either handset SSH endpoint. Recheck boot ID, kernel, exact module/firmware/provider/ISP hashes, camera ownership, rollback, thermal/CMA and free space.
2. Cross compile the changed ISP natively using `shell/nuxel-camera-portal/install-camera-provider.sh` build environment; fix compiler/runtime errors. Build and install the changed rawcap.
3. Use a guarded exclusive camera window to measure opt-in GPU MemFd at 30 fps first, then 60 fps source and software encoder; compare exact stage counters, frames, unique samples and latency. Keep the 30 fps guard until sustained encoded cadence passes.
4. Derive A06 VC1 emitted height through bounded receiver diagnostics. Correct only the evidenced contract; qualify 1/8/30/120/300, cycles, 60 s and regressions.
5. Run missing RAW matrix gates by sensor with the tracked runner. Record receiver counters, cleanup, transitions and applications separately. Restore normal provider and disabled high-load gates after each window.

No R7 physical BAM, 1080p60 recording qualification, 60/60 streamability, or complete RAW matrix is claimed at this checkpoint (`3M3-A06` had bounded physical RAW first light but remains PARTIAL until the interrupted endurance/lifecycle gates are re-run). 3M3-A06 is PARTIAL: it physically delivered bounded 1/8/30/120/300 RAW captures with zero receiver/DMA/steady gaps; first light/endurance/lifecycle remain open after the transport resets. Final live state is the safe R6 baseline (`rear_main_60=N`, `maximum_modes=N`, `rear_tele=Y` under the guarded policy), provider/runtime active, no high-load worker.
