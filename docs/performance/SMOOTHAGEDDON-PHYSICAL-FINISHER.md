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
| Gallery still thumbnails (I-1) | `services/nuxel-bridge/src/pwa_store.py`, `services/nuxel-bridge/src/api.py`, `pwa/nuxel-apps/photos/js/photos.js` | bridge + PWA asset |
| Native top-bar idle repaint skip (I-2) | `tools/s10plus/a45/nuxel-statusbar.c` (binary `nuxel-statusbar`) | `nuxel-statusbar` binary |
| Smoothness performance toolkit (I-3) | `tools/performance/nuxel-smooth-sample.py` | new file |
| DMA-BUF negotiation/lifecycle regressions (I-4) | `tests/smoothageddon/*` | new files |
| Regressions / CI wiring (I-5) | `tests/smoothageddon/run-all.sh`, `.github/workflows/release-preflight.yml`, `tests/pwnage44000/run-all.sh`, `tests/pwnage44000/test_still_thumbnails.py` | new/changed test files |

Parity checks:
- `sha256sum` each changed file on the device equals the repo blob at the
  branch head.
- `nuxel-bridge` process maps/loads the deployed `pwa_store.py`/`api.py`
  (restart `nuxel-bridge` only if the deploy procedure says to; it is not an
  audio service).
- The running `nuxel-statusbar` binary hash equals the freshly built one.
- `nuxel-gpu-status --json` still reports `native-decon`, `Mali-G76 MC12
  (Panfrost)`, `runtime_graphics_level == 4` (or the documented level) with
  `cpu_readbacks == 0`, `zero_cpu_copy_scanout == true`.

---

## 1. Baseline measurements (BEFORE deploying the candidate)

Use the toolkit (copy `tools/performance/nuxel-smooth-sample.py` to the device
or run it from a checkout) and existing evidence tooling:

1. **Idle desktop (Home foreground, screen on, nothing animating), 60 s**:
   `nuxel-smooth-sample.py --seconds 60 --out /var/lib/nuxel/benchmarks/smooth-baseline-idle.json`
2. **Home drawer scroll (continuous finger scroll ~15 s), then 10 s settle**:
   run a real scroll gesture; capture `smooth-baseline-scroll.json` and the
   compositor present telemetry (`/run/nuxel-zc-present.json`: `fps_1s`,
   `ft_ms_p50/p95/p99_5s`, `max_gap_ms`, `fence_timeouts`, `failed_commits`).
3. **Gallery grid open + scroll through all photos (stills + videos)**, capture
   `smooth-baseline-gallery.json` and note visible time-to-first-paint and
   scroll hitching (owner observation + telemetry).
4. **App transitions** Home→Settings→Home→Phone→Home, 20 cycles: note visible
   jank; record `smooth-baseline-transitions.json`.
5. **Full HD video playback** (software decode is in scope; MFC is blocked):
   a legal 1080p clip in the media player; capture dropped frames / A-V sync
   if available and the owner's observation.
6. **Idle with screen off (2 min)**, record GPU util/freq (expect suspend),
   battery discharge, thermal.
7. **Frame-time reference**: `nuxel-gpu-status --json` before/after.

Save every baseline JSON under `/var/lib/nuxel/benchmarks/smooth-baseline-*`.
Copy them off-device with the evidence bundle. NEVER edit a number.

---

## 2. Candidate deployment

1. Build the only changed native artifact: `nuxel-statusbar` from the branch
   source (same command the rootfs builder uses:
   `gcc $CFLAGS_COMMON -I tools/s10plus/a45 $(pkg-config --cflags wayland-client cairo pangocairo pango) -o /tmp/nuxel-statusbar tools/s10plus/a45/nuxel-statusbar.c`).
   Record `sha256sum`. No Phoc/wlroots/Mesa/WebKit rebuild is expected (their
   sources/pins are unchanged) — if a build claims they changed, stop and
   report a parity defect.
2. Deploy the changed bridge Python files and the Gallery `photos.js` into the
   served PWA tree per the canonical release layout (`/usr/share/nuxel/pwa/...`)
   and the bridge's `/usr/lib/nuxel/nuxel-bridge/`; atomic `install` + rename.
3. Install the new `nuxel-statusbar` binary atomically (temp + move) and keep
   the previous binary as rollback.
4. Install `nuxel-smooth-sample.py` to a tools path (e.g.
   `/usr/lib/nuxel/nuxel-smooth-sample.py`), `0755`.
5. Restart only the services that own the changed files (the bridge and the
   shell-chrome supervisor which launches `nuxel-statusbar`). **Do NOT restart
   PipeWire/WirePlumber or telephony units.**
6. Re-run parity checks from §0. Record hashes and process identities.

---

## 3. Candidate measurements (AFTER deploy, same sessions as §1)

Repeat §1 exactly with `-candidate-` filenames:
1. idle 60 s → `smooth-candidate-idle.json`
2. drawer scroll → `smooth-candidate-scroll.json`
3. Gallery gallery → `smooth-candidate-gallery.json`
4. transitions 20 cycles → `smooth-candidate-transitions.json`
5. 1080p software video playback
6. idle screen-off 2 min
7. `nuxel-gpu-status --json`

Then produce the comparable report:
```
python3 /usr/lib/nuxel/nuxel-smooth-sample.py \
    --compare /var/lib/nuxel/benchmarks/smooth-baseline-scroll.json \
              /var/lib/nuxel/benchmarks/smooth-candidate-scroll.json
```
Do the same for idle, gallery, transitions. Record deltas exactly; `null` means
the signal was not measured — never invent it.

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
| Gallery thumbnail transport | open Gallery; watch bridge log / `nuxel-smooth-sample.py` | still cells load `.still.jpg`/`/storage/thumbnail` (not full `/storage/file`), with the full-file fallback only on error |

---

## 5. Combined daily-driver regression checklist (all missions)

Run with SMOOTHAGEDDON deployed. Record PASS/FAIL + evidence for each.

**Graphics (SMOOTHAGEDDON + PERF18W)**
- [ ] Home boots to Level 4, `fully-accelerated`, `native-decon`; no fallback marker.
- [ ] Drawer scroll: no empty/stale/overlapping frames; p95 improves or holds; no dropped frames spike.
- [ ] Gallery grid: stills show; scroll smooth; nothing decode-stalls; thumbnails served (`.still.jpg`), fallback only on error.
- [ ] Native top bar: visible over non-Home apps, correct after minute rollover, after a state change (battery/wifi), and reappears after hide/show.
- [ ] 20 Home↔app transition cycles: no stuck frames, no black flash.
- [ ] 1080p software video playback: plays, A/V sync, no decoder crash.
- [ ] Screen-off: no GPU idle rendering (util drops, runtime_status suspend), panel actually off, wake restores brightness.
- [ ] Suspend/resume (if available): wake completes, no stuck `wake_pending`, panel on.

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
- [ ] Incoming call during GPU load (drawer scroll/video): ring, answer, mic uplink, speaker path (no robotic/silence), end call.
- [ ] Audio playback during GPU load: no underrun/glitch; PipeWire quantum unchanged (48 kHz/1024).
- [ ] SMS/data still work; VoLTE registration unchanged.
- [ ] Do NOT restart `nuxel-audio-session`, PipeWire or WirePlumber as part of SMOOTHAGEDDON.

**Boot / USB / system (BOOTAGEDDON / USBAGEDDON)**
- [ ] Warm reboot boots to Home; no new boot-critical work added by this mission.
- [ ] Cold boot (owner-approved) still reaches Home; no bootloop.
- [ ] USB: connect/disconnect — no telephony/USB detachment regression; status indicator correct.
- [ ] `systemctl --failed` empty; no restart loop in `nuxel-wayland`, `nuxel-wl-fb`, `nuxel-bridge`.

**Long-run stability**
- [ ] 30+ min mixed load (scroll + video + camera + calls): RSS/PSS of `phoc`, `nuxel-pwa-host`, `WebKitWebProcess`, `nuxel-bridge` stable; fd counts stable (no leak); DMA-BUF/memfd fd classes bounded.
- [ ] Thermal stays within the normal band; battery discharge per hour recorded; no thermal throttling panic.
- [ ] Suspend/resume ×N and screen-off ×N: still healthy.

**Verdict**
- Record every check PASS/FAIL with evidence path.
- **No unexplained functional regression is acceptable.**
- If any regression: roll back to the baseline artifacts and report the exact failing check.

---

## 6. Rollback

1. Restore the previous `nuxel-statusbar` binary from its rollback copy and
   restart the shell-chrome supervisor (not audio).
2. Restore the previous bridge `pwa_store.py`/`api.py` and Gallery `photos.js`
   and restart `nuxel-bridge`.
3. Remove `nuxel-smooth-sample.py` (harmless to leave) and any `.still.jpg`
   cache entries if needed (`/var/cache/nuxel/thumbnails`).
4. Verify `nuxel-gpu-status --json` is back to the baseline level/hashes.
5. Because SMOOTHAGEDDON requires NO kernel change, rollback is userspace-only
   — no partition, boot image or kernel flash is involved.

## 7. Report back

Include: identity/boot/commit/hashes; baseline vs candidate deltas (from
`--compare`, no fabrication); frame-time p95/p99 + max gap for scroll;
transport verification table; every checklist line PASS/FAIL with evidence;
rollback performed or not; final `nuxel-gpu-status --json`; and an explicit
yes/no on "no unexplained functional regressions".
