# Mission 21 R9 evidence index (2026-12-27)

All evidence was collected on the handset `nuxel-s10` (SM-G975F beyond2lte
rev26, kernel 4.14.253-g73727632c863-dirty #18, boot
8959c560-ed78-444c-b049-83018e41d111), installed ISP
1068098acb20fc528fa99b6b35d53ad826907ae3ded75180b927c9a903b5d07a,
reboots 0 / TWRP flashes 0. Raw source directories remain on the handset
(`/root/m21-r9-*`, `/root/m21-r8-*`); the files here are the durable copies.

| Area | Gate | Handset source | Files here |
| --- | --- | --- | --- |
| DMA-BUF 600 s endurance | 13, 04, 01–03 | `/root/m21-r8-endurance-dma-20261227T112638/` | `dma-endurance/` (summary, consumer, reacquire, provider, csis, metrics) |
| PWA Home/reopen ×10 (final api) | 06, 09, 14 | `/root/m21-r9-pwa-home-20261227T122738/` | `pwa-home-lifecycle/run-final-api.txt` |
| PWA Home/reopen ×10 (pre-consent api) | 06, 09 | `/root/m21-r9-pwa-home-20261227T115249/` | `pwa-home-lifecycle/run.txt` |
| Five sensors | 08 | `/root/m21-r8-five-sensors-20261227T115700/` | `five-sensors/summary.txt` |
| 20 directed lens edges | 11 | `/root/m21-r8-lens-edges-20261227T120410/` | `lens-edges/summary.txt` |
| Snapshot 51 photo | 07 | — | `snapshot/` (summary, preview-1/2.png, photo-1080x1920.jpeg) |
| Recording 5 cycles (final api) | 10 | `/root/m21-r9-recording-20261227T123219/` | `recording/run-final-api.txt` |
| Recording 5 cycles (pre-consent api) | 10 | `/root/m21-r9-recording-20261227T121833/` | `recording/run.txt` |
| Privacy/resource ownership | 14 | `/root/m21-r9-privacy-20261227T122458/` | `privacy/run.txt` |
| R8 evidence carried forward (GTK lifecycle, idle DMA, transport, PWA photo, MemFd endurance) | 05, 06, 09, 12, 15 | `/root/m21-r8-endurance-nv12-20261227T110515/` + Solarflare R8 dirs | `../mission21-r8/` (committed before R9) |

Solarflare's MemFd NV12 endurance (`/root/m21-r8-endurance-nv12-20261227T110515/`,
19000/19000, 649.639 s, 29.273 FPS) is referenced by its handset path — it was
not re-copied here (it is MemFd fallback evidence for gate 15, not DMA-BUF).
