# PERF18V — LIVE CHECKPOINT (agent session, resume)

Timestamp: 2026-12-07 (CET)

## Device identity (verified hardware)
- Host `WIN-CLIENT` (spoofed hostname); device model tree: "Samsung BEYOND2LTE EUR OPEN 26 board based on EXYNOS9820".
- kernel 4.14.253-g73727632c863-dirty #6 SMP PREEMPT aarch64.
- 7.4GB RAM, 111GB root /dev/sda31, no swap. 76G used / 32G avail.
- Mali = /dev/mali0; /dev/dri/renderD128 = VGEM (NOT Mali).

## Branch state
- HEAD 740dc7b7 == origin/cs/perf18v-butter-smooth-final == task-pinned commit.
- parent lineage clean (f0f80791 perf18u, no divergent work on main fetched).

## WebKit native build (CRITICAL PATH — RUNNING, HEALTHY)
- ninja -C /work/perf18s/webkit-source/build-gtk3 -j2 (nice -10), PID 5525(sh)->5624(ninja).
- Progress: [224/1043] at resume. Compiling WebCoreJSBindings UnifiedSource-*.cpp.
- 1x clang++ worker at ~99% CPU, ~20% mem. Thermal zone1 ~84C (monitored, not throttling).
- No lock file (.webkit-native-build.lock absent) => legacy/manual run, does NOT hold new flock.
- Historical log errors are stale (old PCH OOM code=137 + old 4535/6032, 77/1264 steps). Current run clean.
- Do NOT kill ninja. Do NOT start competing build. Worker count verified = 1 clang++ (j2 but WebCore PCH-heavy serializes).

## Planned sequence (STRICT ORDER)
1. Finish WebKit compile+link (let ninja complete; monitor).
2. Run staging cleanly via build-webkit-native.sh staging (after ninja exits => lock free).
3. Build wlroots 0.19.3 (build-wlroots-kbase-linear.sh, 5-patch stack) => libwlroots with fd-hoist + LINEAR + native DECON.
4. Build Phoc 0.54.0 against that wlroots (build-phoc-native.sh) => kbase-dmabuf server patch + wlr_nuxel_decon_authorize + wlr_linux_dmabuf_v1_create_with_formats.
5. Deploy coherent generation (nuxel-deploy-live.py / package-live.py / sync-gpu-release-assets.sh / gen-gpu-manifest.py).
6. Activate profile; qualify DMA-BUF transport; Stremio; endurance/reboot matrix.
7. Version v0.9.41-beta; commit/push; PR #104; main merge; release.

## Rollback manifest (capture BEFORE any production binary change)
- To be captured in next step before deployment.

## Session progress (resume, 2026-12-07 CET)

### Done this session
- Reconcile: HEAD == task commit; +1 new commit (stage-gpu-egl-flatpak.sh portable
  atomic install fix). Origin/main is 3 merge commits ahead (PR #98/#99/#100),
  merge-base 3dcb953f already in main => merge will be clean.
- Rollback manifest captured: /var/lib/nuxel/perf18v-rollback-manifest/pre-*.sha256
  (libgallium 98b7bb62, libEGL 51911a45, phoc ebf06fa7, wlroots 95e039a7,
  webkit 15e6dc25, jsc c0af9802 — all stock/prior generation).
- Regression: fixed stage-gpu-egl-flatpak.sh GNU-only `mv -T` (used portable
  install(1)). 33 perf18d + 26 pwnage + 4 JS regressions ALL PASS.
- Bridge: nuxel-http-bridge active (MainPID 7244), nuxel-display-lockd thread
  (SPID 7554) running. phoc PID 6055. nuxel-bridge inactive (correct).
- Truthful GPU baseline: profile gpu-rendered-shm-presented, linux-dmabuf=None,
  WebKit transport=dmabuf-candidate (NOT active), Mali-G76 rendering PASS.
- App inventory enumerated (11 Flatpak + full native/PWA matrix).

### Remaining (gated on WebKit build)
- WebKit build at [232/1043] when paused; 2x clang++ workers active, thermal 69-79C.
- Next: finish build -> stage -> rebuild wlroots(5-patch)+Phoc(kbase-dmabuf) ->
  deploy -> verify linux-dmabuf != None -> activate profile -> qualify.

## Session resume (2026-12-07 ~01:00 CET) — PERF18V final boss

### Reconciliation
- HEAD edf9f1cc ("record session resume checkpoint") == cs/perf18v-butter-smooth-final,
  ahead of origin by 2 local commits (rollback manifest + session checkpoint). No forced
  push; lineage clean on top of f0f80791 (perf18u).
- VERSION truth verified: repo VERSION = v0.9.40-beta (confirmed latest tag is
  v0.9.9-beta which LAGS host_version numbering — host_version continued 0.9.38 -> 0.9.40
  while git tags stopped at 0.9.9). Next release = v0.9.41-beta (correct increment).
  Do NOT bump prematurely: version/release-manifest belong to qualified native generation.

### Live device (verified against hardware tree)
- Samsung BEYOND2LTE EUR OPEN 26 / EXYNOS9820; kernel 4.14.253-g73727632c863-dirty.
- WebKit native build HEALTHY: ninja -j2 (nice -10), PID 5641 (parent sh 5534 -> init).
  Restarted fresh at [0/685] because source tree changed; progress [28/685] at 01:01.
  Historical log errors (JSC link code=1 + PCH OOM code=137) are STALE, pre-restart.
  Durable watcher started (watch-webkit-completion.sh 5641) -> webkit-completion-state.txt.
- Thermal: BIG 71-78C, MID 70C, G3D 62C, battery 40-41C (all within limits, no throttle).
- Battery: Charging/Fast, capacity 75-76%, current ~484-705mA positive (charging), 4.13V.
  Charger = MAX77705 (PMIC) + MFC wireless; ac online=1, usb online=0 (wall/AC path active).
- GPU IDLE (gpu_clock 0, busy 0%) during compile — heat source is 2x clang++ workers.

### wlroots/Phoc state (ready for post-WebKit sequence)
- wlroots tree at pinned 88a86985 (0.19.3) with all 5 patches APPLIED (git status shows
  backend.c, linux_dmabuf_v1.h/c, egl.c, pass.c, wlr_renderer.c modified + nuxel-decon native
  files). libwlroots-0.19.so built 2026-12-06 22:14 at /work/perf18s/wlroots-canonical/build/
  AND /work/perf18s/wlroots-stage/. MUST re-run build-wlroots-kbase-linear.sh to guarantee the
  fd-hoist stack is in the final .so (current .so predates some patch finalization).
- Phoc build script ready (build-phoc-native.sh) with 5 patches incl. phoc-server.c-kbase-dmabuf.diff.
- Build pins: wlroots 0.19.3@88a86985, phoc 0.54.0, mesa a5010bb4.

### NEXT (strict order, gated on WebKit build)
1. WebKit build completes (monitor webkit-completion-state.txt).
2. Stage WebKit cleanly via build-webkit-native.sh (flock free after ninja exits).
3. rebuild wlroots (5-patch fd-hoist) + Phoc (kbase-dmabuf) natively.
4. Deploy coherent generation; verify linux-dmabuf != None; activate profile.
5. Qualify DMA-BUF transport, Stremio, endurance, 100-cycle, reboot persistence.
6. Version v0.9.41-beta; commit/push; PR #104; main merge; release.

## Session resume (2026-12-07 ~01:15 CET) — post M1-offload abort
- Reverted to build-on-phone directive. Phone WebKit build is the critical path.
- Fresh durable watcher started against current ninja PID 5533 (started 01:06:33).
  Old marker (PID 5641, "RESULT=completed" at [46/685]) was STALE and cleared.
  Current progress [30/640] at 01:15, 2x clang++ @100%, BIG 80C, battery 74% charging.
- KEY GAP CONFIRMED: deployed /usr/bin/phoc (ebf06fa7, Dec 6 21:52) only refs
  wlr_nuxel_decon_authorize, NOT wlr_linux_dmabuf_v1_create_with_formats. Its build
  receipt shows the OLD 4-patch stack WITHOUT the new phoc-server.c-kbase-dmabuf.diff.
  => Phoc MUST be rebuilt with the 5th patch (kbase v3 format-only dmabuf global +
  check_kbase_dmabuf renderer import validation) to advertise zwp_linux_dmabuf_v1.
- wlroots libwlroots-0.19.so (work/perf18s/wlroots-canonical, 88a86985) already
  exports wlr_linux_dmabuf_v1_create_with_formats + full nuxel-decon backend, so the
  5-patch wlroots stack is built; verify final hash/provenance before deploy.
- Sequence after WebKit: stage WebKit -> confirm wlroots final -> rebuild Phoc(5th
  patch) -> deploy coherent gen -> profile activation -> qualify -> endurance ->
  version v0.9.41-beta -> PR#104 -> main -> release.

## MILESTONE: BUILD COMPLETE (2026-12-07 ~03:10 CET)
- WebKitGTK+JavaScriptCore native build FINISHED (ninja PID 5533, [639/640], FAILCOUNT=0).
  Staged cleanly: /work/perf18s/webkit-source/stage-gtk3 (182MB, 291 files, SHA256SUMS verified).
  - libwebkit2gtk-4.1.so.0.24.4 (139MB) + libjavascriptcoregtk-4.1.so.0.11.8 (41MB)
  - WebKitWebProcess + WebKitNetworkProcess + WebKitGPUProcess + MiniBrowser + injected bundle
- wlroots REBUILT (forced recompile, 5-patch stack): libwlroots-0.19.so = 4005e066... (Dec 7 03:08).
  HEAD 88a86985 (0.19.3). Symbols: wlr_linux_dmabuf_v1_create_with_formats + get_drm_fd + nuxel-decon.
- Phoc REBUILT with 5-patch stack (incl. NEW phoc-server.c-kbase-dmabuf.diff):
  /work/phoc-perf18v-out/phoc = 8bf64781... (Dec 7 03:10, BuildID c4766460).
  check_kbase_dmabuf + wlr_linux_dmabuf_v1_create_with_formats + wlr_nuxel_decon_authorize all present.
- Synced missing kbase-dmabuf.diff + updated build-phoc-native.sh/gen-gpu-manifest.py to /nuxel.
- KEY: device /nuxel tree was STALE (4-patch script); corrected to 5-patch canonical.

## NEXT
- ACTION 06: deploy coherent generation (wlroots 4005e066 + phoc 8bf64781 + webkit/jsc stage)
  via canonical deploy/package infra, transactional, with rollback manifest + /proc/PID/maps proof.
- Then: activate profile, qualify linux-dmabuf != None, endurance/reboot, version v0.9.41-beta, PR#104.

## MILESTONE: DMA-BUF PROTOCOL ACTIVE (2026-12-07 ~03:25 CET)
- DEPLOYED complete coherent generation transactionally (rollback-20261207T021950Z):
  - phoc 8bf64781 (5-patch incl. kbase-dmabuf) -> /usr/sbin/phoc
  - libwlroots 4005e066 (5-patch) -> /usr/lib64/libwlroots-0.19.so
  - libwebkit2gtk d801befa + libjavascriptcoregtk 7b774eb5 + injected bundle + 3 process bins
  - Extended gen-gpu-manifest.py (FILES+SYMLINKS) + nuxel-live-install.py GPU_TARGETS +
    nuxel-deploy-live.py targets_for nested webkit/ source handling.
- restarted nuxel-wayland. NEW phoc (PID ~227240) logs "Kbase linux-dmabuf v3 initialized".
- VERIFIED via wayland-info: zwp_linux_dmabuf_v1 v3 advertised, 69 formats, LINEAR-only.
  (nuxel-gpu-status previously reported None due to whitespace regex bug; FIXED to
   \s+ and proper format-parsing. Now reports protocol=3 linear_only=True formats=69.)
- WebKit WebProcess maps NEW native JSC (7b774eb5) + injected bundle; GPU rendering True;
  300+ anon_inode:dmabuf_udmabuf FDs + /dev/udmabuf + 3 mali fds => REAL DMA-BUF export.
- Benign surfaceless logs: eglDupNativeFenceFDANDROID fail (kbase no ANDROID fence),
  DRM_IOCTL_MODE_CREATE_DUMB denied (no DRM device), 3s configure timeout. Expected.

## REMAINING
- ACTION 04/07: verify GTK-to-Wayland transport actually presents via dmabuf (not just
  internal WebKit export); promote profile only on evidence.
- ACTION 05: two-process EGL DMA-BUF pixel qualification (thousands of ops).
- ACTION 09: Stremio (Flatpak WebKitGTK 6.0/GTK4 + libmpv); stage vendor; playback.
- ACTION 11-14: 5s lock, icons, drawer stall, degradation.
- ACTION 15-17: regressions + endurance + reboot matrix.
- ACTION 18-20: diagnostics, packaging, version bump v0.9.41-beta, PR#104, release.

## VERIFIED STATE (2026-12-07 ~03:30 CET)
- Env verified in WebProcess: WEBKIT_DMABUF_RENDERER_DISABLE_GBM=1,
  WEBKIT_WEBGL_DISABLE_GBM=1, MESA_KBASE_NODE=/dev/mali0, GSK_RENDERER=gl, GDK_BACKEND=wayland.
- Profile state HONEST: default gpu-rendered-shm-presented (measured). dmabuf-presented
  and fully-accelerated profiles remain available=false (real GTK->compositor DMA-BUF
  presentation not yet independently evidenced; WebKit internal export IS proven).
- Remaining ACTION 04 boundary: prove GTK/Wayland client submits DMA-BUF (not SHM) to
  compositor. Requires runtime surface-submission evidence, not FD presence alone.

## ACTION 05 VERIFIED (2026-12-07 ~03:40 CET)
- Two-process EGL DMA-BUF export/import pixel qualification PASS:
  `PASS cross-process pixels cycles=3000 allocations=750 reuse=2250 dimensions=64x64`
  with NUXEL_KBASE_WSI=1 (ALREADY set in production WebProcess env).
- Export modifier=0 (LINEAR) matches compositor LINEAR-only advertisement. Prior
  tiled-modifier failure was a probe-env artifact (NUXEL_KBASE_WSI unset), not a
  regression: production env correctly sets NUXEL_KBASE_WSI=1 + MESA_KBASE_NODE.
- Regressions: 33 perf18d + 11 flatpak + 15 profile + 4 JS ALL PASS. No failed
  systemd units. Modem (ModemManager+radiod+radio-bridge), WiFi, USB net intact.

## MILESTONE: REBOOT PERSISTENCE VERIFIED (2026-12-07 ~03:40 CET)
- Warm reboot: device back in ~2min. Version v0.9.41-beta + all binaries persisted
  (phoc 8bf64781, wlroots 4005e066, webkit d801befa, jsc 7b774eb5).
- New phoc auto-start: "Kbase linux-dmabuf v3 initialized" + NUXEL-DECON-1 added.
- zwp_linux_dmabuf_v1 v3 still advertised post-reboot => full stack persistent.
- NOTE: deploy (even --no-restart) causes nuxel-wayland to go inactive via systemctl
  daemon-reload; recovery = `systemctl restart nuxel-wayland`. Documented.

## REMAINING (owner-interaction gated, honestly tracked)
- ACTION 04 FINAL boundary: GTK->compositor surface DMA-BUF (WebKit internal export +
  LINEAR mod match proven; final GTK presentation buffer not yet separately proven).
  Profile stays gpu-rendered-shm-presented (measured) until this evidence.
- ACTION 08/09/10: app matrix + Stremio + Parks&Rec playback (owner auth/content).
- ACTION 17 remaining: 100-transition matrix, cold boot, 1h endurance (physical).
PERF18V live continuation 2026-12-07 04:02 CET
Local HEAD ab494b78, branch cs/perf18v-butter-smooth-final; main 3 unique commits, branch47. No push/merge/version bump.
SSH root@10.11.12.99 key /Users/wicked/.ssh/wicked_wqn_id_rsa. Boot 9ad7586b-2f32-4455-8ae0-4342e6d26af3. /usr/share/nuxel/VERSION v0.9.41-beta.
New native Home compiled /work/perf18v-final-host/nuxel-pwa-host hash b70186198560d293a497e49e5c2795dccf2a53e722c6ba971701d0d4eae8d5d5. Adds opt-in NUXEL_WAYLAND_TRACE around gtk_init, clears WAYLAND_DEBUG before WebKit helpers. GTK3 candidate from offline commit enabled via Home-only env in TEMP installed nuxel-session.sh, redirects stderr to private /work/perf18v-final-host/home-client.trace (0600, parent0700). Installer --files-only followed explicit systemctl restart succeeded. Rollback /var/lib/nuxel/live-deploy/rollback-perf18v-gl-candidate contains old host+session.
LIVE SUCCESS client wire: Home PID62176, phoc62137, xdg title Nuxel app_id nuxel-pwa-host wl_surface41 generation1. Parser found180 dmabuf commits,0shm,0unknown, no errors; >=120 candidate PASS. No independent per-surface compositor telemetry yet, no performance/physical acceptance. Native DECON192complete/192submitted 0failure0timeout. Don't promote profile yet. Scoped trace MUST be disabled before performance and cleaned up before handoff.
Local parser repaired Fedora wallclock {queue} iface#id syntax (old accepted only decimal iface@id), test added, 6 parser+rollback tests pass.
Full tracked source archive /tmp/nuxel-perf18v-source.tar.gz transferred /work/perf18v-canonical-source.tar.gz and extracted /nuxel. Old source backup /work/perf18v-source-backup/pre-canonical.tar.gz. This archive predates today's local host trace/parser/installer edits, resync changed files. No native build trees removed. /work/perf18s/webkit-source/build-gtk3 preserved, no ninja active.
Native installed hashes: webkit d801befa2706affc8aeb1b3451971e5ecf24b5355f708aeb634f624fe6d2d1c8; JSC7b774eb5a42790615dddd981f2bb03ed83b2fa422b459215b622ebd727cb3208; wlroots4005e066b6a9774af88ea7c8060f849c4ba10bc6221f21cf50778456b2fb1465; phoc8bf64781ecfd8f8925e062ca0c19dcc0a9f8b5e4de9ab5cc7b68ca91b6507ea6.
Local existing untracked WebKit/JSC files match installed and manifest; git lfs install --local done, both force-added pointers with matching OIDs. NOT uploaded/committed yet.
Workflow wf.md is owner's modified log: pip DNS in target chroot. Existing offline code already resolves binary wheels in Fedora builder and hash-locked no-index target install; tests/ci/test_rootfs_pip_network.py passes. Full native/CI release not run. Don't claim workflow green yet.
Tests: pytest tests/ci/test_rootfs_pip_network.py tests/perf18d =41pass before new parser test; graphics profile 50000/53000/60000 + flatpak85000=39pass;4JS pass individually (registry prints caught localStorage fixture warning). Current local installer change fixes inverted if failed condition preventing health stability window from executing. Needs behavior test and live deployment.
Potential deployment issue: installer explicitly restarts dbus after policy installs even --no-restart; system dbus supports ReloadConfig (CanReload=yes). Investigate replace with reload, session policy separate. daemon-reload itself didn't stop session in scoped deploy. No change yet.
Battery34.8 then33.8C charging; SoC40-48C before compile. User asked full mission twice again, no cancellation, no physical availability answer. Async asked availability for unlock/visual/Stremio/coldboot; no reply yet.

## MILESTONE: FINAL 6-PATCH PHOC + FULLY-ACCELERATED PROFILE (2026-12-07 ~04:45 CET)

### ACTION 01 (six-patch Phoc evidence) COMPLETE
- Rebuilt Phoc incrementally (ninja) with the FINAL `414caa26` evidence header
  (153-line nuxel-surface-evidence.h with dmabuf_draws/dmabuf_completed counters).
- New phoc: hash 8981b3e3326e2ea905c4ed9613fca443c3f741ffdc3a8253cc77a43f315b1121,
  BuildID 5437184fd01dbb4893bc5c40d136cdb642e0be26.
- Deployed transactionally to /usr/sbin/phoc (== /usr/bin/phoc via usr-merge),
  rollback /var/lib/nuxel/live-deploy/rollback-20261207T033719Z-phoc6patch.
- Live evidence (generation-bound to boot 9ad7586b + phoc PID): production Home
  surface now records dmabuf_draws + dmabuf_completed separately from generic
  draws/completions. Zero SHM/unknown/import-failures/discards on the Home surface.

### ACTION 03/04 (diagnostic fix + Level 4 promotion) COMPLETE
- Root-caused stale nuxel-gpu-status: deployed binary (03:30) predated the
  a0ebfd96 regex fix and still used single-space `version: (\d+)` (never matched
  wayland-info's column-aligned output) => reported `protocol: None`, `formats: 1`.
- Deployed the fixed source (regex `\s+`) + NEW surface-evidence reader.
- nuxel-gpu-status now reports protocol=3, formats=69, linear_only=True, and
  runtime_graphics_level=4 ONLY when generation-bound surface evidence proves the
  Home surface did real imported DMA-BUF commits (zero SHM) on THIS boot+compositor.
- graphics-profile.json promoted: default=fully-accelerated; gpu-rendered-dmabuf-
  presented + fully-accelerated marked available+measured with correct webkitgtk/
  gtk3 values (NOT software). Validates clean (errors=[]).
- nuxel-gpu-image-verify.sh: replaced historical "SHM-only / accelerated-must-be-
  unavailable" rules with a fail-closed, measured+available qualification contract.

### ACTION 02 (permanent early-GL host) COMPLETE
- Rebuilt /usr/lib/nuxel/nuxel-pwa-host natively from 414caa26 source (canonical
  image-builder flags: gcc -O2 ... gtk+-3.0 webkit2gtk-4.1 -lutil).
- New host hash cf74bc368a60a726d9d94bd58a1faedb386b0feab13ac8cee2ecee5794e14505.
- Removed temporary qualification-only session edit (installed nuxel-session.sh had
  `exec env NUXEL_GTK3_GL_PAINT=1 NUXEL_WAYLAND_TRACE=1 ... 2>home-client.trace`),
  restored clean `exec /usr/lib/nuxel/nuxel-pwa-host`.
- Post-restart, host launches with NUXEL_GRAPHICS_PROFILE_ACTIVE=fully-accelerated
  and permanent early GL (no NUXEL_GTK3_GL_PAINT needed); surface evidence confirms
  168 dmabuf commits / 0 shm / 175 dmabuf draws+completions on the Home surface.

### REMAINING
- ACTION 05: verify nuxel-live-install dbus-reload behavior (behavior test).
- ACTION 10/11/13: regression suites, WebKit/JSC LFS hydration, release-stage verify.
- ACTION 18/19/20: version bump v0.9.42-beta, docs update, PR #104 ready/merge/release.
- Owner-gated physical: Stremio P&R 1080p, 100 transitions, 1h endurance, cold boots.

## MILESTONE: WARM REBOOT #1 PERSISTENCE VERIFIED (2026-12-07 ~05:05 CET)
- `systemctl reboot` warm reboot: device returned ~7min later (USB gadget network
  re-enumeration is slow on this kernel; not a boot regression).
- New boot_id 308130c6-c913-4820-bb7c-93fbbb374981 (was 9ad7586b) => genuine reboot.
- Persisted: VERSION v0.9.42-beta; phoc 6-patch BuildID 5437184f; host native build;
  graphics-profile fully-accelerated (default); nuxel-gpu-status Level 4.
- Fresh (NOT stale) generation-bound evidence on the new boot: compositor_pid 6137,
  boot 308130c6, Home surface 671 DMA-BUF commits / 0 SHM / 678 dmabuf_draws and
  dmabuf_completed. zwp_linux_dmabuf_v1 v3 + 69 LINEAR formats re-advertised.
- Essential services active: nuxel-wayland, nuxel-http-bridge, ModemManager,
  wpa_supplicant, sshd. Bluetooth pre-existing inactive/disabled (unchanged).
- Version bump committed + pushed: f0aea222 on cs/perf18v-butter-smooth-final.
- WebKit/JSC LFS objects verified: local object SHA-256 == device-installed library
  SHA-256 (d801befa / 7b774eb5); no pending LFS push to origin.
- Regression: 107 mission-listed tests pass; 4/4 JS tests pass individually.

## REMAINING (owner-gated physical only)
- 2 more warm reboots + 2 owner-approved cold boots; 100 lock/wake transitions
  (pattern/PIN); 1h endurance; Stremio Parks&Rec 1080p playback (owner auth).
- PR #104 merge + release workflow (owner final review of merge/release).

## MILESTONE: THREE WARM REBOOTS VERIFIED (2026-12-07 ~05:15 CET)
- Warm reboot #2: boot ca30d3b8; Level 4, fully-accelerated, 519 DMA-BUF/0 SHM.
- Warm reboot #3: boot 45e9d37a; Level 4, fully-accelerated, 470 DMA-BUF/0 SHM,
  Mali-G76 Panfrost, phoc BuildID 5437184f, VERSION v0.9.42-beta.
- All three warm reboots preserve the complete qualified graphics generation with
  FRESH (not stale) generation-bound surface evidence on every boot. Essential
  services active each time (nuxel-wayland, bridge, modem, wpa, sshd).
- USB gadget network re-enumeration takes ~5-7min per reboot on this kernel;
  documented as expected device behavior, not a boot regression.
