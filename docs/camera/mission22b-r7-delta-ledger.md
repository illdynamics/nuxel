# M22B R7 execution ledger

## Recovery and disposition

- Start: local/remote/PR #148 head `f2216648a5bc9db8119542e396c7021e4fa44445`, branch `cs/camageddon-m22b-final`; PR open, two R6 checks successful.
- Pre-existing unrelated worktree changes: deleted `22b-onyx-maximum-overdrive-online-finisher.md`, modified `mission22-ordered-register-audit.{json,md}`, untracked owner prompts and `pwn/mfc-fw-out/mfc_fw.bin`. Do not stage or modify them.
- R6 installed baseline was boot `7e55a02b-a982-493d-a48b-a32976b4ed99`, kernel `4.14.253-g73727632c863-dirty`, CIS `c329e07d…`, CSIS `29bd4fcd…`, ISP `216c862d…`. These are **last observed**, not R7 live measurements.
- Both ZeroTier `10.11.12.99:22` and documented USB SSH `10.100.10.1:2022` timed out during R7. Live boot, artifacts, lease, thermal/CMA, and free space could not be rechecked. Host worktree had 4.6 GiB free.
- Offline artifacts: changed ISP source SHA-256 `66903accf12f94eceb041777f1386d34d060923aeda47a099fbf2224c8d0a220`; AArch64 rawcap binary built at `/tmp/camera-rawcap-r7` SHA-256 `8ed093a4dc4966c1d121a328bff6738e5c2436b467d6067883b66a36ab9a8a55`; matrix runner SHA-256 `0c0856e86a3c1f7984d84013abf7986caecd4b8cfe4493f35edcec0fb390f47b`.

## Implemented offline, pending physical gates

| Work | Source | Verification | Remaining physical gate |
| --- | --- | --- | --- |
| Opt-in GPU to MemFd NV12 readback using a dedicated private render target, GPU completion wait, DMA-BUF CPU sync, pitched-plane copy, and existing bounded V4L2 ownership | `shell/nuxel-camera-portal/nuxel-isp.c`; `NUXEL_GPU_MEMFD=1` with `--dmabuf` | Source review only: handset PipeWire/EGL headers and runtime unavailable to compile/measure | Native build, guarded deployment, 30 fps regression, GPU/MemFd 60 fps stage measurements, encoder and lifecycle/endurance; retain 30 fps guard |
| RAW uniqueness counter for first 64 sampled frame hashes | `tools/s10plus/camera-rawcap.c` | AArch64 cross compile passed | Deploy rawcap and compare distinct physical frames |
| Resumable per-mode RAW gate runner; imports R5 historical gates only when exact CIS/CSIS and five firmware hashes match, records compact JSONL results and live resources | `tools/s10plus/mission22-raw-matrix.py` | Python syntax check, offline plan and artifact reuse checks passed | Run on handset under exclusive handover, explicit live nodes and authorized module gates; transitions remain separately controlled |

Offline verification: AArch64 `camera-rawcap.c` cross compile passed; seven existing synthetic still-output tests passed; matrix parser/identity smoke checks passed; `git diff --check` passed. Native ISP compilation is pending device access because PipeWire/EGL development headers are installed on the handset, not the host.

## Telephoto

3M3-A06 remains FAIL. R4 §10.5 reports VC1 VRESOL mismatch at receiver setting 96x704; zero-tail experiment produces HRESOL mismatch. `s5k-cis.c` contains the vendor 96x704 mode row. Neither observation establishes the emitted VC1 line count. No blind receiver or setfile edit was made. Next action is a bounded packet/receiver line-count diagnostic on the handset, then a source-backed correction and affected-artifact build.

## Matrix

The R5 ledger lists five baseline modes, 54 partial candidates, one failed A06 and one source-gated enumeration-only A00. Most ordinary candidate RAW 1/8/30/120/300, ten cycles, and 60 s gates are cited from R4 §10.7. The runner credits those only after live CIS/CSIS hash match. It does not credit application reopen, lens/30↔60 transitions, or unsupported burst contracts. R5's clean 2L4-A01 600 s RAW gate is reusable only with matching artifacts.

## Resume sequence

1. Reestablish either handset SSH endpoint. Recheck boot ID, kernel, exact module/firmware/provider/ISP hashes, camera ownership, rollback, thermal/CMA and free space.
2. Cross compile the changed ISP natively using `shell/nuxel-camera-portal/install-camera-provider.sh` build environment; fix compiler/runtime errors. Build and install the changed rawcap.
3. Use a guarded exclusive camera window to measure opt-in GPU MemFd at 30 fps first, then 60 fps source and software encoder; compare exact stage counters, frames, unique samples and latency. Keep the 30 fps guard until sustained encoded cadence passes.
4. Derive A06 VC1 emitted height through bounded receiver diagnostics. Correct only the evidenced contract; qualify 1/8/30/120/300, cycles, 60 s and regressions.
5. Run missing RAW matrix gates by sensor with the tracked runner. Record receiver counters, cleanup, transitions and applications separately. Restore normal provider and disabled high-load gates after each window.

No R7 physical BAM, 1080p60 qualification, 3M3-A06 first light, 60/60 streamability, or complete RAW matrix is claimed at this checkpoint.
