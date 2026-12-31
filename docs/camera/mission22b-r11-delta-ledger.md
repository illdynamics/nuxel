# M22B R11 delta ledger

## Entry state

- Local/remote/PR #148 `8d63ca34`; worktree `~/x/nuxel-cam-m22b-final`, branch
  `cs/camageddon-m22b-final`. Corrected R9D kernel `4.14.253-g73727632c863-dirty #2`
  running unchanged; boot ID `cbfbe345-e691-4050-bc43-3ca294fb8821` at entry.
- Live artifacts: CIS `c329e07d496e9d6dbdd51973d975b5be59cb33464ecdfa3756368b250d06c623`,
  CSIS `29bd4fcdc0c61f259ff466b867a6970df658d67094ddedc8e058a7650a94d01f`,
  ISP `8e3626b4c8cd4f6428b9377b8d61472a6c6e3257c293f3d444d655e2665b1300`,
  five firmware hashes match R5. Provider, runtime, bridge, web, wayland active.
  `rear_main_60=N`, `maximum_modes=N` (0444 read-only after module load).
- Preserved: corrected R9D BOOT `a9697b31c8feb7110eec4882ea50fdf434dc851379db13d6f116ede7d229d4ad`,
  independent #18 rollback `4cd6a46020ba325ebd1e798620805b36a0d2ad36e995c587aadb31e0d164c5b5`,
  R7 experimental CIS/CSIS pair (`4d3c3bc3…`, `06833864…`), R5-R10 evidence.

## Phase A — ledger reconciliation

- Inherited R8 RAW manifest: 445/457 verified, 57/60 streamable modes fully
  qualified, twelve outstanding gates: 2L4-A01 `lens_transitions` (1),
  4HA-A06 `cycles_20`,`immediate_restarts_10`,`transitions_30_60`,`lens_transitions` (4),
  3M3-A06 seven (`capture_1/8/30/120/300`,`cycles_10`,`sustain_60s`).
- **3M3-A06 vs -A07 discrepancy resolved**: the matrix row-and-source ordering
  (`s5k3m3_modes[]`, firmware slots) gives A06 = 1504x1504@30 (STREAM_ORDINARY,
  controller-table matches `1504x1504`, 0x106) and A07 = 1920x1080@60.3
  (`0x107`). The R8 ledger's "3M3-A06" experimental candidate is the R7
  `s5k-cis-tele-handoff.ko`/`exynos9820-csis-736-handoff.ko` pair, and the R10
  summary's "3M3-A07" is the installed ARTIFACT-identity 60 fps mode. Both were
  exercised in R11.
- 445 + 12 = **457/457 RAW gates**; **60/60** streamable modes fully qualified;
  2L4-A00 stays ENUM_ONLY/source-gated (not counted).

## Phase B — module-parameter blocker exterminated

- Root cause from `drivers/s10-camera-v4l2/s5k-cis.c`: `rear_main_60` and
  `maximum_modes` are `module_param(..., 0444)`; `s5k_model_set_modes[]`
  copies them into `modes[i].stream_mode` only during probe from the module
  parameter defaults (`modes[2].stream_mode = rear_main_60;`
  `modes[1].stream_mode = maximum_modes;` etc.). They are unwritable at runtime
  by design. Supported path is a clean module reload.
- Clean-state procedure verified: `systemctl stop nuxel-camera-provider`;
  wait for `nuxel-isp` exit (0 left); `rmmod exynos9820-csis` (rc 0, refcnt 0),
  `rmmod s5k-cis` (rc 0); `modprobe s5k-cis rear_only=1 rear_extra=1 rear_tele=1
  front_main=1 front_aux=1 rear_main_60=1 maximum_modes=1`; `modprobe
  exynos9820-csis`; `systemctl start nuxel-camera-runtime` then provider.
  No forced removal, no busy module unload; boot ID constant.
- Experimental 3M3-A06 pair: bounded script loads the R7 exact hashes, binds
  only 3M3 on 6-002d, runs captures, and restores baseline in a `trap EXIT`
  (verified: baseline `c329e07d`/`29bd4fcd` restored, provider active, same
  boot). No reset, no panic; `dmesg` clean; `/proc/last_kmsg` unchanged.
- Production defaults re-asserted after every window. R11 ends with
  `rear_main_60=N maximum_modes=N`, baseline module hashes, provider active.

## Phase C — RAW gates closed

Evidence `/root/m22b-r11-matrix/evidence/raw-matrix.jsonl` (host copy under
`/Users/wicked/x/nuxel-recovery/beyond2lte/m22b-r11/`), all artifacts
identity-matched to the R11 baseline or the exact R7 experimental pair.

- 2L4-A01 (4032x2268@60, `rear_main_60=Y`) `lens_transitions` 6/6 phases PASS
  (rear_main→rear_tele→front_main→front_aux→rear_wide→rear_main), identity and
  boot continuous, 6 s of 30-frame controls zero gaps.
- 4HA-A06 (768x576@120, `maximum_modes=Y`) `cycles_20` (20×8-frame start/stop),
  `immediate_restarts_10` (restart gap <=100 ms, <=1 s limit),
  `transitions_30_60` (4HA-A06→A01→A06, 124/31/124 fps), `lens_transitions`
  6/6 phases PASS; every capture zero gaps/receiver/DMA, CMA pool recovered.
- 3M3-A06 (1504x1504@30) with the exact R7 pair `4d3c3bc3`/`06833864`:
  `capture_1/8/30/120/300` (zero gaps, 30.1-36.1 fps, 64/64 distinct), `cycles_10`
  (10×8-frame zero-error), `sustain_60s` (1980/1980 frames, 65.87 s,
  30.06 fps, zero gaps, receiver/DMA 0). Also ran a longer 1980-frame bounded
  run (same result) and a 10-cycle tail before the canonical runner re-run.
- Result: **457/457 RAW gates**, **60/60 streamable modes fully qualified**;
  all twelve inherited gates closed; 2L4-A01 now full (was missing only lens),
  4HA-A06 full, 3M3-A06 full. No mode was silently removed.
- 3M3-A07 (1920x1080@60, STREAM_ORDINARY) fully requalified on the corrected
  kernel (`capture_1/30`, `cycles_20`, `immediate_restarts_10`,
  `transitions_30_60`, `lens_transitions` 6/6); no reset.

## Phase D — recordingageddon

Production CameraPWA REST path: `nuxel-http-bridge` → `nuxel-camera-preview-stream.py`
(pipewiresrc → videoconvert I420 → tee → vp8enc deadline=1 cpu-used=8 threads=4
target-bitrate=4 Mbps → webmmux; pulsesrc → audioconvert → audioresample 48 kHz
stereo S16LE → opusenc 128 kbps). Bridge `--max-seconds` cap raised from 300 to
a bounded 900 (operator env `NUXEL_CAMERA_RECORD_MAX_SECONDS`, floor 5, ceiling
900); tracked source and deployed `/usr/lib/nuxel/nuxel-bridge/api.py`
`fce59b43fe9c099878774829df8da29c7b5e7fdbbc75aee40808341d9fefb028` (backup
`/root/m22b-r11-bridge-backup/api.py.pre-r11-20261229T131201Z`).

- **10 lifecycle cycles PASS** (`cycles.log`, 2026-12-29T12:12Z): each start→
  `.part` grows→stop→finalized 7.66-7.73 s VP8 1920x1080 + Opus 48 kHz stereo
  WebM, 0 decode errors, provider restored, camlinks 0.
- **60 s PASS** (`60s.log`, two clean runs): 59.61 s and 59.59 s clips,
  31.3 MB, VP8 1920x1080 + Opus 48 kHz stereo, packet PTS monotonic (0
  non-monotonic), per-stream decode rc 0 / 0 error lines, audio span 59.57 s.
  Cadence ~27 fps (within the historical application-path 27.9-30.1 fps; the
  VP8 software encoder isolated at 1080x1920 threads=4 cpu-used=8 measures only
  ~32 fps, so 30 fps is marginal on this hardware under load). A bare
  `ffmpeg -f null -` emits 12 "non monotonically increasing dts to muxer"
  lines from the null MUXER re-quantizing frames onto a 30 fps timeline; the
  container PTS and per-stream decode are clean (documented, not a decode error).
- **600 s PASS** (`600s.log`, 2026-12-29T12:30:48Z, 599.61 s): 310324496 bytes,
  VP8 1920x1080 + Opus 48 kHz stereo, video 14082 packets (span 598.63 s),
  audio 29981 packets (span 599.59 s), 0 non-monotonic, per-stream decode rc 0
  / 0 error lines, A/V span delta 0.96 s over 599.6 s (0.16 %), provider
  restored, camlinks 0, csis 0, boot continuous, no reset, no panic.
  Cadence declines 26→20 fps as thermal reaches 76-77 C under load avg ~18 —
  expected software-VP8 marginality, not a fault.
- Privacy/consent: recording route enforces `CheckPermission` `camera:capture`
  and the global privacy switch (`blocked=false`); the existing privacy gate
  remains authoritative.
- Test clips under `/var/lib/nuxel/media/videos/Nuxel Camera/` were removed
  after decode evidence to recover the ~129 MB they occupied; inventory/hashes
  retained in `r11-clips-inventory.txt`.

## Phase E — production restoration

- `rear_main_60=N maximum_modes=N`, `s5k-cis.ko c329e07d…`, `exynos9820-csis.ko 29bd4fcd…`.
- Five-camera switch regression: rear_main→rear_wide→rear_tele→front_main→
  front_aux→rear_main all `selected:true` (provider stopped for the handover,
  then restarted and active).
- Recording smoke PASS after restore (7.54 s VP8/Opus WebM, 0 decode errors).
- Wi-Fi (`wlan0 192.168.178.207/24`), ZeroTier (`ztly5zthnf 10.11.12.99/24`),
  USB SSH all active. No orphan workers, no stale leases (`camlinks=0`,
  `csis_active=0`), CMA pool healthy (CmaTotal 360448 kB, no leak), thermal at
  idle 38-73 C after the endurance run settling.
- Bridge change left deployed (needed for the 600 s gate); backup retained.

## Phase F — gaps and honest disposition

- RAW: 457/457, 60/60 streamable modes fully qualified.
- Recording: 10/10 lifecycle, 60 s PASS, 600 s PASS (software VP8 marginal
  cadence under thermal load; documented, not hidden).
- Remaining out-of-scope / historical: 2L4-A00 is ENUM_ONLY by design (source
  §39 stock conflict; not streamable, excluded from the denominator); MFC /
  FIMG2D remain DEFERRED_OUTSIDE_CAMAGEDDON; 1080p60 recording remains
  unavailable under the MemFd 30 fps guard (documented R5/R6 limitation).
- No new kernel rebuild, no BOOT flash, no TWRP, no reboot; corrected R9D
  kernel preserved; boot ID unchanged.
