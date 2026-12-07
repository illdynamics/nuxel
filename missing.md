# Missing / Outstanding — Nuxel DevMgmt 1.1.0 mission (running list)

Status: open items found while implementing the DevMgmt 1.1.0 hardware-inspector
mission and the owner's follow-up (250 % volume + jack pause/resume). Items that
are **fixed in this branch** are marked ✅; everything else is deferred and must
not be silently dropped.

## Fixed in this branch

- ✅ **250 % media-volume ceiling lost on the physical keys.** Root cause: the
  button-manager binary deployed on the phone (`/usr/lib/nuxel/nuxel-button-manager`,
  2026-12-04, md5 `1ddc40b7…`) is a *stale variant of the A45 source*
  (`tools/s10plus/a45/nuxel-button-manager.c`) that steps the PipeWire sink
  directly with `wpctl set-volume` and clamps to `volume_cap_percent` (100 %).
  It never calls `/usr/bin/nuxel-media-volume`, and it re-caps any sink level
  > 100 % back to 1.0. The repository A33 source (which e4dff5ea fixed) was
  correct, but the deployed build came from the A45 line. The A45 source is now
  aligned with the A33 media-volume authority (`up`/`down` through
  `nuxel-media-volume`, 0–250 %, consent prompt, 250 % OSD).
  Verified manually: `nuxel-media-volume set 245` → sink `Volume: 2.45`.
- ✅ **Unplug/plug 3.5 mm does not pause/resume the player.** The deployed
  `nuxel-amp` RPM is **0.3.0**, which predates `jackwatch.py` (added in
  e4dff5ea but never packaged into the RPM or deployed). The source is correct;
  the installed package is stale. Needs a new nuxel-amp RPM build+install.

## Deferred (not fixed now — captured for a later pass)

- **Stremio black screen.** Stremio Flatpak 1.2.2 launches (webview + node
  server up) but `MESA: error: Opening /dev/dri/card0|renderD128 failed:
  Permission denied` inside the sandbox and `Vulkan … VK_ERROR_INCOMPATIBLE_DRIVER`
  for panvk/asahi/tu. The webview therefore falls back to a black/unpainted
  surface. Needs a proper render-node/`/dev/mali0` sandbox grant or a WebKit
  dmabuf-disabled fallback that still paints; must not disable the sandbox.
- **DevMgmt: CPU/GPU core-frequency fields.** `/sys/devices/system/cpu/cpuN/cpufreq/`
  does not exist on this kernel (only `/sys/devices/system/cpu/cpufreq/policy*`),
  so per-core `scaling_cur_freq` reads report "unavailable". Read from policy
  directories instead.
- **DevMgmt: caches not discovered.** There are no `/sys/devices/system/cpu/cpuN/cache/`
  entries on this 4.14 Exynos kernel; cache topology must come from a
  reference table or `/sys/kernel/debug` if present.
- **DevMgmt: GPU clocks / utilisation / memory.** Real interfaces on this build:
  `/sys/class/misc/mali0/device/{clock,dvfs_table,dvfs_max_lock,utilization,vol,
  time_in_state,mem_pool_size,lp_mem_pool_size}` (kbase r26p0 custom sysfs) plus
  `/sys/kernel/debug/ion/heaps/*` and `/sys/kernel/debug/dma_buf/bufinfo`.
  The offline collector reads devfreq (none for GPU) and debugfs `mali0/gpu_memory`
  (absent). Must be re-pointed at these interfaces.
- **DevMgmt: no `nuxel-gpu-status` in PATH.** Only `/usr/lib/nuxel/nuxel-gpu-status`
  exists; the shipped `release/s10plus/gpu/nuxel-gpu-status` is not deployed yet.
- **DevMgmt: ZRAM is not enabled** (SwapTotal 0, zram0 mm_stat all zeros) — show
  "not enabled", not a fabricated compression ratio.
- **DevMgmt: MFC / hardware video** not yet implemented beyond inventory; firmware
  absent, never open `/dev/video*`.
- **DevMgmt: 30-cycle lifecycle measurement, screenshots, controlled-reboot
  persistence re-verification, PR-ready review** — still pending (dashboard,
  copy/export and the NuxTore re-stage are done in this branch).
- **Unrelated pre-existing NuxTore drift:** `nuxtore-stage.py` also refreshes
  bundle hashes for Console, Nuxtore, Vault, Doom and UnsignedDemo because those
  working-tree files differ from the last staged blobs. Left untouched source-wise;
  reconcile separately.
- **`services/nuxel-bridge/test-call-connector.py`** fails collection
  (`ModemManagerConnector has no answer_call`) on this tree — pre-existing,
  unrelated to DevMgmt.
- **`tools/s10plus/a33/tests/test-button-fsm.py`** reports 6 failing checks on
  this host — pre-existing parity test, not touched by the audio fix.
- **250 % volume: stale "100 % ceiling" wording** in `/etc/nuxel/audio/audio.json`
  and `jack-routes.json` (the `volume_cap_percent` field is the *below-100 %
  codec/ALSA* cap and must stay; only the prose comment is misleading now).
  Update text, not semantics.
- **Press-and-hold from 250 %:** the patched key step reads the current level
  from the authority (`nuxel-media-volume up`) rather than `wpctl`; a held key
  was verified from 120 % → 230 %, but a full 250 % → lower → 250 % key-only
  round trip needs one owner press-and-hold check.
- **nuxel-button-manager has no versioned release artifact** in the repo (the
  phone build came from `tools/s10plus/a45/nuxel-button-manager.c` via gcc).
  Add a `build-a45` step + `release/s10plus/...` binary so the fix is
  reproducible from a checkout.
- **Jack pause/resume only in Nuxel Amp.** Other players (Stremio, VLC, mpv,
  browsers) are not paused on jack removal. If owner wants system-wide behaviour
  it needs the PipeWire session manager (WirePlumber) route callback, not per-app
  watch.
