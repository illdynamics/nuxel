# Mission 21 R7 Zwei live checkpoint — 2026-12-26

## Identity, safety, and rollback

- Branch at entry: `cs/pwn-cam-final`, HEAD/upstream `bb3b477fc8002e4d31cae8d4e03ffcc39999ed50`; pre-existing dirty `m21.md` and untracked briefs preserved.
- Target: `ssh nuxel-s10`, Samsung BEYOND2LTE EUR OPEN 26, kernel `4.14.253-g73727632c863-dirty #18`, boot `b7027f27-55d0-4acd-9b78-6b4d45e81b0e`.
- Starting installed/running ISP SHA-256: `18d0e5e8c32470ec68e90c9860de5b807b73f92e11fa410fa8f835d1066b645f`.
- Exact starting ISP, provider, unit and drop-ins: `/root/nuxel-camera-rollback/mission21-r7-zwei-20261226/` on target. `SHA256SUMS` and a byte comparison passed. Atomic restore was exercised after a rejected trigger-mode candidate: copy saved ISP to a temporary file beside the live ISP, `cmp`, rename, camera-provider-only restart, and verify installed/running SHA-256. No audio restart, reboot, flash, or unrelated worktree change.
- The app-switch lock was free and no camera client was present before deployment. Exactly one PipeWire and one WirePlumber were observed; CSIS suspended at idle.

## Failing boundary and controlled changes

- Baseline native NV12 consumer A received one nonempty `fd` memory buffer and EOS. B received none and timed out. A's link vanished, but source node 54 stayed `running` with plain NV12 Format latched; B's link stayed `init` without a format. `native/m21-r7-zwei-native-nv12-*.json` records the graph. Four DMA-BUF controls received 1, 1, 60, 60 nonempty buffers with real `dmabuf` memory and EOS, on one node without restart.
- Registry link removal based deactivation failed: PipeWire did not deliver the link/peer removal to the producer before B's timeout. `PW_STREAM_FLAG_TRIGGER` broke the first NV12 client. Consumer allocated MemFd still failed on B. All three candidates were removed; the R5 hash was verified after rollback.
- Controlled successful change: moved the full CPU NV12 demosaic out of PipeWire's realtime `process` callback onto the capture thread. In the callback only a bounded NV12 `memcpy` remains. Sequential NV12 A/B then both reached EOS, and the producer changed STREAMING→PAUSED after each client. The first conversion directly from the exported RAW map was too slow: the 60-buffer request timed out after 14 identity buffers in 20 s. Staging RAW into cached scratch before conversion resolved that throughput failure; only MemFd compatibility pays this RAW copy.
- Current candidate source `shell/nuxel-camera-portal/nuxel-isp.c`, source SHA-256 `41f98dd3581b663dac9e887b049c530e55bc5c841f5b61105f23efbab863b24b`, installed and running ISP SHA-256 `22d1234c158bd41c0bae5c80aaa6de0280a21352673dcbecb3294ce6b3c43b05`.

## Current results on cached compatibility candidate

- `mission21-reconnect-matrix.sh` NV12 1, 1, 60, 60: all `rc=0`, EOS and exact identity counts on node 54 / serial 38937, no restart. Mixed DMA→NV12→DMA→NV12→DMA(60) all passed. Ten further sequential NV12 one-buffer opens passed; rear CSIS suspended after the normal idle interval. Target evidence: `/tmp/m21-r7-zwei-cached-{nv12,mixed,ten}/`.
- Native consumer NV12 1, 1, 60: all `rc=0`, EOS, nonempty `fd` memory; 60/60 in 2.312 s. Target logs: `/tmp/m21-r7-zwei-cached-native-{a,b,c}.log`. DMA-BUF native control before the change was 1, 1, 60, 60, all `dmabuf`, nonempty, `rc=0`.
- Host provider/native tests: `11 passed, 5 skipped` (GI and target GStreamer C dependencies unavailable on host). Shell syntax and `git diff --check` passed.
- A same-candidate 3,600-buffer DMA-BUF regression is running. Recording, real GTK/PWA/Snapshot graphics, privacy, forced MemFd death, application copies, and all 18 final gates remain to be qualified. No Mission 21 PASS is claimed.

## Next experiment

Finish the 3,600-buffer DMA result. Verify source/build/running parity, then perform a controlled MemFd forced client termination and post-idle reacquisition. If stable, run real GTK/Camera Web/Snapshot through normal portal identities, real record/start→stop and playback, and affected lifecycle matrix. Record application copies and cadence separately. If a candidate regresses, restore the saved R5 executable and preserve this evidence.

## 2026-12-26 22:xx CET — sustained reconnect defect remains open

- The bounded counted GStreamer client verified ten immediate MemFd one-buffer opens then DMA-BUF 600/600 EOS on one node/serial. A fuller same-generation matrix passed NV12 1,1,60,60 and DMA-BUF 1,1,60,60 and mixed short opens, but its final DMA-BUF 3,600 request received only 1,948 in 80 s (no EOS). Evidence on target: `/tmp/m21-r7-zwei-native-{after-ten,full}/`.
- After the normal five-second idle STREAMOFF, another DMA-BUF 600 request received only 5 in 20 s. Bounded ISP counters at `/tmp/m21-r7-zwei-post-idle-counters.jsonl` show the RAW queue at eight, eight pending RAW buffers, no outstanding EGL fences, rising `pub_nobuf_busy`, and a live PipeWire link. Plain `gst-launch` also timed out, so this is not specific to the counted appsink.
- A controlled fresh-generation sequence with the diagnostic ISP: DMA-BUF 600/600, MemFd 60/60, then DMA-BUF 475/600 in 20 s. Diagnostic source `/tmp/m21-r7-isp-busy.c`, installed/running SHA-256 `c2ec67eb43896b09716cb1141d1e0957b2475de5afc29508ae84cfe6bb0a7469`; target `/tmp/m21-r7-zwei-busy-sequence/`. At add, all 16 output SPA Busy counts were zero; after the failed client, multiple output counts were `-1`, whereas removal after the first successful DMA and MemFd clients showed zero. Another fresh sequence repeated 600/600, 60/60, then 521/600 using diagnostic binary `635748cbd66756577fc62cead1d1a90af11311c4f5562b323f6e0e99b87b639f`.
- Current target boot remains `b7027f27-55d0-4acd-9b78-6b4d45e81b0e`; camera-only provider restart was used for bounded instrumentation. Poll candidate `5184fb280472841014a50c439a9ca517fbaf3247c8e02990e968d960d5873f72` is saved as `/root/nuxel-camera-rollback/mission21-r7-zwei-20261226/nuxel-isp-poll-candidate`; R5 rollback remains available. No audio restart, reboot, flash, or owner media change in this continuation.
- **Next:** capture SPA Busy counts during no-buffer stalls (the current diagnostic's periodic branch still needs enabling), distinguish a PipeWire buffer ownership imbalance from consumer withholding, then implement the smallest source correction and rerun the exact failing 600-frame sequence before the 18-gate matrix. No Mission 21 PASS claimed.

## 2026-12-26 22:xx CET — generation correction passed controlled differential

- The first failing boundary was a stale `rawq` publication slot retained after MemFd EOS. The fresh MemFd 60/60 run left `rawq_head-tail=1`, no outstanding RAW DMA-BUF pending references, and a paused source. The next DMA-BUF session could consume that slot under a different negotiated format. Under the failing sequence, all 16 output SPA Busy counts reached one and the RAW queue filled; GStreamer without buffer-pool sharing also stalled, so copying at the consumer was not a repair.
- Tracked ISP now tags each RAW publication slot with the stream generation. On a new stream generation, the data loop drops unsubmitted older slots before acquiring an output buffer and releases their RAW reference. Publication during a paused stream is discarded. The normal EGL fence and submitted-frame lifetime are untouched. Poll-based fence retirement correction remains. This is source SHA-256 `4f301b2f03d3439367cd21c1f0193b178e4e757fe7b7bd78e087256be2272eda`.
- Controlled before/after on the same board/boot: prior diagnostic candidate `635748cb…` gave DMA-BUF 600/600, MemFd 60/60, then DMA-BUF **521/600 in 20 s**. Generation candidate `22ca7b1f…` gave **600/600, 60/60, 600/600** with EOS and real transport identities. A subsequent same-generation DMA-BUF 3,600/3,600 reached EOS in 60.669 s, delivered 59.624 FPS, max gap 36.733 ms, P95 gap 23.186 ms, no empty buffers. Target evidence `/tmp/m21-r7-zwei-generation-{sequence,long}/`.
- Temporary buffer-count logging was removed. Clean production source compiled to `/tmp/m21-r7-isp-final` and was atomically installed; installed/running ISP SHA-256 `0f5d752cd398c96ecadbd2118dde3881060057f62a0420d4047af3a1ddea9cb5`. The prior generation diagnostic is saved in `/root/nuxel-camera-rollback/mission21-r7-zwei-20261226/nuxel-isp-generation-diagnostic`, and the earlier poll candidate plus R5 baseline remain saved. Camera-only provider restart, no audio restart/reboot/flash.
- The full MemFd/DMA-BUF short and 3,600-frame matrix on the **clean final artifact** is running at `/tmp/m21-r7-zwei-final-matrix/`. Follow it with idle/forced-death recovery, graphical application and recording gates, final endurance, parity, regression and source commit/push. No final gate PASS is claimed from the diagnostic artifact.

## R7-ZWEI checkpoint 03:40 CET — GTK gate 05 core proven, endurance launched
- Boot b7027f27-55d0-4acd-9b78-6b4d45e81b0e, kernel 4.14.253 #18, reboots/flashes 0/0. ISP installed 1068098acb20fc528fa99b6b35d53ad826907ae3ded75180b927c9a903b5d07a (source 1e0023de… decimation guard + cause logging); app py installed==source 21fe2f27… (bounded preview reconnect). Provider py 3ab106cb… unchanged.
- Root cause (R6 wedge): rear_wide GPU-active provider runs src_fps=0/step=1 at --out-fps 60 → CPU demosaic ~31fps vs 60fps sensor → ring overflow, gaps=1386/47.8s, silent break rc=0 ends generation; app treated bus EOS as fatal, single reconnect's authorize could fail terminally during provider restart → window silently dead (old PID 2358771: connected 02:49:23, STREAMOFF 02:49:28, never retried).
- Fix verified live: fresh app PID 2451756 linked 03:20:18 ("camera-gpu: negotiated MemFd-fallback", RAW exports=12, generation renewed), survived >60s (old modes died at 48s/mid-session). Decimation guard fired 02:49:23 log line.
- Photo: tap(360,1080) → nuxel-20261227T022649Z-dd2455d040.jpg (18→19), mjpeg 1080x1920 yuvj420p decoded, mean 16.7 range 16–25 (dark static scene; live-frame proof = capture requires verified + frame<1s).
- Recording: Record button at tap(360,1140) when preview idle-label; staged nuxel-cam-d427f1d8e71c4d2fbd05.part grew ~316KB/s; real mic link alsa_input.hw_0_13→nuxel_camera_native.py; beep via paplay (speaker) mid-record; auto-stop 90s finalized → nuxel-20261227T023418Z-23d6a56d2f.mp4 26.1MB, h264 1080x1920 (89.83s) + aac 48k stereo (90.01s), volumedetect mean -27.3dB max -0.7dB = real audio. Manual stop tap missed (layout shifts while recording; label "Recording with microphone Ns"); auto-stop guaranteed finalization ≤90s.
- Second client concurrent with GTK: parity-consumer nv12 node 54 count=300 → rc=0 received=300 eos=1 memfd=300 dma=0 empty=0, NV12 1080x1920 planes=1 memory=fd size=3110400, delivered_fps=28.448 max_gap=116ms p95=37.7ms → decimated MemFd cadence honest (~28.4fps vs 60 sensor).
- Clean close: SIGTERM exact PID 2451756 → APP-GONE; camera_links=0, node published retained, ALL 4 CSIS suspended (ISP "no consumers for 5s; sensor STREAMOFF" 03:38:33) → autonomous power-down proven. Close-button tap (360,1455) ambiguous (window stayed act=1, stream stopped); use process-level cycles for gate 09.
- Screen 720x1520; preview bbox (252,384)-(468,774); buttons idle-label: Preview~985 Photo~1080 Record~1140; btn_row Retry/Photos/Close ~1305/1375/1455.
- Next: 600s MemFd endurance (17000 bufs) background; local regression rerun; PWA token prep; then parity matrix on 1068098a, forced-death×3, idle-reacq×10, gate 09 ×10 cycles, gate 10 recording cycles w/ mid-record Stop coords, PWA full cycle, Snapshot, privacy, docs+push.

## Outage note 04:28 CET
Handset unreachable from ~03:52 CET: ZeroTier (10.11.12.99) and LAN
(192.168.178.167) both dead simultaneously, ARP incomplete → device-level
event (reboot/wedge/power), not an sshd issue. 600 s MemFd endurance consumer
was detached on-device at ~03:41 (setsid/nohup, `/tmp/m21-r7-endurance-memfd.log`,
node resolved fresh = 54, count=17000 timeout=604) — result unverified; if the
boot changed, /tmp may be wiped and the consumer must be rebuilt from tracked
`tools/s10plus/tests/mission21-pw-gst-consumer.c` (result printf parity with
installed binary confirmed at source line 107). Reconnect loops: loop1 gave up
04:25 after 60 attempts; loop2 running to ~04:57. On reconnect: run
/tmp/m21-r7-runbook.sh equivalent (identity, boot compare vs b7027f27-…, journal
-b -1 tail if rebooted, service/hash/role/CSIS/node checks), then endurance
result-or-rerun, DMA-BUF 36000/600 control, parity matrix nv12/dma/mixed,
ten-open, forced-death ×3, idle-reacq ×10, gate09 ×10+×10, gate10 5 GTK + 5 PWA,
gate07 Snapshot, privacy gate 14, docs+push. Harnesses staged locally:
/tmp/m21-r7-{runbook,gate09,gate10,gate07-snapshot,tenopen}.sh,
/tmp/m21-r7-pwa-session.py (token minted; CameraPWA grants present).

## Outage addendum (05:25 CET, ~93 min down)

Handset unreachable since ~03:52 on BOTH ZeroTier (10.11.12.99, ARP-level dead,
node absent from ZT peers) and LAN alias (192.168.178.167, incomplete ARP).
Full /24 sweep at 05:01 found only .1/.78/.142/.251 up; .78/.142 have no open
ports (not the handset, no new DHCP lease for it). mDNS silent. Device-level
event (reboot/wedge/power loss), not sshd.

- Reconnect loops: loop1 60 attempts gave up 04:25; loop2 90 attempts gave up
  ~04:58; loop3 running in persistent session until ~05:42 (/tmp/m21-r7-reconnect3.log).
- Owner action recorded ONCE (concrete external dependency): physical power-cycle
  of the handset — no remote management interface exists for SM-G975F.
- On reconnect: runbook compares boot ID; if changed → reboot count 1, journal -b -1
  diagnosis, /tmp wiped → rebuild parity consumer from tracked
  tools/s10plus/tests/mission21-pw-gst-consumer.c and re-scp staged harnesses
  (/tmp/m21-r7-onreconnect.sh bundle on Mac). Endurance result log likely lost → rerun.
- Harness review fixes applied pre-deploy: gate07 grim run as nuxel with Wayland env
  writing to /tmp then copied; pwa-session tolerant state parsing + 240 s cap;
  runbook extended with touch-injector service, parity-consumer presence, failed
  units and coredump checks. Touch injector is tracked systemd unit
  nuxel-touch-inject-persist (tail -F /tmp/touch.in | nuxel-touch-inject-persist).
- gate10 assumptions verified against source: recording_id = uuid4().hex (32 chars),
  .part grows directly in videos dir as nuxel-<UTC>-<rid10>.mp4.part, per-app single
  recording lock (api.py _CAM_REC_ACTIVE).

## Offline parity proof (06:00 CET, during outage)

Tracked sources at HEAD `7c8d3012` hash-match the recorded installed artifacts:
- `shell/nuxel-camera-native/nuxel_camera_native.py` =
  `21fe2f273df89aa86ffa68cb9b64bb373c558c02ae490821965d3fd184c970d6` (== installed app py)
- `shell/nuxel-camera-portal/nuxel-isp.c` =
  `1e0023de9f3fd743e60e3193bc26bab2aea24b9d1359564c4fb62f6dba067933` (== recorded ISP source;
  installed binary `1068098a…` built from it on-target)

Source→installed parity therefore holds offline; installed-vs-running verification
still requires the handset (runbook does it first on reconnect).
