# Nuxel Phone OS — Linux on Google Pixel
![Repo Views](https://komarev.com/ghpvc/?username=illdynamics-nuxel&label=Repo+Views&color=blue)
![Nuxel](./assets/nuxel-og-image.png)

[Device compatibility](COMPATIBILITY.md) · [Request a device](https://github.com/illdynamics/nuclear/issues/new?template=device.yml) · **[📱 Donate a smartphone](HARDWARE-DONATIONS.md)** · [Discussions](https://github.com/illdynamics/nuxel/discussions)

## Install Nuxel

[Dual-device downloads](https://github.com/illdynamics/nuxel/releases/tag/v1.0.0) · [Galaxy S10+ and S10 recovery, flashing and rollback PDFs](docs/FLASHING.md) · [Development prompts](prompts/)

## Donate a smartphone

<a href="HARDWARE-DONATIONS.md"><img src="https://raw.githubusercontent.com/illdynamics/nuxel/main/assets/campaign/nuclear-campaign-social.jpg" width="144" alt="Turn e-waste into freedom — Donate a Smartphone"></a>

**[Watch the campaign video (MP4, 10 seconds)](https://raw.githubusercontent.com/illdynamics/nuxel/main/assets/campaign/nuclear-campaign-social.mp4)** · [How to donate safely](HARDWARE-DONATIONS.md)

---

**v1.0.0 — Galaxy S10 and S10+ release.** Both phones share a native
ARM64 build of the PenGuru workers. One publisher verifies both archives and
produces a combined checksum list. See the [release and recovery guide](docs/release/1.0.0.md).


**SCOOPAGEDDON — 100% complete for the bounded three-host rescue.** The R1
Galaxy S10+ handset, R2 MacBook M1 Max and R3 Fedora 43 engineering rescues
are consolidated under [`scripts/`](scripts/README.md), with inventories and
provenance rooted in [`scripts/tooling-manifest.tsv`](scripts/tooling-manifest.tsv)
and [`docs/engineering/THREE-DEVICE-RESCUE-SUMMARY.md`](docs/engineering/THREE-DEVICE-RESCUE-SUMMARY.md).
The final disposition is recorded in
[`docs/engineering/SCOOPAGEDDON-FINAL-ACCEPTANCE.md`](docs/engineering/SCOOPAGEDDON-FINAL-ACCEPTANCE.md).
VM reconstruction and physical qualification are explicitly out of scope; no
claimed result substitutes for hardware qualification.

**v0.9.91-beta — dual-device Exynos qualification.** The release pipeline now
qualifies both Samsung targets — Galaxy S10+ (`beyond2lte`, SM-G975F) and
Galaxy S10 (`beyond1ltexx`, SM-G973F) — from `main`, including revision-specific
boot candidates for all supported EUR OPEN boards and fail-fast clean-checkout
input checks. See [`docs/beyond1ltexx.md`](docs/beyond1ltexx.md).

**v0.9.90-beta — Bluetooth A2DP on a full-speed UART.** The BCM4375 HCI UART was stuck at the 115200 patchram speed (11.5 KB/s), starving stereo SBC A2DP (24–43 KB/s): the owner's JBL Charge 4 sounded sped up and hiccupped every 1.5–2 s. The helper now switches the controller to 3 Mbaud with the Broadcom `0xFC18` command after patchram and attaches H4 at that speed; see [`v0.9.81 release notes`](docs/release/0.9.81-btaudio-uart-speed.md).

**v0.9.90-beta — NFC release candidate.** Adds the S3NRN82 NCI wake/re-power path, persistent AF_NFC APDU sessions, fail-closed NFC permissions, and the dedicated external Pixel HCE test pair. Physical Pixel RF acceptance and passive Type-2 tag acceptance remain explicitly open; see [`v0.9.90 release notes`](docs/release/0.9.90-nfc-release-candidate.md) and [`pwn-nfc-final-results.md`](reports/pwn-nfc-final/20261216T023212Z/pwn-nfc-final-results.md).

**v0.9.80-beta — The Rotating Penguin: native Auto rotation + sensor-hub reliability.** Genuine accelerometer/gyroscope streaming through the BCM47752 SSP hub drives all four display orientations on the Samsung Galaxy S10+ without Android userspace. Measure-calibrated landscape mapping, binary Quick Settings Auto/Locked, seven advanced policies, application-scope restoration, shared GNSS-safe MCU ownership and freshness-aware recovery are complete; see [`v0.9.80 release notes`](docs/release/0.9.80-penguin-rotation.md).

**v0.9.72-beta — release recovery.** Repairs false-green release skipping and allows candidate S10+ builds before physical capture, while publication still requires exact installed-image provenance. A candidate tag identifies source, not a completed release. See [`release recovery`](docs/release/0.9.72-resolve-recovery.md).

**v0.9.71-beta — release pipeline hotfix on top of v0.9.70-beta
(PenguBench-finalized v1.0.0 hardening).** The v0.9.70 `main` build never
produced a release: the latest run hit the workflow's 6-hour job limit while
compiling the PenGuru native runtime (llama.cpp under qemu-aarch64), because
`build-runtime.sh`/`build-speech.sh` were hard-coded to `-j2`. v0.9.71 raises
that to a bounded default (`min(nproc, 4)`, `NUXEL_BUILD_JOBS` override — CI
passes `6`) and turns the per-job timeouts into explicit budgets (prepare 30m,
build 6h, publish 60m) so the pipeline either completes or fails fast with a
clear log. The device-side shipped features and benchmark results are exactly
v0.9.70's; the only product-visible change is the version string, plus the
re-signed NuxTore catalog that always accompanies a version bump. Because the
running handset image is captured per-version, the release job's exact-bytes
provenance gate for `v0.9.71-beta` stays red until the owner re-captures the
installed image with `tools/release/capture-installed-image.sh` after flashing
this build. See
[`docs/release/0.9.71-pipeline-hotfix.md`](docs/release/0.9.71-pipeline-hotfix.md).

**v0.9.70-beta — v1.0.0 release hardening on top of Mobile Stage 06/07
Crystal Clear Penguin.** Carries the native VoLTE stack (RFC 4867
octet-aligned AMR, 65-tap resampler, adaptive jitter/non-starving playout,
DTX-aware PLC, RFC 4733 DTMF), two independent dialers — GNOME Calls (via the
oFono facade) and Nuxel Phone (via Radio1) — sharing one native radio/media
owner, ID-specific `AnswerCallById`/`HangupCallById`/`DialWithId` verbs, and
the owner `nuxel-wonky-ringtone.wav` as the default incoming-call cue. On top:
an honest lock-preset flow (strong-PIN gate only on the generic mode switch,
swipe-only downgrade, pattern + fallback in one action), isolated
Vault/Authenticator service-worker caches with validated encrypted envelopes
and bounded archive resources, DECON IOVMM kernel patches rebased onto the
pinned source, Book Player packaging aligned to 1.0.3, a fail-closed
`release-preflight.yml` with re-signed NuxTore catalog and canonical app
registry. Physical S10+ qualification of the hardening changes is still open.

**This release adds the triple-sweep issue fixes:** the SSP native
bring-up kernel series is de-duplicated against 0020 so `0023`/`0025`/`0026`
apply cleanly in sorted order (the experimental kernel-side two-phase firmware
downloader `0027` is documented as superseded and not applied by default); the
top-level Makefile `assets`/`validate`/`ci` targets now fail closed instead of
warn-and-skip a missing required script; and the GitHub Actions checkout/artifact
pins are bumped from Node 20 (deprecated) to Node 24. See
[`NUXEL-TRIPLE-SWEEP-ISSUES.md`](NUXEL-TRIPLE-SWEEP-ISSUES.md) for the full ledger.
[`reports/S5000AP-07-TELEPHONY.md`](reports/S5000AP-07-TELEPHONY.md) and
[`tools/s10plus/s5000ap-05/docs/VOICE_MEDIA_REPAIR_STAGE06.md`](tools/s10plus/s5000ap-05/docs/VOICE_MEDIA_REPAIR_STAGE06.md).

**v0.9.70-beta** finalizes Operation Booming PenguBench Bizznizz Bossman — a
native GPU/systems benchmark campaign on the physical Samsung Galaxy S10+
(Exynos 9820, Mali-G76 MP12, Mesa Panfrost). The reusable runner lives under
[`tools/benchmarks/`](tools/benchmarks/) with methodology in
[`bench.md`](prompts/bench.md) / [`benchboss.md`](prompts/benchboss.md); the remaining
qualification status is tracked in
[`benchmarks/REMAINING-QUALIFICATION.md`](benchmarks/REMAINING-QUALIFICATION.md).
No production graphics component was modified to obtain any score.

Benchmark results and methodology: [scores.md](scores.md).

**Historical — v0.9.47-beta, Operation Silent Penguin** (implementation shipped,
performance gate failed): pre-lockscreen cinema/startup cue/preload poster
removed with an idempotent, rollback-backed migration; three optimized reboots
measured slower than the unchanged baseline, so it stayed unmerged; see
[`docs/performance/20-silent-penguin/README.md`](docs/performance/20-silent-penguin/README.md).

**Historical — v0.9.46-beta, Operation Penguin Phone Home** (independent GNOME
Calls + Nuxel Phone over shared VoLTE backend, corrected mic capture lifecycle,
speakerphone-first audio): GNOME Calls binds its dial to the real
`/nuxel0/voicecallNN`, and `nuxel-callaudio-bridge` relays Speaker/Mute to
`Radio1Control`. See
[`reports/S5000AP-07-TELEPHONY.md`](reports/S5000AP-07-TELEPHONY.md).

**v0.9.45-beta — Operation Penguin Post: instant native SMS, compose,
contacts and sync.** Messages now surfaces its full action row (New / Sync
Messages / Import SIM) that was previously hidden by a stray
`gtk_widget_set_visible(head, FALSE)` — which is why the owner could not see
the New Message, recipient-from-Contacts, or manual-number entry affordances.
The native Radio1 SMS backend (radiod) is unchanged and already receives,
decodes, deduplicates and persists incoming SMS (including alphanumeric 2FA
senders such as DigiD and shortcodes) over the IMS transport, and owns the
background desktop notification. This release adds a single native **Sync
Messages** reconciliation action (shared by the button, a new pull-to-refresh
gesture, and launch/resume auto-sync) with a truthful last-sync timestamp, and
keeps Contacts recipient selection and manual telephone-number entry reachable
through the restored New action. See
[`docs/sms/sms-penguin-post.md`](docs/sms/sms-penguin-post.md).

**v0.9.42-beta — PERF18V fully-accelerated native DMA-BUF, persistent
ButterSmooth (historical).** The production Home surface (nuxel-pwa-host,
GTK3/WebKitGTK 4.1) now submits real DMA-BUF buffers that the six-patch Phoc
compositor imports, textures and presents through native DECON with zero
SHM/unknown commits and zero import failures. Superseded by v0.9.45-beta. See
[`zc-report.md`](zc-report.md).

**v0.9.38-beta (historical)** — repaired the glvnd symlink drift with a
fail-closed runtime guardian and reconciled `target_fps`. Superseded by v0.9.42-beta. See
[`docs/releases/v0.9.38-beta.md`](docs/releases/v0.9.38-beta.md).

**v0.9.26-beta** — reconciles the `release/s10plus/gpu` SHA-256 checksums and
manifest for the current `nuxel-wayland-gpu-wrapper.sh` / `nuxel-session.sh`
bytes, clearing the stale v0.7.6 hash mismatch that was failing the rootfs GPU
asset verification. Confirms Nuxel Amp v0.3.0 stays installed and visible in the
app drawer, and that the PenGuru Squad, PenguInterface and Nuxel Amp launchers
keep resolving their owner `nuxel-*-applogo.png` artwork. See
[`docs/releases/v0.9.26-beta.md`](docs/releases/v0.9.26-beta.md). Prior release
[`docs/releases/v0.9.25-beta.md`](docs/releases/v0.9.25-beta.md) (PERF-15).

**v0.9.25-beta** — PERF-15 adds the read-only native Nuxel Performance Center
(`/usr/bin/nuxel-performance-center`): on-demand aggregate CPU, memory, network,
GPU, thermal and storage snapshots with no polling, daemon, boot dependency or
privileged action. Also refreshes the PenGuru Squad, PenguInterface and Nuxel Amp
launcher artwork to the owner `nuxel-*-applogo.png` icons and fixes the Amp RPM
build to source its `org.nuxel.Amp.png` from `nuxel-amp-applogo.png`. See
[`docs/releases/v0.9.25-beta.md`](docs/releases/v0.9.25-beta.md). Prior release
[`docs/releases/v0.9.24-beta.md`](docs/releases/v0.9.24-beta.md) (PERF-14).

**v0.9.24-beta** — PERF-14 adds a reusable, trustworthy regression-testing
framework (`tests/perf14`) and physical acceptance documentation
(`docs/performance/14-docs-regression-tests`) that protect every existing
performance gain without introducing any runtime code, service, daemon, timer
or boot dependency. No production path changes; zero runtime overhead by design.
See [`docs/releases/v0.9.24-beta.md`](docs/releases/v0.9.24-beta.md). Prior
release [`docs/releases/v0.9.23-beta.md`](docs/releases/v0.9.23-beta.md)
(PERF-13).

**v0.9.22-beta** — PERF-12 removes redundant presentation polling in the Clock
PWA: the face and world clocks skip duplicate same-second renders (retaining the
500 ms check), the timer UI drops its duplicate periodic paint path (single
250 ms paint while running, immediate paint on state application), and both
presentation intervals pause when the page is hidden and are recreated exactly
once on restore. The one-second scheduler status poll, alarm/timer/snooze/audio
ownership (`nuxel-clockd`), RTC and daemon behavior are unchanged. Clock script
URL/cache advance to `p84000-perf12` / `nuxel-clock-v2-p84000-perf12`, and worker
activation now evicts only obsolete `nuxel-clock-*` caches. The Clock PWA is also
added to the live-deploy payload (previously image-only). No
kernel/firmware/modem/governor/FPS/power-policy/systemd change. See
[`docs/releases/v0.9.22-beta.md`](docs/releases/v0.9.22-beta.md). Prior release
[`docs/releases/v0.9.21-beta.md`](docs/releases/v0.9.21-beta.md) (PERF-11).

**v0.9.21-beta** — PERF-11 fixes Recorder playback lifetime: session and
recovery Blob URLs, waveform/audio listeners, and animation-frame callbacks are
now released per playback with deterministic teardown, and the Recorder
service-worker cache cleanup is scoped to `nuxel-recorder-*` (epoch
`nuxel-recorder-v4-perf11`) so other PWAs keep their caches. Adds an opt-in
read-only memory/FD sampler (`scripts/nuxel-memory-sample.py`; no daemon). Nuxel
Amp v0.3.0 remains installed and its app-drawer icon now uses the owner
`nuxel-amp-applogo.png` artwork. No kernel/firmware/modem/lock/auth/Amp-code
change. See
[`docs/performance/11-memory-leak-investigation/FINAL_REPORT.md`](docs/performance/11-memory-leak-investigation/FINAL_REPORT.md)
and [`docs/releases/v0.9.21-beta.md`](docs/releases/v0.9.21-beta.md).

**v0.9.20-beta** — PERF-10 eliminates redundant polling without behavior
change: Home lifecycle notifications no longer restart the metrics loop, hide/
disable cancels scheduled work, and graphics status is single-flight with a
60 s freshness window; PenGuru model-download polling starts only when a job is
accepted and stops on terminal jobs. The launcher service-worker and manifest
cache epochs advance together to `v0919-perf10-poll01`. Nuxel Amp (v0.3.0) is
now registered in the launcher app registry so it appears in the app drawer. No
kernel/firmware/modem/governor/FPS/power-policy change. See
[`docs/performance/10-jredundant-polling/FINAL_REPORT.md`](docs/performance/10-jredundant-polling/FINAL_REPORT.md)
and [`docs/releases/v0.9.20-beta.md`](docs/releases/v0.9.20-beta.md).

**v0.9.19-beta** — PERF-09 removes redundant JavaScript / native GTK rendering
work without behavior change: Home no longer double-renders widgets on the normal
grid path, grid placement compares coordinates before writing, app search scans
the registry/user maps once and reuses a single escaped highlight regex, and the
native Messages recipient picker is rebuilt exactly once after a programmatic
clear (recipient validation and SMS transport are byte-identical). The launcher
service-worker and manifest cache epochs advance together to
`v0918-perf09-jsgtk01`. Also ships the canonical Phone master icon
(`assets/app-icons/nuxel-phone-appicon.png`, owner re-export) and a configurable
lock-after-screen-off delay (5 s secure default). No kernel/firmware/modem/
governor/FPS/power-policy change. The software compositor/capture/scanout path
remains the dominant hot-path cost, deferred to a dedicated renderer mission. See
[`docs/performance/09-js-gtk-optimize/FINAL_REPORT.md`](docs/performance/09-js-gtk-optimize/FINAL_REPORT.md)
and [`docs/releases/v0.9.19-beta.md`](docs/releases/v0.9.19-beta.md).

**v0.9.5-beta** — SMS final acceptance. Messages shows every stored logical SMS
(conversations, per-thread history, All messages), with add-only SIM import/sync
for messages and contacts and contact-name resolution throughout; Contacts is
restyled to the Nuxel design language; a data-loss bug that prevented contact /
message stores from reloading is fixed. Native VoLTE readiness and the
implementation roadmap are in [`volte-report.md`](volte-report.md); the Round
34.5 acceptance record is in [`sms34.5.md`](sms34.5.md). See
[`docs/releases/v0.9.5-beta.md`](docs/releases/v0.9.5-beta.md) for scope and the
known constraint that `main` does not carry the deployed S5000AP radio sources.

**v0.9.1-beta candidate** — PenGuru Squad Beak integration, shared voice settings and staged download controls; full on-device voice acceptance remains open.

PenGuru Squad is an opt-in local AI subsystem deployed on the S10+ over Wi-Fi
SSH. The application and Settings share model download, progress, cancellation,
deletion and runtime controls. Both GGUF download manifests are signed by the
owner-local release key; installation still requires exact-revision license
acknowledgement and a real manifest-bound runtime self-test. The private key and
model weights are never included in Git or release images.

The implementation is incomplete: ONNX GenAI packages, a validated learned
SonarBird classifier, voice/wake phrase and privileged write workflows remain
unavailable. Squad uses deterministic routing and abstains on uncertain requests.
See [current release status](docs/releases/v0.9.1-beta.md) for tested scope and
release/deployment evidence. Historical release notes describe their own snapshots.

**v0.8.8-beta** — _PenGuru Squad opt-in local AI beta, Phase-0 security gate
closure and a synchronized v0.8.8-beta version lockstep._

> **v0.8.8-beta (2026-11-17).** Opt-in, disabled-by-default local AI —
> **PenGuru Squad** — integrated over the v0.8.7 image: ChatBird/CodeBird llama.cpp
> workers, SonarBird routing, Squad orchestration, a signed-model store and a
> read-only permission broker. The Phase-0 (G0) security gates are closed and
> regression-tested (`test-security-g0.py`), so PenGuru stays chat-only with no
> privileged action reachable by model text alone. The whole repo is synchronized
> to canonical `v0.8.8-beta` behind a passing release-asset lockstep gate. See
> [`docs/releases/v0.8.8-beta.md`](docs/releases/v0.8.8-beta.md). Live on-device
> performance/battery/thermal acceptance must run on the owner S10+ before any
> wider rollout (no handset is attached to this build host).

> **v0.8.7-beta (2026-11-16).** These fixes were reproduced and verified on the
> live S10+ (Wi-Fi SSH and the USB-ECM console):
>
> - **Flatpak apps start again.** A root-owned `/run/user/1000/.flatpak` blocked
>   every sandbox; it is now owned by the session user. Stremio launches;
>   Stremio and Signal refuse a duplicate start.
> - **Messenger microphones work.** WhatsApp/Ferdium recorded sped-up audio and
>   Signal had no mic because the sandbox `PULSE_SERVER` pointed at an empty
>   directory. The live Pulse socket is now mapped at
>   `/run/flatpak/pulse/native`; recording inside the sandbox was verified.
> - **USB tethering and the Wi-Fi hotspot forward traffic again.** The app
>   firewall's forward chain dropped everything before the tether rules;
>   `ip_forward` is now durable. Test AP **NuxNet** runs on `wlan1` with NAT on
>   `wlan0`.
> - **Idle CPU dropped** (a USB-C DeX link was re-linking four times a second;
>   now stopped). System idle ~12 % busy / 89 % idle.
> - **UI:** GTK/Flatpak icons no longer draw a second glyph or coloured tile
>   behind the real icon; the blue rectangle after a power-menu lock is gone;
>   the drawer and Settings are lighter.
>
> See [CHANGELOG.md](CHANGELOG.md), [final-state-components.md](final-state-components.md),
> and the detailed reports in [docs/](docs/).
>
> **Previously in v0.8.2-beta (2026-11-09).** XRDP and VNC are directly reachable on the
> owner ZeroTier address `10.11.12.99` on **TCP 3389** and **TCP 5900**. USB SSH
> remains at `10.100.10.1:2022`. XRDP is TLS + PAM in a separate X11 session; VNC is PAM +
> VeNCrypt TLS/RSA-AES and mirrors the active Phoc session. Every bridge/UI
> security field is derived from the effective daemon configuration. USB
> Tri-Link is now mode-aware and honestly reports NCM as blocked on the recorded
> 4.14.253 kernel and RNDIS as unverified. See
> [CHANGELOG.md](CHANGELOG.md) and [final-state-components.md](final-state-components.md).
>
> **Previously in v0.7.7-beta:** **Nuxel Doom is now a real WAD engine.**
> The old lookalike raycaster is gone: `org.nuxel.Doom` runs the **Chocolate
> Doom 3.0 engine compiled to WebAssembly**, loads Freedoom or an imported WAD
> through a read-only bridge catalogue, and renders the actual DOOM maps with
> a two-thumb multitouch HUD. The same release adds **Chocolate Doom** and
> **UZDoom** comparison apps, both installable/removable from **NuXtore**.
> Every foreground app is now immersive by default: the triple buttons and top
> bar disappear, a bottom-edge swipe brings navigation back, and a top-edge
> pull brings the status bar back. The same gesture works for native apps: the
> layer-shell dock keeps a 14 px bottom strip instead of vanishing. Home and
> the lockscreen are exempt. The phone also always boots in portrait and holds
> that pose through the lockscreen; the saved rotation mode resumes only after
> unlock. No Doom screen contains a text field or raises the system keyboard. See
> [`docs/games/doom.md`](docs/games/doom.md),
> [`docs/games/doom-engines.md`](docs/games/doom-engines.md) and
> [`docs/releases/v0.7.7-beta.md`](docs/releases/v0.7.7-beta.md).
>
> **Previously in v0.7.5-beta:** rotation works (owner-confirmed, transform and
> scale as one transaction, touch calibration follows it), GPU acceleration is
> **partial** (Phoc and WebKit render on the Mali-G76, WebKit presents through
> SHM), and Flatpak/bubblewrap works through kernel user namespaces. The
> release workflow builds the same kernel capability set the phone runs and
> publishes the exact installed BOOT image. See
> [`docs/releases/v0.7.5-beta.md`](docs/releases/v0.7.5-beta.md).

A hardened, GrapheneOS-spirited **Linux phone operating system** built from
scratch on a pure Linux substrate. **Zero Android dependencies.** Immutable OS.
**Flatpak-sandboxed app model** (PWA-first for mainstream apps, native GTK4 for
system apps) on a Phosh/GTK4/Wayland shell. Three device bring-ups in progress.

```text
App model:       Flatpak-sandboxed (Bubblewrap) + XDG portals
                   ├─ PWAs        — hardened WebKitGTK, isolated profiles (PWA-first)
                   └─ Native apps — GTK4/libadwaita, C/Python
Shell:           Phosh + phoc (GTK4)
Display:         Wayland only
Packaging:       Flatpak — org.gnome.Platform//46 base + org.nuxel.Platform PWA runtime
Android deps:    ZERO (no AOSP, no APK, no Play Store, no Waydroid, no libhybris)
Explicitly not:  Snap — Flatpak chosen (better portal/permission fit for this model)
No ambient trust.
VM first.
Hardware only after per-device Phase 0 gates pass.
```

---

> **Test hardware (for now).** We're currently testing Nuxel on three devices —
> not because they're the goal, but because we happen to have them lying around
> and they aren't our daily phones: **Motorola Moto G7 Power**, **Samsung Galaxy
> S10 Plus**, and **Google Pixel 10 Pro XL**. The Pixel 10 Pro XL is the target
> device.

The [Galaxy S10+ boot qualification report](docs/performance/BOOTAGEDDON-PHYSICAL-ACCEPTANCE.md#r9-stable-configuration) records the stable configuration and the 19.366 s historical systemd result. Touch readiness remains open.

## What is Nuxel?

Nuxel is a mobile-first Linux OS built from scratch on a pure Linux substrate.
It borrows the **security mindset** of GrapheneOS without borrowing Android as
the base platform.

| | Nuxel | Android | GrapheneOS |
|---|---|---|---|
| Base | Fedora/GNOME Flatpak runtime (immutable) | AOSP/Linux | AOSP/Linux |
| Kernel | Linux 6.12 LTS | Linux (ACK) | Linux (ACK) |
| Shell | Phosh + GTK4 | SurfaceFlinger | SurfaceFlinger |
| Apps | Flatpak: PWA (WebKitGTK) + native GTK4 | APK | APK |
| Sandbox | 5-layer + Bubblewrap/Flatpak + portals | SELinux | SELinux + hardened |
| Immutable | dm-verity + AVB | dm-verity + AVB | dm-verity + AVB |
| Android deps | **ZERO** | Full AOSP | Full AOSP |

## App Model

Nuxel has **one sandboxed app model** with two app flavours, both delivered and
confined the same way:

| Flavour | Runtime | Used for |
|---|---|---|
| **PWA (PWA-first)** | Hardened **WebKitGTK**, one isolated `WebContext` per app, shipped as a **Flatpak** | Mainstream/user-facing apps: mail, calendar, notes, files, camera, dashboards, social clients |
| **Native GTK4** | **GTK4/libadwaita** (C / Python), Flatpak- or system-confined with AppArmor | Hardware-critical & system apps: dialer, messages, contacts, settings, permissions, sandbox |

**Packaging & sandboxing.** Everything user-installable is a **Flatpak**:
Bubblewrap sandbox (Linux namespaces + seccomp + Landlock + AppArmor + nftables)
that reaches hardware, files, network and devices only through **XDG portals** and
the `nuxel-bridge` capability mediator. The immutable runtime base is
`org.gnome.Platform//46`; PWAs run on the `org.nuxel.Platform` hardened PWA
runtime and are launched with `flatpak run <app-id>` (see `pwa/flatpak/`).

> **Snap is not used.** Nuxel standardises on **Flatpak** — its portal model and
> precise D-Bus/filesystem permissions fit this phone architecture better than
> Snap's interface model, and every app is a Flatpak (there are no Snap
> manifests in this repo). Full detail: [`docs/app-store.md`](docs/app-store.md)
> and [`docs/pwa-model.md`](docs/pwa-model.md).

## Architecture

See [ARCHITECTURE.md](ARCHITECTURE.md) for the component map, capability
ownership, remote-access data flow and USB Tri-Link architecture.

## Samsung image selection

The regular Galaxy S10 requires [the SM-G973F candidate and its preflight](docs/beyond1ltexx.md).
The Galaxy S10+ uses `beyond2lte`. Their BOOT images are incompatible.

## Quick Start

```bash
# Read the quickstart guide
cat prompts/QUICKSTART.md

# Test in UTM VM (Apple Silicon Mac)
bash vm/nuxel-vm-bootstrap.sh
bash vm/phosh-phone-resolution.sh 414x896

# Build images (requires a cross-compiler; the device key is explicit)
NUXEL_DEVICE=mustang bash images/build.sh --quick
NUXEL_DEVICE=g7power bash images/build.sh --quick
# For the Exynos phones see docs/beyond1ltexx.md and docs/s10plus-bringup.md.

# Flash to hardware (per-device; requires an unlocked device)
NUXEL_DEVICE=mustang bash boot/flash.sh --unlock --wipe

# Bring-up guides
#   Moto G7 Power (SDM632, ocean):  docs/g7power-bringup.md
#   Galaxy S10+   (Exynos 9820):    docs/s10plus-bringup.md
#   Pixel 10 Pro XL (mustang):      docs/pixel10proxl-device-inventory.md
```

## Project Structure

| Directory | Contents |
|---|---|
| `services/` | Core D-Bus services (bridge, portal, notifications) |
| `shell/` | Native GTK4 apps (dialer, messages, contacts, settings, permissions) + `nuxel-sandbox` |
| `pwa/` | Progressive Web Apps + Flatpak manifests (`pwa/flatpak/`) + PWA launcher |
| `boot/` | Shared initramfs + per-device flash/recovery/boot config |
| `images/` | Per-device build orchestration (kernel → rootfs → signing) |
| `kernel/` | Per-device defconfig + patches (mustang, beyond2lte, beyond1ltexx, g7power) |
| `configs/` | Shared security configs + per-device display/audio/touch |
| `tools/` | Device selection, AVB key generation, image signing, boot-image tooling |
| `vm/` | UTM VM bootstrap, phone resolution, snapshots |
| `docs/` | Architecture, security model, build guide, device setup |
| `scripts/` | SCOOPAGEDDON engineering tooling catalog, manifests and provenance |
| `docs/engineering/` | Three-host rescue, VM/toolchain inventories and integration reports |
| `phones/` | Per-device documentation bundles (`g7power/`, `s10plus/`, `pixel10proxl/`) |
| `prompts/` | Planning / analysis prompt archive (historical reference) |
| `device/` | Per-device postmarketOS package + deviceinfo |
| `firmware/` | Per-device firmware manifests, install/verify, blobs |
| `ci/` | Build validation |
| `assets/` | Wallpaper + boot animation |

## Release history

See [RELEASE-NOTES.md](RELEASE-NOTES.md) for user-facing release notes and
[CHANGELOG.md](CHANGELOG.md) for the complete engineering history.


## PenGuru Squad opt-in beta (v0.9.1-beta)

PenGuru is a **local-first** AI subsystem and is **disabled by default**. It is an
opt-in beta: enable it in Settings → **PenGuru AI**, pick a model, acknowledge its
immutable revision + license, and run the runtime self-test to reach READY. The
two repository GGUF manifests are unsigned; download stays disabled until a
manifest is signed with the production trust key. Voice/wake-word modes are out
of scope and off. Every bridge/system call passes a typed permission broker, so a
model cannot perform a privileged action by persuasive text. Full component list,
security gates, rollback steps and known limitations:

[`docs/releases/v0.9.5-beta.md`](docs/releases/v0.9.5-beta.md).

## Honest Status — v0.8.7-beta

**S10+ (SM-G975F, beyond2lte) — NUXEL BOOTS, TOUCH WORKS, BLUETOOTH AND
SPEAKER AUDIO WORK, AND NETWORK LOCATION WORKS.**
S-Boot loads the raw arm64 `Image` with the initramfs embedded, the Fedora 43
ext4 rootfs mounts, `switch_root` hands over to **systemd 258 as PID 1**, the
service graph reaches `running`, and the panel shows the boot animation before
the launcher takes ownership. The **touchscreen produces real finger contact
events** through evdev → libinput → phoc → WebKit. Unlock → Home, app launching
and the Tri-Link console entries are physically verified. **Screen-off is now
fully black:** the bridge latches a zeroed framebuffer page, writes
`bl_power=4`, and issues `FBIOBLANK(POWERDOWN)` while keeping the single
`/dev/fb0` owner; the wake path repaints a fresh frame.

**Bluetooth is no longer a blocker.** `CONFIG_BT_HCIUART`/H4 and
`btattach -P h4` register `hci0`; BlueZ reports the controller powered and a
12-second scan discovers a peer. The bridge, Quick Settings, Settings app,
status bar and lockscreen all read that same adapter state. Pairing and
connection actions are implemented and return the real BlueZ result; a specific
headset/keyboard profile test is still an owner step.

**Audio works and is owner-confirmed.** The ABOX Calliope core reaches
`MUB0`, both CS35L41 DSP1 protection images run, `ABOX RDMA1_EN=1`, the
amplifier gain is 12/12, the default sink is `alsa_output.hw_0_1` at 48 kHz and
`hw_ptr` advances. The silent speaker was a **PLL reference** fault: the device
tree programs 6.144 MHz while ABOX UAIF1 clocks the amps at 1.536 MHz. The fix
writes `0x4804=0x1b`, `0x2c04=0x370`, `0x6000=0x8000` and `0x2024=0x0` on both
amps and keeps them alive through the driver cache (`Digital PCM Volume=817`,
`AMP Mute=Unmuted`). `nuxel-audio-warmup` powers the DAPM speaker path with an
inaudible 8 s stream before the 366 ms cue. The owner typed `works` for the
boot cue, the volume cue, Settings Test Audio and after a full reboot. Volume
ceiling is 100 % with a 50 % first-boot default. Microphone/headset/USB-C
capture is still untested.

**Network location works; satellite GNSS is blocked.** A new per-UID GeoClue
agent plus a narrow `CAP_NET_RAW` grant produce a real Wi-Fi/IP fix
(`51.4005, 5.47196 ±25 km`, source `network_wifi`) across reboots, and the PWA
shim never invents coordinates, timestamps or accuracy. Satellite GNSS stays
`BLOCKED_FIRMWARE`: there is no BBD sensor-hub patch and no Android
`lhd`/`gpsd`/HIDL runtime, so no satellite fix is claimed. USB-C HDMI needs
`CONFIG_DRM` plus a Type-C DP Alt Mode stack, camera capture has no usable
V4L2 node, and the Shannon modem has no ModemManager object. Those remain
honestly blocked rather than simulated.

**Camera status, 2026-12-17:** kernel #9 is running on the S10+ rev26, but
the active device tree still exposes the vendor camera path. No native physical
frame, processed preview, photo or microphone video is verified. Current
readbacks, offline tests and the remaining boot/DT and owner gates are recorded
in [the camera current-state ledger](pwn-cam-final-current-state.md).

**PWNAGE-36000 live fixes were proven on the connected S10+ on 2026-10-28.**
The ABOX boot-done hard-IRQ panic is patched and the rebuilt BOOT image stayed
up for more than 11 minutes. HCIUART/H4 + `btattach` bring up `hci0`, the
controller powers on and a 12-second scan discovers a peer. RDMA1 audio routing
produces an advancing `hw_ptr` and successful `aplay -D default`. GPS hardware
responds on SPI but stays `BLOCKED_FIRMWARE` because the Broadcom BBD/LHD vendor
userspace is absent. This is a hardware-fix receipt; owner acceptance for
touch-driven app flows, keyboard/haptic feel, microphone/WAV capture, the full
preload-cinema sequence and laptop-side file transfer remains open.

**Rotation and touch-follow are working, and the GPU is partially
accelerated.** All seven orientation modes apply as one transform+scale
transaction and survive live readback; the libinput calibration matrix follows
the compositor transform, so landscape touches land where the finger lands.
Phoc renders on the vendor Mali-G76 through Mesa panfrost and WebKit is
GPU-rendered with SHM presentation. WebKit DMA-BUF and zero-copy presentation
remain `BLOCKED_KERNEL_ABI`: `drmMainDevice()` is null, `CONFIG_DRM_VGEM` is
unset and there is no `/dev/dri`. `nuxel-wl-fb` still copies the frame into
`/dev/fb0`, which is disclosed and not called zero-copy. Flatpak/bubblewrap now
works through kernel user namespaces, and microphone capture is a real WDMA1
source.

**The release ships the exact image installed on the handset.** The workflow
publishes `nuxel-installed-s10plus-boot.img.gz` — the complete BOOT partition
read back from the owner's SM-G975F on 2026-11-01 (`2cbc5085…`, 57,671,680
bytes) — together with a 5,873-entry hash inventory of the installed userspace
and an `INSTALLED-IMAGES.json` provenance manifest.
`tools/release/capture-installed-image.sh` reproduces the capture read-only.
The separately built `nuxel-<version>-beyond2lte.tar.gz` contains the reproducible
source rebuild and is explicitly labelled as such: it is not byte-identical to
the installed image. The kbase Mesa/wlroots bytes running on the phone are
shipped as the hash-pinned `release/s10plus/gpu/` input. See
[`docs/a61-penguin-eyes/INSTALLED-IMAGE-RELEASE.md`](docs/a61-penguin-eyes/INSTALLED-IMAGE-RELEASE.md)
and [`docs/releases/v0.7.7-beta.md`](docs/releases/v0.7.7-beta.md).

### Completion by device

| Device | Completion | Verified now | Main remaining gap |
|---|---:|---|---|
| Google Pixel 10 Pro XL (`mustang`) | **5%** | UART/initramfs scaffolding and device inventory | No boot artifact yet |
| Samsung Galaxy S10+ (`s10plus`) | **95%** | Boots Nuxel; touch, Bluetooth, speaker audio, network location and fully black screen-off are verified; release image built from repo sources | Satellite GNSS, camera, modem, sensors and full Phosh acceptance |
| Motorola Moto G7 Power (`g7power`) | **40%** | lk2nd + boot + ext4 rootfs flashed to hardware | Display init unresolved; still stops at a black/flashy screen |
| UTM VM (`vm/nuxel-vm-snapshot.sh`) | **70%** | Fedora 43 + Phosh at 720×1440, network and audio work | Development target, not a phone hardware target |

| Area | Score | Notes |
|---|---|---|
| Design/docs | 85% | Architecture, security model, PWA spec, three device bundles, plus the A25–A34 hardware evidence set |
| Repo structure | 90% | Legacy scratch trees and duplicate guides removed; canonical images only |
| PWA apps | 78% | Preload cinema, keyboard/navigation, connection modes, Feature-status docs, Bluetooth/audio/Wi-Fi overlays and app repairs ship; physical app interaction and hardware acceptance remain open |
| Flatpak app model | 45% | aarch64 Firefox/VLC/Signal/Stremio packages are installed and registered, but `CONFIG_USER_NS=n` blocks bubblewrap; Firefox/VLC fall back to the genuine Fedora RPMs and Signal/Stremio report the blocker |
| Native GTK apps | 45% | GTK4/libadwaita sources build and the installed native applications have registry + desktop entries; the handset launcher is the WebKit PWA shell and modem-dependent flows remain blocked |
| D-Bus bridge/portal | 60% | Bridge persistence, Bluetooth/audio/Wi-Fi providers, mail transport and runtime state publication are live; deeper portal integration is still partial |
| Sandbox/security | 25% | Configs exist; enforcement is not wired end-to-end |
| Build system | 90% | Fail-closed CI builds the current boot image and **compiles the current userspace from repo sources**; artifact verification is content-based and the release also ships the captured phone bytes |
| Flashable images | 90% | S10+ boot + Fedora rootfs and G7 Power lk2nd/boot/rootfs are byte-verified on hardware; S10+ boots |
| Pixel 10 Pro XL (mustang) | 5% | UART/initramfs-level only; no boot artifact yet |
| Galaxy S10+ (beyond2lte) | 95% | **Boots Nuxel; touchscreen, Bluetooth, speaker audio, network location and fully black screen-off are verified working.** Display, animation, launcher, systemd service graph and single framebuffer owner are proven. Satellite GNSS, camera, modem, sensors and full Phosh acceptance remain open |
| Moto G7 Power (ocean) | 40% | Images flashed (lk2nd + boot + ext4 rootfs); still hangs at a black/flashy screen |
| UTM VM | 70% | Boots Fedora 43 + Phosh at 720×1440 with working network and **audio** (local, gitignored artifact) |

**Overall: ~78% MVP.** One of three phones (S10+ at **95%**) boots a Nuxel-built
image, its display path is live, its touchscreen delivers real contacts,
Bluetooth registers/powers/scans, the speaker is owner-confirmed audible,
network location works, and screen-off is fully black. The G7 Power is at
**40%** (flashed, display init unresolved); mustang is **5%** (UART/initramfs
level only). The UTM VM demo at **70%** boots and works (display, network,
sound). Satellite GNSS, camera and modem bring-up and sustained app interaction
are the remaining daily-driver gaps.

### What this repo IS:
- A well-documented architecture blueprint for a Linux phone OS
- Working PWA shells with service workers and manifests
- Real Python D-Bus services (bridge, portal, notifications)
- Real native GTK4 C app source code
- Flatpak manifests + a PWA launcher (`pwa/flatpak/`, `pwa/launcher/`)
- Complete security configuration files (AppArmor, nftables, hardened_malloc)
- Build/flash/sign/recovery scripts as architectural planning material
- UTM VM testing scripts, plus a **booted UTM VM** (local artifact) running Phosh + the Nuxel service stack at phone resolution

### What this repo HAS now (verified this cycle):
- A **bootable S10+** — the Galaxy S10+ runs the Nuxel kernel, embedded
  initramfs, Fedora 43 systemd userspace, the panel animation and the launcher.
  The **touchscreen delivers real finger contacts** through evdev, libinput,
  phoc and WebKit, and **screen-off now blanks the AMOLED fully** (black page +
  `bl_power=4` + `FBIOBLANK(POWERDOWN)`). The open item is reliable
  **clickable** UI interaction.
- **A reproducible, fail-closed release CI.** The S10+ job builds the A25 boot
  image and compiles the **current A34 TOUCHDOWN** userspace from repo sources
  inside the arm64 container, then runs the A34/A33 touch regression suites and
  the strict `tools/verify-artifacts.sh` content gate. A red build cannot create
  a release.
- **A bootable UTM VM** — Fedora 43 + Phosh at 720×1440, Nuxel services + PWA
  live on the desktop, guest SSH reachable and **internet working**, with
  **verified VM audio** via `virtio-sound-pci` (local, gitignored artifact).
- **Flashed, checksummed images for two of three phones** — `g7power`
  (`lk2nd.img`, `nuxel-ocean-boot.img`, `nuxel-ocean-rootfs.img`) is flashed but
  still reaches only a black/flashy screen; `s10plus` (`nuxel-beyond2lte-boot.img`
  + the Fedora 43 ARM64 rootfs) is flashed, boots, and its userspace is live.

### What this repo IS NOT YET:
- A fully interactive phone: S10+ sustained app interaction is not fully signed
  off, and microphone capture is not owner-confirmed (speaker audibility is
  owner-confirmed).
- A flashable Pixel ROM (`mustang` has no boot artifact yet)
- A daily-driver phone
- A built Flatpak PWA runtime
- Hardware-validated across radio, camera, sensors and Phosh

### Measured code footprint (accuracy note)

Earlier prose (and `docs/roadmap.md`, `docs/milestones.md`) repeated an inflated
**"~25K lines"** figure for the native core. The verified, reproducible
measurements are far lower but reflect **real, present code**. The full
single-source-of-truth is **[docs/repo-audit.md](docs/repo-audit.md)**; the
headline numbers, re-measured on this cycle, are:

```text
corrected cycle: claimed 25K, actual core ~7.2K
```

```bash
# Pure-Python "true core" across services/ + shell/:
find services/ shell/ -name '*.py' | xargs wc -l
#    => 7,234 lines (services/ 2,863 + shell/ 4,371)

# Python + C (the command the older prose quoted):
find services/ shell/ -name '*.py' -o -name '*.c' | xargs wc -l
#    => 12,246 lines

# Full .py/.c/.js cross-tree total (services + shell + pwa):
find services/ shell/ pwa/ \( -name '*.py' -o -name '*.c' -o -name '*.js' \) | xargs wc -l
#    => 18,036 lines
```

The pure-Python core (bridge, portal, notifications services, the Phosh agent,
firstboot, and the native home in `services/` and `shell/`) is **~7.2K lines**.
Adding the C sources brings Python + C to **12,246** lines. The full
Python + C + JavaScript cross-tree total (which includes the PWA bridge and the
home/launcher JS) is **18,036** lines. The sandbox subsystem is **2,005** lines
(`shell/nuxel-shell/nuxel-sandbox/sandbox.c`, with `sandbox.h` at 256 and
`nftables.sh` at 315), **not** the ~20K previously documented.

**Most "gaps" are already present in the repo, not missing.** In particular:
- **systemd units** — `services/{bridge,portal,notifications}/systemd/*.service`,
  `services/nuxel-web.service`,
  `shell/config/systemd-user/{nuxel-home-native,nuxel-home-kiosk,nuxel-phosh-agent}.service`,
  `shell/nuxel-camera-portal/systemd/nuxel-camera-portal.service`,
  `configs/apparmor/systemd/nuxel-apparmor-enforce.service`
- **D-Bus policy configs** —
  `services/{bridge,portal,notifications}/dbus/*.conf` and `configs/dbus/*.conf`
- **OpenRC init scripts** — `shell/config/openrc/{nuxel-bridge,nuxel-portal,nuxel-notifications,nuxel-firstboot}`

These exist as committed files (verified in the audit checklist); what remains
is integration/wiring, not authoring.

### Development path:
1. **Now**: Fix scripts, validate syntax, test PWAs in browser ✅ Done
2. **Next**: Build the Flatpak PWA runtime, boot Phosh in a VM, run bridge/portal locally
3. **Later**: Prove kernel build for the bring-up targets, produce real boot images
4. **Eventually**: Flash to hardware only after bootloader/display/touch/storage/WiFi/modem gates pass

**Build the bunker first. The rave lights come later.**

## Security Model

- **5-layer sandbox**: Linux namespaces → seccomp BPF → Landlock → AppArmor → nftables
- **Flatpak everywhere**: user-installable apps ship as Flatpak bundles (Bubblewrap) — no ambient filesystem/network/device access
- **Portals everywhere**: hardware, files, network and D-Bus access only via `nuxel-bridge` + XDG portals, with explicit user consent
- **Immutable OS**: read-only system partition, dm-verity, atomic A/B updates, rollback
- **Verified boot**: AVB 2.0 chain, user-controlled signing keys, bootloader relock
- **Hardened allocator**: GrapheneOS-style hardened_malloc (zero-on-free, canary, guard slabs)
- **Wayland only**: no X11, no XWayland, per-app surface isolation
- **No Android**: no Waydroid, no Halium, no libhybris, no APK, no AOSP
- **No Snap**: Flatpak is the single app packaging/sandbox format

## Multi-Device Targets

Nuxel supports multiple hardware targets. Select via `NUXEL_DEVICE` or `--device`:

| Key | Device | Codename | Completion | Status |
|---|---|---|---:|---|
| `mustang` | Google Pixel 10 Pro XL | mustang | **5%** | Scaffold — no boot artifact yet |
| `beyond1ltexx` | Samsung Galaxy S10 (SM-G973F) | beyond1lte | Pending | [Experimental candidates](docs/beyond1ltexx.md), physical boot unverified |
| `beyond2lte` | Samsung Galaxy S10+ (Exynos) | beyond2lte | **95%** | **Boots Nuxel** — touch, Bluetooth, speaker audio, network location and fully black screen-off verified |
| `g7power` | Motorola Moto G7 Power (ocean) | ocean | **40%** | **Flashed to hardware** — powers on but stuck at a black/flashy screen |

Samsung outputs are under `build/out/beyond2lte/` or `build/out/beyond1ltexx/`.
The selector still accepts `s10plus` for the Plus and `beyond1lte` for the S10.
The Exynos builders share sources under the historical `s10plus/` paths.
Captured SM-G975F images and GPU input paths retain their original names.
Never flash those BOOT captures to a regular S10.

Each device's **documentation bundle** (requirements, implementation prompt,
quickstart, go-guide and — for the G7 Power — the on-device stock-evidence
capture) lives under [`phones/`](phones/): `phones/pixel10proxl/`,
`phones/s10plus/` and `phones/g7power/`.

Two of the three targets have real, checksummed boot artifacts, and both are
flashed. The **S10+ (Exynos 9820)** boots Nuxel from the A25 boot image plus the
Fedora 43 ARM64 userspace; its **touchscreen works**, while reliable clicking and
S10+ audio remain open. The **G7 Power (SDM632/msm8953)** has its lk2nd
chainloader, boot image and writable ext4 rootfs flashed, but still hangs at a
black/flashy screen (display init unresolved). The `mustang` path remains a
scaffold with no boot artifact.

See `docs/s10plus-bringup.md` for the S10+ bring-up guide,
`docs/g7power-bringup.md` for the G7 Power bring-up guide, and the per-device
"do it now" checklists at
[`phones/s10plus/s10plus-go-guide.md`](phones/s10plus/s10plus-go-guide.md) and
[`phones/g7power/g7power-go-guide.md`](phones/g7power/g7power-go-guide.md).

## Hardware Targets

**Primary reference target — Google Pixel 10 Pro XL (`mustang`):**

| Spec | Value |
|---|---|
| Device | Google Pixel 10 Pro XL |
| Codename | mustang |
| Serial | 58211FDCQ001LA |
| HW / SKU | MP1.0 / G45RY |
| SoC | Google Tensor G5 (gs501) |
| GPU | Imagination PowerVR DXT-72-2304 |
| Modem | Samsung Exynos 5500 |
| Display | Samsung AMB655X 3120×1440 @120Hz |
| Touch | Samsung S6SY791 |
| WiFi | Broadcom BCM4390 (WiFi 7) |
| Kernel | Linux 6.12 LTS |

The other two bring-up targets are the **Samsung Galaxy S10+** (Exynos 9820,
`beyond2lte`) and the **Motorola Moto G7 Power** (Qualcomm SDM632/msm8953,
`ocean`); their component IDs live in [`docs/hardware-ids.md`](docs/hardware-ids.md).

## Requirements

### For UTM VM testing:
- macOS on Apple Silicon (M1/M2/M3/M4)
- UTM.app
- Fedora/Debian ARM64 ISO

### For building images:
- AArch64 cross-compiler (`aarch64-linux-gnu-gcc`)
- Linux 6.12 kernel source (per-target branch)
- GTK4/libadwaita development libraries
- **Flatpak** + `flatpak-builder` (`org.gnome.Platform//46` runtime base)

### For flashing to hardware:
- The target device with an unlocked bootloader
  (`mustang`/`g7power`: fastboot; `beyond2lte`: TWRP + Download Mode/heimdall)
- Google/Samsung/Motorola factory image where applicable (for firmware extraction)
- fastboot + adb (plus heimdall for the S10+)
- A completed Phase 0 device inventory for the target (build gates stay closed otherwise)

## Documentation

| Document | Description |
|---|---|
| [RELEASE-NOTES.md](RELEASE-NOTES.md) | User-facing release notes and current release summary |
| [CHANGELOG.md](CHANGELOG.md) | Full engineering changelog — v0.1.0 to v0.8.3-beta |
| [docs/engineering/THREE-DEVICE-RESCUE-SUMMARY.md](docs/engineering/THREE-DEVICE-RESCUE-SUMMARY.md) | Final SCOOPAGEDDON three-host rescue summary and handover status |
| [docs/engineering/SCOOPAGEDDON-FINAL-ACCEPTANCE.md](docs/engineering/SCOOPAGEDDON-FINAL-ACCEPTANCE.md) | Final SCOOPAGEDDON acceptance ledger |
| [docs/engineering/CROSS-HOST-BUILD-MATRIX.md](docs/engineering/CROSS-HOST-BUILD-MATRIX.md) | Fedora, Mac and handset build compatibility matrix |
| [docs/engineering/VM-RECREATION-GUIDE.md](docs/engineering/VM-RECREATION-GUIDE.md) | Sanitized VM inventory and recreation boundary (VM work out of scope) |
| [REPORT-PWNAGE-106000.md](REPORT-PWNAGE-106000.md) | Screen-off black-page fix, release-CI repair and per-device completion evidence |
| [REPORT-USBNET.md](REPORT-USBNET.md) | Evidence-based USB network blocker report and next step |
| [GUI-TRI-LINK-QUICKSTART.md](GUI-TRI-LINK-QUICKSTART.md) | Direct-LAN XRDP 13389 / VNC 15900 and native mirror quickstart |
| [TRI-LINK-CLI-QUICKSTART.md](TRI-LINK-CLI-QUICKSTART.md) | Serial, Wi-Fi SSH and USB SSH host CLI quickstart |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Component map, ownership, remote-access and USB architecture |
| [docs/features/README.md](docs/features/README.md) | Canonical feature-status matrix with evidence anchors |
| [prompts/QUICKSTART.md](prompts/QUICKSTART.md) | Get running in 5 minutes |
| [design/nuxel-linux-phone-design.md](design/nuxel-linux-phone-design.md) | Design bible — the full vision |
| [design/Nuxel Phone OS Project Plan and Architecture.md](design/Nuxel%20Phone%20OS%20Project%20Plan%20and%20Architecture.md) | Technical architecture + component map |
| [docs/architecture.md](docs/architecture.md) | Immutable OS architecture |
| [docs/security-model.md](docs/security-model.md) | Sandbox, mitigations, boot chain |
| [docs/app-store.md](docs/app-store.md) | App distribution model (Flatpak + portals, signed packages) |
| [docs/pwa-model.md](docs/pwa-model.md) | Hardened PWA runtime spec |
| [docs/build-guide.md](docs/build-guide.md) | Full build pipeline |
| [.github/workflows/release.yml](.github/workflows/release.yml) | Merged-PR (`main`) build → auto-tag → GitHub **Latest** release pipeline |
| [docs/device-setup.md](docs/device-setup.md) | Mustang hardware setup |
| [docs/bootloader-unlock-guide.md](docs/bootloader-unlock-guide.md) | Unlock + relock guide |
| [docs/driver-status.md](docs/driver-status.md) | Hardware driver matrix |
| [docs/hardware-ids.md](docs/hardware-ids.md) | Canonical hardware component IDs (all targets) |
| [docs/milestones.md](docs/milestones.md) | Development progress |
| [docs/roadmap.md](docs/roadmap.md) | Future plans |
| [docs/update-strategy.md](docs/update-strategy.md) | Immutable/atomic update strategy |
| [docs/s10plus-bringup.md](docs/s10plus-bringup.md) | S10+ (Exynos) bring-up guide — boot chain, TWRP/heimdall flash, Phase 0 |
| [docs/s10plus-device-inventory.md](docs/s10plus-device-inventory.md) | S10+ Phase 0 device inventory template + build gate |
| [docs/g7power-bringup.md](docs/g7power-bringup.md) | G7 Power (ocean) bring-up guide — boot chain, two-phase fastboot, dtbo-first rule, EDL unbrick |
| [docs/g7power-device-inventory.md](docs/g7power-device-inventory.md) | G7 Power Phase 0 device inventory template + build gate |
| [docs/pixel10proxl-device-inventory.md](docs/pixel10proxl-device-inventory.md) | Pixel 10 Pro XL Phase 0 device inventory template + build gate |
| [docs/service-graph.md](docs/service-graph.md) | Service dependency graph |
| [docs/repo-audit.md](docs/repo-audit.md) | Measured LOC, file inventory, verified-exists checklist |
| [phones/g7power/g7power-go-guide.md](phones/g7power/g7power-go-guide.md) | G7 Power (ocean) "do it now" flash checklist |
| [phones/s10plus/s10plus-go-guide.md](phones/s10plus/s10plus-go-guide.md) | S10+ (beyond2lte) "do it now" flash checklist |
| [phones/pixel10proxl/pixel10proxl-go-guide.md](phones/pixel10proxl/pixel10proxl-go-guide.md) | Pixel 10 Pro XL (mustang) "do it now" flash checklist |

## Releasing

Build outputs (`build/out/<device>/`) are git-ignored — they are produced by the
scripts in `images/` and `kernel/`, not committed. To publish them on GitHub:

* **Automated (recommended):** open a PR against `main`. When the PR is merged,
  [`.github/workflows/release.yml`](.github/workflows/release.yml) runs for the
  merge commit and builds both Samsung targets. The SM-G973F package stays
  in Actions as `candidate-beyond1ltexx` pending hardware testing.
  For `beyond2lte` the workflow verifies the
  source-to-image parity gates, creates the annotated `v<VERSION>` tag, and
  publishes a GitHub release explicitly marked **Latest** (the `-beta` tag and
  title keep the beta status). The sidebar therefore shows the newest release.
  Candidate tags are created after resolve, before the build; tag pushes do not trigger the workflow; `main` is protected, so the release
  route is a merged PR.
  **Budget:** prepare 30 min, build 6 h per device, publish 60 min. The arm64
  C/C++ builds (PenGuru whisper.cpp + llama.cpp, A34 userspace) run under qemu
  binfmt with `NUXEL_BUILD_JOBS=6` (overridable); local runs default to
  `min(nproc, 4)`. A `main` push that does not change `VERSION` is skipped
  cheaply instead of rebuilding an already-released version.
  The S10+ build runs `images/s10plus/build-a25-boot.sh` (raw arm64 kernel with
  the repo-source initramfs embedded) plus the Fedora 43 ARM64 phone rootfs,
  which **compiles the current A34 TOUCHDOWN userspace and socket-activated
  metrics daemon from repo sources** inside the arm64 container. It also emits
  the matching hash-manifested live userspace payload.
* **Manually / locally:** run the packager against an existing build tree, then
  upload the archives yourself:

  ```bash
  tools/package-release.sh --version "$(cat VERSION)"   # -> dist/
  ```

  Add `--device g7power` to package a single device, or `--from-assets` to
  (re)generate `SHA256SUMS.txt` + `RELEASE-NOTES.md` over archives already in
  `dist/`.

## License

Nuxel is released under the **MIT License**. See [LICENSE](LICENSE) for the
full text. Maintained by [RikkeTik](https://rikketik.dev).

```text
MIT License

Copyright (c) 2026 RikkeTik (https://rikketik.dev)
```

**Third-party components keep their own licenses** and are *not* covered by the
MIT grant above. This includes, but is not limited to:

| Component | License |
|---|---|
| Linux kernel and patches | GPL-2.0-only |
| `external/avbtool` (AOSP) | MIT |
| `bin/toybox` | 0BSD |

Any file that carries an explicit `SPDX-License-Identifier` or copyright header
is governed by that header, which overrides the project-wide MIT terms for that
file.

## Non-Goals

- No Android app compatibility (no APKs, no Play Store)
- No Waydroid, Halium, or libhybris
- No Snap — Flatpak is the single app packaging/sandbox format
- No KDE or Qt — GTK4/libadwaita only
- No X11 — Wayland only
- No banking/government app compatibility promises
- No daily-driver claim until hardware gates pass

---

_Build the bunker first. Add the rave lights later._

---

<!-- Reconciliation & code-size accuracy owned by the Repo state audit & doc reconciliation build group (briq-01-audit). Single source of truth for all measured counts: docs/repo-audit.md. -->


---

## PenguBench

Benchmark results and methodology: [scores.md](scores.md).

Campaign status and deferred categories:
[benchmarks/REMAINING-QUALIFICATION.md](benchmarks/REMAINING-QUALIFICATION.md).
