# M22B R5 mode and gate delta ledger

Candidate artifacts: `s5k-cis.ko c329e07d…`, `exynos9820-csis.ko 29bd4fcd…`; five candidate firmware hashes and fresh rollback are in §11 of `mission22b-physical-acceptance.md`. R4 evidence: §10.7–10.11 of that file. `PASS_R5` on baselines means the 30-frame regression capture passed, with prior baseline qualification reused. `PARTIAL` on candidates means RAW evidence exists but the full M22 mode and application contract remains open. Do not equate this ledger with certification.

| Mode | Role | Native RAW | Status | RAW evidence / missing gate |
| --- | --- | --- | --- | --- |
| 4HA-A00 | front_aux | 3104x2326 @ 24 | PASS_R5 | R5 USB SSH: 30 frames, zero gaps/errors; historical baseline + R4 §10.7 reused |
| 4HA-A01 | front_aux | 2744x2056 @ 30 | PARTIAL | R4 §10.7: 1/8/30/120/300, 10 cycles, 60 s; stills, controls, GPU, recording, app lifecycle open |
| 4HA-A02 | front_aux | 3104x1746 @ 24.1 | PARTIAL | R4 §10.7: 1/8/30/120/300, 10 cycles, 60 s; stills, controls, GPU, recording, app lifecycle open |
| 4HA-A03 | front_aux | 3104x1746 @ 30 | PARTIAL | R4 §10.7: 1/8/30/120/300, 10 cycles, 60 s; stills, controls, GPU, recording, app lifecycle open |
| 4HA-A04 | front_aux | 3104x1472 @ 24.1 | PARTIAL | R4 §10.7: 1/8/30/120/300, 10 cycles, 60 s; stills, controls, GPU, recording, app lifecycle open |
| 4HA-A05 | front_aux | 2328x2328 @ 24.1 | PARTIAL | R4 §10.7: 1/8/30/120/300, 10 cycles, 60 s; stills, controls, GPU, recording, app lifecycle open |
| 4HA-A06 | front_aux | 768x576 @ 120.1 | PARTIAL | R4 §10.7: 60 s had 11–12 starvation gaps; R5 8 buffers, 7200 frames/59.933 s, 120.13 fps, zero gaps; cross gates open |
| 3J1-A12 | front_main | 3648x2736 @ 30.1 | PARTIAL | R4 §10.7: 1/8/30/120/300, 10 cycles, 60 s; stills, controls, GPU, recording, app lifecycle open |
| 3J1-A14 | front_main | 1824x1368 @ 30 | PASS_R5 | R5 USB SSH: 30 frames, zero gaps/errors; historical baseline + R4 §10.7 reused |
| 3J1-A00 | front_main | 3648x2736 @ 30.1 | PARTIAL | R4 §10.7: 1/8/30/120/300, 10 cycles, 60 s; stills, controls, GPU, recording, app lifecycle open |
| 3J1-A01 | front_main | 2736x2736 @ 30.1 | PARTIAL | R4 §10.7: 1/8/30/120/300, 10 cycles, 60 s; stills, controls, GPU, recording, app lifecycle open |
| 3J1-A02 | front_main | 3968x2232 @ 30.1 | PARTIAL | R4 §10.7: 1/8/30/120/300, 10 cycles, 60 s; stills, controls, GPU, recording, app lifecycle open |
| 3J1-A03 | front_main | 3968x1880 @ 30.1 | PARTIAL | R4 §10.7: 1/8/30/120/300, 10 cycles, 60 s; stills, controls, GPU, recording, app lifecycle open |
| 3J1-A04 | front_main | 2944x2208 @ 30.1 | PARTIAL | R4 §10.7: 1/8/30/120/300, 10 cycles, 60 s; stills, controls, GPU, recording, app lifecycle open |
| 3J1-A05 | front_main | 3216x1808 @ 30.1 | PARTIAL | R4 §10.7: 1/8/30/120/300, 10 cycles, 60 s; stills, controls, GPU, recording, app lifecycle open |
| 3J1-A06 | front_main | 3216x1528 @ 30.1 | PARTIAL | R4 §10.7: 1/8/30/120/300, 10 cycles, 60 s; stills, controls, GPU, recording, app lifecycle open |
| 3J1-A07 | front_main | 2208x2208 @ 30.1 | PARTIAL | R4 §10.7: 1/8/30/120/300, 10 cycles, 60 s; stills, controls, GPU, recording, app lifecycle open |
| 3J1-A08 | front_main | 1824x1368 @ 30 | PARTIAL | R4 §10.7: 1/8/30/120/300, 10 cycles, 60 s; stills, controls, GPU, recording, app lifecycle open |
| 3J1-A13 | front_main | 3968x2232 @ 30.1 | PARTIAL | R4 §10.7: 1/8/30/120/300, 10 cycles, 60 s; stills, controls, GPU, recording, app lifecycle open |
| 3J1-A15 | front_main | 1472x1104 @ 30 | PARTIAL | R4 §10.7: 1/8/30/120/300, 10 cycles, 60 s; stills, controls, GPU, recording, app lifecycle open |
| 3J1-A16 | front_main | 1616x904 @ 30 | PARTIAL | R4 §10.7: 1/8/30/120/300, 10 cycles, 60 s; stills, controls, GPU, recording, app lifecycle open |
| 3J1-A17 | front_main | 1616x768 @ 30 | PARTIAL | R4 §10.7: 1/8/30/120/300, 10 cycles, 60 s; stills, controls, GPU, recording, app lifecycle open |
| 3J1-A18 | front_main | 1104x1104 @ 30 | PARTIAL | R4 §10.7: 1/8/30/120/300, 10 cycles, 60 s; stills, controls, GPU, recording, app lifecycle open |
| 3J1-A19 | front_main | 3648x2736 @ 60 | PARTIAL | R4 §10.7: 1/8/30/120/300, 10 cycles, 60 s; stills, controls, GPU, recording, app lifecycle open |
| 3J1-A20 | front_main | 3968x2232 @ 60 | PARTIAL | R4 §10.7: 60 s had 2 starvation gaps; R5 MODE_SELECT=18, 8 buffers, 3600 frames/59.936 s, 60.06 fps, zero gaps; cross gates open |
| 3J1-A21 | front_main | 3216x2208 @ 30.1 | PARTIAL | R4 §10.7: 1/8/30/120/300, 10 cycles, 60 s; stills, controls, GPU, recording, app lifecycle open |
| 2L4-A00 | rear_main | 4032x3024 @ 30 | SOURCE_GATED | R4 §10.7: enumeration only; additive stock table conflict; stream authorization absent |
| 2L4-A05 | rear_main | 2016x1512 @ 30 | PASS_R5 | R5 USB SSH: 30 frames, zero gaps/errors; historical baseline + R4 §10.7 reused |
| 2L4-A01 | rear_main | 4032x2268 @ 60.1 | PARTIAL | R4 §10.11: 600 s/36004 frames, 8 driver drops, 7 steady gaps; 20 cycles/restarts done; clean endurance and app/recording open |
| 2L4-A02 | rear_main | 4032x2268 @ 30.1 | PARTIAL | R4 §10.7: 1/8/30/120/300, 10 cycles, 60 s; stills, controls, GPU, recording, app lifecycle open |
| 2L4-A08 | rear_main | 4032x3024 @ 24 | PARTIAL | R4 §10.7: 1/8/30/120/300, 10 cycles, 60 s; stills, controls, GPU, recording, app lifecycle open |
| 2L4-A04 | rear_main | 3024x3024 @ 30 | PARTIAL | R4 §10.7: 1/8/30/120/300, 10 cycles, 60 s; stills, controls, GPU, recording, app lifecycle open |
| 2L4-A11 | rear_main | 3024x3024 @ 24 | PARTIAL | R4 §10.7: 1/8/30/120/300, 10 cycles, 60 s; stills, controls, GPU, recording, app lifecycle open |
| 2L4-A03 | rear_main | 4032x1908 @ 30.1 | PARTIAL | R4 §10.7: 1/8/30/120/300, 10 cycles, 60 s; stills, controls, GPU, recording, app lifecycle open |
| 2L4-A10 | rear_main | 4032x1908 @ 24 | PARTIAL | R4 §10.7: 1/8/30/120/300, 10 cycles, 60 s; stills, controls, GPU, recording, app lifecycle open |
| 2L4-A09 | rear_main | 4032x2268 @ 24 | PARTIAL | R4 §10.7: 1/8/30/120/300, 10 cycles, 60 s; stills, controls, GPU, recording, app lifecycle open |
| 2L4-A06 | rear_main | 2016x1134 @ 30 | PARTIAL | R4 §10.7: 1/8/30/120/300, 10 cycles, 60 s; stills, controls, GPU, recording, app lifecycle open |
| 2L4-A07 | rear_main | 1504x1504 @ 30 | PARTIAL | R4 §10.7: 1/8/30/120/300, 10 cycles, 60 s; stills, controls, GPU, recording, app lifecycle open |
| 3M3-A00 | rear_tele | 4032x3024 @ 30 | PARTIAL | R4 §10.7: 1/8/30/120/300, 10 cycles, 60 s; stills, controls, GPU, recording, app lifecycle open |
| 3M3-A05 | rear_tele | 2016x1512 @ 30 | PASS_R5 | R5 USB SSH: 30 frames, zero gaps/errors; historical baseline + R4 §10.7 reused |
| 3M3-A01 | rear_tele | 4032x2268 @ 30 | PARTIAL | R4 §10.7: 1/8/30/120/300, 10 cycles, 60 s; stills, controls, GPU, recording, app lifecycle open |
| 3M3-A02 | rear_tele | 4032x1960 @ 30 | PARTIAL | R4 §10.7: 1/8/30/120/300, 10 cycles, 60 s; stills, controls, GPU, recording, app lifecycle open |
| 3M3-A03 | rear_tele | 4032x1908 @ 30 | PARTIAL | R4 §10.7: 1/8/30/120/300, 10 cycles, 60 s; stills, controls, GPU, recording, app lifecycle open |
| 3M3-A04 | rear_tele | 3024x3024 @ 30 | PARTIAL | R4 §10.7: 1/8/30/120/300, 10 cycles, 60 s; stills, controls, GPU, recording, app lifecycle open |
| 3M3-A06 | rear_tele | 1504x1504 @ 30 | FAIL | R4 §10.5: VC1 PDAF VRESOL mismatch; no frames; emitted tail height unresolved |
| 3M3-A07 | rear_tele | 1920x1080 @ 60.3 | PARTIAL | R4 §10.7: 1/8/30/120/300, 10 cycles, 60 s; stills, controls, GPU, recording, app lifecycle open |
| 3M3-A09 | rear_tele | 2016x1134 @ 30 | PARTIAL | R4 §10.7: 1/8/30/120/300, 10 cycles, 60 s; stills, controls, GPU, recording, app lifecycle open |
| 3P9-A10 | rear_wide | 2304x1728 @ 60 | PASS_R5 | R5 USB SSH: 30 frames, zero gaps/errors; historical baseline + R4 §10.7 reused |
| 3P9-A00 | rear_wide | 4608x3456 @ 30 | PARTIAL | R4 §10.7: 1/8/30/120/300, 10 cycles, 60 s; stills, controls, GPU, recording, app lifecycle open |
| 3P9-A01 | rear_wide | 4608x2592 @ 30 | PARTIAL | R4 §10.7: 1/8/30/120/300, 10 cycles, 60 s; stills, controls, GPU, recording, app lifecycle open |
| 3P9-A02 | rear_wide | 4608x2240 @ 30 | PARTIAL | R4 §10.7: 1/8/30/120/300, 10 cycles, 60 s; stills, controls, GPU, recording, app lifecycle open |
| 3P9-A03 | rear_wide | 4608x2184 @ 30 | PARTIAL | R4 §10.7: 1/8/30/120/300, 10 cycles, 60 s; stills, controls, GPU, recording, app lifecycle open |
| 3P9-A04 | rear_wide | 3456x3456 @ 30 | PARTIAL | R4 §10.7: 1/8/30/120/300, 10 cycles, 60 s; stills, controls, GPU, recording, app lifecycle open |
| 3P9-A05 | rear_wide | 4608x3456 @ 24 | PARTIAL | R4 §10.7: 1/8/30/120/300, 10 cycles, 60 s; stills, controls, GPU, recording, app lifecycle open |
| 3P9-A06 | rear_wide | 4608x2592 @ 24 | PARTIAL | R4 §10.7: 1/8/30/120/300, 10 cycles, 60 s; stills, controls, GPU, recording, app lifecycle open |
| 3P9-A07 | rear_wide | 4608x2240 @ 24 | PARTIAL | R4 §10.7: 1/8/30/120/300, 10 cycles, 60 s; stills, controls, GPU, recording, app lifecycle open |
| 3P9-A08 | rear_wide | 4608x2184 @ 24 | PARTIAL | R4 §10.7: 1/8/30/120/300, 10 cycles, 60 s; stills, controls, GPU, recording, app lifecycle open |
| 3P9-A09 | rear_wide | 3456x3456 @ 24 | PARTIAL | R4 §10.7: 1/8/30/120/300, 10 cycles, 60 s; stills, controls, GPU, recording, app lifecycle open |
| 3P9-A11 | rear_wide | 2304x1296 @ 60 | PARTIAL | R4 §10.7: 1/8/30/120/300, 10 cycles, 60 s; stills, controls, GPU, recording, app lifecycle open |
| 3P9-A12 | rear_wide | 1728x1728 @ 60 | PARTIAL | R4 §10.7: 1/8/30/120/300, 10 cycles, 60 s; stills, controls, GPU, recording, app lifecycle open |
| 3P9-A13 | rear_wide | 1152x864 @ 112 | PARTIAL | R4 short gates reused; R5 8-buffer 6720-frame/60.025 s run, 111.95 fps, zero gaps; cross gates open |

All new-mode still, physical control, GPU transport, recording, portal, GTK/PWA, independent app and Gallery gates remain NOT_RUN under this candidate unless individually evidenced elsewhere. Flash/torch: OWNER_REQUIRED.
