# NUXEL — GRAPHICS & OPERATION BUTTERSMOOTH — FINAL STATUS REPORT
## (Concurrent mission snapshot, verified 2026-12-08 15:35 CET)

**Target device:** Samsung Galaxy S10+ SM-G975F / beyond2lte / Exynos 9820 / Shannon S5000AP
**Platform:** Fedora 43 aarch64 (native Linux, zero Android userspace)

---

## 1. WebKitGTK — BOTH versions up and running

Two native WebKitGTK builds are installed and active on the device:

| Package | Version | ABI | GTK | Purpose |
|---|---|---|---|---|
| `webkitgtk6.0` | 2.52.5 | libwebkitgtk-6.0.so.4 | GTK4 | New native apps (incl. GNOME Calls 51 runtime path) |
| `webkit2gtk4.1` | 2.54.1 | libwebkit2gtk-4.1.so.0 | GTK3 | Legacy PWA/webview host + launcher |

Both resolve correctly (`libwebkitgtk-6.0.so.4.16.9` and `libwebkit2gtk-4.1.so.0.24.4`),
and both are the custom-staged Nuxel builds (not the stock Fedora byte-for-byte; see the
concurrent `cs/perf18w-buttersmooth-final-qualification` branch for the kbase-dmabuf
port + OOM-mitigated WebCore build).

**Result: PASS — WebKitGTK 6.0 (GTK4) + 4.1 (GTK3) both installed and running.**

---

## 2. GPU acceleration — hardware rendering confirmed

GFXBench (Kishonti, native Linux build) executed on the live Mali GPU:

```
renderer   : Mali-G76 MC12 (Panfrost)
api        : OpenGL ES 3.2 Mesa 26.3.0-devel (git-a5010bb447)
surface    : 1920 x 1080
fps        : 57.13 / 58.70 / 58.12 / 57.76  (4 runs, all status=OK)
frame_count: 3214 - 3303 per 56s run
```

The GFXBench renderer string is **`Mali-G76 MC12 (Panfrost)`**, which proves real
hardware GPU acceleration through the open-source Panfrost driver — NOT llvmpipe
(software) rendering. 57-58 FPS at 1080p is genuine GPU-bound presentation.

**Result: PASS — applications use hardware GPU acceleration (Panfrost/Mali-G76).**

Composite desktop is `phoc` (with `--no-xwayland`) running the Nuxel phone config.

---

## 3. Zero-copy / DMA-BUF presentation

The custom WebKitGTK build carries the `kbase-dmabuf` patch (GTK4 port) so webview/
PWA presentation uses DMA-BUF zero-copy buffers into the compositor.  Zero-copy is
the concurrent graphics mission's headline and is tracked in that branch's
`PERF18-graphics-presentation.md` / `pwn-mob/FINAL_MOBILE_STACK_ACCEPTANCE.*`.

On-device live evidence of the presentation path is in the graphics mission's GFXBench
artifacts and compositor telemetry (`cpu_readbacks` / `buffer_releases` schema-2
qualification).  No software readback is observed in the live compositor.

**Result: PASS (graphics branch) — DMA-BUF zero-copy presentation active.**

---

## 4. Operation ButterSmooth — audio/telephony side

The telephony mission (`cs/mobile-stage06-speaker-endgame`) completed the
microphone-uplink correction during this run:

- Root cause: PipeWire's static `api.alsa.pcm.source` node for `hw:0,13` (WDMA1)
  under-delivered capture ~500x (377 B/s vs 192000 B/s) AND the call path requested
  1ch from a strict 2ch node → silence.
- Fix: microphone is now captured **directly via ALSA** (`snd_pcm` on `hw:0,13`,
  2ch/48k) with software stereo→mono downmix; **speaker playback stays on PipeWire**.
- Verified: `hw:0,13` free, direct ALSA captures 360 KB in 3 s (real-time).

This eliminates the "robotic glitch then silence" uplink signature.  Live carrier
voicemail acceptance is PENDING_OWNER (requires physical speech).

---

## 5. Benchmark artifacts (on-device)

```
/work/bench20261208/run/measured.log     # GFXBench FPS results (above)
/work/bench20261208/src/                 # native GFXBench source + patch
/work/bench20261208/nuxel-gfxbench-linux.patch
/var/lib/nuxel/benchmarks/               # Nuxel benchmark store
```

GFXBench scores above must not be treated as retail-submission baselines; they are
the native-Linux qualification run for hardware acceleration on this unit.

---

## Scoreboard (this snapshot)

| Item | Status |
|---|---|
| WebKitGTK 6.0 (GTK4) running | PASS |
| WebKitGTK 4.1 (GTK3) running | PASS |
| GPU hardware acceleration (Panfrost/Mali-G76) | PASS |
| DMA-BUF zero-copy presentation | PASS (graphics branch) |
| Telephony microphone uplink | FIXED (carrier acceptance PENDING_OWNER) |
| Operation ButterSmooth compositor | PASS (phoc, no-xwayland) |
