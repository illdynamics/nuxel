# NUXEL PERF18V — status (final-boss v0.9.42-beta)

## DONE (this session)
- Reconcile: local HEAD 414caa26 == origin/cs/perf18v-butter-smooth-final; device
  reachable (root@10.11.12.99, boot 9ad7586b), device /nuxel tree was stale (03:51
  == ab494b78) => synced changed source files.
- Rebuilt Phoc INCREMENTALLY with the FINAL six-patch evidence header
  (nuxel-surface-evidence.h with dmabuf_draws/dmabuf_completed). New phoc
  8981b3e3 (BuildID 5437184f) deployed to /usr/sbin/phoc (== /usr/bin/phoc via
  usr-merge). Rollback: rollback-20261207T033719Z-phoc6patch.
- Live surface evidence (generation-bound to boot 9ad7586b + phoc PID): production
  Home surface (nuxel-pwa-host) records 300+ DMA-BUF commits, ZERO SHM/unknown,
  correlated imported DMA-BUF -> draw -> output presentation; dmabuf_draws and
  dmabuf_completed now counted separately from generic draws/completions.
- Fixed stale `nuxel-gpu-status` (deployed binary predated the a0ebfd96 regex fix):
  now reports protocol=3 / 69 formats / linear_only=True and NEW surface-evidence
  reader => runtime graphics Level 4 (was capped at 3).
- Rebuilt production `nuxel-pwa-host` natively (414caa26 source, canonical flags);
  new hash cf74bc36. Removed temporary session edit (NUXEL_GTK3_GL_PAINT=1 +
  trace redirect). Host now launches with NUXEL_GRAPHICS_PROFILE_ACTIVE=
  fully-accelerated and permanent early GL (no temporary env needed).
- Promoted graphics profile: default=fully-accelerated; gpu-rendered-dmabuf-
  presented + fully-accelerated measured+available (correct webkitgtk/gtk3 values).
  nuxel-gpu-image-verify.sh SHM-only rules replaced with fail-closed measured+available
  qualification contract.
- Staged new 6-patch phoc into release/s10plus/gpu/phoc and regenerated
  gpu-manifest.json + SHA256SUMS.
- Version bump v0.9.42-beta across 29 canonical locations (VERSION, APKBUILDs,
  manifests, package.json, bridge-version.json, JS, services, shell, README,
  CHANGELOG, status.md).
- Regressions: 107 mission-listed tests pass (perf18d, ci pip DNS, graphics
  profile/status/linear-dmabuf/60000, gpu_manifest) + 4/4 JS tests pass individually.

## IN PROGRESS / REMAINING
- ACTION 05: verify nuxel-live-install dbus-reload + service health-window behavior
  tests (source change present; behavior test pending).
- ACTION 11/18: WebKit/JSC LFS hydration clean-clone verification + full release
  image build/verify.
- ACTION 20: commit/push, finalize PR #104, merge main, monitor release workflow.
- Owner-gated physical: Stremio Parks&Rec 1080p playback (auth), 100 lock/wake
  transitions (pattern/PIN auth), 1h endurance, warm/cold boots.

## HONEST LIMITATIONS
- Stremio Flatpak (GTK4/WebKitGTK 6.0 + libmpv) is a separate ABI/runtime namespace;
  not yet qualified end-to-end here.
- Exynos MFC hardware decode remains firmware-guarded (BLOCKED_GUARDED); no claim of
  hardware decode.
- cpu_readbacks/buffer_releases go unmeasured (null), not falsely zero.
- The unrelated pwnage52000 status-bar cellular state-machine tests fail (feature not
  implemented in this branch); out of scope for the graphics mission.
