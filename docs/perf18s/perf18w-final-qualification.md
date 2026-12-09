# PERF18W — Persistent ButterSmooth qualification / v0.9.42-beta
Base main 0bf90aba includes merged PR104 and Book Player PR106. Do not redo proven Home architecture. Reported warm boots: 671+519+470 DMA-BUF commits, zero SHM. 3000 pixel coherence cycles passed. Four levels implemented for Home, not every app or workload. CPU readbacks/release telemetry remains unknown.

Offline changes: strict Home PID identity (no unrelated-client fallback), current boot + fresh monotonic sample, starttime age check, explicit DMA-BUF draw/completion counters and consistent compositor/output identity, correct transport summary, synchronized status mirror and manifest hash; four missed version fields corrected; release preflight follows selected source (manual tag checkout first), early LFS hydration/checksum gate; misleading fixed version test label corrected. No native build or hardware test performed. Exact process start ticks, surface role/app ID, executable hashes and per-frame CPU readback/release measurements still require native producer instrumentation and qualification. Do not weaken the new gates when testing under sandboxed bridge permissions.

## Mandatory action sequence
1. Fetch feature branch, reconcile current main and live /nuxel; preserve existing native build tree and known-good rollback. Native build all affected components on physical S10+, deploy every changed runtime artifact via canonical scripts. Do not rebuild unaffected WebKit from scratch. Verify source/installed/maps hashes; retain recovery and secure lockscreen.
2. Run new runtime-evidence regressions plus all applicable Python/JS and full release-asset gate. Validate status via CLI AND actual bridge/DevMgmt/Performance Center. If process identity inaccessible, solve scoped read-only telemetry permissions; never fake success. Add exact producer/client start ticks and role identity to evidence if needed; recompile Phoc, update provenance only after actual native build. No CPU readback/release claims without instrumentation. Runtime path detection is not endurance proof. Verify idle/wake/reboot and fallback.
3. Prove real Home dynamic content >=120 DMA-BUF commits per qualification window, no SHM/unknown/import failures; correlate client, GPU import/draw and DECON completion, inspect real readback/copy path. Measure frame pacing, memory/FD/BO stability, fix drawer stalls/icons/lock races. Run 100 secure lock/wake/unlock transitions, 1h representative endurance, three warm reboots for changed generation and two owner-approved cold boots. Preserve Wi-Fi/LTE/IMS/audio/USB/Book Player/other existing functions. Record actual data, not estimates.
4. Qualify all installed apps by toolkit/runtime and surface identity, not blanket SHM ban. Stremio Flatpak GTK4/WebKit6/libmpv is separate from Home GTK3/WebKit4.1. Use canonical launcher/renderer policy, correct runtime-compatible Mesa vendor, real GPU/video surface/decoder evidence. Fix applicable defects natively; no sandbox disabling or unsafe MFC firmware bypass. Owner enters account credentials directly; play legally available Parks and Recreation episode at verified 1080p for >=30min, measure drops/A-V sync/decoder/buffering/frame pacing/thermal and switch/seek/pause/resume/reopen/reboot. Final live acceptance should end with real smooth playback. If unavailable, record blocked, not pass.
5. VERSION already v0.9.42-beta. Retain requested version while no published release/tag conflicts; complete canonical lockstep, tests and docs. Confirm LFS actual objects hydrated in clean clone, fresh rootfs includes exact WebKit/JSC/Phoc generation and SONAMEs, complete image and live payload verification, actual D-Bus reload/rollback behavior. Previous release failed version gate; do not rerun old commit as fix. Reconcile other concurrent PRs, rerun affected tests, deploy final versioned generation, commit/push feature branch, finalize PR only after acceptance, merge main, verify actual release run/tag/assets/checksums. If version now published, do not overwrite immutable tag; report conflict and use next approved version. No premature 100% report.


## Schema 2 producer follow-up (required native build)
The native Phoc evidence header now captures exact compositor/client /proc start ticks at tracking time, identifies the Home xdg-toplevel with a fixed identity bit (no app strings/titles), and reports whether the current surface buffer is an imported DMA-BUF. The reader rejects old schema 1, missing role, mismatched start ticks and a non-DMA current buffer. Deploy Phoc and the status helper together; Level 3 until new evidence appears is intentional. The pinned Phoc archive API still needs native compilation validation. **Do not regenerate the Phoc source/ELF provenance from the old binary**: the committed Phoc asset and its recorded source hash remain the previous six-patch binary until Codex rebuilds and stages the actual schema-2 executable. Manifest regeneration and clean release preflight are mandatory after rebuild.

Flatpak vendor staging now uses actual same-filesystem os.replace for complete files, plus a regression fixture keeping the old opened inode intact. Stop consumers before replacement: per-file atomic renames are not a multi-file atomic transaction. Verify scoped deployment, staged runtime ABI and both launch paths on the device.

## LIVE QUALIFICATION RESULTS (schema-2 generation, native build on S10+)

Native build timestamp: 2026-12-07 ~13:33 CET, on the physical S10+ (/dev/mali0).

**Schema-2 Phoc (7-patch stack + instrumented evidence header):**
- phoc sha256 `74ada2124677c6d59699c26433d43500ccb189ec77ac1b56682e0d2ec5480daf`
- BuildID `64ab3e59bcc3fddcfb81385491a94f76986179e6`
- All 6 original patches + new `phoc-render-cpu-readback.diff` apply with `--fuzz=0`.
- Verified against pinned wlroots 0.19.3 (`wlr_xdg_toplevel_try_from_wlr_surface`
  exists and matches the call site; `app_id` field present in `wlr_xdg_toplevel`).
- Symbols verified: `wlr_nuxel_decon_authorize`, `wlr_linux_dmabuf_v1_create_with_formats`,
  plus `nuxel_evidence_cpu_readback` / `nuxel_evidence_release` / `nuxel_evidence_draw`.

**cpu_readbacks / buffer_releases instrumentation (actions 02):**
- `cpu_readbacks` counts `wlr_texture_read_pixels` (screencopy/export GPU->CPU download)
  via a real renderer hook in render.c. Qualified Home path measures `0`.
- `buffer_releases` counts `wlr_buffer.events.release` (consumer done, producer reuse)
  via a bounded listener attached to each imported DMA-BUF. Measures steady reuse.

**Runtime evidence (fresh, generation-bound, after every reboot):**
- schema 2, exact `compositor_start_ticks` + per-surface `client_start_ticks` + fixed
  `home_toplevel` bit (app_id == "nuxel-pwa-host", verified live via Wayland wire trace).
- Home surface: hundreds of DMA-BUF commits, `imported_commits == dmabuf_commits`,
  zero SHM/unknown/import-failures, `current_imported_dmabuf == true`.
- runtime_graphics_level == 4 (same compositor pid across surface evidence and output).

**Three warm reboots passed (fresh evidence on each new boot_id):**
- boot 023c6eed: level 4, 230 DMA-BUF/0 SHM, cpu_readbacks 0
- boot e9dccd9b: level 4, 263 DMA-BUF/0 SHM, cpu_readbacks 0
- boot 7633c4dd: level 4, 264 DMA-BUF/0 SHM, cpu_readbacks 0, Mali-G76 MC12 (Panfrost)

**Regressions:** 48 perf18d + 61 pwnage graphics/profile/manifest + 4 JS + release-asset
gate (0 failures) all pass after the instrumentation change.

**Cold boots (2) and 100 lock/wake/unlock + 1h endurance + Stremio 1080p playback remain
owner-gated physical acceptance; recorded as blocked, not passed.**

---

## PERF18W FINAL ENDGAME — 2026-12-09 (runtime regression found & pinned)

**The working-portrait vs broken-landscape discrepancy is a GNOME Platform 50
runtime WebKitGTK update regression, not a launcher bug.**

- The image auto-pulled runtime commit `16167c9c…` (GNOME 50.6-22, 2026-11-25)
  which ships **WebKitGTK 2.54.3** (`libwebkitgtk-6.0.so.4.19.6`). On this build
  Stremio 1.2.2's shell<-WebView JS bridge fails
  (`Failed to send message: TypeError: undefined is not a function`;
  `window.webkit.messageHandlers.ipc` undefined) and the WebProcess commits one
  frame then stalls — **reproducible with a bare `flatpak run com.stremio.Stremio`**.
- The previous runtime commit `ca8d07f0…` (GNOME 50.6-20, 2026-11-19) ships
  **WebKitGTK 2.54.1** (`…so.4.19.4`, JSC `.1.8.8`) with **ICU 77** — the owner's
  working baseline. A Platform-51 2.54.1 lib is unusable (needs ICU 78, Stremio
  has 77); the Platform-50 `ca8d07f0` 2.54.1 lib is the correct ABI.

### Changes
- Live device: `flatpak update --commit=ca8d07f0… org.gnome.Platform//50` and
  `flatpak mask org.gnome.Platform//50` (blocks auto re-update to 2.54.3).
  Repo tool: `tools/s10plus/a67/pin-gnome-platform50-webkit2541.sh`.
- `services/nuxel-bridge/src/flatpak_provider.py`: Stremio policy changed from
  the patched-2.54.3-vendor override (which reintroduced the IPC failure) to
  `mode: auto` that injects **no WebKit/EGL/LD_LIBRARY_PATH override** and keeps
  only `WEBKIT_DMABUF_RENDERER_DISABLE_GBM=1`. The runtime's own 2.54.1 WebKit
  plus the persistent Flatpak GPU override (`/app/share/stremio-gpu` kbase EGL +
  `WEBKIT_DISABLE_COMPOSITING_MODE=1`) now drive the launch.
- Test updated: `tests/pwnage85000/test_flatpak_launch_perf.py::test_stremio_runtime_2541_policy`
  guards against re-injecting the 2.54.3 vendor override.

### Verified live (production argv via systemd-run as nuxel, runtime 2.54.1)
- Stremio UI loads runtime **WebKitGTK 2.54.1**, `/app/share/stremio-gpu` kbase
  EGL, `/dev/mali0`, `udmabuf` DMA-BUFs.
- Compositor surface evidence: up to **926 DMA-BUF commits / 651 completed
  draws / 0 import failures**, settling to a static idle frame after paint.
- Remaining logs: harmless libmpv `sub-ass-force-margins/force-media-title/vo:
  Unsupported` warnings (compatible-property warnings).
- Nuxel Home baseline unaffected (pwa-host alive; Level 4 Home path untouched).

### NOT done (blocked, not passed)
Headless phoc has no screencapture, so the interactive Stremio UI content and the
mandatory Ron Swanson 1080p 30-min playback, 20-cycle icon acceptance, endurance,
warm/cold reboot re-qualification are **owner-gated and not verified by this
agent**. Per the mission's evidence rules, the version bump, push, PR-finalise
and merge are **withheld** until those gates pass. The runtime pin is the
actionable regression fix; upstream WebKitGTK 2.54.3+ must be re-evaluated for
Stremio compatibility before the pin can be lifted.
