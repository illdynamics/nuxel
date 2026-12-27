# Mission 21 — final accelerated lifecycle acceptance

Status: live candidate deployed; mandatory revised gates remain open.

Historical evidence retained in the accelerated pipeline and 60 FPS
investigation documents: 20 direct start/stop cycles, 10 forced consumer
reconnect cycles, five-sensor smoke and a 60-second full-rate rear-ultrawide
direct run. These results precede the final-finisher buffer correction.

Deployed source corrections: MemFd fallback RAW ownership,
EGL fence retirement after context binding, and integrity worker join before
RAW map teardown. Teardown now finishes submitted GPU work and destroys
remaining fences on the owning EGL context before releasing RAW imports. It
unmaps the actual exported buffer length. The idle V4L2 recycle path cannot
reuse the old RAW DMA-BUF exports and EGL imports after REQBUFS; the candidate
exits that generation for the provider's bounded restart instead of rendering
stale storage. Seamless accelerated idle reacquisition remains BLOCKED until
fresh export/import renewal and physical consumer tests pass.

Application close/reopen, recording cycles, 20 directed lens edges, ten idle
reacquisitions, five 60-second streams, 600-second sustained load and privacy
regression are pending on the updated artifact. No revised-scope PASS is
claimed.

## Second-pass gate review

| Gate | State | Evidence still needed |
| --- | --- | --- |
| 01 GPU acceleration | PASS | Fresh installed-artifact GPU buffer delivery |
| 02 Native RAW export | PASS | Fresh installed-artifact export log |
| 03 RAW CPU-copy elimination | PASS | Fresh installed-artifact `copy_raw=0` |
| 04 Rear-wide application 60 FPS | BLOCKED | Graphical consumer progression and idle recycle |
| 05 GTK acceleration | PENDING | Visible preview, copies, photo, recording |
| 06 PWA acceleration | PENDING | Visible preview, bridge copies, photo, recording |
| 07 Snapshot negotiation | PENDING | Actual negotiated buffer type and graphical result |
| 08 Five sensors | PENDING | Five 60-second updated-artifact streams |
| 09 Application lifecycle | PENDING | Close/reopen and reconnect cycles |
| 10 Recording lifecycle | PENDING | Ten record cycles and resource audit |
| 11 Lens switching | PENDING | Twenty directed edges |
| 12 Idle STREAMOFF | BLOCKED | Export/import renewal and ten reacquisitions |
| 13 Sustained performance | PENDING | 600-second load and metrics |
| 14 Privacy and ownership | PENDING | Revocation and resource audit on new artifact |
| 15 CPU/MemFd fallback | PENDING | Live regression after source correction |
| 16 Durable parity | PENDING | Build, install, hashes and source parity |
| 17 Regression tests | PENDING | C build and live ownership tests |
| 18 Scope transfer | PASS | Transfers recorded in mission brief and plan |

Revised scope verdict: `MISSION_21_BLOCKED`. Original broader contract:
`MISSION_21_IMPLEMENTATION_COMPLETE_PENDING_FINAL_QUALIFICATION` remains
historical, pending the transferred missions. `MISSION_22_READY=NO` until
the idle RAW import lifecycle and application starvation are qualified.

## 2026-12-26 R4 live deployment checkpoint

Source `2449fbea` (ISP source SHA-256 `2897e3f04dd262bc855d70a054b3e54642fc0d6556b82c86a6e12f8f9a292566`) was deployed as `/usr/libexec/nuxel/nuxel-isp` SHA-256 `031947ef7b3650809996726f42ff9484216b5ab18e44a3a7dbf4be78c4be802c`. The prior executable and provider/config copies are at `/root/nuxel-camera-rollback/mission21-r4-20261226/` with `SHA256SUMS`. Rollback: copy the saved `nuxel-isp` to a temporary file in `/usr/libexec/nuxel`, verify its SHA-256, atomically rename it to `nuxel-isp`, then restart only `nuxel-camera-provider.service` and check its status. No rollback was needed during this checkpoint.

Fresh provider generation: an authorized `nuxel` PipeWire client consumed 60 buffers with `gst-launch-1.0 pipewiresrc path=69 num-buffers=60 ! fakesink`; exit 0. Publisher negotiated DmaBuf; shutdown counters showed 61 GPU frames, `copy_raw=0`, `copy_pub=0`, `upload=0.000ms`, zero source gaps and zero PipeWire no-buffer events. A subsequent fresh-generation 3,600-buffer run exited 0; engine counters showed 3,613 GPU frames in 66.111 seconds, **54.7 processed FPS**, 3,937 source frames, zero sequence gaps, zero `pw_nobuf`, `copy_raw=0`, `copy_pub=0`, and `upload=0.000ms`. This is sustained generic transport, below the 60 FPS target. It does not qualify graphical preview or the required 600-second load.

After five-second idle STREAMOFF, the same authorized client timed out after nine seconds (`rc=124`, zero delivered buffers). The engine logged `RAW dmabuf idle reacquisition requires fresh engine generation`, then exited safely; the provider restarted it after two seconds, but the client remained linked to the old node. This proves an idle reacquisition defect at the V4L2/export generation to PipeWire node continuity boundary. A permanent fix requires rebuilding RAW exports and EGL imports for the new REQBUFS generation while preserving the linked PipeWire node, or an equivalent reconnect contract. Never reuse old exports. Gates 04 and 12 remain BLOCKED; application, endurance and privacy gates remain PENDING. Gate 16 source/build/install parity is PASS for this ISP artifact only. Gate 17 provider suite: 10 passed, 4 skipped on host; physical ownership regression remains PENDING. M21 revised scope remains `MISSION_21_BLOCKED`; `MISSION_22_READY=NO`. Reboots/flashes: 0/0.
## Subsequent live RAW generation correction

The ISP now detaches EGL on its owning PipeWire data thread, joins the integrity worker, stops the loop, finishes GPU work, destroys old fences/EGLImages/textures, unmaps exact RAW export lengths, closes old export fds, and then creates a new V4L2 REQBUFS generation with fresh exports. It restarts the same published PipeWire node. The first candidate delivered one idle cycle but failed the next because EGL remained bound to the old data thread; the second candidate added explicit data-thread detach. Installed second-candidate SHA-256: `52ef327bf042bf2643405624e0c1795dedf396559ab62541b59984fe885f7c5a`. Rollback: `/root/nuxel-camera-rollback/mission21-r4-recycle-v2-20261226/` (prior candidate); original pre-R4 executable: `/root/nuxel-camera-rollback/mission21-r4-20261226/`.

Ten consecutive authorized generic PipeWire client cycles after five-second idle STREAMOFF each delivered 60 buffers (`rc=0`) on unchanged node 71. Each cycle logged fresh 12-buffer exports and retained node continuity. At teardown: 600 GPU frames, zero source gaps, `copy_raw=0`, `copy_pub=0`, `upload=0.000ms`, zero no-buffer events; marker worker produced ten hashes after its restart correction. CSIS runtime power was suspended at idle. This qualifies the generic transport/reacquisition portion of gate 12; privacy indicator and graphical app reacquisition remain PENDING. Gate 04 remains PENDING for sustained 60 FPS and graphical delivery; revised mission remains `MISSION_21_BLOCKED` until mandatory gates pass. No reboot or flash.
## Active-stream recovery candidate and 120-second run

The installed v4 ISP SHA-256 `d9cd3abcfe2b0ed0a750b3d7b3625e96bec0c423b4711d45e1cae5764ea8b611` also routes bounded active capture-stall recycle through fresh RAW exports and EGL imports, retaining the PipeWire node. It queries the new V4L2 bytes-per-line for the EGL import pitch. Its predecessor delivered 4,421 frames at 60.0 FPS over 73.662 seconds with zero gaps, then V4L2 stalled and its unconverted RAW recycle path ended the node. The v4 candidate delivered 7,241 frames at 60.0 FPS over 120.684 seconds with zero gaps, zero `pw_nobuf`, `copy_raw=0`, `copy_pub=0`, and `upload=0.000ms`. The 600-second final load is still required; this shorter result is not endurance PASS.

## 2026-12-26 — M21 R5 continuation: clean fixes deployed, sustained + lifecycle qualification, MemFd-fallback defect found

**Continuation checkpoint** `7874cebc` on `cs/pwn-cam-final`; handset boot
`b7027f27-55d0-4acd-9b78-6b4d45e81b0e`, kernel #18, no reboot/flash.

### Recovering the interrupted 600-second test
The previous session was cut by SSH/usage exhaustion while a 600 s consumer
was streaming on the 11:47 engine generation. The consumer had stopped at
11:57:32 (9m50s; SSH session gone), the engine idled with STREAMOFF. The
engine had accumulated two active windows in one generation
(11:47:32–11:57:32, 12:18:42–12:28:41): 71 997 frames / 3 600 s of active
streaming = 60.05 processed FPS, 0 gaps, 0 `pw_nobuf`, `copy_raw=0`,
`copy_pub=0`, `upload=0.000ms`. This exposed a *reporting* defect: the
engine's `wall`/`fps` were measured from the first-ever frame across idle
gaps (`wall=2519.991s fps=28.6`), hiding the real rate.

### Source fixes deployed (r5 final, SHA-256 `18d0e5e8c32470ec68e90c9860de5b807b73f92e11fa410fa8f835d1066b645f`)
- `nuxel-isp.c` active-delivery wall accounting: `active_wall` sums only the
  inter-frame intervals while frames actually flow (gaps capped at 250 ms),
  so `wall`/`fps` describe this engagement rather than the cumulative engine
  lifetime across consumer sessions. (Before: a 65.9 s 10-cycle idle-reacquire
  generation reported `fps=9.2`; now a 62-buffer consumer reports `1.015 s,
  61.1 fps`.)
- `v4l2_recycle_raw_idle()` partial-failure cleanup: export/map/stride/loop
  failures now `goto recycle_fail`, which unmaps every already-mapped export
  with its exact length and closes each export fd, resets pitch and
  `gpu_raw_dmabuf_n`, clears `gpu_recycle_detach_req`, closes the new V4L2 fd
  and returns -1 (caller breaks → provider fresh generation; fail-closed).
- `v4l2_recycle_raw_idle()` detach-timeout and EGL-acquire-failure paths now
  clear `gpu_recycle_detach_req` so the data thread is never left permanently
  detached.
- Build parity: source `shell/nuxel-camera-portal/nuxel-isp.c` built on the
  handset with the qualified flags reproduces installed
  `/usr/libexec/nuxel/nuxel-isp` byte-for-byte
  (`18d0e5e8c32470ec68e90c9860de5b807b73f92e11fa410fa8f835d1066b645f`).
  Rollback of the pre-r5 artifact: `/root/nuxel-camera-rollback/mission21-r5-20261226/nuxel-isp`
  (SHA-256 `d9cd3abc…`, the v4 recycle candidate). Provider-only restart used.

### Qualification on the installed r5 artifact (all counter fields from the engine `isp:` stats line)
- **600 s sustained rear_wide 60 FPS** (fresh provider generation, node 71,
  one consumer `pipewiresrc do-timestamp ! fakesink sync=false`): engine
  `frames=36000 gaps=0 converted=0 src_frames=36481 wall=599.745s fps=60.0`,
  `pw_queued=36000 pw_nobuf=0`, `copy_raw=0 copy_pub=0 gpu_dropped=0`,
  `gpu_frames=36000`, `mean upload=0.000ms submit=0.828ms`,
  `markerhash calls=150 mean=145.4ms`. Consumer `rc=124` is the intended
  `timeout 600` kill. RSS 95.9→100.1 MB (flat), fds 52→58 (flat), thermal
  46–55 °C, single-core CPU 15–18 %. **Gate 13 / Gate 04 sustained PASS.**
- **Five sensors, 60 s each, via `nuxel-camera-set-role` → runtime lease →
  fresh engine generation** (all `gaps=0 copy_raw=0 pw_nobuf=0`):
  `rear_main` S5K2L4 1797 f / 59.835 s = **30.0 FPS** pitch 4032;
  `rear_wide` S5K3P9 3583 f / 59.663 s = **60.1 FPS** pitch 4608;
  `rear_tele` S5K3M3 1781 f / 59.211 s = **30.1 FPS** pitch 4032;
  `front_main` S5K3J1 1807 f / 59.668 s = **30.3 FPS** pitch 3648;
  `front_aux` S5K4HA 1430 f / 59.531 s = **24.0 FPS** pitch 6208.
  Every role switch produced a new runtime lease and re-derived the sensor
  stride. **Gate 08 PASS.**
- **Twenty directed lens transitions** (Euler route over all 5 sensors, 20/20
  edges, fresh role switch + consumer per edge): every edge `rc=0`, 120–125
  frames, `gaps=0`, `copy_raw=0`, `copy_pub=0`, `gpu_dropped=0`, new pitch
  matching the target sensor (6208/3648/4032/4608). Old GPU imports retired by
  a new generation per switch. **Gate 11 PASS** (at the direct-engine level).
- **rear_wide 60 FPS lifecycle matrix** on constant node 83: 20/20 start/stop,
  10/10 immediate restart, 10/10 forced consumer SIGKILL + reconnect, 10/10
  close/reopen with fresh node lookup. **Gate 09 PASS** (generic consumer).
- **Idle STREAMOFF / reacquisition**: `tools/s10plus/tests/mission21-idle-reacquire.sh`
  10/10 cycles, 60 buffers each on unchanged node 69, `PASS: 10 idle
  shutdown/reacquisition cycles and CSIS suspend` (`rc=0`); fresh 12-buffer
  RAW exports every cycle, CSIS suspended after the last consumer.
  **Gate 12 PASS (generic transport).** Graphical reacquisition indicator
  remains PENDING.

### NEW BLOCKER found: MemFd-fallback consumer path delivers no frames
On the installed artifact (and identically on the pre-r5 v4 artifact),
an authorized `gst-launch-1.0 pipewiresrc path=<node> ! video/x-raw,format=NV12 ! fakesink`
(and `video/x-raw,format=NV12,width=1080,height=1920`) negotiates
`camera-gpu: negotiated MemFd-fallback` and the producer runs the CPU
demosaic/queue path (logged `memfd-fallback process ... ddata=... chunk=...`),
but the GStreamer consumer **never leaves PAUSED** and times out (`rc=124`).
A plain `pipewiresrc ! fakesink` (DmaBuf) works (`rc=0`).
This is the exact path used by:
- the Nuxel Camera GTK preview: `pipewiresrc ! video/x-raw,format=NV12 ! videoconvert …`
- the Camera Web / recorder helper: `pipewiresrc ! video/x-raw,format=NV12,width=1080,height=1920 ! videoconvert …`

Consequence: the bridge `record/start` succeeds, the helper pipeline never
reaches PLAYING, the `.part` stays 0 bytes, and `record/stop` reports
`recorder_finalize_timeout` (observed: 10/10 cycles with 0-byte parts).
Follow-up consequence (separate defect): an abruptly SIGKILLed MemFd consumer
leaves the producer's `pw_stream` in STREAMING with the consumer Link global
not revoked (PipeWire 1.4.11), so the sensor stays on at ~60–72 % single-core
CPU with no consumer (the idle gate keys on stream state). A registry
link-count observer was prototyped and rejected (this PipeWire build does not
deliver `global_remove` for that link).

Likely cause (GStreamer `pipewiresrc` 1.4.11, `src/gst/gstpipewiresrc.c`):
`create()` builds the GstBuffer from the consumer-owned pool
(`gst_buffer_peek_memory (data->buf, i)`); with the producer allocating buffers
(`PW_STREAM_FLAG_ALLOC_BUFFERS`, needed by the DmaBuf path) the MemFd path's
`GstBuffer` ends up with size 0 → "Buffer is empty, dropping this", so the
consumer never completes. A fix needs the MemFd-fallback negotiation to let
the consumer allocate (flag/params per negotiated format), which the current
single-flag `pw_stream_connect` cannot express without reworking the
connect/negotiate flow.

### Gate state after this run
| Gate | State |
| --- | --- |
| 01 GPU acceleration | PASS (DmaBuf 60 FPS path) |
| 02 Native RAW export | PASS (12 fresh exports, exact lengths) |
| 03 RAW CPU-copy elimination | PASS (`copy_raw=0`, `upload=0.000ms`) |
| 04 Rear-wide 60 FPS | PASS — sustained generic consumer 60.0 FPS; graphical 60 FPS BLOCKED by MemFd defect |
| 05 GTK acceleration | BLOCKED — MemFd-fallback consumer hangs; graphical preview not qualified |
| 06 PWA acceleration | BLOCKED — same MemFd path; not qualified |
| 07 Snapshot negotiation | BLOCKED — not qualified on r5 |
| 08 Five sensors | PASS (60 s each, native cadence, fresh stride) |
| 09 Application lifecycle | PASS (generic consumer matrix 20/10/10/10) |
| 10 Recording lifecycle | BLOCKED — 0-byte `.part`, `recorder_finalize_timeout`; MemFd defect |
| 11 Lens switching | PASS (20 directed edges, fresh generation each) |
| 12 Idle STREAMOFF | PASS (generic 10/10 + CSIS suspend); graphical indicator PENDING |
| 13 Sustained performance | PASS (600 s at 60.0 FPS, stable memory/fds/thermal) |
| 14 Privacy and ownership | PENDING (not re-run on r5) |
| 15 CPU/MemFd fallback | **FAIL** — MemFd-fallback consumer receives no frames |
| 16 Durable parity | PASS (source→build→installed hash `18d0e5e8…`) |
| 17 Regression tests | PASS for provider suite (10 passed / 4 skipped); `test-camera-native.py` 2 pre-existing NameError failures (os not imported) on HEAD |
| 18 Scope transfer | PASS (recorded) |

Revised scope verdict: **`MISSION_21_BLOCKED`** — gates 05/06/07/10 and 15 are
blocked by the MemFd-fallback delivery defect, which also underlies the
recording finalize timeout. `MISSION_22_READY=NO`.
Reboots/flashes in this continuation: 0 / 0.

## R7 checkpoint — 2026-12-26 21:03 CET

On boot `b7027f27-55d0-4acd-9b78-6b4d45e81b0e`, installed and running
`nuxel-isp` matched R5 SHA-256 `18d0e5e8c32470ec68e90c9860de5b807b73f92e11fa410fa8f835d1066b645f`.
The exact starting ISP, provider, unit, drop-ins and calibration were saved at
`/root/nuxel-camera-rollback/mission21-r7-20261226/`; byte comparisons for
the ISP and unit passed. Restore procedure: stop only
`nuxel-camera-provider.service`, copy the saved ISP to a temporary file next
to the installed binary, verify its hash, rename atomically, and start only
that camera unit. Do not use the older R5 rollback without checking its hash.

The bounded `nuxel` session reproducer
`tools/s10plus/tests/mission21-memfd-reconnect.sh` saved snapshots and logs at
`/tmp/m21-r7-repro-20261226/` on the handset. On node 54, serial 55, client A
requested one NV12 buffer and reached EOS (`rc=0`). Immediate identical B
timed out (`rc=124`, no EOS). C and D requested 60 each and also timed out
(`rc=124`). A's camera link was `active` with NV12 format; B's link existed
but remained `init` with no format, and B's node stayed `suspended`. The source
node remained `running` after A disconnected, with its old NV12 Format and
Buffers params still set. Thus the first observed difference is link format
negotiation, before buffer delivery; the earlier empty-chunk explanation is
not established for this reconnect failure. No production fix was deployed.

The unlinked source kept rear CSIS `active`. After verifying no camera client,
the exact stuck ISP PID was terminated through camera-specific recovery; its
parent started a fresh generation. The replacement reached idle STREAMOFF and
CSIS `suspended`. One PipeWire and one WirePlumber remained. The native offline
test's missing `os` fixture and stale exact result assertion were corrected;
its denial test passes and its encoder test still skips on this host because
the GStreamer C library is absent. The provider offline suite passes 10 tests
with four GI-dependent skips.

Open: determine why a completed MemFd consumer leaves the producer Format
latched and a later link in `init`; compare DMA-BUF control and both mixed
orders, then implement and deploy a source correction and rerun all affected
gates. MemFd compatibility and the full 18-gate matrix remain unqualified.

### R7 DMA-BUF control on the recovered generation

Two consecutive unfiltered one-buffer GStreamer clients used actual
`video/x-raw(memory:DMABuf)` caps and both reached EOS (`rc=0`) on the same
node 54. Their logs are `/tmp/m21-r7-dma-1.log` and `-2.log` on the handset.
After both exited, the producer node returned to `suspended`, its Format
parameter cleared, and rear CSIS suspended after the idle interval. The
MemFd first client, by comparison, left the producer `running` with Format
latched after EOS; that is the earliest observed state divergence. This
narrows the correction to MemFd teardown/ownership or producer activation,
without yet proving which callback retains that state.

### R7 mixed order

A fresh idle generation ran DMA-BUF one buffer (`rc=0`), then MemFd NV12 one
buffer (`rc=0`), then DMA-BUF one buffer (`rc=124`). The MemFd disconnect thus
poisons subsequent DMA-BUF negotiation too; the fault is at source/graph
lifecycle rather than a later MemFd copy loop alone. Logs are target
`/tmp/m21-r7-mixed-*.log` and graph `/tmp/m21-r7-mixed-after.json`.
The exact stuck ISP PID 1842625 was recovered after verifying no client.

### R7-ZWEI 2026-12-27 — root cause of the MemFd wedge and the production fix

The R5/R7 "MemFd consumer never leaves PAUSED" diagnosis was incomplete. On
the generation-tagged binary lineage (`9f4953c3` → installed ISP SHA-256
`1068098acb20fc528fa99b6b35d53ad826907ae3ded75180b927c9a903b5d07a`) the real
failure chain for rear_wide was:

1. The GPU-active provider runs `--out-fps 60` with no `--src-fps` for
   rear_wide (S5K3P9 sensor at 60 fps), so the ISP executes `src_fps=0 step=1`:
   per-frame CPU demosaic at ~31 fps against a 60 fps sensor.
2. The capture ring overflows (`gaps=1386` in 47.8 s) and a silent `break`
   path ends the generation with rc=0 (engine always `_exit(0)` after loop);
   the supervisor restarts within 2 s ([n/8], max 8). Four generations since
   00:34 all ended rc=0 with `copy_raw=frames gpu_frames=0` — including one
   that died mid-session while the GTK app was alive (the silent R6 "restart").
3. The GTK app treated bus ERROR/EOS as fatal; its single reconnect could fail
   terminally at the `authorize()` stage during a provider restart, leaving the
   window silently dead with no PipeWire client (old PID 2358771: linked
   02:49:23, STREAMOFF 02:49:28, never retried).

Production fix (commit `2acd3c8f`, installed and running):

- `nuxel-isp.c`: cause logging at every silent break (`capture poll failed
  errno=…`, `in-generation V4L2 recycle failed after N frames` ×4 sites,
  `starvation recycle budget exhausted` ×3, `V4L2 QBUF failed errno=…` ×2);
  MemFd decimation guard — when `out_fps > 30 && step == 1 && no GPU DMA-BUF
  negotiation`, requeue every other selected source frame as an intentional
  conversion (`converted++`) with a one-shot log. The first deploy keyed on
  `src_fps>30` (0 in GPU mode, guard never fired); corrected to `out_fps>30`
  and verified firing live at 02:49:23. DMA-BUF full-rate path untouched;
  front_aux (24 fps) never engages.
- `nuxel_camera_native.py`: bounded preview reconnect (≤3) on bus ERROR/EOS
  with honest detail label; `_reconnects` resets once a verified frame flows;
  recording keeps failure semantics.

Live qualification on installed `1068098a` (boot `b7027f27-…`, kernel #18,
0 reboots/flashes at that point):

- Fresh GTK consumer linked 03:20:18 (`camera-gpu: negotiated MemFd-fallback`,
  RAW dmabuf fresh exports=12, generation renewed), survived >60 s — the old
  failure modes died at 48 s or mid-session.
- Photo via real UI tap (360,1080): `nuxel-20261227T022649Z-dd2455d040.jpg`
  (18→19), mjpeg 1080×1920 yuvj420p decoded, mean 16.7 range 16–25 (dark
  static scene; capture requires verified state + frame <1 s old).
- Recording via real UI: staged `nuxel-cam-d427f1d8e71c4d2fbd05.part` grew
  ~316 KB/s with a real mic link (`alsa_input.hw_0_13 → nuxel_camera_native.py`);
  beep played through the speaker mid-record; auto-stop (90 s staged cap)
  finalized `nuxel-20261227T023418Z-23d6a56d2f.mp4` 26.1 MB, h264 1080×1920
  (89.83 s) + aac 48 kHz stereo (90.01 s), volumedetect mean −27.3 dB /
  max −0.7 dB = real authorized mic audio. Manual Stop tap missed because the
  layout shifts while recording ("Recording with microphone Ns" label);
  auto-stop guarantees finalization ≤90 s. Mid-record Stop coordinates to be
  re-derived by screenshot in the gate-10 cycles.
- Second concurrent NV12 client (parity-consumer, node resolved fresh = 54):
  `rc=0 received=300 eos=1 memfd=300 dma=0 empty=0 other=0`, buffers NV12
  1080×1920 planes=1 memory=fd size=3110400, `delivered_fps=28.448`
  (decimated preview cadence vs the 60 fps sensor — honest), max_gap 116 ms,
  p95 gap 37.7 ms. Multi-client MemFd proven live alongside the GTK app.
- Clean close (SIGTERM exact PID 2451756): camera links 0, published node
  retained, ALL FOUR CSIS devices suspended autonomously after the idle
  interval (`isp: no consumers for 5s; sensor STREAMOFF` 03:38:33).
- Regression rerun after the patches: `test-camera-native.py` +
  `test-camera-provider.py` + `test-camera-offline-gates.py` +
  `test-camera-runtime.py` = **84 passed, 5 skipped** — identical counts to
  the R6 baseline (11 native/provider + 73 offline/runtime); the two reported
  `os` NameErrors do not reproduce (fixed by the `b56b895d` fixture repair),
  assertions unchanged.

Rollback: `/root/nuxel-camera-rollback/mission21-r7-zwei-20261226/` holds
`nuxel-isp-predecimate-36519b16` (R7 parity artifact) and
`nuxel_camera_native.py.pre-decimate-92f88f52`.

Pending at this checkpoint: 600 s MemFd endurance result (consumer launched
03:41, detached; handset went unreachable ~03:52 — boot ID to be reverified),
DMA-BUF 36 000/600 s control rerun on `1068098a`, parity matrix + mixed orders
+ ten-open + forced-death ×3 + idle-reacq ×10 on the new binary, gate-09
×10 genuine close/reopen + ×10 forced disconnects, gate-10 recording cycles,
PWA (gate 06) and Snapshot (gate 07) graphical cycles, privacy revoke/restore
(gate 14), docs/push finalization.
# R8 resurrection checkpoint — 2026-12-27

New boot `8959c560-ed78-444c-b049-83018e41d111` after the reported 0% battery outage. The interrupted 17,000-frame MemFd log was absent and cannot count as endurance evidence. The final ISP `1068098a…` was hash-identical installed/running. On this boot, ten consecutive one-buffer MemFd opens and the sequential MemFd/DMA-BUF 1,1,60,60 matrix passed with real negotiated memory types and exact EOS counts. Evidence: `evidence/mission21-r8/{tenopen,short-matrix}.log`. These short checks do not close 600-second or graphical gates. Battery was 8–11% and charging; prolonged runs deferred until adequate reserve. The provider was manually restored from an inactive boot state; its runtime service boot ordering cycle was corrected in the tracked and installed unit, but reboot qualification is pending. See `evidence/mission21-r8/checkpoint.md`.

R8 later proved normal-launcher CameraPWA moving preview and a decoded JPEG. Home backgrounding left the camera link and receiver active beyond 14 seconds; forced app close released them. This is an observed resource lifecycle failure, not a PASS for gates 06, 09, 12 or 14. Three PWA-local attempts did not correct it and were reverted. Exact current status and evidence: `evidence/mission21-r8/checkpoint.md`.

R8 subsequently passed ten 60/60 DMA-BUF post-idle reacquisitions with all CSIS receivers suspended after every idle interval, ten process-level GTK graphical launch/close cycles with concurrent MemFd 60/60 clients and clean release, and ten forced client death/reopen cycles with 60/60 MemFd reacquisition. This closes those subcases only. The first GTK harness run had a syntax error and was discarded; the corrected run is in `evidence/mission21-r8/gate09-rerun.log`.

The next same-artifact transport matrix passed 20 sequential 60-frame DMA-BUF start/stops, ten immediate one-frame DMA-BUF restarts, and both legs of all four MemFd/DMA-BUF transport-order transitions without provider restart. Final CSIS state was suspended. Evidence: `evidence/mission21-r8/transport.log`. These do not replace the required graphical application cycles or endurance.
