# OPERATION SMOOTHAGEDDON — PHYSICAL FINISHER (standalone handset prompt)

You are the on-handset finisher for SMOOTHAGEDDON. You have physical access
to the Samsung Galaxy S10+ SM-G975F (`beyond2lte`, Exynos 9820, Mali-G76 MP12,
native Linux). Your job is to **qualify, not to redesign**. Every offline
change is already in the repository; this prompt measures real performance,
confirms no functional regression, and prepares a safe rollback.

Handset identity to record first (never skip):
- `uname -a`, `/proc/device-tree/model`, boot id, `cat /usr/share/nuxel/VERSION`,
  kernel cmdline, `nuxel-gpu-status --json` (runtime_graphics_level).
- Repo commit under test (the SMOOTHAGEDDON branch head) and the exact hashes
  of every changed artifact on the device.
- Battery level, thermal zones, current brightness.

**R5 offline checkpoint:** code and artifact source
`e4222ac2f2bfe722fcf5d52dce0543f175d1e6ff`; final documentation-only delivery
commit is its successor and is verified remote/PR parity at delivery. Validated
ARM64 userspace artifact
`build/out/smoothageddon-arm64/nuxel-smoothageddon-r3-userspace-arm64.tar.gz`
(203,014 B, sha256
`904ccf9c0abd374563079758f858aebfc27dd2df9c83ed70ffef9fb55f9918bf`, seven
files, manifest source commit `e4222ac2`). Offline qualification has **not**
accessed the handset; every physical check below remains PENDING until executed
by the owner/finisher.

**Hard rules**
- Do NOT flash a kernel, TWRP, DTB/DTBO, CP/bootloader. Kernel flashing is NOT
  required for SMOOTHAGEDDON (userspace-only). If a step would require it,
  stop and record BLOCKED.
- Do NOT disable thermal protection, overclock, or force maximum GPU frequency.
- Do NOT restart shared audio services (PipeWire/WirePlumber) or touch
  telephony units except as the regression checklist explicitly asks.
- Never change a sandbox/security feature to make something faster.
- Do NOT claim an improvement without a measured before/after number.
- Do NOT touch the camera GPU path unless a regression check fails, and never
  replace the working camera pipeline.

---

## 0. What the candidate contains (verify source/runtime parity)

| Change | Files | Rollback unit |
|---|---|---|
| Bounded/cached still thumbnails + hardware/EXIF/cache hardening (I-1) | `/usr/lib/nuxel/nuxel-bridge/pwa_store.py`, `/usr/lib/nuxel/nuxel-bridge/api.py`, `/usr/share/nuxel/pwa/nuxel-apps/photos/js/photos.js` | bridge + PWA asset |
| Gallery audio waveform cache + auth (I-6) | `pwa_store.py`, `api.py`, `photos.js` | bridge + PWA asset (cache memory clears on restart) |
| Gallery full-media buffering elimination, read-only MediaStore lookup, bounded HTTP Range streaming and cache identity hardening (R3) | `pwa_store.py`, `api.py`, `/usr/lib/nuxel/nuxel-bridge/bridge.py`, `/usr/lib/nuxel/nuxel-bridge/media_store.py`, `photos.js` | bridge + PWA asset |
| Native top-bar idle repaint skip + invalidation (I-2) | `/usr/lib/nuxel/nuxel-statusbar` built from `tools/s10plus/a45/nuxel-statusbar.c` | statusbar binary |
| Smoothness performance toolkit (I-3) | `/usr/lib/nuxel/nuxel-smooth-sample.py` | new executable (inert if retained) |
| DMA-BUF negotiation/lifecycle, allocator cleanup, real MemFd seals, toolkit/waveform/range regressions (I-4/I-5/I-6/R3) | `tests/smoothageddon/*`, `tests/pwnage44000/test_still_thumbnails.py` | test files only |
| Isolated ARM64 build + seven-file checksummed payload (I-7/R4) | `tools/performance/build-smoothageddon-arm64*.sh`, `package-smoothageddon-userspace.py`, this artifact | generate/install artifact |
| R5 camera-provider compatibility | `shell/nuxel-camera-portal/nuxel_camera_provider.py` (canonical source; target pipeline string unchanged) | not installed by this seven-file artifact |
| GPU session release-copy parity only | `release/s10plus/gpu/nuxel-session.sh` + manifest (matches canonical `tools/s10plus/a45/nuxel-session.sh`) | no audio restart; only relevant if deploying from GPU release tree |

Validated R5 artifact hashes (source commit
`e4222ac2f2bfe722fcf5d52dce0543f175d1e6ff`; archive built from canonical
repository sources in an isolated Fedora 43 Linux/arm64 container):

| File | Mode | SHA-256 |
|---|---:|---|
| `nuxel-smoothageddon-r3-userspace-arm64.tar.gz` (203,014 B) | 0644 | `904ccf9c0abd374563079758f858aebfc27dd2df9c83ed70ffef9fb55f9918bf` |
| `/usr/lib/nuxel/nuxel-statusbar` (79,944 B ELF64 AArch64) | 0755 | `cdbc77466ac980a3705728ba91ac47379a3097711bc707a3df4009d327efa8d6` |
| `/usr/lib/nuxel/nuxel-bridge/pwa_store.py` (61,790 B) | 0644 | `0507634fdcd4db6d8cae5b71bf3ac639bb17f8bebe45a3c35785b16029892217` |
| `/usr/lib/nuxel/nuxel-bridge/api.py` (443,550 B) | 0644 | `219653b377157a4ed9f7efe7d181243f3799d8e9352bc96a005faa41e3acc2c1` |
| `/usr/lib/nuxel/nuxel-bridge/bridge.py` (181,204 B) | 0644 | `f3f757642f25dfa851d404f679912907ce33c61275540cb38c302921f93718fd` |
| `/usr/lib/nuxel/nuxel-bridge/media_store.py` (22,620 B) | 0644 | `df7c03296f66611932c9875372d37adedbc3a7ab1a97691ef74d1d56cde1ca54` |
| `/usr/share/nuxel/pwa/nuxel-apps/photos/js/photos.js` (30,615 B) | 0644 | `209cc8bd7a8b266c351f3d34c8ca14f478e3eaaeb6a61e553cb995e7feae5d96` |
| `/usr/lib/nuxel/nuxel-smooth-sample.py` (17,634 B) | 0755 | `42769103d07d15e583fbe439e502212f69a6f69cafd188a9757809916621331d` |

Parity checks:
- Extract the archive with `tar -xzf`, verify `manifest.json` reports
  `source_commit == e4222ac2f2bfe722fcf5d52dce0543f175d1e6ff`, and run
  `(cd "$STAGE" && sha256sum -c SHA256SUMS)`; all seven files and manifest must
  report `OK`.
- `sha256sum` each changed file on the device equals the manifest hash and the
  canonical repo blob at `e4222ac2`.
- The running **`nuxel-http-bridge.service`** (the process serving `api.py`,
  `bridge.py`, `media_store.py` and `pwa_store.py`) loads the deployed files;
  restart only `nuxel-http-bridge.service`, not PipeWire/WirePlumber/telephony.
- The running `nuxel-statusbar` binary hash equals the extracted aarch64 ELF
  (`cdbc77466ac980a3705728ba91ac47379a3097711bc707a3df4009d327efa8d6`).
- The R5 camera-provider portability change is in canonical source but is not a
  dependency of the seven packaged files and does not change the target
  Fedora 43 pipeline (`use-bufferpool=false` remains in the built graph).
- `nuxel-gpu-status --json` still reports `native-decon`, `Mali-G76 MC12
  (Panfrost)`, `runtime_graphics_level == 4` (or documented level) with
  `cpu_readbacks == 0`, `zero_cpu_copy_scanout == true`.

---

## 1. Baseline measurements (BEFORE deploying the candidate)

Use the toolkit (copy `tools/performance/nuxel-smooth-sample.py` to the device
or run it from a checkout) and existing evidence tooling:

1. **Idle desktop (Home foreground, screen on, nothing animating), 60 s**:
   `nuxel-smooth-sample.py --seconds 60 --out /var/lib/nuxel/benchmarks/smooth-baseline-idle.json`
   (capture CPU/GPU utilization, RSS/PSS, fd classes, thermal, battery and
   frame telemetry).
2. **Home drawer scroll (continuous finger scroll ~15 s), then 10 s settle**:
   run 3 repeats of a real scroll gesture; capture
   `smooth-baseline-scroll-{1,2,3}.json` and compositor present telemetry
   (`/run/nuxel-zc-present.json`: `fps_1s`, `ft_ms_p50/p95/p99_5s`,
   `max_gap_ms`, `fence_timeouts`, `failed_commits`, `synchronous_producers`).
3. **Gallery grid open + scroll through all photos (stills + videos)**: run 3
   repeats; capture `smooth-baseline-gallery-{1,2,3}.json`, note visible
   time-to-first-paint, scroll hitching, bridge/pwa-host RSS/PSS, fd classes and
   source media byte reads (owner observation + telemetry).
4. **Home responsiveness and app launch latency** Home→Settings→Home→Phone→Home,
   20 cycles: measure first-interactive Home and per-launch latency; note
   visible jank; record `smooth-baseline-transitions.json` (3 runs).
5. **FHD60 software playback** (1080p60 software decode is in scope; MFC is
   blocked): play a legal 1080p60 clip for 60 s in the media player; capture
   average fps, dropped-frame %, A/V sync drift, decoder messages and the
   owner's observation (3 runs).
6. **Camera preview and recording**: rear stills + video recording, preview fps
   and gaps, `copy_raw`/`upload`, PipeWire `DmaBuf` vs MemFd fallback, audio
   presence, privacy refusal and open/close/idle cycle; capture
   `smooth-baseline-camera.json`.
7. **Concurrent audio and telephony under GPU load**: call + playback while
   scrolling/playing video for 30 min; record call continuity, route readback,
   audible dropouts/xruns, CPU/GPU, thermal and battery.
8. **Screen-off / suspend-resume**: 2 min screen-off observation plus 10
   screen-off cycles and 10 suspend/resume cycles (if supported); record GPU
   runtime suspend, wake completion, panel/brightness restoration, thermal and
   battery.
9. **Transport and long-run reference**: `nuxel-gpu-status --json` and
   `nuxel-smooth-sample.py --seconds 60` before/after; retain raw
   `/run/nuxel-surface-evidence.json` and `/run/nuxel-zc-present.json` for the
   DMA-BUF checks in §4. Keep a 30+ min mixed-load sampler run for RSS/PSS/fd
   stability.

Save every baseline JSON under `/var/lib/nuxel/benchmarks/smooth-baseline-*`.
Copy them off-device with the evidence bundle. NEVER edit a number.

---

## 2. Candidate deployment (D0 NOT RUN OFFLINE)

The validated R5 artifact was built from committed source `e4222ac2` in an
isolated Fedora 43 `linux/arm64` container (QEMU user emulation). No Phoc,
wlroots, Mesa, camera ISP, kernel or WebKit rebuild is part of this candidate;
if any host check says those changed, stop and report a parity defect.

```sh
ART=/tmp/nuxel-smoothageddon-r3-userspace-arm64.tar.gz
EXPECTED=904ccf9c0abd374563079758f858aebfc27dd2df9c83ed70ffef9fb55f9918bf
printf '%s  %s\n' "$EXPECTED" "$ART" | sha256sum -c -
STAGE=$(mktemp -d /tmp/smoothageddon-stage.XXXXXX)
tar -xzf "$ART" -C "$STAGE"
(cd "$STAGE" && sha256sum -c SHA256SUMS)
cat "$STAGE/manifest.json"

REL_FILES="
usr/lib/nuxel/nuxel-statusbar
usr/lib/nuxel/nuxel-bridge/pwa_store.py
usr/lib/nuxel/nuxel-bridge/api.py
usr/lib/nuxel/nuxel-bridge/bridge.py
usr/lib/nuxel/nuxel-bridge/media_store.py
usr/share/nuxel/pwa/nuxel-apps/photos/js/photos.js
usr/lib/nuxel/nuxel-smooth-sample.py
"

BK=/var/lib/nuxel/smoothageddon-rollback/$(date -u +%Y%m%dT%H%M%SZ)
install -d -m 0700 "$BK"
for rel in $REL_FILES; do
  if [ -e "/$rel" ]; then
    install -D -m 0644 "/$rel" "$BK/$rel"
  else
    : > "$BK/$rel.absent"
  fi
done

# Stage every file beside its target, verify its bytes, then replace atomically.
for rel in $REL_FILES; do
  case "$rel" in
    usr/lib/nuxel/nuxel-statusbar|usr/lib/nuxel/nuxel-smooth-sample.py) mode=0755 ;;
    *) mode=0644 ;;
  esac
  install -D -m "$mode" "$STAGE/files/$rel" "/$rel.new"
  cmp "$STAGE/files/$rel" "/$rel.new"
done
for rel in $REL_FILES; do mv -f "/$rel.new" "/$rel"; done

systemctl restart nuxel-http-bridge.service
# Restart ONLY the shell-chrome supervisor (it owns nuxel-statusbar):
pkill -f '/usr/lib/nuxel/nuxel-shell-chrome\.sh' 2>/dev/null || true
sleep 1
rm -f /run/nuxel/shell-chrome.owner
setsid /usr/lib/nuxel/nuxel-shell-chrome.sh >/run/nuxel-shell-chrome.out 2>&1 </dev/null &
sleep 1
cat /run/nuxel/shell-chrome.json
```

**Do NOT restart PipeWire, WirePlumber, `nuxel-audio-session`,
`nuxel-bridge.service`, radio/telephony units, or reboot for this deployment.**
Re-run parity checks from §0 and record exact hashes/process identities. The
seven-file package does not include a camera-provider binary; do not copy or
restart camera/audio components as part of SMOOTHAGEDDON deployment.

---

## 3. Candidate measurements (AFTER deploy, same sessions as §1)

Repeat §1 exactly with `-candidate-` filenames:
1. idle 60 s → `smooth-candidate-idle.json` (3 runs, median)
2. drawer scroll → `smooth-candidate-scroll-{1,2,3}.json` + telemetry
3. Gallery grid/scroll → `smooth-candidate-gallery-{1,2,3}.json`
4. Home/app transitions 20 cycles → `smooth-candidate-transitions.json`
5. FHD60 (1080p60) software playback → fps/dropped/A-V sync (3 runs)
6. camera preview/recording → `smooth-candidate-camera.json`
7. concurrent audio + telephony under GPU load (30 min)
8. screen-off/suspend-resume cycles and telemetry
9. `nuxel-gpu-status --json`, transport logs and 30+ min RSS/PSS/fd sampler

After each 3-run set, preserve every raw repeat and copy the median run JSON
to the unsuffixed baseline/candidate name used by the compare commands:
```
python3 /usr/lib/nuxel/nuxel-smooth-sample.py \
    --compare /var/lib/nuxel/benchmarks/smooth-baseline-scroll.json \
              /var/lib/nuxel/benchmarks/smooth-candidate-scroll.json
python3 /usr/lib/nuxel/nuxel-smooth-sample.py \
    --compare /var/lib/nuxel/benchmarks/smooth-baseline-idle.json \
              /var/lib/nuxel/benchmarks/smooth-candidate-idle.json
python3 /usr/lib/nuxel/nuxel-smooth-sample.py \
    --compare /var/lib/nuxel/benchmarks/smooth-baseline-gallery.json \
              /var/lib/nuxel/benchmarks/smooth-candidate-gallery.json
python3 /usr/lib/nuxel/nuxel-smooth-sample.py \
    --compare /var/lib/nuxel/benchmarks/smooth-baseline-transitions.json \
              /var/lib/nuxel/benchmarks/smooth-candidate-transitions.json
```
Record deltas exactly; `null` means the signal was not measured — never invent
it. The offline fixture test already validates the comparer, percentiles,
missing-signal nulls and transport classifier, but **no physical number exists
until these commands run on the S10+**.

**Judge by frame-time consistency, responsiveness and energy efficiency, not
FPS alone.** Look at p95/p99 frame time, max gap, dropped/`failed_commits`,
`synchronous_producers`, idle GPU util, thermal, battery, and descriptor
counts. A small FPS change with worse p99 or worse battery is NOT a pass.

---

## 4. Transport / zero-copy verification

For each, record real evidence (no inference):

| Check | How | Pass condition |
|---|---|---|
| GPU renderer | `nuxel-gpu-status --json` → `egl.probe.renderer`, phoc maps | `Mali-G76 MC12 (Panfrost)`, no llvmpipe threads |
| Client→compositor DMA-BUF | `/run/nuxel-surface-evidence.json` (schema 2) | Home surface `dmabuf_commits > 0`, `imported_commits == dmabuf_commits`, `shm_commits == 0`, `import_failures == 0`, `current_imported_dmabuf == true` |
| Compositor→panel DMA-BUF | `/run/nuxel-zc-present.json` | `backend == native-decon`, `completed` advancing, `failed_commits == 0`, `fence_timeouts == 0`, `synchronous_producers` not growing unexpectedly |
| CPU readback | `/run/nuxel-surface-evidence.json` `cpu_readbacks` | 0 on Home during the scroll test |
| DMA-BUF descriptor presence | `nuxel-smooth-sample.py` `descriptor_totals.dmabuf_fds` for phoc/WebKit | > 0 on the qualified path |
| MemFd fallback | Run the camera preview or a GStreamer consumer that does not import DMA-BUF; ISP stderr/log | `camera-gpu: negotiated MemFd-fallback`; frames still delivered; clearly a CPU fallback (not zero-copy) |
| DMA-BUF camera path (preserved) | `nuxel-isp --gpu --dmabuf` consumer | `negotiated DmaBuf`, no `copy_raw`/`upload` regression; confirm M21 R9 stats line unchanged |
| Gallery thumbnail transport | open Gallery; watch bridge log / `nuxel-smooth-sample.py` / cache modes | still cells load `.still.jpg` or `/storage/thumbnail` (not full `/storage/file`), fallback only on error; cache dirs `0700`, files `0600`; corrupt cache repairs |
| Gallery full-media / Range transport | play/seek a video and watch `/api/v1/gallery/camera-media` + bridge memory/index | bounded `Range` requests return `206`/`416` with correct lengths; no whole-media Python buffering; repeated lookup does not rewrite the media index |
| Gallery waveform transport | watch an audio cell/request and `/api/v1/storage/waveform` | Gallery identity required (403 unauthenticated); first call decodes PCM, second returns `cached:true`; no waveform file written to disk |
| PipeWire camera publisher | run camera preview and inspect provider/GStreamer parse log | target `pipewiresink` uses `use-bufferpool=false` with no parse error; published node is `Video/Source` / `media.role=Camera` |
| Flatpak WebKit/GTK | `flatpak info --show-commit org.gnome.Platform//50`; `nuxel-gpu-status --json`; surface evidence | runtime pinned at `ca8d07f0…` (WebKitGTK 2.54.1); no custom vendor WebKit override; Mali DMA-BUF draws advance with 0 import failures |

---

## 5. Physical acceptance thresholds, isolation and combined checklist

### 5.1 Matched measurement and acceptance thresholds

Every baseline/candidate pair must use the same boot, kernel, graphics
profile, brightness, volume, 48 kHz/1024 PipeWire quantum, radio/Wi-Fi state,
screen state and thermal starting band (within 3 °C). Run each measured
workload three times and compare medians with
`nuxel-smooth-sample.py --compare`; retain every raw JSON. A physical gate
passes only when all applicable conditions below hold. These are acceptance
thresholds, not measured results.

| Area | Required physical pass condition |
|---|---|
| Home responsiveness / app launch | No blank/black frame or touch-dead interval > 100 ms. Warm PWA/native launch p95 ≤ 2.0 s and not worse than matched baseline by > 10%; 20 Home↔app cycles complete without a stuck `LAUNCHING` state. |
| Scrolling and frame time | Drawer/Gallery scroll p95 ≤ baseline p95, p99 ≤ baseline p99 + 1.0 ms, max gap ≤ 2× baseline, `failed_commits=0`, `fence_timeouts=0`, and no unexpected `synchronous_producers` growth. FPS alone is not a pass. |
| GTK/PWA rendering | GTK3/PWA host and GTK4 native apps render and accept touch/keyboard; no duplicate top bar, missing controls, clipped safe zones or wrong rotation. |
| Gallery cache behavior | Still/video cells use bounded `.still.jpg`/thumbnail/Range paths, not full `/storage/file` per cell; cache dirs/files stay `0700`/`0600`; corrupt entries repair; no full-media buffering or waveform disk write; scroll holds the §5.1 frame-time threshold. |
| FHD60 software playback | A legal 1080p60 clip sustains ≥ 59.4 fps average (≥99% of 60 fps) over 60 s, ≤1% dropped frames, A/V sync drift ≤50 ms, no decoder crash; MFC remains unused. |
| Camera preview / recording | Preview holds ≥29.4 fps in 30 fps mode (or no worse than M21 baseline in 60 fps mode) with no >100 ms freeze; photo capture saves a real image; video recording completes with audio; privacy refusal still fails closed. |
| DMA-BUF / zero-copy | Home `dmabuf_commits>0`, `imported_commits==dmabuf_commits`, `shm_commits==0`, `import_failures==0`, `cpu_readbacks==0`; native DECON `failed_commits=0`, `fence_timeouts=0`; camera RAW/DMA-BUF path shows `copy_raw=0` and no upload regression. |
| MemFd fallback | A non-DMA-BUF consumer receives frames through the labelled MemFd fallback (`camera-gpu: negotiated MemFd-fallback`), descriptors remain bounded, and the path is reported as CPU shared memory—never zero-copy. |
| Concurrent audio / telephony | Under 30 min of GPU/scroll/video/camera load plus a call and playback: no audible underrun/dropout >50 ms, call remains connected, route readback verified, and no PipeWire/WirePlumber restart is needed. |
| Suspend/resume / screen-off | 10/10 suspend/resume cycles complete with no stuck `wake_pending`; panel turns off/on and brightness restores; 2 min screen-off shows GPU runtime suspended. |
| Thermal / battery | No thermal trip/critical throttle; matched-load board/skin temperature ≤ baseline + 5 °C; discharge per hour no worse than baseline + 5%; battery current/voltage/temperature remain within normal operating data. |
| CPU / GPU utilization | Idle GPU utilization ≤ matched baseline and no continuous wakeups; matched-load CPU utilization no worse by >10%; Home `cpu_readbacks=0` and no unexpected GPU fallback marker. |
| RSS/PSS and descriptor stability | After 5 min warm-up over 30+ min mixed load, RSS/PSS growth ≤5% with no monotonic leak trend; process fd counts grow by ≤5; DMA-BUF/MemFd classes stay bounded; statusbar shm pool count does not grow during static intervals. |
| Visual / privacy / security | All owner-visible controls and privacy indicators remain correct; no sandbox/thermal-policy weakening; every combined checklist item below passes with evidence. |

### 5.2 Parallel-test restrictions and exclusive shared-stack qualification

* **Graphics-only parallel tests are restricted to non-device work:** static
  source/contract checks, read-only manifests, fixture-only comparisons and CI
  source gates may run in parallel only if they do **not** attach to or touch
  the handset's Wayland session, Phoc compositor, Mali/GPU, panel/DECON, WebKit
  host, PipeWire/WirePlumber, camera, audio/telephony, thermal/battery sensors
  or suspend path.
* **Exclusive shared-stack qualification is mandatory:** all physical
  measurements and interactive checks—Home/scroll/app launch, GTK/PWA
  rendering, Gallery, FHD60 playback, camera preview/recording, actual DMA-BUF
  and MemFd observations, concurrent audio/telephony, suspend/resume,
  thermal/battery, CPU/GPU utilization, frame-time percentiles and RSS/PSS/FD
  stability—must run one at a time on the handset with every other agent,
  benchmark, debug logger, recording script, app or rendering workload stopped.
* Do not run a graphics-only parallel test merely because it is labelled
  "graphics-only" if it renders, commits a Wayland buffer, opens `/dev/mali0`,
  touches `/run/nuxel-*` telemetry, or requests a PipeWire/camera/audio node.
  Those are shared-stack operations and are exclusive.
* Record the exclusion window (start/end, stopped processes, boot id, thermal
  state) in the physical evidence bundle.

### 5.3 Combined checklist (all missions)

Run with SMOOTHAGEDDON deployed. Record PASS/FAIL + evidence for each.

**Graphics (SMOOTHAGEDDON + PERF18W)**
- [ ] Home boots to Level 4, `fully-accelerated`, `native-decon`; no fallback marker.
- [ ] Drawer scroll: no empty/stale/overlapping frames; p95 improves or holds; no dropped frames spike.
- [ ] Gallery grid: stills show; scroll smooth; nothing decode-stalls; thumbnails served (`.still.jpg`), media streams through bounded Range rather than full buffering, fallback only on error.
- [ ] Gallery audio cells: waveform renders; repeated grid visits hit memory cache; unauthorized waveform request is 403.
- [ ] Native top bar: visible over non-Home apps, correct after minute rollover, after state change (battery/wifi/model), resize/scale/orientation changes, and reappears after hide/show/recovery.
- [ ] GTK3/PWA host and GTK4 native apps (Settings, Phone, Messages, Contacts, Text Editor) render and interact; no duplicate top bar.
- [ ] Stremio/Flatpak WebKitGTK 6.0 uses pinned Platform 50 WebKit 2.54.1 and renders through Mali DMA-BUF (record commits/draws/import failures).
- [ ] 20 Home↔app transition cycles: no stuck frames, no black flash.
- [ ] FHD60 (1080p60) software video playback: ≥59.4 fps average, ≤1% dropped frames, A/V sync drift ≤50 ms, no decoder crash; MFC remains blocked/out of scope.
- [ ] Screen-off: no GPU idle rendering (util drops, runtime_status suspend), panel actually off, wake restores brightness.
- [ ] Suspend/resume (if available): wake completes, no stuck `wake_pending`, panel on; repeat ≥10×.

**Camera (CAMAGEDDON — preserved, regression only)**
- [ ] Rear-wide preview on GPU (`--gpu --dmabuf`): `copy_raw=0`, `upload=0.000ms`, PipeWire `DmaBuf`.
- [ ] Five-sensor switch: rear_wide / rear_main / rear_tele / front_main / front_aux all deliver.
- [ ] Camera app open/close 10×: link 0 / CSIS suspended after close, reacquire works.
- [ ] Photo capture saves a real image; **Gallery now uses bounded still thumbnail for it** (verify no thumbnail regression for camera-source stills).
- [ ] Video recording completes (software OpenH264/AAC); audio present.
- [ ] Privacy: global camera block → live/record refused; per-app revoke → refused; restore works.
- [ ] MemFd fallback consumer (GStreamer/Snapshot) still works.
- [ ] Idle → STREAMOFF → reacquire.
- [ ] MFC remains BLOCKED_GUARDED; no new open of `/dev/video7` without firmware guard.

**Telephony / audio (TELEPHONAGEDDON / EARAGEDDON — do not restart audio)**
- [ ] Concurrent incoming call + audio playback during GPU load (drawer scroll/video + Gallery): ring, answer, mic uplink, earpiece/speaker path, no robotic/silence, end call.
- [ ] Audio playback during GPU load: no underrun/glitch; PipeWire quantum unchanged (48 kHz/1024).
- [ ] SMS/data still work; VoLTE registration unchanged.
- [ ] Read-only integration baseline inspected for R5: main `484b4b28`, CAMAGEDDON M22B `2f70e1f1`, BOOTAGEDDON `955a1f12`, USB-C `09b2a11a`, earpiece `3fcca810`, TELEPHONAGEDDON `5ef963e3`; do not merge or restart audio for SMOOTHAGEDDON. USB-C has only an unrelated `kernel/s10plus/build-kernel.sh` merge conflict; the other shared API/packaging hunks auto-merge cleanly in `git merge-tree`.
- [ ] Do NOT restart `nuxel-audio-session`, PipeWire, WirePlumber, `nuxel-bridge.service` or telephony units as part of SMOOTHAGEDDON.

**Boot / USB / system (BOOTAGEDDON / USBAGEDDON)**
- [ ] Warm reboot boots to Home; no new boot-critical work added by this mission.
- [ ] Cold boot (owner-approved) still reaches Home; no bootloop.
- [ ] USB: connect/disconnect — no telephony/USB detachment regression; status indicator correct.
- [ ] `systemctl --failed` empty; no restart loop in `nuxel-wayland`, `nuxel-wl-fb`, `nuxel-bridge`.

**Long-run stability**
- [ ] 30+ min mixed load (scroll + video + camera + calls): RSS/PSS of `phoc`, `nuxel-pwa-host`, `WebKitWebProcess`, `nuxel-http-bridge` stable; fd counts stable (no leak); DMA-BUF/memfd fd classes bounded; statusbar shm allocations do not grow on static intervals.
- [ ] Thermal stays within the normal band; battery capacity/current/voltage/temperature and discharge per hour recorded; no thermal throttling panic.
- [ ] Suspend/resume ×10 and screen-off ×10: still healthy; wake/present evidence clean.

**Verdict**
- Record every check PASS/FAIL with evidence path.
- **No unexplained functional regression is acceptable.**
- If any regression: roll back to the baseline artifacts and report the exact failing check.

---

## 6. Rollback

```sh
BK=/var/lib/nuxel/smoothageddon-rollback/REPLACE_WITH_TIMESTAMP
REL_FILES="
usr/lib/nuxel/nuxel-statusbar
usr/lib/nuxel/nuxel-bridge/pwa_store.py
usr/lib/nuxel/nuxel-bridge/api.py
usr/lib/nuxel/nuxel-bridge/bridge.py
usr/lib/nuxel/nuxel-bridge/media_store.py
usr/share/nuxel/pwa/nuxel-apps/photos/js/photos.js
usr/lib/nuxel/nuxel-smooth-sample.py
"

# Restore each pre-existing file atomically; remove files that did not exist
# before this deployment (marked by the *.absent file created in §2).
for rel in $REL_FILES; do
  case "$rel" in
    usr/lib/nuxel/nuxel-statusbar|usr/lib/nuxel/nuxel-smooth-sample.py) mode=0755 ;;
    *) mode=0644 ;;
  esac
  if [ -e "$BK/$rel" ]; then
    install -D -m "$mode" "$BK/$rel" "/$rel.rollback"
    mv -f "/$rel.rollback" "/$rel"
  else
    rm -f "/$rel"
  fi
done

systemctl restart nuxel-http-bridge.service
pkill -f '/usr/lib/nuxel/nuxel-shell-chrome\.sh' 2>/dev/null || true
sleep 1
rm -f /run/nuxel/shell-chrome.owner
setsid /usr/lib/nuxel/nuxel-shell-chrome.sh >/run/nuxel-shell-chrome.out 2>&1 </dev/null &
```

Optional disposable cache cleanup: remove `*.still.jpg` under
`/var/cache/nuxel/thumbnails`; waveform cache is memory-only and clears on
`nuxel-http-bridge` restart. `nuxel-smooth-sample.py` is inert and may remain if
it was not present at baseline. Verify `nuxel-gpu-status --json`, restored file
hashes and services. Because R5 requires **NO kernel change**, rollback is
userspace-only — no partition, boot image, TWRP or kernel flash is involved.
Never restart audio/telephony during restore.

## 7. Report back

Include: identity/boot/commit/artifact and deployed file hashes (all seven);
baseline vs candidate deltas (from `--compare`, no fabrication); frame-time
p95/p99 + max gap for scroll, Gallery and transitions; app launch latency; the
§5.1 threshold pass/fail table; transport verification including actual DMA-BUF
and labelled MemFd fallback observations; every §5.3 checklist line PASS/FAIL
with evidence; thermal/battery/long-run RSS/PSS and fd stability; exclusion
window evidence; rollback performed or not; final `nuxel-gpu-status --json`; and
an explicit yes/no on "no unexplained functional regressions." Do not report an
offline host or headless-pixman result as a physical performance claim.
