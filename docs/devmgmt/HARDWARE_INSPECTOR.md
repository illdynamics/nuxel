# DevMgmt hardware inspector (1.1.0)

DevMgmt 1.1.0 is the Nuxel equivalent of CPU-Z + GPU-Z + a Linux graphics-stack
diagnostic, inside the existing `org.nuxel.DevMgmt` application (same icon,
launcher entry, tabs and `system:inspect` capability). It is strictly read-only.

Live device verified 2026-12-07: Samsung SM-G975F `BEYOND2LTE` (Exynos 9820,
`arch/arm64`, kernel `4.14.253-g73727632c863-dirty`), Nuxel `v0.9.42-beta`,
Phoc + wlroots with Panfrost on Mali-G76, `native-decon` presenter.

## Architecture

| Layer | Location | Notes |
|---|---|---|
| UI | `pwa/nuxel-apps/devmgmt/js/hardware-inspector.js` | typed parsing + rendering, UMD so Node tests run on the host |
| RPC | `services/nuxel-bridge/src/api.py` (`devmgmt_hardware_snapshot`, `devmgmt_graphics_snapshot`) | fixed path list, bounded reads, 5 s cache for graphics, no path/command parameter |
| Provider | `/usr/lib/nuxel/nuxel-gpu-status --json --no-probe` | existing canonical layered provider |
| Telemetry | `/run/nuxel-zc-present.json` | native DECON presenter counters (uid of the presenter) |

The RPC accepts only:
- `devmgmt.graphics` with `params == {}`
- `devmgmt.hardware` with exactly `{"section": "cpu"|"gpu"}`

Anything else returns `invalid_parameters`/`invalid_section`; a different
application id is denied before the handler (`capability_denied`), and only
`org.nuxel.DevMgmt` with a granted `system:inspect` may call it. The collector
never opens `/dev/fb0`, `/dev/video*`, `/dev/mali0` or any `/dev` node, never
mounts debugfs and never writes a sysfs attribute.

## CPU & RAM

| Field | Source | Unit / conversion |
|---|---|---|
| Board model / compatible | `/sys/firmware/devicetree/base/model`, `compatible` | string |
| SoC id / family / revision | `/sys/devices/soc0/{soc_id,family,revision}` | string |
| Architecture, implementer/part/variant/revision, features, logical CPUs | `/proc/cpuinfo` | MIDR fields as printed |
| Clusters | `/sys/devices/system/cpu/cpufreq/policyN/affected_cpus` | this 4.14 Exynos kernel has no per-CPU `cpufreq/`; policy is authoritative |
| Per-core online / capacity | `cpuN/online`, `cpuN/cpu_capacity` | |
| Current / min / max / available clocks | `policyN/scaling_cur_freq` etc. | kHz → MHz (÷1000) |
| Governor / driver | `policyN/scaling_governor`, `scaling_driver` (`schedutil`, `exynos_cpufreq`) | |
| Utilization | `/proc/stat` deltas per CPU | `guest`/`guest_nice` are already inside `user`/`nice`; reset/hotplug (decreasing counter) yields "pending", never a value |
| Caches | `cpuN/cache/indexN/*` | absent on this kernel → shown as unavailable (never guessed) |
| Thermal | `/sys/class/thermal/thermal_zoneN/{type,temp}` | millidegrees → °C (÷1000) |
| Memory | `/proc/meminfo` | kB → bytes (×1024) |
| zram | `/sys/block/zramN/{disksize,mm_stat}` | zram disabled on this image → "Not enabled"; `mm_stat` pages → bytes ×4096 |
| Swap | `/proc/swaps`, `SwapTotal/Free` | |

Reference specifications (clearly separated, not measured): SoC manufacturing
process "8 nm LPP", LPDDR "LPDDR4X-2133" for the Exynos 9820 platform. Physical
installed RAM, memory speed/bus/timings are **not** exposed by this kernel and
are reported as such — `MemTotal` (≈7.25 GiB usable) is never presented as the
marketed 8 GB.

## GPU & VRAM

| Field | Source | Notes |
|---|---|---|
| GPU | `/sys/class/misc/mali0/device/gpuinfo` | `Mali-G76 12 cores r0p0 0x7211` |
| kbase version | `/sys/module/mali_kbase/version` | `r26p0-01eac0 (UK version 11.27)` |
| EGL / GLES / renderer | provider `egl.probe` (cached, no deep probe) | `EGL 1.5`, `OpenGL ES 3.2 Mesa 26.3.0-devel`, `Mali-G76 MC12 (Panfrost)` |
| Current clock | `mali0/device/clock` | MHz (kbase `show_clock` prints MHz; matches `dvfs_table`) |
| Frequency table | `mali0/device/dvfs_table` | MHz, highest first (`702000 … 156000`) |
| DVFS governor / locks | `dvfs_governor`, `dvfs_min_lock`, `dvfs_max_lock` | |
| Utilization | `mali0/device/utilization` | integer percent (`gpu_control_is_power_on * env_data.utilization`, 0–100) |
| Power state / voltage | `power_state`, `vol` | raw driver values |
| Core masks | `core_mask` | `0x770077` (3 shader cores × 2 groups) |
| Memory pools | `mem_pool_size`, `mem_pool_max_size`, `lp_mem_pool_size`, `lp_mem_pool_max_size` | kbase pool **counts of 4 KiB pages**; `mem_pool_max_size 16384` = 64 MiB, `lp_mem_pool_max_size 32` = 128 KiB |
| DMA-BUF accounting | `/sys/kernel/debug/dma_buf/bufinfo` | parsed for object count, total bytes, per-exporter and bytes attached to Mali; no per-context pointers are returned |
| ION heaps | `/sys/kernel/debug/ion/heaps/*` | TOTAL/PEAK per heap (kB) |
| Thermal (G3D) | `thermal_zone` with type `G3D` | millidegrees → °C |

There is **no dedicated VRAM** on this integrated GPU: the GPU uses shared
LPDDR, so "GPU memory" is reported as kbase pool pages plus DMA-BUF/ION
accounting — never as total system RAM. Memory technology (LPDDR4X) is a
reference spec; bandwidth is not claimed.

## Live graphics chain (Device / Graphics tabs)

APPLICATION → TOOLKIT → WINDOW SYSTEM → COMPOSITOR → RENDERER → GPU DRIVER →
BUFFER TRANSPORT → DISPLAY BACKEND → DISPLAY CONTROLLER → PHYSICAL PANEL.

- Compositor: Phoc pid 6189 + wlroots, EGL renderer; `accelerated: true`,
  EGL library hash pinned by the provider.
- WebKit: `gpu_rendering: true`, transport `dmabuf-candidate` (transport ≠
  final presentation).
- Buffer: `linux-dmabuf` protocol observed with linear-only formats; udmabuf
  imports on Mali visible in `bufinfo`.
- Presenter: `final_output.telemetry` from `/run/nuxel-zc-present.json`
  (submitted/completed, reuse, acquire fences, synchronous producers, fence
  timeouts, failed commits, fps, p50/p95/p99, max gap, `display_on`,
  `wake_pending`, `secure_authorized`, `fatal`).
- Zero CPU copy / direct scanout are shown only when telemetry is **verified**
  *and* the panel is on, awake, authorised and not falling back. Stale,
  missing, unauthorised or screen-off telemetry renders as "Not proven active".
  Idle FPS 0 is not a failure; panel refresh is never derived from FPS.

## Video hardware

`s5p-mfc` V4L2 nodes (`video6/7` decode/encode, `video8/9` secure, `video10/11`
OTF) are inventoried by name only (nodes are never opened; firmware
`mfc_fw.bin` absent). State is reported as AVAILABLE/BLOCKED/NOT TESTED — not
claimed ACTIVE.

## Performance & lifecycle

- Only the visible tab polls; CPU/GPU collectors run only for CPU/GPU tabs, the
  graphics snapshot only for Device/Graphics (5 s bridge cache).
- One request in flight, 6 s cadence, epoch guard drops stale responses,
  `visibilitychange`/`pagehide` stop polling, open `<details>` are preserved.
- Static identification is parsed identically each time but the payload is
  cheap (fixed reads + one subprocess every 5 s at most).

## NuxTore packaging

`python3 pwa/nuxel-apps/nuxtore/tools/nuxtore-stage.py` regenerates bundles;
DevMgmt 1.1.0 = 20 files, signed with the published beta development fixture
(`nuxel-beta-dev-2026`, **not** a production trust anchor). `nuxtore-verify.py
--require-signature` passes; a tampered file yields `DIGEST_MISMATCH`.

## Rollback

- PWA: `/var/backups/nuxel-devmgmt-<stamp>/devmgmt` (pre-deploy copy).
- Bridge: `/usr/lib/nuxel/nuxel-bridge/api.py.pre-devmgmt-<stamp>`.
- Button manager: `/var/backups/nuxel-predeploy-<stamp>/nuxel-button-manager`,
  plus `/usr/lib/nuxel/nuxel-button-manager.pre-250cap-<stamp>`.
- Amp: `/usr/share/nuxel-amp` reinstalled from `nuxel-amp-0.9.10-1.fc43.noarch.rpm`
  (previous `0.3.0` RPM is in the repo root as `nuxel-amp-0.3.0-1.fc43.noarch.rpm`).

See `FINAL_REPORT.md` for live measurements and acceptance evidence.
