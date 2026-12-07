# DevMgmt 1.1.0 — final report (in progress)

Date: 2026-12-07. Branch `feature/devmgmt-hardware-inspector` (PR #102).

## Device (verified, not the spoofed hostname)

| Fact | Value |
|---|---|
| Kernel | `Linux WIN-CLIENT 4.14.253-g73727632c863-dirty aarch64` (hostname is spoofed) |
| Device tree | `Samsung BEYOND2LTE EUR OPEN 26 board based on EXYNOS9820` |
| SoC | `soc0` Exynos 9820; CPUs `0xd05`×8, capacity groups 253 / 587 / 1024 |
| GPU | `mali0/device/gpuinfo`: `Mali-G76 12 cores r0p0 0x7211`, kbase `r26p0-01eac0` |
| Graphics | Phoc pid 6189 + wlroots, Panfrost `Mali-G76 MC12`, EGL 1.5, GLES 3.2 Mesa 26.3.0-devel |
| Presenter | `native-decon`, `/run/nuxel-zc-present.json` pid 6189 |
| Nuxel | `v0.9.42-beta`, 0 failed systemd units, boot 4.585 s kernel + 21.735 s userspace |
| Network | wlan0 `10.20.30.16/24` connected |

## What was changed and deployed

1. **Bridge collector** (`services/nuxel-bridge/src/api.py`), deployed to
   `/usr/lib/nuxel/nuxel-bridge/api.py` (md5 `75758a9c…`), service restarted:
   schema `nuxel.devmgmt-hardware/2`; fixed reads for cpufreq policies, per-core
   online/capacity/cpuidle, thermal, zram; Mali `clock`, `dvfs_table`,
   `utilization`, `vol`, `power_state`, `core_mask`, pools; ION heaps; DMA-BUF
   bufinfo (aggregates, no pointers); V4L2/MFC inventory by name only; presenter
   telemetry. Never opens `/dev/fb0`, `/dev/video*`, `/dev/mali0`; never mounts debugfs.
2. **Inspector UI** (`pwa/nuxel-apps/devmgmt/js/hardware-inspector.js`,
   `index.html`, `sw.js`): CPU-Z/GPU-Z tabs, cluster grouping from policies,
   per-core meters, RAM/zram/thermal, GPU clocks/utilisation/memory, 10-stage
   live chain, verified-telemetry gating, copy/export (redacted), lifecycle
   (single flight, 6 s, visibility/pagehide, stale-response epoch guard).
   Deployed to `/usr/share/nuxel/pwa/nuxel-apps/devmgmt` (hashes equal to repo).
3. **NuxTore**: `nuxtore-stage.py` re-run; DevMgmt 1.1.0 = 21 files,
   `SIGNED_VERIFIED` (fixture key `nuxel-beta-dev-2026`, not a trust anchor);
   `--check` reports no drift; tampered file ⇒ `DIGEST_MISMATCH`.
4. **Permissions integration**: the `system:inspect` grant for DevMgmt was
   absent, so the RPC returned `capability_denied`. Corrected surgically with
   `nuxel-permd grant org.nuxel.DevMgmt system:inspect` (the daemon's own
   store). `org.nuxel.Settings` remains denied.
5. **250 % volume on the physical keys**: the deployed button manager was a
   2026-12-04 A45 build stepping `wpctl` and clamping to 100 %. Rebuilt from
   patched `tools/s10plus/a45/nuxel-button-manager.c` on the phone (gcc
   15.3.1, `-lasound`) → `/usr/lib/nuxel/nuxel-button-manager` md5
   `ef740f69…`, service restarted, `--config-check` OK.
6. **Jack pause/resume**: built and installed `nuxel-amp-0.9.10-1.fc43.noarch.rpm`
   (replaces 0.3.0, which had no `jackwatch.py`), sha256
   `103cfc7a493c4f88ecbdd37ca69e967db6a41e7954cb225c78cabd9dad9b0b98`.
7. **`nuxel-media-volume` fast path** for the key loop
   (`NUXEL_MEDIA_VOLUME_FAST=1`, ~190 ms per step) deployed to
   `/usr/bin/nuxel-media-volume`.

## Live acceptance evidence (executed today)

- RPC with DevMgmt token: graphics `200` ✓, cpu `nuxel.devmgmt-hardware/2`
  (251 fields) ✓, gpu (45 fields) ✓.
- RPC with `section=/etc/passwd` → `invalid_section`; extra `path` param →
  `invalid_parameters`; Settings token → `unauthorized`; no token → `unauthorized`.
- Volume keys (via the real `/run/nuxel-buttons.cmd` control FIFO, consumed by
  the running manager): set 120 % → 3× V↑ = 135 % (sink 1.35) → V↓ 130 % →
  20× V↑ = 230 % (sink 2.30), then V↓/V↑ 225 → 230 %; OSD `{"text":"230%  BOOST","max":250}`;
  a full clamp test from 250 % is in `missing.md` for owner hand-check.
- Live inspector rendered on host against the device's captured payloads:
  CPU view 34 KB HTML (1950 MHz policy0, schedutil, G3D thermal), GPU view
  13 KB (Mali-G76, utilisation, pools), Graphics view 10.8 KB; no
  `undefined`/`NaN`.
- Presenter telemetry at capture time: `display_on:false`,
  `wake_pending:true`, `secure_authorized:true`, `fatal:false`, completed 2788,
  failed commits 0, fence timeouts 0 → dashboard shows *unverified* (correct
  for a locked/asleep panel), not a fabricated success.
- Audio regression: 3× GStreamer `playbin` playback → `EOS`, exit 0.
- Tests: `test-parsers.js` 30/30; `test-hardware-inspector.js` pass;
  `test-inspector-contract.js` pass; `test_a45_volume_authority.py` 4/4;
  `test_jack_pause_resume.py` 3/3; amp suite 37 pass; NuxTore Python 12/12,
  JS 18/18; bridge suites 14 pass (pre-existing `test-call-connector.py`
  collection error is unrelated and recorded in `missing.md`); `node --check`,
  `py_compile`, `git diff --check` clean.

## Acceptance gates still open (not claimed as done)

- **Live screenshots of the four tabs:** not captured. In-app browser capture
  was attempted with the on-device Epiphany + `grim`; Epiphany (GTK3/WebKit
  GBM-disabled) renders a blank host window under Phoc here, so its output is
  not DevMgmt. The raw live payloads (`evidence/hw_cpu.json`, `hw_gpu.json`,
  `gfx_awake.json`, `gfx.json`) were rendered through the real
  `hardware-inspector.js` on the host and verified (10 chain stages, no
  undefined/NaN, zero-copy active only with verified awake telemetry). The
  device-level proof is the launcher/bridge tests above.
- **30 open/close lifecycle cycles** with timer/RSS measurement: not run
  (the lifecycle contract is covered by the fake-DOM harness in
  `test-inspector-contract.js`: one request per refresh, hardware-only on the
  CPU tab, nothing while hidden or after pagehide).
- **Controlled reboot persistence** re-verification: not performed.
- **Stremio black screen**: deferred to `missing.md` (per owner instruction).
