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
