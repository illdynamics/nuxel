# Mission 12 camera capability matrix — kernel #18

Boot `a731a89b-2236-4b69-b39e-dccccf27fcdf`, kernel `4.14.253-g73727632c863-dirty #18`. The five entries below use physical RAW10 capture and the installed native ISP, published as 1920 × 1080 NV12 through PipeWire. Telephoto and front main share video2 and require the guarded switch lease.

| Role | Physical sensor | Capture node | Source mode | CFA | 60 s delivered FPS | Source gaps | Optical acceptance |
| --- | --- | --- | --- | --- | ---: | ---: | --- |
| Rear main | S5K2L4 | video0 | 2016 × 1512 @ 30 | GRBG10LE | 29.93 | 0 | Blocked: dark scene |
| Rear ultrawide | S5K3P9 | video1 | 2304 × 1728 @ 60, intentionally decimated to 30 | GRBG10LE | 30.00 | 1 | Blocked: dark scene |
| Rear telephoto | S5K3M3 | video2 via lease | 2016 × 1512 @ 30 | GRBG10LE | 30.05 | 0 | Blocked: dark scene |
| Front main | S5K3J1 | video2 via lease | 1824 × 1368 @ 30 | GRBG10LE | 30.27 | 0 | Blocked: dark scene |
| Front auxiliary | S5K4HA | video3 | 3104 × 2326 @ 24 | GRBG10LE | 24.00 | 0 | Blocked: dark scene |

All five expose measured exposure and analogue gain controls; the installed profiles remain `calibrated: false` until a lit scene supports independent colour, white balance, brightness and orientation acceptance. AF, flash, optical stabilization and dynamic orientation controls are not implemented. Front preview mirror and saved orientation require visual acceptance. The 25 fresh JPEG files are under `/root/cam-m12-final/optical/` on the handset; the private manifest is `FIVE_EYES_MANIFEST.json` in that directory. The captures are genuine, but several JPEGs are identical after black-level subtraction, so they do not prove usable detail.

The 60-second counts come from `/root/cam-m12-final/kernel18-qualification/five-eye-60s-50cycles.json` on the handset. Longer endurance and restart reruns are in progress and will be reported in the Mission 12 report.

## 2026-12-21 owner-deferred optical status and final capture matrix

All five optical acceptance cells above are now
`OPTICAL_DAYLIGHT_QUALIFICATION=DEFERRED_BY_OWNER`. The owner is keeping the
room poorly lit; no sensor is marked `calibrated:true`. The previous 60-second
rates belong to the earlier installed ISP and are not final-artifact rates.

| Role | Final selected logged RAW/JPEG pairs | RAW format | JPEG decode and orientation | Baseline 600 s consumer FPS | Daylight optical |
| --- | ---: | --- | --- | ---: | --- |
| Rear main S5K2L4 | 5 | 2016×1512 BA10/GRBG | 1080×1920, TopLeft | 29.98 | DEFERRED_BY_OWNER |
| Rear ultrawide S5K3P9 | 5 | 2304×1728 BA10/GRBG | 1080×1920, TopLeft | 30.00 | DEFERRED_BY_OWNER |
| Rear telephoto S5K3M3 | 5 | 2016×1512 BA10/GRBG | 1080×1920, TopLeft | 30.04 | DEFERRED_BY_OWNER |
| Front main S5K3J1 | 5 | 1824×1368 BA10/GRBG | 1080×1920, TopLeft | 30.24 | DEFERRED_BY_OWNER |
| Front auxiliary S5K4HA | 5 | 3104×2326 BA10/GRBG | 1080×1920, TopLeft | 24.005 | DEFERRED_BY_OWNER |

The selected private manifest and validator report are
`/root/cam-m12-final/optical/after/final-jpegs/FIVE_EYES_MANIFEST.json` and
`validation.json`. All 25 capture logs identify the selected physical role;
all 25 RAW and JPEG hashes are distinct. These facts qualify capture/encoding,
not colour or visual detail. The five 600-second figures are saved baseline
evidence from the prior installed binaries; final-artifact endurance remains
open after SSH went down during a 50-cycle qualification.

## 2026-12-21 final artifact qualification status

All five eyes have five validated, independently logged dark-room RAW/JPEG
pairs (25 total). This verifies capture and encoding, with normal-light
optical quality `DEFERRED_BY_OWNER`. Five earlier 600-second baseline runs
achieved about 29.98, 30.00, 30.04, 30.24 and 24.005 FPS for rear main,
rear wide, rear tele, front main and front aux respectively. These predate
the installed ISP `e7927f89…`. Its rear-main 600-second result is 22.89 FPS
and its GStreamer reconnect regression fails; engineering endurance is open.

The recovered final-artifact checkpoint contains 50/50 starts with frames,
44/50 strict full-window passes and 47/50 separate steady-rate passes.
Per-eye strict/steady counts are rear main 9/10 and 10/10, rear ultrawide
10/10 and 10/10, rear telephoto 10/10 and 10/10, front main 9/10 and 9/10,
front auxiliary 6/10 and 9/10. Measured startup latency is 0.078–0.250 s.
These are final ISP `e7927f89…` results; the five baseline 600-second FPS
figures in the table above belong to the earlier ISP. The final ISP rear-main
600-second GStreamer run failed at 22.89 FPS. Capture/encoding is verified
at 25/25 selected logged pairs; engineering endurance and full cycle
acceptance are open. Normal-light optics remain `DEFERRED_BY_OWNER`.

## 2026-12-22 final artifact (ownership correction installed, CAS-hardened)

Boot `acc5a30a-2d49-4a83-9819-2b08867fb0f9`, kernel `4.14.253-g73727632c863-dirty #18`.
Installed native ISP `e7927f89cd7960412bfe3148518611572a6a86e33aa5d25787f6accd5380fe9f`,
still library `3de682bec2cae389d5e87f584092e415aafaa26577439c084d3f423a3021bb1d`,
`libpipewire-module-client-node.so` `743dccca05d1747d8d1bdebb755799cf7e659b14c5c4c59806d1f78e08f3df1e`
(server-side dead-consumer `spa_meta_busy` retirement; tracked patch
`shell/nuxel-camera-portal/pipewire/0001-client-node-retire-dead-consumer-busy.patch`),
stock `libpipewire-0.3.so.0.1411.0` `14f7aa4e…` and stock GStreamer pipewire
plugin `7d0f31e1…` unchanged.

This is the final Mission 12 five-eye capability matrix on the final artifacts.
Reconnect and buffer-ownership safety pass; the 60-second matrix and the
50-cycle start/stop matrix both pass; the 600-second endurance matrix is being
re-run on this same stack (results appended below when complete).

| Role | Physical sensor | Capture node | Source mode | CFA | 60 s delivered | FPS | Reconnect 10 s after 3 kills | Optical daylight |
| --- | --- | --- | --- | --- | ---: | ---: | --- | --- |
| Rear main | S5K2L4 | video0 | 2016 × 1512 @ 30 | GRBG10LE | 1801 | 30.02 | 300 / 30.0 FPS | pending physical light |
| Rear ultrawide | S5K3P9 | video1 | 2304 × 1728 @ 60, intentionally decimated to 30 | GRBG10LE | 1801 | 30.02 | 300 / 30.0 FPS | pending physical light |
| Rear telephoto | S5K3M3 | video2 via lease | 2016 × 1512 @ 30 | GRBG10LE | 1803 | 30.05 | 299 / 29.9 FPS | pending physical light |
| Front main | S5K3J1 | video2 via lease | 1824 × 1368 @ 30 | GRBG10LE | 1814 | 30.23 | 302 / 30.2 FPS | pending physical light |
| Front auxiliary | S5K4HA | video3 | 3104 × 2326 @ 24 | GRBG10LE | 1440 | 24.00 | 240 / 24.0 FPS | pending physical light |

Buffer-ownership safety: multi-consumer (native + GStreamer) SIGKILL of one
consumer leaves the survivor full-rate with zero busy; five alternating hard
kills then a fresh GStreamer consumer 360/12 s @ 30.0 FPS zero busy; graceful
SIGTERM then fresh native 358/12 s; link removal while the client stays alive,
`pw_stream_update_params` renegotiation and four reconnect generations all
clean, then a fresh GStreamer consumer 300/10 s @ 30.0 FPS.  See
`docs/camera/mission12-reconnect-escalation.md` and
`evidence/mission12-solargeddon/runs/`.

Start/stop matrix: 50/50 strict full-window AND 50/50 steady-rate on the
final artifacts (`/root/cam-m12-final/qual-cas-final/cycles-50.json`, 6 s
windows, per-role 10/10).  The first attempt recorded one transient strict
miss (front main cycle 2: 176 buffers in 6 s, 18 gaps > 45 ms, 29.43 FPS,
during a system load average ~14); a single-sensor front-main re-run was
10/10 strict+steady at 30.44 FPS and the complete 50-cycle matrix was then
re-run clean 50/50.  Both the original miss and the clean rerun are retained
in `evidence/mission12-solargeddon/runs/`.

Optical daylight qualification remains `PENDING_PHYSICAL_LIGHT`: with the
current unlit scene the rear-main RAW reaches only green mean ~53/1023 at
max exposure+gain (target 115).  All five profiles remain `calibrated:false`.
Supported controls remain exposure, analogue gain and vertical blank only;
AF, flash, optical stabilisation and dynamic orientation are not implemented.

### 2026-12-22 600-second endurance (final artifacts, 5/5 PASS)

Run serially, one camera at a time, 1080p NV12, on boot `acc5a30a…`,
kernel #18, `nuxel-isp` `e7927f89…` + `module-client-node` `743dccca…`.
Files: `/root/cam-m12-final/qual-cas-final/<role>-600.json` and
`evidence/mission12-solargeddon/runs/endurance/`.

| Role | Consumer buffers / 600 s | Delivered FPS | PTS missing | dup/invalid/backward | Publisher busy | Max wall gap |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Rear main | 18,007 | 30.01 | 1 | 0/0/0 | 0 | 148.5 ms |
| Rear ultrawide | 18,008 | 30.01 | 3 | 0/0/0 | 0 | 156.0 ms |
| Rear telephoto | 18,017 | 30.03 | 10 | 0/0/0 | 0 | 99.1 ms |
| Front main | 18,159 | 30.27 | 3 | 0/0/0 | 0 | 116.4 ms |
| Front auxiliary | 14,402 | 24.00 | 2 | 0/0/0 | 0 | 116.1 ms |

Publisher counters: `pw_nobuf_busy=0` and `pw_nobuf_empty=0` on all five;
`pw_nobuf=0` on all five (telephoto `gaps=9` reflects the physical sensor
source gaps, not missing delivery).  During endurance: nuxel-isp ~90 % CPU,
RSS ~65 MB, thermal 64–67 °C, MemAvailable 5.6 GB, CMA free 4.5 MB in use
(returns to 124 MB after release), SysMMU fault 0, no camera kernel warnings.

### 2026-12-22 switching and recovery requalification (final stack)

- 20 directed physical lens-switching transitions (1 Euler round, 21 captures):
  `PASS`, cma_used 11631 unchanged, zero source gaps
  (`/root/cam-m12-final/qual-cas-final/switch-20.log`).
- Concurrent-client rejection + parent-termination inherited-lease recovery:
  `PASS` (`/root/cam-m12-final/qual-cas-final/concurrency-crash.log`).
- Negative profile tests: cross-sensor profile rejected, empty profile
  rejected, invalid gain range rejected (fail-closed).
- Runtime restored to default bound state (rear_main, rear_wide), no lease
  held, no stale workers, boot ID unchanged.
