# NUXEL PERF18W — status (Operation ButterSmooth Immortal, v0.9.42-beta)

## DONE (schema-2 native generation, this session 2026-12-07)
- Reconcile: feature branch cs/perf18w-buttersmooth-final-qualification at 64f1d71d
  (2 commits on top of base main 0bf90aba); PR #108 exists (DRAFT). Device
  reachable root@10.11.12.99, v0.9.42-beta aarch64, no competing native build.
- Built schema-2 Phoc NATIVELY on S10+ against pinned wlroots 0.19.3@88a86985:
  sha256 74ada212..., BuildID 64ab3e59. All 7 patches apply with --fuzz=0.
  New phoc-render-cpu-readback.diff adds the cpu_readback renderer hook.
- Extended nuxel-surface-evidence.h: exact compositor/client /proc start ticks,
  fixed Home xdg-toplevel identity bit (app_id=="nuxel-pwa-host"), current
  imported DMA-BUF backing, and MEASURED (not null) cpu_readbacks + buffer_releases.
- Deployed phoc + nuxel-gpu-status transactionally (rollbacks:
  rollback-perf18w-schema2-20261207T132414Z, rollback-perf18w-instrumented-20261207T133531Z).
- Regression: 48 perf18d + 61 pwnage graphics/manifest + 4 JS + release-asset gate PASS.

## VERIFIED LIVE (Level 4, schema 2, fresh evidence)
- runtime_graphics_level 4; profile fully-accelerated; Mali-G76 MC12 (Panfrost);
  linux-dmabuf v3 (69 LINEAR formats); native DECON zero-copy output.
- Home: hundreds of DMA-BUF commits, 0 SHM, imported==dmabuf, cpu_readbacks 0.
- Three warm reboots pass (fresh boot_id each): 230/263/264 DMA-BUF, 0 SHM.

## REMAINING (owner-gated physical; recorded blocked, not passed)
- 2 owner-approved COLD boots.
- 100 secure lock/wake/unlock transitions (pattern/PIN auth).
- 1h representative endurance run.
- Stremio Parks&Rec 1080p playback (owner credentials/content), 30min.
- ACTION 05 full app matrix, ACTION 06 Stremio GTK4/WebKit6/libmpv ABI qualification.
- PR #108 ready/merge + release workflow + actual v0.9.42-beta publication.

## HONEST LIMITATIONS
- Exynos MFC hardware decode firmware-guarded (BLOCKED_GUARDED); no HW-decode claim.
- /usr/lib64/libEGL_mesa.so.0 symlink currently -> .nuxel-bak (stale from prior Mesa
  staging); runtime loads custom libEGL_mesa.so.0.0.0 (verified via /proc/PID/maps +
  renderer git-a5010bb447). Should be reconciled to canonical target before release.
- Unrelated pwnage52000 status-bar cellular FSM tests out of scope (pre-existing).
