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
