# PERF18D implementation and acceptance

2026-12-05 continuation. Prior reports are historical, not acceptance evidence.
The audited branch was fetched at 69dcd7ae; no local code changes were present.
Owner prompt files were preserved. No kernel changes or flashes in this run.

- [x] Connect using verified SSH key; establish normal Nuxel baseline.
- [x] Verify actual baseline: kernel #5, Pixman, CPU bridge, Mali memory zero,
  WebKit processes stable for 9+ hours in SOFTWARE mode, 0 failed units,
  boot 27.792 seconds. GPU rendering is not established by this baseline.
- [x] Back up compatible userspace on phone and host outside repository;
  prepare checksum-validated rollback independent of Phoc (execution pending).
- [x] Correct cumulative pinned wlroots renderer device selection; preserve
  LINEAR-only dmabuf advertisement and ordinary DRM path.
- [x] Apply to pristine pinned 88a86985 and build on Fedora 43 aarch64 phone
  with canonical builder. Isolated Phoc probe starts; renderer proof pending.
- [x] Establish actual DPU20 layout from kernel source and vmlinux DWARF:
  window 200 bytes, config 1440, compression byte 193, HDR word 196.
  IDMA_SRC_WIDTH uses src.f_w; padded pitch must be described as pitch / 4.
- [x] Establish retire semantics: old buffers released before commit fence;
  new front remains owned until replacement completes. Release descriptors
  alias the commit fence and must also be closed. Early-off ioctls can return
  success without submitting: returned queue and release state must be checked.
- [ ] Build/test/deploy persistent swapchain, checked fences, event loop,
  genuine damage scheduling, atomic shared ownership and secure generations.
- [ ] Correct draw-and-readback stress test; run imports/reuse/presentation.
- [ ] Confirm producer completion (upstream GLES pass only glFlushes).
- [ ] Resolve remaining EGL failures and investigate actual panic evidence.
- [ ] Native DECON compositor backend and legitimate app buffer transport.
- [ ] Canonical source/build/deploy/services; release assets and diagnostics.
- [ ] Behavioral, packaging and existing graphics regression tests.
- [ ] Sustained hardware workload/security/performance tests and owner checks.
- [ ] Production-default promotion after acceptance; three normal reboots.
- [ ] Sanitized report, reviewed commits, push, actual PR against main.
- [ ] Resume authorized Stremio episode last; verify and leave playing.

FULL_SUCCESS has not been reached. No untested capability is marked passed.
