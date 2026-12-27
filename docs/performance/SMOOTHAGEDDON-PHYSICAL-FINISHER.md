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

**R2 offline checkpoint:** code `3936463531678f7deb39f998a09e8e75149c955c`;
validated ARM64 userspace artifact
`build/out/smoothageddon-arm64/nuxel-smoothageddon-r2-userspace-arm64.tar.gz`
(sha256 `5a733078e8646904ef163a11d04b864f5a3a14eb561dbdd79e0cebdbf61b6bc9`, five files, manifest source commit `39364635`).
Offline qualification has **not** accessed the handset; every physical check
below remains PENDING until executed by the owner/finisher.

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
| Native top-bar idle repaint skip + invalidation (I-2) | `/usr/lib/nuxel/nuxel-statusbar` built from `tools/s10plus/a45/nuxel-statusbar.c` | statusbar binary |
| Smoothness performance toolkit (I-3) | `/usr/lib/nuxel/nuxel-smooth-sample.py` | new executable |
| DMA-BUF negotiation/lifecycle + toolkit/waveform regressions (I-4/I-5/I-6) | `tests/smoothageddon/*`, `tests/pwnage44000/test_still_thumbnails.py` | test files only |
| Isolated ARM64 build + checksummed payload (I-7) | `tools/performance/build-smoothageddon-arm64*.sh`, `package-smoothageddon-userspace.py`, this artifact | generate/install artifact |
| GPU session release-copy parity only | `release/s10plus/gpu/nuxel-session.sh` + manifest (matches canonical `tools/s10plus/a45/nuxel-session.sh`) | no audio restart; only relevant if deploying from GPU release tree |

Validated R2 artifact hashes (source commit
`3936463531678f7deb39f998a09e8e75149c955c`):

| File | Mode | SHA-256 |
|---|---:|---|
| userspace archive | 0644 | `5a733078e8646904ef163a11d04b864f5a3a14eb561dbdd79e0cebdbf61b6bc9` |
| `/usr/lib/nuxel/nuxel-statusbar` | 0755 | `cdbc77466ac980a3705728ba91ac47379a3097711bc707a3df4009d327efa8d6` |
| `/usr/lib/nuxel/nuxel-bridge/pwa_store.py` | 0644 | `c13e0d8f440377c623f16378435c915969cf75194d4660e4babb07b287982930` |
| `/usr/lib/nuxel/nuxel-bridge/api.py` | 0644 | `3bf0aa72dd439706026572e987a0ac66da447215b35548bb6fb16654ad5e0eda` |
| `/usr/share/nuxel/pwa/nuxel-apps/photos/js/photos.js` | 0644 | `209cc8bd7a8b266c351f3d34c8ca14f478e3eaaeb6a61e553cb995e7feae5d96` |
| `/usr/lib/nuxel/nuxel-smooth-sample.py` | 0755 | `42769103d07d15e583fbe439e502212f69a6f69cafd188a9757809916621331d` |

Parity checks:
- `sha256sum` each changed file on the device equals the repo blob at the
  branch head.
- The running **`nuxel-http-bridge.service`** (the process serving `api.py` /
  `pwa_store.py`) loads the deployed files; restart only
  `nuxel-http-bridge.service`, not PipeWire/WirePlumber/telephony.
- The running `nuxel-statusbar` binary hash equals the extracted aarch64 ELF
  from the R2 artifact (`cdbc77466ac980a3705728ba91ac47379a3097711bc707a3df4009d327efa8d6`).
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

## 2. Candidate deployment (D0 NOT RUN OFFLINE)

The validated R2 artifact was built from committed source `39364635` in an
isolated Fedora 43 `linux/arm64` container (QEMU emulation). No Phoc, wlroots,
Mesa, camera ISP, kernel or WebKit rebuild is part of this candidate; if any
host check says those changed, stop and report a parity defect.

```sh
ART=/tmp/nuxel-smoothageddon-r2-userspace-arm64.tar.gz
EXPECTED=5a733078e8646904ef163a11d04b864f5a3a14eb561dbdd79e0cebdbf61b6bc9
printf '%s  %s\n' "$EXPECTED" "$ART" | sha256sum -c -
STAGE=$(mktemp -d /tmp/smoothageddon-stage.XXXXXX)
tar -xzf "$ART" -C "$STAGE"
(cd "$STAGE" && sha256sum -c SHA256SUMS)
cat "$STAGE/manifest.json"

BK=/var/lib/nuxel/smoothageddon-rollback/$(date -u +%Y%m%dT%H%M%SZ)
install -d -m 0700 "$BK"
for f in /usr/lib/nuxel/nuxel-statusbar \
         /usr/lib/nuxel/nuxel-bridge/pwa_store.py \
         /usr/lib/nuxel/nuxel-bridge/api.py \
         /usr/share/nuxel/pwa/nuxel-apps/photos/js/photos.js; do
  install -D -m0644 "$f" "$BK/$(basename "$f")"
done

install -d -m0755 /usr/lib/nuxel /usr/lib/nuxel/nuxel-bridge \
  /usr/share/nuxel/pwa/nuxel-apps/photos/js
install -m0755 "$STAGE/files/usr/lib/nuxel/nuxel-statusbar" \
  /usr/lib/nuxel/nuxel-statusbar.new
install -m0644 "$STAGE/files/usr/lib/nuxel/nuxel-bridge/pwa_store.py" \
  /usr/lib/nuxel/nuxel-bridge/pwa_store.py.new
install -m0644 "$STAGE/files/usr/lib/nuxel/nuxel-bridge/api.py" \
  /usr/lib/nuxel/nuxel-bridge/api.py.new
install -m0644 "$STAGE/files/usr/share/nuxel/pwa/nuxel-apps/photos/js/photos.js" \
  /usr/share/nuxel/pwa/nuxel-apps/photos/js/photos.js.new
install -m0755 "$STAGE/files/usr/lib/nuxel/nuxel-smooth-sample.py" \
  /usr/lib/nuxel/nuxel-smooth-sample.py.new
mv -f /usr/lib/nuxel/nuxel-statusbar.new /usr/lib/nuxel/nuxel-statusbar
mv -f /usr/lib/nuxel/nuxel-bridge/pwa_store.py.new \
  /usr/lib/nuxel/nuxel-bridge/pwa_store.py
mv -f /usr/lib/nuxel/nuxel-bridge/api.py.new /usr/lib/nuxel/nuxel-bridge/api.py
mv -f /usr/share/nuxel/pwa/nuxel-apps/photos/js/photos.js.new \
  /usr/share/nuxel/pwa/nuxel-apps/photos/js/photos.js
mv -f /usr/lib/nuxel/nuxel-smooth-sample.py.new \
  /usr/lib/nuxel/nuxel-smooth-sample.py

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
Re-run parity checks from §0 and record exact hashes/process identities.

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
| Gallery waveform transport | watch an audio cell/request and `/api/v1/storage/waveform` | Gallery identity required (403 unauthenticated); first call decodes PCM, second returns `cached:true`; no waveform file written to disk |
| Flatpak WebKit/GTK | `flatpak info --show-commit org.gnome.Platform//50`; `nuxel-gpu-status --json`; surface evidence | runtime pinned at `ca8d07f0…` (WebKitGTK 2.54.1); no custom vendor WebKit override; Mali DMA-BUF draws advance with 0 import failures |

---

## 5. Combined daily-driver regression checklist (all missions)

Run with SMOOTHAGEDDON deployed. Record PASS/FAIL + evidence for each.

**Graphics (SMOOTHAGEDDON + PERF18W)**
- [ ] Home boots to Level 4, `fully-accelerated`, `native-decon`; no fallback marker.
- [ ] Drawer scroll: no empty/stale/overlapping frames; p95 improves or holds; no dropped frames spike.
- [ ] Gallery grid: stills show; scroll smooth; nothing decode-stalls; thumbnails served (`.still.jpg`), fallback only on error.
- [ ] Gallery audio cells: waveform renders; repeated grid visits hit memory cache; unauthorized waveform request is 403.
- [ ] Native top bar: visible over non-Home apps, correct after minute rollover, after state change (battery/wifi/model), resize/scale/orientation changes, and reappears after hide/show/recovery.
- [ ] GTK3/PWA host and GTK4 native apps (Settings, Phone, Messages, Contacts, Text Editor) render and interact; no duplicate top bar.
- [ ] Stremio/Flatpak WebKitGTK 6.0 uses pinned Platform 50 WebKit 2.54.1 and renders through Mali DMA-BUF (record commits/draws/import failures).
- [ ] 20 Home↔app transition cycles: no stuck frames, no black flash.
- [ ] 1080p software video playback: plays, A/V sync, no decoder crash; MFC remains blocked/out of scope.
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
- [ ] Read-only integration baseline: BOOTAGEDDON `b1774a43`, USB-C `09b2a11a`, earpiece `3fcca810`; do not merge or restart audio for SMOOTHAGEDDON. USB-C has only an unrelated `kernel/s10plus/build-kernel.sh` merge conflict; earpiece/api/rootfs hunks merge cleanly.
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
test -f "$BK/nuxel-statusbar" && test -f "$BK/api.py" && test -f "$BK/pwa_store.py"
install -m0755 "$BK/nuxel-statusbar" /usr/lib/nuxel/nuxel-statusbar.rollback
install -m0644 "$BK/pwa_store.py" /usr/lib/nuxel/nuxel-bridge/pwa_store.py.rollback
install -m0644 "$BK/api.py" /usr/lib/nuxel/nuxel-bridge/api.py.rollback
install -m0644 "$BK/photos.js" \
  /usr/share/nuxel/pwa/nuxel-apps/photos/js/photos.js.rollback
mv -f /usr/lib/nuxel/nuxel-statusbar.rollback /usr/lib/nuxel/nuxel-statusbar
mv -f /usr/lib/nuxel/nuxel-bridge/pwa_store.py.rollback \
  /usr/lib/nuxel/nuxel-bridge/pwa_store.py
mv -f /usr/lib/nuxel/nuxel-bridge/api.py.rollback \
  /usr/lib/nuxel/nuxel-bridge/api.py
mv -f /usr/share/nuxel/pwa/nuxel-apps/photos/js/photos.js.rollback \
  /usr/share/nuxel/pwa/nuxel-apps/photos/js/photos.js
systemctl restart nuxel-http-bridge.service
pkill -f '/usr/lib/nuxel/nuxel-shell-chrome\.sh' 2>/dev/null || true
sleep 1
rm -f /run/nuxel/shell-chrome.owner
setsid /usr/lib/nuxel/nuxel-shell-chrome.sh >/run/nuxel-shell-chrome.out 2>&1 </dev/null &
```

Optional disposable cache cleanup: remove `*.still.jpg` under
`/var/cache/nuxel/thumbnails`; waveform cache is memory-only and clears on
`nuxel-http-bridge` restart. `nuxel-smooth-sample.py` is inert and may remain.
Verify `nuxel-gpu-status --json` and baseline hashes are restored. Because R2
requires **NO kernel change**, rollback is userspace-only — no partition, boot
image, TWRP or kernel flash is involved. Never restart audio/telephony during
restore.

## 7. Report back

Include: identity/boot/commit/artifact and deployed file hashes; baseline vs
candidate deltas (from `--compare`, no fabrication); frame-time p95/p99 + max
gap for scroll, Gallery and transitions; transport verification table including
actual DMA-BUF and MemFd fallback observations; every checklist line PASS/FAIL
with evidence; thermal/battery/long-run memory and fd stability; rollback
performed or not; final `nuxel-gpu-status --json`; and an explicit yes/no on
"no unexplained functional regressions". Do not report an offline host or
headless-pixman result as a physical performance claim.
