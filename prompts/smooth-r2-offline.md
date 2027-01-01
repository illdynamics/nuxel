# SMOOTHAGEDDON R2 — FINAL OFFLINE EXTERMINATOR

**FLASHBANG / SOL HIGH — ACTION ONLY — MAXIMUM OVERDRIVE**

Repository: `illdynamics/nuxel`  
Branch: `cs/daily-driver-gpu-zerocopy-dmabuf-memfd`  
Worktree: `~/x/nuxel-daily-driver-gpu-zerocopy-dmabuf-memfd`  
Existing draft PR: #146; R1 checkpoint `1d712ce252a4f30453da06de6d39f96edd7775f6`.  
Target: SM-G975F, beyond2lte, Exynos 9820, native Linux.

## 1. Mandate
Close every actionable offline qualification gap. Routine source edits, dependencies, isolated Linux builds, tests, packaging, commits, pushes and existing PR updates are pre-authorized. No routine approval requests, report-only exits or stopping at the first failure. Diagnose, fix, rerun and continue. No paid infrastructure without approval. No handset access, deployment, SSH to phone, reboot, TWRP, flashing, production release, force push, main merge or modification of other active worktrees. Zero Android userspace dependencies. Preserve untracked owner files including smooth.md. Checkpoint each coherent milestone. MFC and FIMG2D remain out of scope.

## 2. Recover authoritative R1 state
Read `docs/performance/SMOOTHAGEDDON-OFFLINE-LEDGER.md`, `SMOOTHAGEDDON-BUFFER-ARCHITECTURE.md`, and `SMOOTHAGEDDON-PHYSICAL-FINISHER.md`. Verify branch/PR parity and current main. R1 delivered seven commits, cached 320px Gallery still thumbnails, unchanged native statusbar repaint skip, `tools/performance/nuxel-smooth-sample.py`, negotiation/lifecycle regressions and CI wiring. Host suites passed; perf18d reported 49 passed and two skipped. Native builds and ARM64 artifacts explicitly BLOCKED. Camera source checkpoint `2acd3c8f` (M21 R9); verify current authoritative camera revision read-only. DMA-BUF, MemFd and media optimizations were JUSTIFIED, not newly implemented. Preserve this distinction.

## 3. Native ARM64 build and packaging — primary blocker
Locate the actual production build recipe for `nuxel-statusbar.c`, target sysroot, Wayland protocol generation, Cairo and other dependencies. Establish an isolated native aarch64 Linux VM or supported cross-build environment. Build and link the production statusbar with target-compatible dependencies. Build all other affected native targets where applicable. Verify ELF architecture, ABI, dynamic dependencies, symbols and packaging/install paths. Run target-compatible offline smoke tests, using headless Wayland or emulation where appropriate; label simulated GPU behavior honestly. Fix all actionable errors. Validate packaging of bridge `pwa_store.py`, `api.py`, `photos.js`, statusbar and diagnostics toolkit, including permissions and canonical/release payload parity. Generate checksummed deployable userspace artifacts and reproducible commands; do not deploy.

## 4. Regression hardening
Run `tests/smoothageddon/run-all.sh`, `tests/perf18d`, `test_still_thumbnails.py`, `test_media_thumbnails.py`, `test_shell_chrome.py`, `test_phone_ui_fixes.py`, `test_final_polish_run4.py`, `test_pwnage45000.py`, `test_release_assets.py` and live-payload release gate using actual repository paths. Investigate both perf18d skips and enable tests where offline infrastructure permits. Verify the reported pre-existing clock alarm failure in pwnage54000 and stale nuxel-session.sh release copy in pwnage60000 against clean main. Fix attributable failures; make minimal justified packaging corrections within scope, document unrelated baseline failures rather than masking them. Run relevant CI and record actual results. Use ASan/UBSan for affected native code where supported.

Exercise thumbnail cache bounds, invalidation, concurrent requests, malformed media, fallback, orientation and privacy; preserve video-helper contract. Verify statusbar signature covers every draw input, including resize, scale, theme, state changes and recovery, without missing updates. Test buffer negotiation, multi-plane layouts, invalid FDs, ownership, synchronization, backpressure, disconnect/restart, bounded pools, descriptor cleanup and privacy. Distinguish contract models from production-code tests; add real-path tests where feasible.

## 5. Remaining optimization dispositions
Investigate Gallery audio waveform caching and WebKitGTK 6.0 kbase patch port using actual source/version compatibility. Implement and qualify only demonstrably safe, useful improvements. Otherwise document exact technical reason for deferral. Do not force unsupported modifiers, direct scanout, explicit sync, undocumented WebKit switches or Flatpak GPU runtimes. Do not disable sandboxing or thermal protection. Preserve native DECON, Phoc/wlroots/Mesa, camera GPU Bayer/NV12 pipeline and honest DMA-BUF/MemFd/MJPEG fallback. MemFd is not automatically GPU zero-copy. No unnecessary kernel changes; R1 was userspace-only. Do not invent work merely to reach 100%.

## 6. Toolkit and integration
Validate `nuxel-smooth-sample.py` on supported offline fixtures: missing metrics remain null, frame-time percentiles, transport classification, FD/PSS/RSS, comparison, thermal and battery sampling. No private content or fabricated hardware metrics. Inspect current BOOTAGEDDON, CAMAGEDDON, USB-C, earpiece and telephony branches read-only; record exact revisions, packaging and service conflicts, preserve telephony responsiveness and camera privacy. Do not merge other branches. Update the combined regression checklist.

## 7. Physical finisher and delivery
Update existing physical finisher with validated userspace artifact hashes, exact deployment and rollback commands, baseline/candidate measurements, Home/scrolling/app transitions, Gallery, GTK/PWA, full HD video, camera, actual DMA-BUF and MemFd fallback verification, concurrent calls/audio under GPU load, screen-off, suspend/resume, thermal endurance, battery and long-running memory/FD stability. Require frame-time consistency and no unexplained regressions. No physical claims from host tests.

Commit and push incrementally; update existing PR #146 if authoritative; verify remote HEAD, PR parity and CI. Update all three existing documents with commands, exit codes, evidence, skips, remaining blockers and optimization dispositions. Do not commit unrelated owner files or huge generated artifacts.

## 8. Mandatory final gates
Report evidence for: NATIVE_BUILDS; ARM64_ARTIFACTS; USERSPACE_PACKAGING; REGRESSIONS; SKIP_DISPOSITION; BUFFER_LIFECYCLE; PRIVACY; CI; TOOLKIT; INTEGRATION; PHYSICAL_FINISHER; REMOTE_PARITY. Use PASS/FAIL/BLOCKED as appropriate. Report DMA-BUF/MemFd/media changes as IMPLEMENTED or JUSTIFIED accurately. Explicitly report MFC_IMPLEMENTATION_CHANGED=NO, FIMG2D_IMPLEMENTATION_CHANGED=NO, HANDSET_ACCESSED=NO, PHYSICAL_PERFORMANCE_QUALIFICATION=PENDING, and whether kernel flashing is required. Give exact commit, offline implementation and qualification %, overall estimate and BAM-O-METER. No 100% claim with actionable offline gaps. If unavoidable external blocker remains, document exact unblock instructions and preserve resumable checkpoint.

**BUILD THE ARM64 ARTIFACTS. CLOSE THE GAPS. MAKE NUXEL SMOOTH AS HELL. EXECUTE NOW.**
