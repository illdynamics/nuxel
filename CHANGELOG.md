# Changelog

## v1.0.0 — 2026-12-31

The owner cleared release with suspend/resume and physical power-cycle qualification
**DEFERRED_BY_OWNER**. No reboot or cold boot pass is claimed. Earlier release
holds and test instructions below are historical.

M18 orders the approved camera runtime, bounded recovery and provider at startup.
M24A integrates permission checks, mirrored preview and saved media handling,
exposure controls and transactional camera switching across native and web clients.
M24B physical validation remains open. M12 remains deferred and hardware codecs
remain outside camera qualification.

- Order read-only EFS before CP and fingerprint startup and wait for ZeroTier address events. Retain main’s graphics stack. Defer the experimental boot handover and NFC kernel change.

## [v0.9.92-beta] — 2026-12-31 — SCOOPAGEDDON final three-host rescue

- Consolidate the completed R1 Galaxy S10+ handset, R2 MacBook M1 Max and R3
  Fedora 43 engineering rescue under `scripts/` and `docs/engineering/`, while
  preserving the existing SCOOP01/02/03 tooling and release assets.
- Reconcile the unified tooling manifest against the delivered tree and add the
  final three-host handover, acceptance, cross-host build and VM-boundary
  documentation.
- Mark SCOOPAGEDDON **100% complete** for its bounded scope. Further VM
  reconstruction and physical qualification are explicitly out of scope; no
  hardware qualification claim or additional release is created.
- Keep recovered originals, VM disks and credentials in private storage only;
  do not recreate existing release tags or trigger duplicate releases.

## [v0.9.92-beta] — 2026-12-30 — Complete dual-device releases

- Build the pinned Whisper and llama.cpp workers once on ARM64 to keep each
  phone image build within the six-hour job budget.
- Require both Exynos builds before publication. Verify each archive against
  its own manifest, then publish both with one checksum list and release notes.
- Use beyond2lte for the Galaxy S10+ and beyond1ltexx for the experimental
  Galaxy S10. The separate v0.9.70-beta S10+ capture is historical evidence.

## [v0.9.91-beta] — 2026-12-29 — dual-device Exynos qualification

- **beyond1ltexx (SM-G973F):** adds revision-specific EUR OPEN boot candidates,
  the isolated Fedora phone rootfs and guarded recovery path for all supported
  board revisions.
- **beyond2lte (SM-G975F):** retains the established S10+ release pipeline and
  now runs in the same dual-device qualification matrix.
- **Release integrity:** tracks the generated `navdock-art.h` input and adds a
  clean-checkout preflight so multi-hour builds fail fast on missing inputs.
- **Publishing:** builds both Exynos 9820 devices from `main`, creates the
  `v0.9.91-beta` tag, and publishes the release only after both builds pass.

## [v0.9.90-beta] — 2026-12-16 — Bluetooth A2DP audio at full UART speed

Native Linux Bluetooth audio on the S10+ (beyond2lte) now has a usable A2DP
link: the owner's JBL Charge 4 played music through Nuxel Amp, but the sound
was sped up and glitched every ~1.5-2 s. Root cause: the BCM4375 HCI UART ran
at the 115200 baud patchram speed. 115200 8N1 carries 11.5 KB/s while stereo
SBC A2DP needs 24-43 KB/s, so the controller starved and the stream stuttered.

- **BCM4375 UART speed switch (`nuxel-bcm4375-patchram.py`, `nuxel-bluetooth-up`):**
  after the HCD download the helper sends the Broadcom HCI update-UART-baud
  command `0xFC18` (payload `le16 zero; le32 baud_rate`, exact format from the
  kernel's `bcm_set_baudrate`), waits for the command-complete at the old
  speed, sets the host tty speed (default 3 Mbaud) and `btattach -P h4 -S`
  attaches at that speed. If the controller refuses the switch the helper
  falls back to the patchram speed; `NUXEL_BT_BAUD=115200` forces the legacy
  path for debugging.
- **Fast, clean OFF:** the helper still `exec`s `btattach` as the unit main
  PID, so Bluetooth OFF stops in well under a second and never re-attaches.
- **Firmware provenance:** the installed `/lib/firmware/BCM4375B1.hcd` is
  byte-identical to the vendor image's `bcm4375B1_semco.hcd`
  (sha256 35fd013f…).
- **Tests:** payload/termios unit tests and helper-contract regression tests
  in `tests/pwnage37000/test_btaudio_final.py`; Bluetooth diagnostic suite and
  the wizard JS harness still pass.

## 2026-12-15 — v0.9.80-beta: native sensor-hub Auto rotation + binary Auto/Locked

- **Native BCM47752 accelerometer + gyroscope path:** the production
  `nuxel-ssp-bridge` supervisor and TL/RPC peer relay stream genuine fresh
  samples from the shared MCU; no Android LHD/Bionic runtime or synthetic
  vectors are involved.
- **Four-pose calibration and display mapping:** measured mount matrix plus
  corrected landscape gravity references. Physical top-edge-left maps to
  Landscape (90) and top-edge-right to Reverse landscape (270), with the
  existing compositor transform table retained and touch matrices driven from
  the verified readback.
- **Default policy:** full Auto is the fresh-install default in config, policy
  fallback and app defaults. Explicit saved owner preferences are respected
  across restarts.
- **Quick Settings:** binary Auto ↔ Locked toggle locks the exact current
  effective orientation; all seven advanced modes remain in Settings and the
  long-press chooser. Settings, Quick Settings, bridge RPCs and CLI converge on
  one orientation daemon.
- **Application scopes:** forced/fixed app overrides capture and restore the
  owner policy exactly; foreground app changes do not overwrite global Auto or
  the locked pose; Home releases stale claims.
- **Reliability:** shared GNSS-safe MCU ownership, value-change-independent
  kernel sample freshness, reset-in-flight handling and bounded recovery.
- **Release payload:** the orientation daemon, policy/config, MCU owner,
  supervisor and SSP bridge now travel in the canonical live payload and deploy
  mapping.
- **Docs and evidence:** `docs/release/0.9.80-penguin-rotation.md` and the live
  acceptance report under `evidence/pwn-sens-final-20261215-r9/`.

## 2026-12-11 — v0.9.73-beta: SMS delivery latency, release payload repair

Owner report: logging into a portal needed an SMS; the first SMS only arrived
after ~10 minutes (a manual "Sync Messages" did not help) while the second
identical SMS arrived instantly. The first delivery window could not even be
diagnosed from the journal. Five concrete defects were found and fixed; the
release pipeline was also repaired so these fixes actually reach the phone.

- **A new SMS is always announced (`nuxel-radiod`).** The inbound path only
  showed a notification while the 10-per-60-s burst budget was cold; otherwise
  it silently recorded the message id as "already notified". A real SMS that
  landed during (or after) a notification storm never produced an alert. The
  budget now only suppresses the *sound* hint (`suppress-sound`); the
  notification always appears. Every `SmsReceived` emission is also
  announced (the old code announced only on a completed state).
- **SMS-over-IMS usable on the first tick.** `sms_service_ready()` required the
  IMS bearer to have been observed on the *previous* tick, so the status bar
  reported "no transport" until a later tick even though the native SIP
  `REGISTER` had just been answered with a 200 OK. Readiness now follows the
  authoritative native registration immediately; the modem IIL claim alone can
  still never open the IMS transport.
- **Radio bridge follows the real owner.** `nuxel-radio-bridge` bound
  forwarding to the root compositor bus at startup and never re-resolved it.
  If radiod was not on that bus yet (or `nl.nuxel.Radio1` lived on the system
  bus) every `ListSms`/`GetSms` answered `UpstreamDown` and the inbox stayed
  empty until the bridge happened to restart. It now watches
  `NameOwnerChanged`, seeds the current system-bus owner, and reconnects the
  root bus lazily.
- **Sync Messages cannot wedge.** A dropped `GetSmsStatus`/`ListSms` reply left
  the Messages app's `syncing` flag stuck, so the button and pull-to-refresh
  silently did nothing until an app restart. A 20 s watchdog now completes the
  sync honestly, and a second tap reports "already in progress".
- **radiod diagnostics reach the journal.** `diag()` never flushed stderr
  (a pipe under systemd is fully buffered), so the evidence for a late SMS was
  held in libc's buffer and lost on restart. Every line is flushed.
- **Release pipeline repaired.** The S10+ live payload no longer requires the
  gitignored `tools/s10plus/fimc-capture/nuxel-fimc-capture` build output that
  aborted every clean CI release, every payload member now has an installation
  mapping for the `--source-only` gate, a new offline gate replays the exact
  release payload step (release build + PR preflight), and the release build
  recompiles `nuxel-radiod`, `nuxel-radio-bridge` and `nuxel-messages` from
  source for the Fedora phone image instead of only rescaling repo bytes.
- Details: `docs/release/0.9.73-sms-latency-and-payload.md`.

## [v0.9.73-beta] - 2026-12-11

## 2026-12-10 — v0.9.72-beta: release resolve recovery

- Fix false-green skipping of an unpublished tag on a different commit; never retarget an existing tag.
- Create annotated candidate tag after resolve on main; keep release publication fail-closed.
- Separate source-only runtime verification and candidate artifact delivery from exact handset capture verification at publication.
- Bump OS version pins and restage the NuxTore development-fixture catalog. Physical acceptance remains pending.
- Details: `docs/release/0.9.72-resolve-recovery.md`.

## [v0.9.72-beta] - 2026-12-10

## 2026-12-10 — v0.9.71-beta: release pipeline hotfix

- **Why:** the v0.9.70 `main` Release run
  ([48553832400](https://github.com/illdynamics/nuxel/actions/runs/48553832400))
  was cancelled at exactly `6h0m16s` by the build job's `timeout-minutes: 360`
  while PenGuru was still compiling `llama.cpp` under qemu-aarch64. The previous
  run ([48449759008](https://github.com/illdynamics/nuxel/actions/runs/48449759008))
  failed on the missing `/usr/share/nuxel/doc/PWNAGE-31000.md` wiring that
  v0.9.70 already repaired, so v0.9.70's fix was correct but the pipeline ran
  out of clock before it could finish.
- **Root cause:** `services/nuxel-penguru/tools/build-runtime.sh` and
  `build-speech.sh` hard-coded `-j "${NUXEL_BUILD_JOBS:-2}"` and CI never set
  `NUXEL_BUILD_JOBS`, so ~2h of emulated C/C++ compilation ran on two cores.
- **Fix:** both builders now default to `min(nproc, 4)` (qemu memory safety) and
  still honour `NUXEL_BUILD_JOBS`. The Release workflow sets
  `NUXEL_BUILD_JOBS: '6'` and forwards it into the arm64 container via
  `build-phone-rootfs-fedora.sh` → `build-phone-rootfs-inside-fedora.sh`.
- **Budgets:** `prepare` 30 min, `build` 6 h per device, `publish` 60 min are
  now explicit; the publish job still only runs from a fully green build.
- **Capture-gate timing fix.** The first retry
  ([48650385925](https://github.com/illdynamics/nuxel/actions/runs/48650385925))
  failed in `prepare` after 30 s because the installed-image capture still
  named v0.9.70: by design the capture is only re-labelled when the owner
  re-captures from the handset, so the exact-bytes gate can never be green on
  the first run of a new version. That prepare step is now informational
  (notice/warning); the fail-closed record gate remains in the `release` job and
  the rootfs builder.
- **Version lockstep.** Whole-repo bump to **v0.9.71-beta** (VERSION +
  manifests/APKBUILDs/meson/systemd/OTA/VM/metainfo/bridge/portal/home) and the
  NuxTore catalog re-staged and re-signed for the `nuxtore` manifest digest.
- **No device-side behaviour change.** Boot image, userspace A34 runtime and
  benchmark results are v0.9.70's. Details:
  `docs/release/0.9.71-pipeline-hotfix.md`.
- **Known gate:** `release/s10plus/INSTALLED-IMAGES.json` is still the v0.9.70
  capture; the release job's exact-bytes provenance check stays red until the
  owner flashes v0.9.71 and re-captures (`tools/release/capture-installed-image.sh`).

## 2026-12-10 — v0.9.70-beta: release rootfs fix + PenguBench sprint finalization

- **Release rootfs repair (fixes the failed v0.9.69 image build).** The Fedora
  phone-image builder now installs the genuine
  `docs/pwnage-31000/IMPLEMENTATION.md` as
  `/usr/share/nuxel/doc/PWNAGE-31000.md`, satisfying the strict rootfs verifier
  (`not a file: /usr/share/nuxel/doc/PWNAGE-31000.md`). `pwnage90000`
  release-asset preflight gained regression checks so a missing doc wiring fails
  fast instead of hours into the image build. The verifier was not weakened.
- **PenguBench campaign finalized.** The in-progress category — GFXBench T-Rex
  onscreen at 1920×1080 — was completed with a third measured run; the three
  runs (63.86 / 63.36 / 63.46 FPS) give a median of 63.46 FPS on the Panfrost
  stack. All previously reported offscreen and glmark2 results are preserved.
- **Remaining benchmark categories deferred.** Manhattan/Manhattan 3.1/Car
  Chase/Aztec onscreen, Aztec Normal offscreen, glmark2 non-800×600
  configurations, native surfaceless GLES2, Speedometer 3, JetStream 2,
  MotionMark, WebGL Aquarium, DMA-BUF stress, ButterSmooth/UI and thermal
  endurance and Stremio acceptance are explicitly deferred (not failed, not
  release gates). Status and resume commands:
  `benchmarks/REMAINING-QUALIFICATION.md`.
- **Scoring consolidated in `scores.md`.** Official results, configurations,
  statistics, comparisons, completed/deferred counts and evidence index live in
  root `scores.md`; the README scorecard was removed and replaced with a neutral
  link.
- **Version lockstep.** Whole-repo bump to **v0.9.70-beta** (VERSION + lockstep
  manifests/APKBUILDs/meson/systemd/OTA/VM/metainfo/bridge/portal/home).
- **Raw evidence.** Onscreen T-Rex runs, environment snapshot and hashes committed
  under `benchmarks/results/20261210-trex-onscreen/`.

## 2026-12-10 — v0.9.69-beta: PenguBench Full Monty benchmark qualification

- **PenguBench campaign completed.** GFXBench 5.1.5 (pinned `89aa956f4…`) executed
  natively on the Samsung S10+ (Exynos 9820 / Mali-G76 MP12, Mesa 26.3.0-devel
  Panfrost, Phoc 0.54.0 native DECON + kbase DMA-BUF WSI) and qualified end to end.
  Measured (offscreen, median): T-Rex 1080p 57.86 FPS (10 + 34 sustained runs),
  Manhattan 29.40, Manhattan 3.1 15.78, Car Chase 24.58, Aztec Ruins High 11.18;
  onscreen T-Rex 63.86 FPS; glmark2 2023.01 onscreen Score 297. Reference
  same-device Android (Mali driver) medians are recorded for a controlled
  Panfrost-vs-proprietary comparison in root `scores.md`.
- **Leaderboard.** New root-level `scores.md` documents min/max/mean/median/SD/CV,
  valid/invalid run counts, renderer, API, resolution, workload version and
  qualification status for each reported row, plus Android (Exynos/Adreno), iOS
  (iPhone XS/XS Max) and mobile-Linux provenance notes.
- **Reusable tooling.** PenguBench offline preparation (55 cases, 12 pinned GFXBench
  descriptors), Python/shell checks and dry-runs verified; T-Rex strict offscreen
  protocol preserved (2 warmups + 10 measured + ~30 min sustained).
- **Graphics bottleneck investigation.** The historical ~60 FPS T-Rex offscreen
  ceiling is confirmed as genuine GPU throughput at 572 MHz under Panfrost (tight
  sustained CV 2.47%, no vsync, no thermal decay), not a synchronization artifact.
- **Known blockers (documented, not zeroed).** glmark2 offscreen canvas init, and the
  pre-kbase `nuxel-gles-bench` surfaceless configless-context path (historical 218.8
  FPS) are recorded as unsupported on the current production stack; no production
  graphics component was modified.
- **Version lockstep.** Whole-repo bump to **v0.9.69-beta** (VERSION + lockstep
  manifests/APKBUILDs/meson/systemd/OTA/VM/metainfo) and documentation (README,
  performance docs, scores.md).

## 2026-12-09 — v0.9.66-beta: triple-sweep issue fixes (SSP kernel series de-dup, Makefile fail-closed, CI Node 24 pins)

- **SSP kernel series de-duplicated (NX-005).** `0023-nuxel-ssp-native-`
  `bringup-reconciled.patch` no longer re-declares 0020's `bSspShutdown` /
  regulator / `set_mcu_power` hunks; it now layers only its incremental native
  peer + `nuxel_ssp_register_data()` + `nuxel_ssp_bcm_diag()` /
  `nuxel_ssp_bringup_hw()` wiring on top of 0020. The full sorted series now
  applies cleanly through `0023`/`0025`/`0026` (`git apply`+reverse verified
  against the pinned `Linux4/android_kernel_samsung_exynos9820@f7194c1d`).
  The experimental kernel-side two-phase firmware downloader `0027` is
  documented as superseded/not-deployment-ready (README added); it duplicates
  0023/0025/0026 and carries a known `pending_mutex` re-acquire hazard, so it
  remains optional and is not applied by default.
- **Makefile fails closed (NX-006).** `make assets`/`validate`/`ci` now abort
  with a hard error when `tools/dedupe-assets.sh` or
  `tools/verify-pwa-assets.sh` is missing/non-executable, instead of
  warn-and-skip, and a verifier's non-zero exit fails the target.
- **CI action pins on Node 24 (NX-009).** `actions/checkout@v4` →
  `actions/checkout@v5`, `actions/upload-artifact@v4` →
  `actions/upload-artifact@v6`, `actions/download-artifact@v4` →
  `actions/download-artifact@v7` (all `node24`), resolving the runner's
  deprecated-Node-20 warnings; parameters (`pattern`, `merge-multiple`,
  `if-no-files-found`, `retention-days`) verified still supported.
- **Version lockstep.** Whole-repo bump to **v0.9.66-beta** (VERSION + all
  lockstep manifests/APKBUILDs/meson/systemd/OTA/VM/metainfo).
- **Not claimed.** NX-004 (captured-image provenance) still requires a genuine
  new physical capture; NX-007/NX-008 (private/ignored-but-tracked artifacts)
  require an owner-approved history-remediation pass. No kernel `make` build or
  device deployment was performed.


## 2026-12-09 — v0.9.62-beta: v1.0.0 release-hardening integration (security, kernel, packaging, version lockstep)

- **Integrated on top of v0.9.60-beta.** The final v1.0.0 release-hardening
  branch was reconciled with `main` (Mobile Stage 06/07, v0.9.60-beta). The three
  merge conflicts were resolved toward the stronger side: Home keeps the
  canonical registry (`registry_version` 18) with main's cache token
  (`mobile-endgame-offline-2`) so manifest/sw stay lockstep, and the Book Player
  Debian builder keeps its source-derived package version plus a source-archive
  version mismatch check instead of a hard-coded version.
- **Security fixes.** Lock preset flow made honest — `set_pin` stores any 4–16
  digit PIN (owner fallback `3838`), `set_mode("pin")` refuses guessable PINs
  (`pin_too_weak`), the explicit swipe-only `unlock` preset removes every
  credential without prompting, and the `pattern` preset stores pattern +
  fallback PIN in one action. Vault/Authenticator PWA service-worker caches are
  isolated, stale unlocks are cancelled, explicit wrong Vault passwords are
  rejected, encrypted envelopes are validated before import, and Vault archive
  KDF/ciphertext resource use is bounded.
- **Kernel and packaging.** DECON 0031/0032 IOVMM lifetime patches rebased onto
  the pinned clean kernel source; Book Player Debian metadata/CI artifact
  version aligned (Book Player 1.0.3).
- **Release gates.** New fail-closed `release-preflight.yml` (source/security
  preflight, signed-catalog verification, main-only publication guard), NuxTore
  catalog re-signed from committed sources (the unsigned demo stays
  `UNSIGNED_REFUSED`), app registry restored to the canonical schema, and
  regression guards retargeted to the current implementations — all of
  `45000`, `a84`, `v086` and `pwnage110000` pass together.
- **Version lockstep.** Whole-repo bump to **v0.9.62-beta**: `VERSION`,
  package/manifest metadata, bridge/portal env, systemd units, APKBUILDs,
  meson, Settings About, status bar/lockscreen, metainfo, OTA and VM snapshot.
- **Not claimed.** Physical S10+ qualification of these security/kernel
  changes and the v1.0.0 tag/release remain open; this bump does not assert
  device acceptance.

## 2026-12-09 — v0.9.62-beta merged to main (Mobile Stage 06/07 release)

- **Release.** `cs/mobile-stage06-speaker-endgame` (PR #109) fast-forward
  merged into `main`; authoritative `VERSION` and all lockstep manifests,
  APKBUILDs, meson builds, bridge/portal env, About/version reporters, OTA,
  VM snapshot and PWA manifests/service-worker cache token are at
  **v0.9.62-beta**.
- **Docs of record.** README, this changelog,
  `pwn-mob/FINAL_MOBILE_STACK_ACCEPTANCE.{md,json}`,
  `reports/S5000AP-07-TELEPHONY.md` and
  `tools/s10plus/s5000ap-05/docs/VOICE_MEDIA_REPAIR_STAGE06.md` carry the
  released state.
- **Standing limitations.** Physical earpiece, 3.5 mm, USB-C and
  Bluetooth/HFP routes remain deferred; owner-supervised carrier call and
  reboot acceptance is the final physical gate.

## 2026-12-09 — v0.9.62-beta: Mobile Stage 06/07 Crystal Clear Penguin — native VoLTE, independent dialers, Wonky ringtone and clean call lifecycle

- **ID-specific call-control verbs end phantom self-call mis-selection.**
  The legacy `AnswerCall`/`HangupCall` were no-argument, list-based selectors
  that answered the first incoming offer or hung up the first call regardless
  of state. When the owner's self-call leaves both an outbound leg and a
  separately offered incoming leg, these selected the wrong leg and the stale
  offer survived as an answerable phantom call. Added backward-compatible
  `DialWithId`/`AnswerCallById`/`HangupCallById` and threaded them through
  radiod (`cm_dial_with_id`/`cm_answer`/`cm_hangup`), the oFono facade (atomic
  Dial with real call id, no GetCalls heuristic), the radio bridge, the
  per-user radio client, the GTK4 dialer (per-leg answer/hangup incl. a
  separate waiting-offer id) and the restricted lockscreen controls (refuse
  stale ids, never fall back to another leg).
- **Incoming-call lifecycle.** The production watcher reconciles the complete
  Radio1 call set on every state change, rings only a genuine unanswered offer
  that does not already own the audio plane, names owner loss on the bus, and
  withdraws the freedesktop notification and ring worker on terminal states so
  no ring, worker or notification survives hangup/answer/CANCEL/BYE.
- **Wonky ringtone ships as the default incoming-call cue.** The exact owner
  `assets/nuxel-wonky-ringtone.wav` (44.1 kHz stereo 24-bit PCM, 4.48 s,
  sha256 `ce0822…f631`) is played via `pw-play` with the 425 Hz cadence only as
  a missing-asset fallback. POW volume/power cues are unchanged.
- **Native build and host test provenance.** radiod, oFono bridge, radio bridge
  and the GTK4 dialer all compile cleanly on-device (aarch64, `-Werror`); the
  full S5000AP host suite is green including all 11 VoLTE call scenarios,
  full-duplex, RTP/RTCP, RFC 4733 DTMF, and jitter-buffer endurance.
- **Release-asset lockstep repaired.** The Home service-worker cache token now
  matches `manifest.json` (`mobile-endgame-offline-2`), and the Wonky WAV is
  verified by the release gate as a tracked, non-empty RIFF WAVE.

## 2026-12-09 — v0.9.48-beta: PERF18W final polish — application-scoped orientation

- **Application-scoped orientation.** Forcing an app's orientation (Stremio
  landscape) is no longer a global mode write.  `nuxel-orientationd` captures
  the previous owner policy (mode, effective pose, lock and automatic-rotation
  behaviour) on the first app claim and restores it **exactly** — never a
  hard-coded portrait — on close, crash, stale ownership, app switch, Home and
  session/daemon restart.  New pure model `nuxel_orientation/scopes.py`
  (unit-tested) plus `app-scope {set,release,cleanup,reconcile,status}`.
  `com.stremio.Stremio` is forced landscape as a scope in
  `configs/nuxel/orientation/app-defaults.json`.
- **Measured on the S10+** (physical compositor, real toplevels): portrait,
  landscape, reverse-portrait and auto previous policies all restore exactly;
  25/25 clean Stremio open/close cycles and 5/5 SIGKILL crash cycles restored
  the previous pose (300–900 ms, no stale override).
- **Orientation owner no longer churns the presenter.** The 2 s tick rewrote
  `status.json` with identical content and nudged the presenter/input sidecars
  on an unchanged surface; a steady-state publish is now a no-op unless
  something observably changed.
- **Foreign-toplevel helper repaired.** The deployed
  `/usr/lib/nuxel/nuxel-foreign-toplevel` was a shell-interpreted C source; it
  is now a real ELF built on-device from the vendored
  `wlr-foreign-toplevel-management` protocol, and the protocol XML is tracked.
- **Preserved:** GNOME Platform 50 pinned WebKitGTK 2.54.1, kbase/panfrost
  Mesa, DMA-BUF and native DECON, Stremio launch policy, Flatpak sandboxing.
- **Known limitations:** software-decoded 4K is slightly choppy (native Samsung
  MFC hardware decode is PERF19); startup/menu flicker attribution is still
  under investigation (see `docs/perf18w/`).

## 2026-12-09 — v0.9.47-beta: Operation Silent Penguin (qualified implementation, performance gate FAILED)

- **Removed** the pre-lockscreen cinema controller, its dedicated clip, the
  startup cue (3 byte-identical copies), `nuxel-boot-sound.{service,path}` and
  its drop-ins, the session cinema launch/overlay claim, the Launcher preload
  poster + polling + cover, the Settings "Boot-up" action and the sound-cue
  `boot` verb. Native status bar and foreign-toplevel lose their cinema
  exception. The initramfs animation and framebuffer handoff are untouched.
- **Upgrade migration** in `scripts/nuxel-live-install.py`: idempotent,
  exact-path, hash/owner/symlink-inventoried, backed up for rollback, no unit
  masking. First run removed 39 retired paths; second run 0.
- **Deployer**: real `scp` with framed fallback, scoped `--only-source`,
  on-device native build (`scripts/nuxel-phone-build.py`), payload `VERSION`
  install + stale-version refusal.
- **Measured on the handset** (kernel boot → visible locked launcher):
  BASELINE-00 10.877 s (cinema active). Three release-candidate reboots:
  17.43 s, 19.12 s, 17.93 s. **Every optimized reboot is slower than the
  mandatory unchanged baseline; the performance gate failed and PR #114 is not
  merged.** Evidence and analysis:
  `docs/performance/20-silent-penguin/README.md`.
- Regression baseline: 0 failed units, secure lockscreen/touch/GPU/DECON/
  networking/audio route/telephony services intact on the final image.

## 2026-12-08 — v0.9.46-beta candidate (unreleased): Operation Penguin Phone Home — independent dialers and crystal-clear speakerphone VoLTE

Live-device reconciliation and corrections for the mobile Stage 06/07
speakerphone telephony mission:

- **Microphone uplink capture lifecycle.** Initialise `cap_rate`/`play_rate`
  to 48 kHz before any capture thread runs, so `pull_mic()`'s downmix ratio
  never collapses to 1 during the async media-open window (the chipmunk/robotic
  glitch that preceded starved-read silence). Fix media-open idempotence to key
  off the direct-ALSA capture handle (`a->cap`) instead of the removed Pulse
  `pcap`, and drop/close the ALSA capture handle at teardown so a prior XRUN
  cannot persist into the next call as permanent `-EPIPE`/`-EAGAIN`.
- **GNOME Calls outbound call binding.** After `Dial`, poll Radio1 `GetCalls`
  for the real outbound call id and return its `/nuxel0/voicecallNN` path rather
  than the phantom `/nuxel0/voicecall00`, so GNOME Calls binds its dial to the
  actual call and gains in-call controls/state independently of Nuxel Phone.
- **GNOME Calls Speaker/Mute relay.** Add `services/nuxel-callaudio-bridge`,
  the session-bus relay that exposes `org.mobian_project.CallAudio` and
  translates `SelectMode`/`EnableSpeaker`/`MuteMic` into
  `Radio1Control.SetAudioRoute`/`SetMute`. Previously device-only.
- **Speakerphone default.** Set `NUXEL_CALL_DEFAULT_ROUTE=speaker` in
  `nuxel-radiod.service` so every call defaults to the built-in loudspeaker
  (earpiece receiver remains deferred).
- **CI.** Derive the nuxel-book-player Debian package version from the source
  tarball instead of hardcoding a stale `1.0.1`, and sync the `bookplayer.yml`
  dpkg/SBOM/artifact references, unblocking `test-and-package`.
- **Repository hygiene.** Ignore private telephony forensic evidence (EFS/NV
  snapshots, call recordings) and mission working documents.

Physical acceptance (four carrier voicemail calls, reboot persistence, owner
audio confirmation) is owner-supervised and reported in the Stage 06/07
acceptance scoreboard.

## 2026-12-08 — v0.9.45-beta: Operation Penguin Post — instant native SMS, compose, contacts and sync

- **Restored New Message / compose / contact picker / manual number entry.** The
  Messages conversation-list action row (`New` / `Sync Messages` / `Import SIM`)
  was hidden by `gtk_widget_set_visible(head, FALSE)` in `build_list_page()`.
  That one line removed the only entry point to compose, recipient selection
  from Contacts, and manual telephone-number entry — making the whole feature
  appear missing even though the code was present. The row is now visible.
- **Native Sync Messages.** A single reconciliation entry point
  (`sync_messages_native`) re-reads the authoritative Radio1 SMS store
  (`GetSmsStatus` → `ListSms` → `GetSms`) and performs the additive SIM-mirror
  merge. It is the same pipeline behind the Sync Messages button, the new
  pull-to-refresh gesture, and launch/resume auto-sync, with overlap coalesced
  by a `syncing` guard and a truthful last-sync timestamp (`sync_detail`).
- **Native pull-to-refresh.** A GTK4 drag gesture on the conversation list
  triggers the shared reconciliation only when a downward pull *begins while
  already at the top* and exceeds 96 px, so ordinary scrolling never fires it
  and the scroll position never jumps.
- **Backend unchanged and already qualified.** `nuxel-radiod` still owns the
  Shannon S5000AP modem, receives/decodes/deduplicates/persists incoming SMS
  over the IMS transport (including alphanumeric senders and shortcodes), emits
  the `SmsReceived` event and owns the background desktop notification. 39
  messages (including DigiD 2FA and shortcode `1233`) remained intact through
  this release's deployment.
- Docs: `docs/sms/sms-penguin-post.md`.

## 2026-12-07 — ROCK-SOLID connectivity: hotspot no longer resets the radio

- **Root cause (live):** the hotspot helper's health probe queried hostapd's
  control socket (`STATUS`) on the *static* AP vif `wlan1`. On the vendor
  `dhd` driver that wedges the nl80211 beacon path and hostapd drops the AP to
  managed a few seconds later; because `status()` called it, every watchdog
  tick and every no-op `start()` check was killing the AP — the "random
  disconnects". `_count_stations()` is now purely kernel-derived
  (`iw station dump` + ARP).
- **Destructive teardown removed:** `stop()` no longer runs `iw dev wlan1 del`
  while a station is operational (that returned `-527` and triggered a full
  dongle reset). `_release_ap_vif()` only deletes a down, non-shared vif.
- **Honest status:** `status()`/`probe()` require `iw dev <if> info` → `type AP`,
  so a managed vif left by a crashed hostapd no longer reads as "on".
- **No rebuild churn:** `start()` is a no-op for an already-healthy AP on both
  owner and watchdog paths; verified 20/20 hotspot toggles on-device with zero
  firmware resets and a connected external client.
- **Single ownership shipped:** `configs/networkmanager/99-nuxel-p2p-unmanaged.conf`
  (enforced `keyfile.unmanaged-devices`) is now tracked, packaged and deployed.
- Docs: `docs/connectivity-stability/FINAL_REPORT.md`.

## 2026-12-07 — v0.9.42-beta: PERF18V fully-accelerated native DMA-BUF

- **Six-patch Phoc evidence**: rebuilt Phoc with the final `nuxel-surface-evidence.h`
  (distinguishes DMA-BUF draws/completions from generic ones). Live evidence on the
  production Home surface: 300+ DMA-BUF commits, zero SHM/unknown commits, zero
  import failures, correlated imported DMA-BUF -> draw -> output presentation.
- **Permanent early-GL painting**: `nuxel-pwa-host` rebuilt natively; qualified
  DMA-BUF/fully-accelerated profiles auto-select GL painting before the first frame
  (no temporary `NUXEL_GTK3_GL_PAINT=1` session edit). Software-safe recovery and the
  explicit `NUXEL_GTK3_GL_PAINT=0` opt-out remain intact.
- **Fully-accelerated profile promoted**: `gpu-rendered-dmabuf-presented` and
  `fully-accelerated` are now measured+available; `nuxel-gpu-status` raises to
  runtime graphics Level 4 only on generation-bound surface evidence. The
  release-image verifier's historical SHM-only rules are replaced by a fail-closed,
  measured+available qualification contract.
- **Fixed stale diagnostic**: `nuxel-gpu-status` now reports `linux-dmabuf` protocol 3
  with 69 LINEAR formats (was reporting a false `None` due to a stale deployed binary).
- **WebKit/JSC release packaging**: the fresh rootfs image explicitly stages the six
  manifest-pinned WebKit/JSC files and four SONAME links with hash/ELF-identity
  validation (`install-webkit-release.py`).

## 2026-12-07 — v0.9.41-beta: PERF18V native DMA-BUF, persistent ButterSmooth
## 2026-12-07 — v0.9.41-beta: PERF18V native DMA-BUF, persistent ButterSmooth

- **Complete native WebKitGTK/JSC generation**: WebKitGTK 2.54.1 built
  natively on-device (AArch64, clang, -O3) with the kbase-dmabuf patch
  (`AcceleratedBackingStore` surfaceless DMA-BUF import + `glFinish`
  producer synchronization). JavaScriptCore, WebKitWebProcess/NetworkProcess/
  GPUProcess, injected bundle and MiniBrowser staged and deployed.
- **Linux DMA-BUF protocol active**: rebuilt wlroots 0.19.3 with the full
  5-patch stack (surfaceless + LINEAR + fd-hoist + EGL fd-hoist + native
  producer + native DECON). Rebuilt Phoc 0.54.0 with the new
  `phoc-server.c-kbase-dmabuf.diff`, which advertises `zwp_linux_dmabuf_v1`
  v3 with 69 LINEAR-only DRM formats and renderer-backed import validation.
- **Zero-copy coherence verified**: 3000-cycle two-process EGL DMA-BUF
  export/import pixel qualification passes (LINEAR modifier; 750 alloc +
  2250 reuse, exact ABGR pixels, no SMMU faults/leaks).
- **Deployed transactionally**: phoc/wlroots/WebKit/JSC installed via the
  canonical live installer with rollback manifest and /proc/PID/maps proof.
- **Truthful diagnostics**: fixed `nuxel-gpu-status` wayland-info regex so
  it reports protocol=3, linear-only, 69 formats instead of a false `None`.

## 2026-12-06 — v0.9.40-beta: PERF18O zero-copy ultrasmooth, persistent


- **Persistent accelerated desktop**: the `native-decon` wlroots backend now
  owns /dev/fb0 (lifetime flock, sole writer) and presents a zero-copy
  compositor-to-panel swapchain. Telemetry: 0 failed commits, 0 fence timeouts,
  frames completed without a CPU bridge.
- **Boot-time downgrades eliminated**: `apply-pwnage36000.sh` is now
  restore-only; stale staged assets with newer mtimes can no longer overwrite a
  qualified live graphics generation. Updates flow only through explicit
  deployment/install transactions.
- **EGL guardian fail-closed on provenance**: a missing or invalid pinned EGL
  hash in the runtime manifest now fails closed instead of silently accepting an
  unverified library.
- **Truthful GPU status**: `nuxel-gpu-status` fixed a backend-name mismatch
  (`native-decon` vs `decon-native`) that left the verified zero-copy path
  reported as unknown/INACTIVE. `frames_ok` now derives from live telemetry.
- **Production profile promoted**: presentation block now reflects
  `native-decon` zero-copy scanout (target_fps 60, allow_dma_path/zero_copy
  enabled) with GPU DMA-BUF profiles gated on `measured==true`.
- **Stremio hardware acceleration (D3)**: Stremio Flatpak promoted off llvmpipe
  to the host kbase panfrost build through a staged GPU EGL set
  (`/var/lib/nuxel/gpu-egl`), verified live (Mali-G76 MC12, 3x /dev/mali0 +
  2x /dev/udmabuf, 0 llvmpipe threads).
- **Version lockstep** to v0.9.41-beta; Nuxel Amp remains independently
  versioned.

## 2026-12-04 — v0.9.38-beta: PERF18 graphics presentation optimization

- **Repaired glvnd symlink drift** (PERF17 finding): `libEGL_mesa.so.0` was
  silently re-pointed at the stock llvmpipe `.nuxel-bak` by a mesa-libEGL
  reinstall; restored to the pinned kbase build with a fail-closed runtime
  guardian (`nuxel-egl-guard`) that repairs recurrence and never fakes a GPU path.
- **Reconciled `target_fps` source-of-truth**: installed `graphics-profile.json`
  `target_fps` back to `20` (the measured-safe PWNAGE-96000 target) to match runtime
  `NUXEL_TARGET_FPS=20`.
- Added off-device guardian regression tests (repair / no-op / fail-closed /
  backup-preservation / fps-drift).
- Hardware zero-copy DMA-BUF scanout remains **BLOCKED** on kernel 4.14.253 (no
  `/dev/dri`); documented in the PERF18 report with the precise next experiment.
- Version lockstep to v0.9.38-beta; Nuxel Amp remains independently versioned.

## 2026-12-04 — v0.9.37-beta: PERF17 graphics acceleration re-audit

- **Read-only graphics audit** (no renderer/kernel/profile mutation) with live evidence.
- Confirmed final scanout is CPU-only into `/dev/fb0` (no `/dev/dri` DRM/KMS node).
- Confirmed Phoc + WebKit render on Mali (`libgallium_dri.so` + `libEGL_mesa.so.0.0.0`,
  3× `/dev/mali0`, 0 llvmpipe threads) but present via SHM + CPU copy/scale.
- Recorded (not repaired) two drifts: glvnd symlink pointing at the stock llvmpipe
  `.nuxel-bak`, and installed `graphics-profile.json` `target_fps:30` vs runtime
  `NUXEL_TARGET_FPS=20`.
- Added `docs/performance/17-graphics-acceleration-audit/FINAL_REPORT.md` with a ranked PERF18 plan.
- Version lockstep to v0.9.37-beta; Nuxel Amp remains independently versioned.

## 2026-12-04 — v0.9.28-beta: power menu, volume cue, Amp launch icon

- **Power menu:** restore the primary reboot entry label as **Reboot** (was
  "Restart") across the FSM header, `button-fsm.json`, `power-menu.json` and
  the Settings power surface, and render **"Reboot accepted"** on the native OSD.
- **Power off:** the native OSD no longer leaves an empty `power-menu` record on
  the glass after Cancel/Lock/Power off (the "empty blue rectangle"); the OSD
  document is removed on menu close.
- **Volume cue:** `nuxel-pow.mp3` plays at the current PipeWire sink level
  (0–250 % media band) via the pre-warmed soundd stream.
- **Amp icon:** point the launcher `org.nuxel.Amp` entry at the owner
  `assets/app-icons/nuxel-amp-applogo.png` master instead of the GTK placeholder.
- Version lockstep to v0.9.28-beta; Nuxel Amp remains independently versioned.

## 2026-12-04 — v0.9.27-beta candidate: PERF-16 ABOX firmware readiness

- Complete pending pre-rootfs Calliope firmware requests before synchronous
  ABOX parent resume; retain RDMA/effect pins and existing MUB0 checks.
  Measured warm-reboot boot improves from ~74.2 s to ~27.7–29.2 s (keepawake
  53.611 s -> ~0 s) across two independent boots; CP/LTE/audio preserved.
- Remove redundant core pins. Instrumented hardware tests identified the
  first RDMA write, rather than core pinning, as the 53.85-second wait.
- Preserve the handset's known-good reload recovery policy in canonical source.
- Add scoped live deployment, protected backups, VERSION installation, and
  release inventory/version/runtime-payload verification.
- Restore GTK4/libadwaita API compatibility in the native Settings build.
- Version lockstep to v0.9.27-beta; Nuxel Amp remains independently versioned.
- Deployed and confirmed across two boots; physical two-way speech remains
  owner-gated (NOT_TESTED) and captured image parity is still being finalized.

## 2026-12-04 — v0.9.26-beta: GPU release asset checksum reconcile

- **Release asset integrity:** regenerate `release/s10plus/gpu/SHA256SUMS` and
  `release/s10plus/gpu/gpu-manifest.json` so the two session scripts
  (`nuxel-wayland-gpu-wrapper.sh`, `nuxel-session.sh`) pin their current bytes
  instead of the stale v0.7.6 hashes. This clears the SHA-256 verification
  failure in the rootfs build (`ERROR: release GPU assets failed SHA-256
  verification in /nuxel/release/s10plus/gpu`) that blocked the release.
- **Launcher artwork:** confirm the PenGuru Squad (`nuxel-pengurusquad-applogo.png`),
  PenguInterface (`nuxel-penguinterface-applogo.png`) and Nuxel Amp
  (`nuxel-amp-applogo.png`) app-drawer icons resolve from their owner masters,
  and that Nuxel Amp v0.3.0 remains installed and visible in the app drawer.
- **Release:** whole-repo version lockstep `0.9.25-beta -> 0.9.26-beta`.

## 2026-12-04 — v0.9.25-beta: PERF-15 read-only Nuxel Performance Center

- **PERF-15:** add the native GTK4 `Nuxel Performance Center`
  (`/usr/bin/nuxel-performance-center`) — an on-demand, read-only sampler of
  aggregate CPU (guest ticks not double-counted), memory (MemAvailable), per-
  interface network counter deltas, GPU, thermal and storage snapshots. No
  periodic polling, daemon, boot dependency, network requests, privileged
  actions, settings writes or process control; inactive/unmapped windows cancel
  pending timers. Installed via the launcher registry (`org.nuxel.PerformanceCenter`),
  desktop entry and bridge session-user allowlist.
- **Icons:** refresh app artwork so the PenGuru Squad, PenguInterface and
  Nuxel Amp launchers use the owner-provided `nuxel-{pengurusquad,penguinterface,
  amp}-applogo.png` icons; fix the Amp RPM build to source `nuxel-amp-applogo.png`
  for `org.nuxel.Amp.png` (previously fell back to the mascot when the appicon
  name was absent).
- **Release:** whole-repo version lockstep `0.9.24-beta -> 0.9.25-beta`.

## 2026-12-04 — v0.9.24-beta: PERF-14 documentation & regression acceptance

- **PERF-14:** add `tests/perf14/run.py` (explicitly selected 21-job offline
  fixture gate) and `tests/perf14/test_runner.py` (5 harness contract tests),
  plus `docs/performance/14-docs-regression-tests/` (README, physical
  DEVICE-ACCEPTANCE worksheet, FINAL_REPORT). Documentation and host-only test
  infrastructure only — no runtime code, service, daemon, timer, boot dependency,
  firmware, kernel, radio or lock-policy change, and zero runtime overhead.
- **Fixtures:** modernize two stale host test fixtures so their assertions match
  the current (already merged) product contract without weakening the invariant:
  `pwa/nuxel-home/tests/test-qs-wifi-state.js` (QuickSettings `document.querySelector`/
  `nuxelPerfDiag` sandbox, static Wi-Fi label, class-based StatusBar mock) and
  `tests/pwnage110002/test_hotspot_dhcp_and_boot.py` (hotspot tri-state via
  `dataset.hotspot` + generic `data-enabled` QS color + top status-bar `data-sharing`
  glyph). Both failed identically on the baseline, confirming pre-existing stale
  expectations rather than regressions.
- **Release:** whole-repo version lockstep `0.9.23-beta -> 0.9.24-beta`.

## 2026-12-04 — v0.9.23-beta: PERF-13 on-demand performance diagnostics

- **PERF-13:** add opt-in `tools/diagnostics/nuxel-perf-sample.py` (installed as
  `/usr/local/bin/nuxel-perf-sample`) — a bounded, JSON-only sampler of aggregate
  CPU, per-process CPU (one-core normalized, PID+start-ticks identity), memory,
  per-interface network byte/packet/error/drop deltas, per-device disk counters,
  and optional `--systemd`/`--thermal` probes. Standard-library-only Python 3,
  no daemon/timer/service/socket/listener/tracing/root requirement or persistent
  state; sleep budget capped at 300 s; missing/counter-reset values reported
  `null`, never fabricated zeros. No kernel/boot/modem/governor/FPS/power-policy/
  lockscreen/audio/network/systemd production path changed.
- **Regression:** add `tests/perf13/test_perf_sample.py` (9 cases) covering CPU
  guest-tick exclusion, missing-vs-zero memory, process-name parsing, PID reuse/
  counter-reset, network/disk mapping, fixture snapshot and CLI bound rejection.
  PERF02/03/04/06/07/08 suites all remain green; service-graph verifier failures
  are the unchanged pre-existing baseline (live-console single-owner guards and
  VM-only dev paths).
- **Live validation:** deployed script SHA-256
  `617b45794fa897d46e74179118c93b3e7f5afa608d9ec2ea1653d3e21eb17fda` (byte-
  identical), `-rwxr-xr-x root root`; both prescribed smoke invocations exit 0
  with valid JSON; collector max RSS ≈1.6 MiB, no residual process; systemd
  `running` with empty `--failed` before/after; internet HTTP 200 (Wi-Fi +
  mobile data); phoc/WebKit/PWA host healthy. 80 s memory watch shows no leak.
  Documented (not fixed) boot critical-path bottleneck: `nuxel-abox-keepawake.
  service` ≈54 s. See `docs/releases/v0.9.23-beta.md` and
  `docs/performance/13-performance-diagnostic-tooling/FINAL_REPORT.md`.
- Whole-repo version lockstep `0.9.22-beta -> 0.9.23-beta`.

## 2026-12-04 — v0.9.22-beta: PERF-12 Clock presentation polling

- **PERF-12:** the Clock PWA no longer renders the face/world clocks twice per
  second (duplicate same-second renders, including city-list rebuild, are
  skipped while the 500 ms check is retained). The timer UI's duplicate periodic
  paint path is removed (single 250 ms paint while running, immediate paint on
  state application, idle stopwatch/timer periodic paints skipped). Both
  presentation intervals pause on document hide and are recreated exactly once
  on visibility restore; the one-second scheduler status poll is deliberately
  unchanged (alarms/timers/snooze/audio/RTC remain `nuxel-clockd`-owned). Clock
  script URL and cache advance to `p84000-perf12` /
  `nuxel-clock-v2-p84000-perf12`, and worker activation removes only obsolete
  `nuxel-clock-*` caches. No kernel/boot/modem/governor/FPS/power-policy/systemd
  change.
- **Live-deploy gap:** `pwa/nuxel-apps/clock/` was only installed by the full
  rootfs image and was absent from the live-deploy payload; it is now part of
  `package-live.py`, so Clock PWA fixes ship over the live path.
- Verified: `tests/perf12/test_clock_presentation.js` (14 assertions) and
  `tests/pwnage84000/test_clock_scheduler.py` (10) pass; live S10+ deploy to
  `0.9.22-beta` with byte-identical Clock files, all core services active,
  empty `--failed`, HTTP 200, and a clean controlled reboot. See
  `docs/releases/v0.9.22-beta.md`.
- Whole-repo version lockstep `0.9.21-beta -> 0.9.22-beta`.

## 2026-12-04 — v0.9.21-beta: PERF-11 Recorder memory-leak fixes + sampler + Amp icon

- **PERF-11:** Recorder playback resources are released deterministically per
  playback. Session fallback and late-recovery Blob URLs have single ownership
  and teardown; waveform click and audio event listeners are detached; the
  session is invalidated before unload; animation callbacks are cancelled; late
  recovery is aborted with `AbortController`; `pagehide` stops playback. The
  service-worker cache advances to `nuxel-recorder-v4-perf11` and its `activate`
  deletes only `nuxel-recorder-*` caches (previously every origin cache). A new
  `test-playback-lifetime.js` runs a 100-cycle play/stop/recovery/pagehide
  regression. No RadioD/modem/Wi-Fi/telephony/lock/kernel change.
- **Diagnostics:** add opt-in read-only `scripts/nuxel-memory-sample.py`
  (RSS/Anon/File/Swap + PSS + FD + threads + meminfo/slab to JSON-lines; no
  daemon, no timer/unit).
- **Nuxel Amp v0.3.0 icon:** the launcher app-drawer icon for `org.nuxel.Amp` now
  uses the owner `assets/app-icons/nuxel-amp-applogo.png` artwork at hicolor
  sizes (application code unchanged).
- Whole-repo version lockstep `0.9.20-beta -> 0.9.21-beta`.


## 2026-12-04 — v0.9.20-beta: PERF-10 redundant polling

- **PERF-10:** eliminates redundant Home metrics and PenGuru model-download
  polling without behavior change. Home lifecycle notifications no longer
  restart the metrics loop, hide/disable cancels scheduled work and aborts the
  active fetch (serial fencing still rejects late completions), and graphics
  status is single-flight with a 60 s freshness window. PenGuru model downloads
  start status polling only when a job is accepted, keep the 1.5 s cadence after
  each status pass, and stop on terminal jobs or a disabled library. The actual
  downloader/service is unchanged. Launcher service-worker and manifest cache
  epochs advance together to `v0919-perf10-poll01` (`pwa_version` ->
  `0.9.20-beta`). No kernel, boot, modem, systemd, lock/auth, radio, Wi-Fi,
  telephony, audio, hotspot or bridge-provider change. Deployed and
  regression-validated on the S10+ — see
  `docs/performance/10-jredundant-polling/FINAL_REPORT.md`. Physical
  credential/SMS/voice owner gates remain NOT_TESTED.
- **Nuxel Amp:** registered `org.nuxel.Amp` in the launcher app registry so the
  native GTK music player (v0.3.0) is visible in the app drawer.
- Whole-repo version lockstep `0.9.19-beta -> 0.9.20-beta`.

## 2026-12-04 — v0.9.19-beta: PERF-09 JavaScript / GTK rendering efficiency

- **PERF-09:** removes genuinely redundant rendering work without behavior
  change. Home no longer double-renders widgets on the normal grid path (reset,
  full refresh, drag-edge transition) while retaining the missing-grid/open-drawer
  fallback; grid placement compares coordinates before writing; app search scans
  the registry/user maps once in insertion order, sorts matches once, and reuses
  a single escaped global highlight regex. Native GTK Messages blocks only its
  own recipient-picker changed callback during a programmatic clear and refreshes
  exactly once; recipient validation and SMS transport are byte-identical.
  Launcher service-worker and manifest cache epochs advance together to
  `v0918-perf09-jsgtk01` (`pwa_version` -> `0.9.19-beta`). No kernel, boot, modem,
  governor, FPS or power-policy change. Deployed and regression-validated on the
  S10+ (GUI, lock, LTE + Wi-Fi, controlled normal reboot) — see
  `docs/performance/09-js-gtk-optimize/FINAL_REPORT.md`. Physical credential/SMS/voice
  owner gates remain NOT_TESTED.
- **Phone icon:** dialer artwork re-exported to the canonical master
  `assets/app-icons/nuxel-phone-appicon.png` (owner RGB export).
- Whole-repo version lockstep `0.9.18-beta -> 0.9.19-beta`.

## 2026-12-03 — v0.9.18-beta: PERF-08 remove redundant touch/scroll/drag layout work

- **PERF-08:** the Home launcher's hot path is made cheaper without changing
  behavior. The identical document-and-grid scroll guard is collapsed to the
  document capture listener (a native grid scroll no longer fires the same handler
  twice), and the drag reorder reuses the live tile bounds it has already read
  instead of re-reading them. Scroll indicators coalesce one animation frame of
  geometry reads and skip unchanged style/visibility mutations, and an expired
  indicator cannot be resurrected by a delayed frame or resize without a new
  scroll. Existing thresholds, 650 ms click suppression, 1400 ms hide, drag
  rejection, app launch, swipe and lock decisions are unchanged; the dual
  pointer/touch fallback is retained. Launcher service-worker cache epoch advances
  to `v0917-perf08-touch01`. No kernel, boot, modem, governor, FPS or power-policy
  change. Deployed and regression-validated on the S10+ (GUI, lock, LTE, Wi-Fi,
  reboot) — see `docs/performance/08-touch-cpu-spike/FINAL_REPORT.md`. Physical
  touch-scroll CPU A/B and credential/SMS/voice owner gates remain NOT_TESTED.
- **Phone icon:** dialer artwork now uses the canonical master
  `assets/app-icons/nuxel-phone-appicon.png` (merged via PR #82).
- **Screen-lock delay:** configurable lock-after-screen-off with a 5 s secure
  default (PR #79), verified present on the deployed device.
- Whole-repo version lockstep `0.9.17-beta -> 0.9.18-beta`.

## 2026-12-03 — v0.9.17-beta: PERF-06 radio/ABOX parallel boot + PERF-07 redundant boot-service retirement

- **PERF-07:** two redundant framebuffer boot-activation paths are retired at the
  source and reconciled live. The rootfs builder no longer creates the
  `multi-user.target.wants/nuxel-firstlight.service` link and only enables the
  legacy animation link when `NUXEL_ENABLE_LAUNCHER != 1`; the firstlight unit
  drops `[Install] WantedBy=multi-user.target` and becomes static/manual. On the
  handset the firstlight/animation boot links were already absent (ALREADY_CORRECT)
  and the firstlight unit was reconciled from the known base to the candidate
  (SHA `8b43fbeb…` → `212c3d59…`, metadata/SELinux preserved). Zero additional
  services qualified for removal. Three guarded candidate boots show no regression
  and no measurable boot-speed change (the retired paths were already inert), which
  is reported exactly as such. Full redacted report in
  `docs/performance/07-identify-redundant-services/FINAL_REPORT.md`.
- **PERF-06:** one redundant ordering edge (`nuxel-abox-keepawake.service →
  nuxel-radiod.service`) removed so radio/telephony readiness proceeds in parallel
  with the audio-DSP pin; CP ONLINE/LTE/IMS now reachable ~51 s earlier. Audio
  barrier and ABOX pin policy preserved verbatim. Full report in
  `docs/performance/06-parallel-boot/FINAL_REPORT.md`.
- **Lockscreen:** configurable lock-after-screen-off delay (5 s default). Audio/amp
  volume, jack pause/resume, phone app icon, and hotspot lock fixes from follow-up
  PRs are included in this release.
- Whole-repo version lockstep `0.9.15-beta -> 0.9.17-beta`.


## 2026-12-03 — v0.9.15-beta: PERF-05 bound initial SIM-readiness status-sweep delay

- **One scoped userspace change in the native radio daemon.** The serialized read-only status sweep previously waited 60 s between successful sweeps, so a late SIM could defer the next SIM status query until ~70 s. PERF-05 shortens at most three completed sweep-wrap delays from 60 s to 5 s during the first 60 s of a fresh daemon started with write permission and an authorized armed mobile-data session, only while the SIM is not yet genuinely ready.
- **Everything else is preserved.** Query order, successful-write requirement, 1 s intra-sweep spacing, 5 s failed-write retry, and the outer TX/CP/FMT/idle-or-unready/mobile-stop gates are unchanged. The fast budget permanently disarms on genuine SIM readiness, mobile-data disable, expiry or exhaustion and never re-arms on CP flap or user action. The `startup_sim_recheck_scheduled` event is a timing marker only.
- **No measured boot-speed change.** On the handset the SIM became readable within ~1.7 s of the startup marker, so the fast path never fired (zero fast markers) and the ABOX keepawake (~53.8 s) remains the dominant critical path. Verified natively: two clean candidate boots, 0 failed units, `NRestarts=0`, functional LTE/IMS/Wi-Fi/SMS store. Full redacted report in `docs/performance/05-earlier-mobile-networking/FINAL_REPORT.md`.
- Whole-repo version lockstep `0.9.14-beta -> 0.9.15-beta`.

## 2026-12-03 — v0.9.14-beta: PERF-04 remove permission-daemon reverse ordering cycle

- **Remove only `nuxel-bridge.service` from `nuxel-permd.service`'s `After=`.** The portal → bridge → permd → portal ordering cycle made systemd delete `nuxel-portal.service/start` on every boot, leaving the portal `inactive (dead)`. permd's local grant-store listener needs no bridge dependency; `After=dbus.service`, `Before=nuxel-portal.service` and `Wants=nuxel-bridge.service` are preserved. Verified natively on the handset (systemd 258.11/Fedora 43): baseline verify rc=1 unfixable cycle, candidate rc=0 cycle-free, and the portal now reaches `active (running)` from its boot transaction.
- **No measured boot-speed change.** The cycle was already broken at runtime by systemd; the critical chain remains dominated by `nuxel-abox-keepawake.service`. The benefit is purely functional (portal no longer dropped), documented in `docs/performance/04-systemd-dep-graph/FINAL_REPORT.md`.
- **Fix the release CI build.** Added `glib2-devel` and `pulseaudio-libs-devel` to the Fedora host `dnf install` so `nuxel-incoming-call-watch.c` finds `gio/gio.h` and `libpulse-simple.pc`.
- Whole-repo version lockstep `0.9.13-beta -> 0.9.14-beta`.


## 2026-12-03 — v0.9.13-beta: PERF-03 eliminate guessed PIN-to-pattern boot transition

- **No transient PIN keypad before the provider confirms the mode.** Unknown mode is now a neutral existing lockhead (no credential panel, no direct-swipe). Only an explicit successful security status with a real mode and boolean lock flag paints a surface; an early tap/swipe queues a panel open and the confirmed pattern opens on its own once the provider answers. Late replies from older lockscreen lifecycles are ignored, same-mode refresh preserves input, an explicit PIN fallback persists, and hide cancels the read-only observation.
- **Cancellation is scoped to the read-only `security/status` call** (12-second deadline, abort on hide). Credential submission, lock, unlock, enrollment and policy writes are untouched. Polling is skipped with display off once the mode is known.
- **Configured pattern + PIN fallback remain the active method**; PIN-only, swipe and fingerprint (where supported) routes stay functional. No credential provider, hash, salt, store, lock policy, biometric enrollment, keyring or chrome change.
- Whole-repo version lockstep `0.9.12-beta -> 0.9.13-beta`. PERF-03 runtime cache marker stays `v0912-perf03` (script suffix `perf03-mode`), independent of this release metadata bump.

## 2026-12-03 — v0.9.12-beta: PERF-02 authoritative lock-state propagation

- **A warm reload never re-locks an authenticated session.** `security_provider.ensure_state()` is now idempotent: it validates and retains the provider-owned schema-1 lock state (`/run/nuxel/security/lock-state.json`) instead of unconditionally rewriting `locked: true`. Home startup requests `security/ensure-state` once and reconciles against the provider rather than issuing an explicit boot `security/lock`. The provider, native navdock/statusbar, the bridge launch gate and Home all read the same authority; none of them may release the lock from a stale or unknown answer.
- **Native lock helper authenticates at the G0 token boundary.** `nuxel-security-lock-rpc` (used by the native host when a GTK/Flatpak window covers Home) previously posted `security/lock` with no bearer token and was refused `401` on the production image, silently dropping the authoritative lock. It now mints a Home-scoped token via the device launcher secret (`POST /api/v1/auth/app-token`, `X-Nuxel-Launcher-Secret`) and sends `Authorization: Bearer`, the same authenticated path as `nuxel-security-state-rpc`. A loopback origin is never identity; a refused answer is reported, not invented.
- **Stale responses cannot cancel a newer lock or unlock.** Home tracks a local lock-state epoch and a pending-lock flag; a pre-unlock status reply is discarded, a confirmed `locked: true` settles a pending write, and an unlocked observation never cancels a requested local lock.
- Whole-repo version lockstep `0.9.10-beta -> 0.9.12-beta`; Home service-worker cache bump to `v0910-perf02` and `app.js?v=perf02-lockstate`.


## 2026-12-03 — v0.9.10-beta: PERF-01 shell chrome consolidation

- **One shell. One topbar. One navdock.** PERF-01 lands the handset navigation
  isolation begun on the branch: the native `nuxel-host` capability (installed
  before HTML parsing) is now the sole handset-nav owner; the browser system
  navigation template is only instantiated in desktop/VM mode. The legacy
  `_resolveNativeDock()` status-read readiness/visibility polling and the 10 s
  reconciliation timer are gone, and cached pre-PERF-01 HTML is defensively
  removed.
- **Atomic chrome ownership.** `nuxel-shell-chrome.sh` uses a lifetime-held
  `flock` (never a bare PID file) and worker shells close the lock descriptor
  (FD 9) before exec so a dead supervisor cannot leave the lock held by a
  renderer or sleep child. Native renderers take their own CLOEXEC locks before
  touching logs/FIFOs/Wayland, so concurrent or accidental duplicate starts can
  never map duplicate bars or docks.
- **Actual renderer diagnostics.** The supervisor now records each renderer's
  real child PID into per-renderer pidfiles (corroborated against `/proc` to
  reject stale/PID-reused values) and `nuxel-chrome-status` reports real
  supervisor/topbar/navdock/lock-watcher identity and instance counts, not the
  worker wrapper PIDs.
- **Native topbar icon parity.** `nuxel-statusbar` now renders the Bluetooth
  rune (green/amber/grey per state), the sound-mode glyph (normal/vibrate/silent
  with exact Home colours) and the wired USB glyph using the exact Home
  `status-bar.css` design tokens, joining the existing clock/battery/Wi-Fi/
  cellular/location/sharing glyphs.
- **Single session startup path.** Both session scripts removed their degraded
  direct-navdock fallback; a missing chrome supervisor now fails closed and is
  reported loudly for fix in packaging rather than starting an unsupervised
  renderer.
- **Mission deploy/rollback/verify tooling** under
  `tools/performance/01-shell-chrome/` (build-on-device, coherent rollback
  manifest, authoritative lifecycle stop, one restart, uniqueness + lock-state
  verification).
- Whole-repo version lockstep `0.9.8-beta -> 0.9.10-beta` (skipping the rolled
  back v0.9.9); Home service-worker cache bump to `v0910-perf01`.

## 2026-12-02 — v0.9.8-beta: known-good checkpoint (jack audio, hotspot, Amp 0.2.7, telephony reconcile)

- **Stable checkpoint restored to `main`.** `restore/known-good-20261202` (a
  three-way merge of the working 3.5 mm jack-audio base `63aede16` with the full
  PR #62 telephony/hotspot/icon history through `3aa3defc`) is now merged into
  `main`. The live S10+ handset runs this exact revision.
- **Jack audio preserved.** The CS47L93 `madera-extcon` analogue-headphone route
  (HPOUT2 on insert, speaker restore on remove) and the retained internal mic are
  carried from the jack-audio base with no USB-C experimentation.
- **Hotspot restored in full.** hostapd + dnsmasq on a second vif, DHCP/DNS/
  forward, reboot persistence, and the self-heal watchdog timer.
- **Telephony reconcile.** `radiod` is a strict superset of the live
  speaker-route-during-ringing improvement plus the media-pacer liveness
  watchdog; icons/UI/telephony recovered from PR #62.
- **Nuxel Amp v0.2.7.** Native GTK4/GStreamer player source (22 modules incl.
  Visualizer Studio, native media bridges, lock-screen visualizer) captured from
  the live device and committed under `apps/nuxel-amp/` so the release build is
  reproducible from the running handset.
- **Dock PenGuru Squad.** `org.nuxel.PenGuru` occupies the 4th launcher slot
  (replacing Terminal), matching the live device.
- Whole-repo version lockstep to `0.9.8-beta`; Home service-worker cache bumped.

## 2026-12-02 — v0.9.7-beta: unlock edge pulse + Quick Settings tether/hotspot colour parity

- **Unlock edge pulse plays again.** A legacy or missing `lifecycle` document
  no longer silently wipes the configured `unlock` (and `screen_on`) defaults
  to OFF. `normaliseSettings` now resolves absent lifecycle keys to the engine
  defaults before merging, and the Edge FX settings panel mirrors the same
  behaviour instead of painting a legacy document as all-OFF. The lifecycle
  event listeners are registered on `document` (where `nuxel:display-on`,
  `nuxel:screen-off` and the lockscreen events are actually dispatched) instead
  of `window`, so the wake/unlock pulses are never dropped.
- **BT tether / USB tether / Hotspot Quick Settings colour parity.** Removed the
  special blue/green/white treatment these three tiles carried; they now use the
  same generic `data-enabled` accent/muted colour contract as every other Quick
  Settings toggle. The blue/green/white glyph treatment remains only for the
  top status-bar icons.
- **Mobile data tile reflects the live LTE link** (radiod `GetDataSessionState`)
  rather than a stale persisted preference, and the tether/hotspot tiles keep
  their verified provider read-back. Home service-worker cache bumped.


## 2026-11-30 (fourth pass) — SMS/voice actually send, honest green signal icons, fast Quick Settings

- **SMS could not send (root cause):** the SMS4.5 safety hold file
  `/var/lib/nuxel/sms-submit.hold` was never removed, so every `SendSms` stayed
  `queued` forever. Removing it made the queued messages flush over
  SMS-over-IMS (TS 24.341): a real self-test to +31 6 48444066 went
  `sending → submitted` (SIP MESSAGE → SC) and the returned copy arrived as an
  inbound SMS. Nothing else was needed in the daemon.
- **Phone "D-Bus error" on dial (root cause):** `nuxel-radio-bridge` owned the
  `nl.nuxel.Radio1Control` name but only exported an object at
  `/nl/nuxel/Radio1`, so every `Dial`/`Hangup`/`Answer`/`SetMute`/
  `SetAudioRoute` from the session-user Dialer failed with *"Object does not
  exist"*. The bridge now registers the same vtable at
  `/nl/nuxel/Radio1Control`, and relays `CallStateChanged` with the correct
  `(u,s)` signature (it was declared `(s,s)`, so the app dropped call-state
  updates). Verified with the real Dialer dialing 1200 (SIP 100 → 200 → active).
- **Wi-Fi / mobile still white with a red cross:** the bridge never reported
  Wi-Fi strength, and the cellular block came from ModemManager (absent on this
  handset). `phone/status` now carries the real serving-AP `wifi_strength`
  (NM `AccessPoint.Strength`) and a `cellular` block from radiod
  (`GetSignalInfo`/`GetImsStatus`/`GetVoiceStatus`). The status bar draws 1–4
  green Wi-Fi arcs from real strength and 1–4 green cellular bars whenever CS
  **or IMS** is registered (LTE denies CS and carries voice/SMS over IMS), with
  the red cross only when truly unregistered. The native overlay top bar draws
  four Wi-Fi arcs keyed to the same level.
- **Hotspot icon colours:** blue while the AP is on, green while a client is
  actually associated (the `nuxel-hotspot` helper now reports a real
  `clients`/`client_connected` from hostapd's control socket), muted when off.
- **Quick Settings slow / mic-cam flashing:** `system.indicators` took ~540 ms
  because every read re-ran remote-desktop probes (`ss`/`systemctl`/`ps`/`adb`)
  through an uncached `privacy_summary()`; it is now TTL-cached (~25 ms). The
  HTTP bridge is a `ThreadingHTTPServer` so one slow provider can no longer
  stall the whole panel, opening the panel paints cached tiles on the same
  frame, and the 5 s privacy poll can no longer overwrite a Wi-Fi toggle's
  in-flight state (the mic/cam flash).
- **Triple buttons in Messages/Phone/Contacts:** the in-app bottom gesture strip
  only revealed the dock after an 18 px horizontal drag, which scrollable app
  lists consumed. A touch on the grabber now reveals the buttons immediately
  (the same touch selects if it stays put; an upward drag within 300 ms still
  scrolls the app).

## 2026-11-30 (third pass) — lock screen after reboot (pattern + PIN 3838) and the duplicate top bar

- **PIN 3838 not unlocking (root cause)**: the keypad submitted the digits with
  no `verify_as`, so on a `mode=pattern` device they were verified as a
  *pattern* (no match) and refused as `invalid_credential`; only the
  transport-retry path added `verify_as=pin`. `submitCredential()` now sends
  `verify_as=pin` on the **first** keypad attempt. The provider's
  `mode=pattern && verify_as=pin` branch now uses the exact same ownership check
  as a normal unlock, and saving a new pattern drops any stale
  `pending_fallback_pin` verifier.
- **"No pattern lock" after reboot**: the boot render's `show()` resolved
  `undefined` (so the lockhead logged `auth-sync mode=-` and re-derived the
  launch mode from a guess), and the mode reconciler only ran once a panel was
  already open, so a boot with no revealed surface never healed. `show()` now
  returns its authoritative status, `_syncAuthMode` uses it, the reconciler runs
  on every locked tick and re-arms the provider's surface when none is
  revealed, `openPanel()`/`closePanel()` fall back to the provider mode, and a
  transient `security/status` miss is retried before it is treated as "no
  status". Verified on the handset across a real reboot: `mode-rearmed
  swipe->pattern`, `auth-sync mode=pattern`, `boot-locked mode=pattern`, and
  3838 unlocks.
- **Only ONE top bar**: Messages, Phone and Contacts each painted their own
  clock/Wi-Fi/cellular strip (a *second* top bar with different icons). Those
  per-app shell bars are deleted completely (widgets, refresh/tick timers, tap
  handlers, `.shellbar` CSS and struct fields); the only top bar is the
  desktop/Home shell bar and its native layer-shell presentation. Verified by
  source test, on-device build (no `shellbar` symbols) and the native app tests.
- Deploy: `tools/s10plus/a45/deploy-lockfix-20261130.sh` (userspace only,
  timestamped backup + rollback; installed files persist across reboot).

## 2026-11-30 (second pass) — borked top-bar icons, missing triple buttons, silent sound, grey hotspot

- **Top bar Wi-Fi restored to the proper arced fan**: the previous change drew
  a single rotated CSS border, which rendered as a lone quarter circle. The
  Wi-Fi meter is again the familiar three nested arcs + dot (native Cairo and
  Home CSS). A disconnected/off radio is a WHITE glyph with a RED cross; a live
  link is GREEN with 3 quality stages (2/3..1/3 green arcs, rest white).
- **Cellular** keeps its four bars: WHITE + red cross when unregistered, GREEN
  for the first *level* bars (quality) with the rest white when registered.
- **Triple buttons (Back / Penguin Home / Tabs)** were gone because the dock
  binary had lost its exec bit (`rc=126 Permission denied`, restart loop) and
  the startup only mapped the 14 px strip. The supervisor now repairs the mode,
  respawns after a replaced binary, and the dock derives its own state: Home in
  front → full buttons, a native app in front → gesture strip, locked → hidden.
- **Sound gone again**: the audio health consumer re-ran the route apply on
  every cycle, flipping `/run/nuxel-audio-route.state` to `pending`, which
  gates and silences `nuxel-soundd`; and a stalled `pw-cat` wedged the only
  player thread in `pipe_write` forever. The health consumer is now read-only,
  the apply is owned by the one-shot unit, and the player detects a non-draining
  `pw-cat` and restarts it (verified cue completion + `stream_alive` on device).
- **Hotspot greyed out**: the capability probe required both `iw` markers and
  the tile latched `n/a` from one failed poll; it now accepts either AP proof,
  mounts from init, retries, and never blocks the click on a stale face.

## v0.9.6-beta — phone crash/Send fixes, single top bar with connected/disconnected icons, mobile-data toggle (2026-11-30)

- **Dialer**: fixed the crash on the first keypad digit. `GtkButton "clicked"`
  was wired straight to `dialer_append_digit()`, so the button was passed as the
  digit string and the dialer struct as the target (garbage `g_strconcat` →
  SIGSEGV). A dedicated `on_digit_clicked` reads the button's `digit` data, the
  display has a label guard, and a keypad tap no longer runs the radio-driven
  full repaint. On-target regression: `tests/native-apps/test_dialer_keypad.c`.
- **Messages**: Send is enabled whenever a valid recipient and a non-empty body
  exist; the transport check moved into `send_message()` (which refuses
  truthfully). Thread/list re-renders are deferred while the conversation model
  is rebuilt, removing the mid-refresh walk of freed conversations and the
  GtkViewport cast assertion. Regression: `tests/native-apps/test_messages_send_gate.c`.
- **Contacts / shared store**: `save_contacts()` is now a locked
  read-modify-write that keeps the Dialer call log, Messages SIM mirror, ids and
  `updated_at`; only records deleted in this session are removed; `updated_at`
  is bumped only when a value differs from disk. Regression:
  `tests/native-apps/test_contacts_save.c`.
- **nuxel-phone-data**: control-byte JSON overflow (2× stack buffer vs 6×
  expansion) fixed with streamed escaping; invalid UTF-8 sanitised to U+FFFD;
  id de-duplication on load and process-unique ids; optional `flock` + `fsync`
  save (`nuxel_phone_store_save_ex`). 99/99 checks.
- **Top bar**: one native `nuxel-statusbar` (Cairo/Pango, layer-shell) owned by
  the shell-chrome supervisor (single instance). Wi-Fi and cellular are white
  glyphs with a **red cross when not connected** (never hidden), green only for
  a verified link; the per-app "second top bar" header is removed. The Home DOM
  bar gained the same red-cross rules and a CSS-drawn Wi-Fi glyph that needs no
  external asset.
- **Quick Settings mobile data**: new provider verbs `network.mobile-data`,
  `network.mobile-data-status`, `network.mobile-data-set` (preference-gated
  cellular IPv6 link + CLAT; never touches modem power, IMS, SMS or VoLTE) and
  the Home tile wired to them, replacing the "unknown RPC network.mobile-data"
  error.
- Deployment: userspace-only `tools/s10plus/a45/deploy-phonefix-20261130.sh`
  (backup + install + service restart; no partitions, no flashing).

## v0.9.5-beta — SMS final acceptance: SIM import/sync, contact-name resolution, honest VoLTE audit (2026-11-28)

- **Messages**: conversations open the complete thread; an "All stored messages"
  list under the thread and an explicit All-messages tab make every stored
  logical SMS reachable (17/17 verified on device against `sms.sqlite3`).
  "Import SIM" and "Sync" merge SIM-mirror messages plus the SIM phonebook
  mirror into the local store/address book additively and idempotently — no
  record is ever deleted and the physical SIM is never written. Conversation
  titles resolve to contact names (numbers remain visible underneath); the
  new-message composer resolves recipients from the address book and validates
  the number before any submission. The legacy ModemManager/thread-file path
  that duplicated history is gone; the native snapshot is the only model.
- **Contacts**: restyled to the Nuxel design language (Maps/Snekbyte/Firewall
  tokens) with "Back up all" writing timestamped copies of both stores.
- **nuxel-phone-data data-loss fix** (root cause of "names never resolve" and
  of Contacts appearing empty): the JSON reader's `sb_take()` returned NULL for
  any empty string, so every store containing `"email": ""` failed to load.
  Round-trip regression tests added (90 checks). Contact-number matching no
  longer treats alpha SIM names as numbers.
- **SMS/notification/IMS subsystem**: this release documents the Round 34.5
  work that is deployed on the handset (notification-storm elimination,
  notification-centre hardening, Radio1Bridge caller-EUID guard, native SMS
  over IMS). The deployed S5000AP sources are **not present on `main`** — main
  no longer carries `tools/s10plus/s5000ap-05` or the notifications hub version
  that runs on the phone — so the GitHub Release builds and publishes the
  main-tree image, while the handset keeps the locally installed binaries
  listed in `sms34.5.md` §13.
- **VoLTE**: source-level readiness audit and dependency-ordered roadmap in
  `volte-report.md` (no voice signalling implemented in this release).

## v0.9.1-beta — PenGuru Beak userspace integration (candidate; live acceptance pending)

- Added a single user-owned `beak.json` configuration shared by PenGuru Squad and Nuxel Settings: Qwen ASR selected, VAD and interruption enabled, RNNoise requested, Piper talkback enabled. Continuous foreground listening remains explicit opt-in.
- Added device-side Beak download-to-staging controls for Qwen ASR, Needle 3, Whistle and Spark TTS; they do NOT claim to install trusted runtime executables. The existing signed model manifest trust system is preserved.
- Added bounded Qwen3-ASR CLI and Piper CLI integration paths, with explicit errors until ARM64 runtime binaries and approved model artifacts are installed and tested.
- Added foreground microphone/wake transcription controls and an ephemeral talkback path. Silero VAD, native RNNoise, continuous background wake recognition, Cactus Whistle/Needle3 and Spark audio decoding still require device implementation and acceptance.
- Disabled selection of ONNX Runtime GenAI for GGUF packages; stale saved GenAI preferences are reset to Auto on service startup. SonarBird's ONNX Runtime classifier remains separate.
- Updated device installer for Beak defaults and common Settings UI script. All phone-side validation, energy measurements and release image verification are outstanding until performed by the owner agent.


All notable changes to the Nuxel Phone OS repository are documented here.

## [v0.8.9-beta] - 2026-11-17

- Enroll owner-local model signing trust while preserving the handset test key.
- Sign immutable ChatBird/CodeBird GGUF metadata; retain owner license controls.
- Require exact license notice and manifest-bound self-test before READY.
- Include PenGuru in live payloads and build the pinned CPU runtime in phone images.
- Synchronize active version pins; retain unavailable ONNX, learned routing and voice states.

## [v0.8.8-beta] - 2026-11-17

- Integrated an **opt-in, disabled-by-default local AI subsystem (PenGuru Squad)**: ChatBird/CodeBird llama.cpp workers, SonarBird intent routing, Squad orchestration, signed-model Model Store and a read-only permission broker (`services/nuxel-penguru`), plus the launcher-authenticated bridge route in `penguru_api.py`.
- Closed the Phase-0 security gates (G0): dev-mode loopback bypass neutralized, per-token app-id binding, consumed `once`/bounded `session` grants and a canonical capability registry. Bridge G0 regression suite passes; PenGuru stays chat-only until higher gates close.
- Synchronized the entire repository to canonical version **v0.8.8-beta** (VERSION, PWA manifests/version pins, device APKBUILD pkgver, meson project versions, native app-version constants, OTA builder default and systemd bridge pins). `tests/pwnage90000/test_release_assets.py` lockstep gate: 0 failures.
- Added release note [`docs/releases/v0.8.8-beta.md`](docs/releases/v0.8.8-beta.md).

## [v0.8.7-beta] - 2026-11-16

- Fixed USB-link addressing and shared-Internet diagnostics, refreshed VNC/XRDP capture settings, and tightened pointer hiding.
- Refined Quick Settings expansion, live microphone control, lock-pattern geometry, and status presentation.

## [v0.8.6-beta] - 2026-11-16 - *USB networking, remote access persistence, audio/icon polish and truthful hardware state*

- Consolidated the current NFC, fingerprint, sensor, mobile-networking and
  camera state in [`final-state-components.md`](final-state-components.md).
- USB CDC-ECM uses the dedicated `10.100.10.0/24` link (`.1` phone, `.2`
  host); the host route was verified without disabling Wi-Fi.
- XRDP and Wayland VNC wait for ZeroTier/Wayland readiness, bind only to the
  ZeroTier address, and are enabled as persistent services on the live phone.
- Launcher tiles now keep a rounded, colorful Nuxel background behind original
  GTK/Flatpak artwork; the icon cache namespace was bumped.
- `RELEASE-NOTES.md` history is now represented by this canonical changelog.

## [v0.8.5-beta] - 2026-11-15 - *Live repair: Flatpak apps, messenger microphones, tethering, hotspot, idle CPU and UI polish*

### Fixed

- **Flatpak apps could not start.** `/run/user/1000/.flatpak` was owned by
  `root:root`, so every sandboxed app died with `Unable to lock …/.ref:
  Permission denied`. The session script and the Flatpak provider now own that
  tree as the session user at boot and before each launch. Stremio/Signal also
  gained single-instance guards (Stremio aborts with `EADDRINUSE :11470`).
- **Messenger microphones (WhatsApp/Ferdium "sped-up robot", Signal silent).**
  `--filesystem=src:dst` is invalid for Flatpak 1.16 and was ignored, while
  `--socket=pulseaudio` created an empty `/run/flatpak/pulse` exported as
  `PULSE_SERVER`. The launcher now maps the live session Pulse socket onto that
  path (three explicit mounts); `parec` inside the sandbox recorded 393 KB from
  the S10+ mic with the launcher's exact argv.
- **Tethering/hotspot forwarding.** The app-firewall forward chain (priority
  −100, policy drop) ran before the tether/hotspot tables and had no allows; the
  drop log was first and shadowed accepts. It now accepts the tether/hotspot
  interfaces/subnets and logs last. `ip_forward` is durable
  (`/etc/sysctl.d/90-nuxel-tether.conf`), the tether provider sets loose
  `rp_filter` and no longer restores a stale value on stop.
- **Hotspot from the app.** `network_manager.hotspot_*` no longer calls the
  impossible `nmcli device wifi hotspot` path; it drives the hostapd+dnsmasq
  owner and persists the owner's SSID/password. Test AP `NuxNet` is live on
  `wlan1` with NAT on `wlan0`.
- **Idle CPU.** The Broadcom DeX PCIe link (`14E4:4475`) re-linked ~4×/s and
  burned softirq on every core; a device remove+rescan ended it (softirq
  2000 → 27 ticks/10 s). Stale debug nftables tables removed; system idle CPU
  ~12 %.
- **Double GTK/Flatpak icons.** The fallback glyph behind partially transparent
  app icons could still paint (and the coloured tile backdrop added a second
  shape). External icons are now origin-tagged and their glyph/backdrop are
  structurally unpaintable.
- **Blue rectangle after locking from the power menu.** Transient OSD /
  power-menu cards are hidden on every lock transition and while the lock glass
  is up.
- **Drawer/settings smoothness.** Delegated icon load handling (no per-tile
  inline handlers), CSS custom-property tints, deferred sweeps, no drop-shadow
  filter on the live pattern stroke, visible-only settings polling.

### Documentation

- `final-summary.md` rewritten from the live device: mobile networking, NFC,
  auto-rotate sensors, fingerprint and camera with exact evidence and remaining
  work. Full report: `docs/v0.8.5-beta/REPORT.md`.
- Version bumped to `v0.8.5-beta` across userland, manifests and packaging.

### Tests

- `tests/pwnage_v085/test_v085_live_fixes.py` (8 contracts).
- `tests/pwnage_usbnet/test_usb_tether_provider.py` updated for shared
  forwarding stop semantics.


## [v0.8.3-beta] - 2026-11-10 - *Fully black screen-off, per-device completion docs and release-CI repair*

### Fixed

- **Screen-off is now fully black on the S10+ AMOLED.** `nuxel-wl-fb` (the
  active A67 presenter compiled by the phone rootfs builder) now clears and
  latches a black framebuffer page before it powers the panel down. The
  screen-off sequence is: black page + `FBIOPAN_DISPLAY`, brightness 0,
  `bl_power=4` (`FB_BLANK_POWERDOWN`), `FBIOBLANK(POWERDOWN)`, then a second
  `bl_power=4` re-assert. This covers the measured vendor behaviour where
  brightness 0 still reports `actual_brightness=2` and `bl_power=4` alone does
  not clear the last DECON frame. The wake path still forces a fresh capture and
  commit, so the black page is never shown after a successful wake.
- **Release CI gate repaired.** The v0.8.2 `main` build failed in
  `pwa/nuxel-home/tests/test-immersive-chrome.js` because the shipped
  immersive controller used a combined `BANDS` object and the native status bar
  used `bar_show`. The controller now exposes explicit `BOTTOM_BAND`/`TOP_BAND`
  constants; the native bar exposes `bar_reveal`; and the top-pull contract
  check follows the actual Quick Settings handoff instead of one historical
  one-line layout.
- **Regression coverage for the screen-off path.** The A35 DECON contract test
  now requires the black-page latch, the zeroed visible framebuffer, the
  powerdown call and the post-FBIOBLANK `bl_power` re-assert in the active A67
  source that the rootfs builder compiles.

### Changed

- **Whole-repo version lockstep to `v0.8.3-beta`** across `VERSION`, device
  `APKBUILD`s, PWA manifests and the service-worker cache namespace
  (`v095-p106000`), bridge/portal/notification pins, native shell versions,
  OTA builder, VM snapshot pins and the release-asset gate.
- **README completion reporting now includes explicit per-device percentages**
  for Galaxy S10+ (95%), Moto G7 Power (40%), Pixel 10 Pro XL (5%) and the UTM
  VM (70%), in both the dedicated completion table and the multi-device target
  table.
- Added `REPORT-PWNAGE-106000.md` and `docs/releases/v0.8.3-beta.md` with the
  root cause, evidence and deployment/release instructions.

## [v0.8.2-beta] - 2026-11-09 - *System-wide FileChooser picker, File Handlers settings, Network Manager, ZeroTier and landscape VNC*

### Added

- **XDG FileChooser portal backend** with Gallery/Files sources, OpenFile/SaveFile/SaveFiles, cancellation, filters, multi-select, directory selection and per-request grants; `org.nuxel.Portal` remains a separate hardware-permission broker.
- **Settings → File Handlers** with global/per-app picker policy, MIME Open-with defaults, portal health and a real test picker.
- **Network Manager wrapper app** around the existing Wi-Fi connector, plus private DNS, WireGuard/OpenVPN import and ZeroTier controls.
- **Landscape direct-LAN VNC** (TigerVNC VncAuth) with saved Jump Desktop profile support; Wi-Fi/devmgmt now show the live IPv4/IPv6 address.

### Fixed

- One SSH banner only: `/etc/banner` is the SSH banner; local interactive shells keep the Nuxel banner.
- Release CI generates the A45 navigation-dock artwork before the PWNAGE-45000 gate so clean checkouts do not fail on a gitignored generated header.
- **USB-C hub HID input:** `libnuxel-libinput-path.so` now accepts USB pointers and
  keyboards by capability (not only DIRECT touch surfaces), tracks them by event
  node/inode, wakes Phoc for idle hotplug, and no longer calls
  `libinput_path_remove_device()` inside dispatch (which crashed libinput 1.30).
  Settings gains **Mouse & Keyboard** with pointer/touchpad/keyboard controls and
  a real GSettings applier. The separately attached keyboard on hub port 3 still
  fails USB enumeration (`error -32` / `-71`) before Linux input exists; see
  `REPORT-PWNAGE-103000.md` for the evidence and the port/power next steps.
- **Visible Nuxel cursor + keyboard/OSK finalization:** both wlr-screencopy
  framebuffer bridges now ask for the cursor overlay, so the pointer is visible
  on the AMOLED and the external HDMI output; a generated Nuxel cyan Xcursor
  theme (`cursor-theme=nuxel`, size 32) replaces Adwaita. The libinput shim
  rewrites its seeded udev entry on every add (event nodes are reused after hub
  resets), publishes `NUXEL_INPUT_HW_KEYBOARD`/`AUX_KEYBOARD` from USB interface
  grouping, and Phoc uses those safe tags to distinguish a real Keychron
  keyboard from the Razer mouse's macro-keyboard endpoints and ydotoold. Stevia
  now auto-hides the OSK around a real keyboard while still raising it for
  touch-only use; tapping an already-focused field no longer forces it back.
  See `REPORT-PWNAGE-104000.md`.
- **Boot poster no longer freezes the penguin:** the preload controller wrote
  `preload-status.json` to the legacy `/usr/share/nuxel/nuxel-home` path while
  this image serves the launcher from `/usr/share/nuxel/pwa/nuxel-home`, so the
  PWA received 404 on every poll and kept its opaque first-frame cover (the
  static penguin) up to the hard timeout. The controller now resolves the
  served docroot, the session exports `NUXEL_PRELOAD_STATUS`, and the launcher
  cover fails open after 4 s on a missing status document (15 s hard bound
  instead of 40 s). Verified on reboot: `starting → covered → done`, video
  frames on the panel, then the lockscreen. See `REPORT-PWNAGE-105000.md`.


The canonical version lives in [`VERSION`](VERSION) and is bumped in lockstep
across the shell apps, the PWA manifest, the device `APKBUILD`s, the VM tooling
and the OTA builder (see *Versioning* below).

### PWNAGE-91000 systems + PenguInterface spoof

### Added

- **PenguInterface global + per-app spoofing.** The spoof panel now has a
  Global scope, an app selector fed by the canonical registry, persistent
  per-app field values across menu visits and reboot, scoped per-app/global
  reset, and an explicit "reset all". Effective global values are shown in the
  current UA/uname/os-release rows above the form.
- **Launch-time spoof injection.** Non-Flatpak native launches receive a
  per-scope runtime profile (`LD_PRELOAD` + `NUXEL_SPOOF_PROFILE`); the
  os-release path/text bug in the old profile format was fixed.
- `SYSTEMD-GRAPH.md`, `GPU-ACCEL-REPORT.md`, seven hardware reports and
  `PWNAGE-91000-REPORT.md` with live S10+ evidence and rollback steps.

### Changed

- **avahi no longer pulls `network-online.target` into boot.** It orders after
  `NetworkManager`/`wpa_supplicant` and keeps bounded restart semantics. The
  ordered critical chain moved from `NM-wait-online` (5.774 s) to
  `nuxel-wifi`, while the launcher-readiness fallback safety gate remains.
- **NFC policy refresh.** The live `/etc/nuxel/nfc/nfc.json` was stale and
  reported the verified S3NRN82 firmware as missing; the repo policy (151,852
  bytes, SHA-256 `d315cd8b…`) is now deployed. The real first blocker is the
  kernel NFC subsystem/netlink, not firmware.

### Fixed

- `nuxel-spoof` os-release redirection now points at a generated file instead
  of parsing raw os-release text as a path.
- Spoof resets are scoped; an empty v2 profile is no longer misinterpreted as a
  legacy global config.
- `/var/lib/nuxel/spoof` is provisioned for the bridge identity so profiles
  persist across reboot.

### PWNAGE-90000 shell reliability

### Fixed

- **Preload video froze after one second.** Root cause was compositor frame
  scheduling, not mpv: the lock watcher re-raised/maximized the fullscreen Home
  view every second, so phoc treated the playing preload surface as invisible
  and stopped its frame callbacks. Lock enforcement is now edge-triggered,
  exempts the trusted `/run/nuxel/preload-cinema.overlay` surface, and the
  controller records clock/frame/stall telemetry. On the S10+ the clip now
  advances through its full 6.016 s (15 consecutive distinct composited frames,
  `clock_advances=48`, `stall_count=0`).
- **Restart acknowledgement leaked into the next boot.** The power menu no
  longer reports a reboot as "accepted", its overlay/result are destroyed on
  pagehide/pagehide-equivalent transitions, and the overlay is neutral black.
- **Reload launcher left stale boot/power layers.** Reloads now use an explicit
  one-shot marker, retire transient overlays and the preload cover, and never
  replay the boot splash or dark-blue rectangle.
- **Short Back could hide the app but leave it as an input interceptor.** PWA
  Back now uses a correlated `nuxel:back-request` protocol; native Back returns
  typed `handled|at_root|unsupported|failed|pending` results. Only a confirmed
  root backgrounds the app to Home; unknown capability stays foreground.
- **Top-edge gestures.** First pull reveals the compact bar; second pull opens
  expanded Quick Settings through the single owner; upward swipe always closes
  compact/expanded. Native statusbar forwards the second pull to `pwa-host`.
- **Bottom gesture with OSK.** The navdock strip re-maps above the keyboard when
  OSK visibility changes without changing keyboard focus.
- **First-paint icons.** Immutable versioned icons are cache-first/precached;
  visible desktop/dock icons are eager/high priority with an immediate correct
  fallback and stable keyed DOM nodes.
- **systemd evidence.** Added `tools/diagnostics/nuxel-systemd-graph.py`,
  root `SYSTEMD-GRAPH.md`, `diagnostics/systemd/SYSTEMD-BOOT.svg` and raw
  boot/shutdown evidence from the S10+ (clean boot 16.143 s total; previous-boot
  shutdown timeline captured).

### Changed

- Home service-worker cache namespace: `v080-p90000`.
- Added `pwa/nuxel-common/back.js` and packaged it in live/image manifests.
- Added `tools/pwnage90000/deploy-pwnage90000.sh` and
  `tools/pwnage90000/rollback-pwnage90000.sh`.

## [v0.8.1-beta] - 2026-11-08 - *Direct LAN RDP/VNC, truthful security state and mode-aware USB Tri-Link*

### Added

- **Direct LAN XRDP on TCP 13389.** TLS 1.2/1.3 only, PAM as the local `nuxel`
  account, separate xorgxrdp X11 session, no SSH tunnel. The privileged
  controller binds the listener to the current trusted WLAN IPv4 address and
  writes the runtime `xrdp.ini` atomically.
- **Direct LAN VNC on TCP 15900.** wayvnc with `enable_auth=true` and
  `enable_pam=true`, per-device TLS and RSA-AES material, bound to the current
  trusted WLAN IPv4 address. VNC mirrors the active Phoc/Wayland session.
- **Mode-aware USB status.** `system.tri-link` and `system.remote-desktop` now
  publish per-mode state: NCM `BLOCKED_KNOWN_PANIC`, RNDIS
  `NEEDS_VALIDATION`, ECM `BLOCKED_KERNEL`, with ACM preservation and
  `mutated:false`.
- **Host USB adapter for macOS and Linux.** `nuxel-usb-net-host.sh` supports
  `--status`, `--discover`, `--preflight`, `--apply`, `--remove`, `--diagnose`
  and `--json`; it never installs a driver or changes the default route.
- **REPORT-USBNET.md** with the NCM panic evidence, vendor-source RNDIS
  teardown comparison, host limitation and safe next step.
- **RELEASE-NOTES.md** and **ARCHITECTURE.md**; README now links to both.

### Changed

- The canonical remote-access policy, controller, Bridge, PWA, firewall docs and
  tests agree on XRDP 13389 and VNC 15900. Historical 3389/5900 references are
  removed from operational docs.
- VNC status is derived from the effective config and certificate fingerprint.
  Authentication-disabled or wildcard listeners report ERROR, never READY.
- XRDP defaults to the installed `Xorg` backend (`autorun=Xorg`); the
  uninstalled Xvnc/TigerVNC backend is no longer offered as the default.
- The retired `nuxel-remote` image account and its generated password were
  removed. Both RDP and VNC PAM policies accept only `nuxel` (uid 1000).
- The production `--allow-unsafe-kernel` USB escape hatch was removed.
- Repository version is now `v0.8.1-beta`, registry revision 18.

### Fixed

- Remote-desktop Bridge status no longer crashes when VNC client count is
  unknown (`None > 0`).
- Stop/Stop All verifies listener closure and terminates only managed remote X11
  children; Phoc and `nuxel-wl-fb` are never targeted.
- Existing PWNAGE-90000 shell reliability and PWNAGE-91000 PenguInterface spoof
  fixes are included and deployed in this release.

### Verification

- Offline: 42 remote-desktop/Tri-Link tests and 51 USB/Tri-Link helper tests
  passed; PWNAGE-45000 contract suite passed.
- Live S10+: VNC 15900 offered RFB security types `129` and `5` with no
  unauthenticated type; RDP 13389 negotiated TLS 1.3; both listeners closed on
  `stop-all`.
- USB physical data plane: **NOT RUN**; serial ACM and WLAN SSH remained the
  verified recovery paths.

## [v0.8.0-beta] - 2026-11-08 - *Release-blocker repair, firewall/permissions surfaces, launcher handoff lockdown*

This release finishes the v0.7.9 boot-audio repair and removes the remaining
release-path blockers found by a full offline analysis pass. The canonical boot
cue stays committed at `assets/nuxel-boot-audio.mp3` and is still gated by the
Release `prepare` job before the kernel/rootfs matrix starts.

### Fixed

- **Rootfs build input was untracked.** `docs/interface-state.md` is installed
  by `images/s10plus/build-phone-rootfs-inside-fedora.sh` but was never committed,
  so the v0.7.9 Release build failed after the long rootfs stage with
  `install: cannot stat '/nuxel/docs/interface-state.md'`. The document is now
  tracked, and the Release `prepare` job checks it before any expensive build.
- **Launcher swallowed/replayed stale app launches.** Switching from the native
  Terminal to another app now explicitly retires the Terminal surface, and every
  new foreground launch advances `appGeneration` so a late `open-terminal`
  acknowledgement can no longer overwrite the app the owner actually opened.
  Native launches now hide the previous foreground surface before mapping.
- **Launcher registry lockstep.** `pwa/nuxel-home/manifest.json` was still on
  registry revision 14 and omitted Firewall, Permissions and Nuxel Doom from
  `apps_in_registry`; it now matches `pwa/nuxel-common/app-registry.json` (v16,
  45 apps), and `sw.js`/manifest share cache namespace `v080-release`.
- **NuxTore catalogue integrity.** Bundle manifests and Ed25519 signatures were
  restaged from the current Doom sources, removing the `DIGEST_MISMATCH` the
  release verifier reported.
- **Release test drift.** The PWNAGE-49000 cache-buster guard, version lockstep
  gate and service-worker precache list were updated for this revision.
- **Release workflow dependency failure.** The v0.8.0-beta build reached the
  PWNAGE-45000 asset checks after the full kernel/rootfs matrix and then died
  with `ModuleNotFoundError: No module named 'PIL'`. The workflow now installs
  `python3-pil` and proves `import pytest, PIL` before any expensive build step.
- **Whole-repo version lockstep drift.** The device `APKBUILD`s, native shell
  Meson/Python metadata, Settings About label, browser user agent, VM snapshot
  tooling and Home AppStream metadata still reported v0.7.7/v0.7.8. They now all
  report **v0.8.0-beta**, and `tests/pwnage90000/test_release_assets.py` gates
  those surfaces so the next drift fails in the cheap prepare job.

### Added

- **Firewall control center** (`pwa/nuxel-apps/firewall`, `services/nuxel-firewall`,
  `configs/nuxel/firewall`) with an authoritative policy model, native iptables
  backend for the S10+ (no kernel nftables), honest unsupported reporting for
  per-app cgroup attribution, and Settings/Quick Settings entry points.
- **Permissions manager** (`pwa/nuxel-apps/permissions`) wrapping the central
  `nuxel-permd` policy service shared with Settings.
- **A75/A76 Phoc keyboard reshow and text-input v1 tooling** for the S10+.

### Changed

- Version lockstep is now **v0.8.0-beta** across `VERSION`, PWA manifests, the
  bridge/portal/notification host versions, systemd pins, status bar, OTA
  builder, launcher Meson package and service-worker cache.
- The boot cue remains byte-identical in `assets/` and `assets/nuxel-sounds/`,
  and remains part of the phone rootfs, live userspace payload and release
  archive verification.

## [v0.7.9-beta] - 2026-11-07 - *Boot-audio release repair, fast sound control plane, durable alarms*

This release supersedes **v0.7.8-beta**, whose release workflow failed before it
could publish because `assets/nuxel-boot-audio.mp3` existed only as an
untracked working-tree file. The canonical cue is now committed at
`assets/nuxel-boot-audio.mp3`, byte-identical to the sound-library copy, wired
into the phone rootfs, checked by the rootfs verifier, included in the live
userspace payload, and gated in the Release workflow before the expensive build
matrix starts. The same cue is installed and active on the S10+ handset.

### Fixed

- **Committed boot cue asset.** `assets/nuxel-boot-audio.mp3` is now tracked and
  checked by `tests/pwnage90000/test_release_assets.py`; the release prepare job
  fails closed if it is missing, untracked, empty or differs from
  `assets/nuxel-sounds/nuxel-boot-audio.mp3`.
- **Version lockstep.** `VERSION`, the PWA manifests, bridge/portal/notification
  host versions, systemd environment pins, launcher status bar and service
  worker cache now all report `0.7.9-beta` / `v079-release`.
- **NuxTore catalogue integrity.** Bundle manifests and Ed25519 signatures were
  restaged from the current app sources so the release verifier no longer sees
  stale digests.
- **Release-test drift.** Boot-cue gating, power-menu count, live-console
  semantics, native top-bar touch bounds, immersive top-pull and Back trace
  contracts were updated to the behavior shipped in v0.7.9-beta.

### Changed

- **PWNAGE-89000 boot readiness.** `nuxel-soundd` exposes its control socket
  before PipeWire/ABOX hardware is ready (`Type=notify`, no 40 s
  `nuxel-audio-route.sh --wait` in `ExecStartPre`). Alarm/timer cues are
  durable, token-deduplicated and resumed after a daemon restart.
- **Event-driven audio consumers.** `nuxel-audio-route.sh` publishes an atomic
  `/run/nuxel-audio-route.ready` receipt; boot sound and microphone routing are
  path-triggered from that receipt, and the boot cue plays once per boot.
- **Parallel boot path.** `nuxel-web`, interface-state and device-permission
  ordering no longer serializes first paint behind the HTTP bridge or radio
  restore; `nuxel-audio-session` is pulled in asynchronously by `soundd`.
- **Measured result on the S10+:** `multi-user.target` median improved from
  45.648 s to 12.547 s, and sound-control readiness from 49.596 s to 8.825 s,
  with zero `pw-cat` restart storms across the final measured boots.

## [v0.7.7-beta] - 2026-11-04 - *Real WAD engine, Chocolate Doom + UZDoom comparison, global immersive chrome*

**This is the release where Nuxel Doom becomes a real Doom.** The old
lookalike 320x180 raycaster is replaced by **Chocolate Doom 3.0 compiled to
WebAssembly**. The app now loads actual Freedoom or imported IWAD/PWAD maps
through a read-only bridge catalogue, warps into a real map, renders real
geometry and textures, and drives the engine from a two-thumb touch HUD. Two
native comparison apps, **Chocolate Doom 3.1.1** and **UZDoom 5.0.3**, are
separate NuXtore packages.

Every foreground app is now immersive by default. The triple buttons and top
bar disappear; a bottom-edge swipe reveals Back/Home/Recents and a top-edge pull
reveals the status bar. Home and the lockscreen remain exempt. No Doom screen
contains a text field or raises the system keyboard.

### Added

- `pwa/nuxel-apps/doom/engine/` — pinned Chocolate Doom WebAssembly build from
  `cloudflare/doom-wasm` commit `65e0d3ae`, with provenance, GPL text and
  SHA-256-pinned JS/WASM artifacts.
- `services/nuxel-bridge/src/doom_assets.py` and the read-only
  `/api/v1/doom/wads` / `/api/v1/doom/wad?id=<sha256>` endpoints.
- Real WAD launcher: IWAD/PWAD composition, `-warp`, explicit touch bindings,
  progress and failure UI.
- `pwa/nuxel-apps/doom-chocolate/` and `pwa/nuxel-apps/doom-uzdoom/`
  comparison apps with distinct icons, manifests and service workers.
- `tools/s10plus/a33/doom-engines/nuxel-doom-engine` native wrapper and bridge
  allowlist entries for both engines.
- `services/nuxel-bridge/test-doom-assets.py` (16 passed).
- Native aarch64 UZDoom 5.0.3 bundle and the `build-uzdoom.sh` reproducer.
- `docs/games/doom-engines.md` and `docs/releases/v0.7.7-beta.md`.

### Changed

- `org.nuxel.Doom` bumped to `2.0.0`; the manifest describes a WAD engine and
  the old `doom-engine.js` is no longer loaded.
- NuXtore stages and signs `org.nuxel.Doom` 2.0.0 plus
  `org.nuxel.Doom.Chocolate` and `org.nuxel.Doom.UZDoom`.
- App registry revision 14; native shell consumer regenerated.
- Global immersive chrome is the default for every ACTIVE/LAUNCHING app.
  The native `nuxel-navdock` now hides to a 14 px bottom-edge gesture strip
  instead of unmapping, so native apps can reveal Back/Home/Recents by swiping
  up; the strip auto-hides after a reveal.
- Native `nuxel-statusbar` likewise collapses to a 12 px top-edge strip over a
  native foreground app. A downward swipe reveals the full bar for a few
  seconds, then it collapses again. Home and the lockscreen never map it.
- Cold boot always applies portrait orientation through
  `nuxel-orientationd` (first start of each kernel boot) and holds it until a
  successful lockscreen unlock, then restores the mode selected before boot.
- App launch explicitly dismisses the OSK after the session becomes ACTIVE.
- Rootfs builder installs `chocolate-doom`, `freedoom`, `freedoom2` and
  `freedoom-freedm`.
- Live userspace payload includes the Doom apps, engine artifacts, NuXtore
  catalog and WAD module.
- Version lockstep bumped to `v0.7.7-beta`.

### Fixed

- Empty/no-map Doom: real WAD geometry now renders.
- Doom keyboard: no text inputs, focus blur and host/compositor dismissal.
- Stuck touch input: every pointer-cancel/blur/visibility/pause/exit path emits
  key-up for every held key.
- Top bar and triple buttons are recoverable by edge gesture in every app, not
  only apps that explicitly request immersive mode.

## [v0.7.6-beta] - 2026-11-04 - *Nuxel Doom, immersive app chrome and NuXtore install/remove*

**This is the release where Nuxel becomes a handheld.** The headline feature is
**Nuxel Doom**, an original touch-first shooter shipped as a signed NuXtore
package. It uses a 320x180 raycasting engine, three sectors, separate movement
and aim surfaces, simultaneous fire/use/weapon/run bindings, doors, enemies,
pickups, audio, optional host haptics, pause/resume and offline saves. It is
installable and removable from NuXtore through the canonical app registry.

The launcher also gains an immersive chrome contract. Foreground PWA apps hide
the triple buttons by default; a bottom-edge swipe reveals Back/Home/Recents.
Real fullscreen apps such as Doom hide the top bar as well, with a top-edge pull
to reveal it. Home and the lockscreen are excluded. Doom contains no text inputs
and dismisses the system keyboard on start, focus and resume.

### Added

- `pwa/nuxel-apps/doom/` — original engine, touch HUD, settings, campaign,
  pause/end screens, offline service worker, icons, manifest, app metadata and
  tests (`31 passed`).
- `pwa/nuxel-home/js/immersive.js` — bottom/top edge chrome gestures, including
  same-origin iframe listeners and source-checked app immersive requests.
- `pwa/nuxel-home/tests/test-immersive-chrome.js` — offline contract test
  (`21 passed`).
- `docs/games/doom.md`, `docs/games/doom-touch-controls.md`,
  `docs/games/doom-troubleshooting.md` and
  `docs/releases/v0.7.6-beta.md`.
- NuXtore package `org.nuxel.Doom` with a signed bundle, catalogue metadata and
  SHA-256-pinned file list.

### Changed

- Nuxel Home hides PWA nav chrome in the foreground and restores it on Home or
  background; the native dock follows the same public `setNavVisible` contract.
- Dynamic NuxTore apps are removed from the Home registry when unregistered,
  while static built-in apps remain untouched.
- Registry revision 13 records the Doom tree as a catalogue-only app.
- Repository version lockstep bumped to `v0.7.6-beta` across the OS, shell,
  bridge, PWA manifests, device APKBUILDs, OTA and VM tooling.

### Fixed

- Doom never opens the system keyboard: no text inputs exist and the shell
  explicitly dismisses the OSK on start, focus, resume and exit.
- Fullscreen exit releases every touch/button state and restores the previous
  orientation.
- The top bar and triple buttons can always be recovered with edge gestures
  except on the launcher and lockscreen.

## [v0.7.5-beta] - 2026-11-01 - *Rotation confirmed, partial GPU acceleration, PWNAGE-47000..54000*

**This is the release where rotation works and the Mali GPU is really in the
render path.** The compositor runs on the vendor kbase Mali-G76 through Mesa
panfrost (not llvmpipe), the screen rotates without the presenter rotating
twice, and touch is calibrated together with the display. GPU acceleration is
**partial** and is described as such: WebKit renders on the GPU but presents
through SHM, and true zero-copy DMA-BUF presentation is blocked by the kernel
ABI on this board.

### Rotation and touch — WORKING (owner-confirmed)

- **`wlr-randr` is the only truthful output inventory.** The live Phoc session
  exposes `HEADLESS-1` (720x1520), not `DSI-1`. Transform and scale are now
  applied as one transaction; the reverse 90/270 mapping is the physical mapping
  recovered from the historical configuration.
- **Every successful rotation was silently reverted.** The 75 s "owner
  confirmation" trial ran on the normal `set` path and nothing ever confirmed
  it. A normal `set` now commits only after live readback, and a failed apply
  restores the previous verified transform. `--trial` is opt-in only.
- **Touch was never transformed by the compositor.** Phoc feeds raw libinput
  touch coordinates; wlroots rotates the rendered scene and the screencopy
  buffer, not touch. `libnuxel-libinput-path.so` now applies the calibrated
  matrix from `/run/nuxel-orientation/input.json` through
  `libinput_device_config_calibration_set_matrix()` and re-applies it from an
  inotify thread while the screen is idle.
- **Triple navigation unblocked.** The launcher's stale boot-gate cache
  discarded every Back/Home/Recents request; it now reconciles against
  `security.status` and replays the action only after the provider confirms
  `locked=false`.
- Evidence: `docs/beta-finalization/live/PWNAGE-54000-REPORT.md`,
  `evidence/pwnage-54000/`.

### GPU — PARTIAL (measured on the handset)

- **Phoc renders on the real Mali-G76.** `GL_RENDERER=Mali-G76 MC12
  (Panfrost)`, three `/dev/mali0` contexts, zero llvmpipe threads; the kbase EGL
  build is pinned by absolute path in `/etc/nuxel/egl-kbase.json`.
- **wlroots advertises `zwp_linux_dmabuf_v1` v3 with LINEAR formats only**, and
  validates plane/offset/stride/dimension before import (malformed buffers
  disconnect only that client; Phoc survives).
- **WebKit renders on the GPU** (`gpu-rendered-shm-presented`): three
  `/dev/mali0` contexts, four `ThreadedCompositor` threads and 186
  `KBASE_IOCTL_JOB_SUBMIT` calls in 3 s, with `WEBKIT_FORCE_COMPOSITING_MODE=1`.
- **Not accelerated, and not claimed.** WebKit DMA-BUF export/import and true
  zero-copy presentation are `BLOCKED_KERNEL_ABI`: `drmMainDevice()` is null,
  `CONFIG_DRM_VGEM` is unset and there is no `/dev/dri`. GTK4 GSK stays
  auto/cairo. `nuxel-wl-fb` still CPU-copies the frame into `/dev/fb0`.
- Profiles are truthful (`software-safe` default, `gpu-rendered-shm-presented`,
  and two `unavailable` profiles with loud fallback reasons).
- Measured effect: active userspace CPU 47.0 % → 27.8–31.3 % of one core,
  16.0 % post-reboot idle; blit 45 ms → 20–38 ms; idle capture 24 fps → 1 fps.

### PWNAGE-47000..53000

- **GUI tri-link remote desktop**: VNC (mirrors the Phoc session), XRDP
  (separate X11 session) and scrcpy (Android targets only), loopback listeners
  reached through a pinned-key SSH tunnel, with orientation sync.
- **Kernel capabilities now match the phone**: DRM core, `CONFIG_UDMABUF`, the
  Mali Bifrost kbase driver, user namespaces/SECCOMP/cgroups, NFC, and the
  `STATX_MNT_ID` backport. The release workflow builds the same capability
  fragment and fails closed if the built `.config` drifts
  (`tools/s10plus/verify-kernel-config.py`).
- **Flatpak/bubblewrap works**: the Samsung `current_chrooted()`/`LOD_SEC` user
  namespace gates are removed and `bwrap` gets a `--ro-bind-fd` compatibility
  shim for this 4.14 kernel.
- **Microphone capture works** through a real WDMA1 source (48 kHz S16LE),
  with an enforceable mute round-trip in the privacy provider.
- **NFC** is enabled in the kernel (`/dev/sec-nfc`, controller bound and
  firmware staged) but has no userspace NCI reader: `BLOCKED_EXTERNAL_RESOURCE`.
- **Contacts / Messages / Dialer** are now compiled from source into the image
  (`shell/nuxel-shell/nuxel-phone-data`), and the Clipper PWA is shipped.

### Release engineering

- **The release publishes the exact installed image.** `release/s10plus/` was
  re-captured from the running handset: the complete BOOT partition
  (`2cbc5085…`, 57,671,680 bytes) plus a 5,873-entry userspace hash inventory.
  `tools/release/capture-installed-image.sh` reproduces the capture and
  `tools/release/verify-installed-image.py` gates it fail-closed.
- **The kbase GPU userspace is a hash-pinned release input**
  (`release/s10plus/gpu/`, `SHA256SUMS`), so a clean CI build ships the exact
  Mesa/wlroots bytes running on the phone instead of silently falling back to
  llvmpipe.
- **CI repair**: `gen-navdock-art.py` resolves its repository root from a build
  copy (`missing art /assets/button-left.png` was the v0.7.4-beta main failure),
  the A34 decon contract reads the active A67 bridge, the launcher input harness
  stubs `getElementById`, and the home cache version matches its manifest.
- **Honest limits unchanged**: satellite GNSS `BLOCKED_FIRMWARE`, fingerprint
  unlock not implemented, camera and cellular modem not working, charger/LPM
  cold-boot acceptance still an owner action.

## [v0.7.4-beta] - 2026-10-31 - *Release: working audio, near-complete GNSS, GTK/Flatpak apps and the PWNAGE-41000..44000 UI pass*

**This is the release where the S10+ speaker became owner-confirmed audible.**
It also ships the network-location repair, the PWNAGE-44000 Home/hardware UI
work, and the first fully green CI run on `main` since 2026-10-30.

### Audio — WORKING (owner-confirmed)

- **The speaker is audible on the handset.** The root cause was the CS35L41
  PLL reference: the device tree programs `ampclk=6.144 MHz`, but ABOX UAIF1
  clocks the amplifiers at **1.536 MHz** (16-bit stereo 48 kHz), so the
  protection DSP was locked to the wrong reference and never drove the
  speaker. Four register writes on both amps (`0x40`/`0x41`) fix it:
  `SP_RATE_CTRL 0x4804=0x1b`, `PLL_CLK_CTRL 0x2c04=0x370`,
  `AMP_DIG_VOL_CTRL 0x6000=0x8000`, `AMP_OUT_MUTE 0x2024=0x0`.
- **The fix persists across playback and reboot.** The old raw write was wiped
  by the driver's own `cs35l41_pcm_mute(1)` on `hw_free`. The durable path is
  the driver cache: `Left/Right Digital PCM Volume = 817` (maps to
  `DIG_VOL_CTRL=0x8000`, 0 dB) and `AMP Mute = Unmuted`, which
  `cs35l41_pcm_mute(0)` re-applies on every playback start.
  `nuxel-audio-route.sh` now sets those controls on route application.
- **New `nuxel-audio-warmup`** (`/usr/lib/nuxel/nuxel-audio-warmup`, with
  `nuxel-cs35l41-apply.sh` as its compatibility entry point) fixes the
  remaining swallow of the 366 ms `nuxel-pow.mp3` cue: it starts an inaudible
  8 s 48 kHz stream at volume 0.0, repairs the driver cache, applies the proven
  registers and waits for DAPM `SPEAKER=On` before the caller plays the real
  cue. It is wired into the sound cue (boot cue + volume keys), Settings →
  Test Audio (`AudioProvider.test_audio`) and the boot service drop-in
  `nuxel-boot-sound.service.d/20-warmup-keepalive.conf`.
- **Owner confirmations (2026-10-30, Notes title as the reply channel):**
  manual warm-up + POW `works` at 21:56Z, production volume cue `works` at
  21:58Z, Settings Test Audio `works` at 22:00Z, volume cue after a full
  reboot `works` at 22:05Z and the frozen helper build `works` at 22:06Z.
  Evidence: `out.md`, `/root/pwnage-40000/frozen-state/` on the device.
- **Volume policy raised to the owner-approved ceiling.** The 25 %
  low-volume bring-up cap is retired: ceiling **100 %**, first-boot default
  **50 %**, live sink 50 %, `max_dB = 0.0`. The bridge reports
  `volume_cap_percent=100`.
- **Honest limits.** The raw I2C writer (`/usr/local/bin/nuxel-cs35.py`) is a
  device-only deployment artifact and is deliberately **not** in a fresh
  image; `nuxel-audio-warmup` logs that the raw patch was not applied and uses
  the driver-cache 0 dB/unmute path. The PWNAGE-43000 variants (ABOX Sound
  Type SPEAKER, PCM Source DSP, 55 % volume) were measured **silent** and were
  rolled back to the known-good configuration — they are not claimed working.
- Microphone capture, wired headset and USB-C audio remain **NOT STARTED**.

### GNSS and location — ALMOST (network location working)

- **Real network location is verified live.** GeoClue 2.8.2 returned
  `51.4005, 5.47196 ±25000 m`, source `network_wifi`, after a full reboot.
  Two root causes were fixed:
  1. GeoClue queues `Manager.GetClient` until an **agent** is registered for
     the calling UID. The agent cannot live in the bridge's single-threaded
     D-Bus loop (`GetClient` deadlocks on the callback), so the new
     `nuxel-geoclue-agent.service` runs as the `nuxel-bridge` user, exports
     `org.freedesktop.GeoClue2.Agent`, authorizes only `org.nuxel.Bridge` and
     re-registers after a GeoClue restart.
  2. The Samsung 4.14 kernel denies `AF_INET` socket creation without
     `CAP_NET_RAW`; GeoIP/DNS needs it, so
     `geoclue.service.d/10-nuxel-network.conf` grants that single ambient
     capability to GeoClue only.
- **The bridge uses the real GeoClue API.** `DesktopId`,
  `RequestedAccuracyLevel` and the read-only `Location` property are accessed
  through `org.freedesktop.DBus.Properties` (there is no `GetLocation`
  method), the `(seconds, microseconds)` timestamp is parsed, and the client
  reconnects once after a provider restart.
- **The PWA side is truthful.** `pwa/nuxel-common/geolocation.js` rejects
  missing/NaN/out-of-range coordinates (never `0,0`), preserves a missing
  provider timestamp instead of substituting `Date.now()`, leaves unknown
  accuracy `null`, maps W3C options, and keeps one shared polling watch that
  stops every timer when the last watch is cleared or policy goes OFF.
  `maps-core.js`/`maps.js` distinguish GNSS, network and stale fixes; the
  location tile and top-bar indicator are source-aware.
- **`nuxel-gnss-diag.sh` and `configs/nuxel/gnss/gnss.json` are protocol-aware.**
  `/dev/ttyBCM` is Broadcom BBD/LHD RPC, **not** NMEA; stock `gpsd` cannot
  decode it. Stages are device node → module → firmware → vendor runtime →
  userspace → stream → fix, and the first failing stage is reported.
- **Still blocked:** satellite GNSS. The BCM4773 needs a compatible BBD
  sensor-hub patch (`bcm_sensorhub_a1.patch`) and the Android/Bionic
  `lhd`+`gpsd`+HIDL runtime; neither exists in the Nuxel rootfs. The verdict is
  `BLOCKED_FIRMWARE`, `gnss_fix=false`, `fix_supported=false`. **No satellite
  fix, coordinate, accuracy or satellite count is claimed.** An outdoor owner
  test (`docs/beta-finalization/manual-proof/13-gps.md`) remains.

### GTK applications — ALMOST

- The GTK4/libadwaita sources (dialer, messages, contacts, settings,
  permissions) build with `shell/nuxel-shell/meson.build`, and
  `shell/nuxel-home-native` provides the GTK/Python Home twin.
- The S10+ launcher is the WebKitGTK PWA (`nuxel-pwa-host`), not the GTK
  shell; the release image does not compile the GTK apps into `/usr/bin`.
- Dialer/messages remain limited by the modem: ModemManager finds no modem
  object on this port, so calls/SMS are unavailable and the apps report that
  honestly.
- `nuxel-statusbar.c` (cairo/Pango, layer-shell, empty input region) is now
  compiled into the image so a fullscreen native app keeps the Nuxel top strip.

### Flatpak applications — ALMOST

- The aarch64 Flatpak packages for Firefox, VLC, Signal and Stremio are
  installed, **but Flatpak cannot launch on this kernel**: `CONFIG_USER_NS=n`,
  so bubblewrap cannot create its user namespace.
- Truthful per-app wrappers now exist and are installed:
  `nuxel-flatpak-firefox` and `nuxel-flatpak-vlc` exec the genuine Fedora
  aarch64 RPMs; `nuxel-flatpak-signal` and `nuxel-flatpak-stremio` exit 2 with
  the `CONFIG_USER_NS=n` explanation instead of faking a launch.
- The registry (revision 8) registers all eight installed native applications
  (Firefox, VLC, Signal, Stremio, Archive Manager, Image Viewer, Document
  Viewer, System Monitor) with their real install paths and
  `shell/config/*.desktop` entries.

### PWNAGE-44000 — Home, hardware controls, gallery and file sharing

- **Home drag/reorder repaired.** One pointer state machine, primary-pointer
  ownership, pointer capture on the stable `#app-grid`, a full model snapshot
  (`_dragSnapshot`) taken before any render and restored on
  `pointercancel`/`lostpointercapture`, live hit-testing, edge-hover page
  switching, and a drop outside the grid that cancels instead of appending.
  Tap-to-launch still requires release over the same icon.
- **Notes and widgets.** One-based desktop mapping (schema-1 documents migrate
  losslessly), a real sticky Notes widget with add/remove/select/open,
  resize and long-press move, serialized saves through a revision queue, and
  `nuxel:notes-updated` synchronisation with an already-open Notes app.
- **15-entry power menu.** `tools/s10plus/a34/nuxel-button-fsm.h` now matches
  the configured JSON/OSD (Back, Forward, Stop, Reload launcher included);
  Recovery/Download remain refused with `NO_FLASH_INVARIANT`, and the reboot
  gate, cooldown, hourly cap and rollback-path checks are untouched.
- **Screenshot.** `tools/s10plus/a68/nuxel-screenshot.c` is compiled by the
  image builder to `/usr/lib/nuxel/nuxel-screenshot` (the path
  `nuxel-pwa-host` calls), captures through Wayland screencopy, and the host
  publishes a real PNG into `/home/nuxel/Gallery` before raising a toast.
- **Gallery thumbnails.** Server-side still generation
  (`ffmpeg` → `mpv` → GStreamer, argv + `shell=False` + hard timeouts) is
  cached by path/size/mtime and served by `storage.thumbnail`; the grid uses
  one shared `IntersectionObserver` instead of a `<video>` per cell.
- **Files and Bluetooth send.** Delegated listeners, `DocumentFragment`
  batches and stale-render tokens (measured 1000-entry p95 59.74 ms → 34.27
  ms), plus a Send flow over BlueZ `org.bluez.obex` ObjectPush1 with
  traversal/symlink/`>20 files`/`>512 MB` guards and honest completion states.
- **Flashlight.** One owner (`flashlight_provider.py`) writes the real
  `torch-sec1` brightness with a 60 s cap, explicit OFF, camera arbitration
  and thermal guard, reporting `NOT_SUPPORTED_ON_DEVICE`/`BLOCKED_CAMERA`/
  `THERMAL_LIMIT` instead of a fake ON.
- **Status truth.** Location, sound mode and compact USB (`file`/`term`/
  `chrg`) cells, a charging-only lightning bolt, and expanded Quick Settings
  for charging/external power, USB host, file transfer and live console.

### Build and CI — main is green again

- **`nuxel-boot-sound.service` gates on the live route state again.** The
  `v0.2.1` merge (`e68958d`) replaced `ConditionPathExists=/run/nuxel-audio-route.state`
  with the player asset alone, which broke the A40 contract assertion and kept
  the S10+ regression step red on every `main` run since 2026-10-30. The unit
  now carries the early state gate as well as the cue's own live
  `nuxel-audio-route.sh --check`.
- **Stale launcher contract corrected.** `test_launcher_contract.py` still
  looked for the retired per-drag `layoutBefore:`/`hiddenBefore:` fields; it
  now asserts the shipped `_dragSnapshot` model (layout, hidden set, cancel
  restore) so the test guards the code that exists instead of a previous
  implementation.
- **Registry drift fixed.** `apps.js` `NUXEL_REGISTRY_VERSION`,
  `manifest.json` `registry_version` and the canonical registry now agree at
  revision 8; the verifier's native-entry rule accepts an installed package
  with a real desktop entry instead of demanding a repository source tree for
  RPM/Flatpak applications.
- **Fresh images carry the new runtime.** The rootfs builder now installs
  `python3-dbus`/`python3-gobject` (the bridge and GeoClue agent import them
  unconditionally), `nuxel-audio-warmup`, `nuxel-cs35l41-apply.sh`, the
  8 s silence asset, the boot-sound warm-up drop-in, `nuxel-gps-status`,
  `nuxel-audio-status`, the eight desktop entries, the GeoClue agent unit and
  its `CAP_NET_RAW` drop-in, and enables the agent.
- **Verification:** local runs of the CI steps are green — libinput shim,
  A34, A33 touch quick gate, A40 (metrics + launcher contract), system
  indicators, A45 lockscreen indicators (Python + node), `pwnage30000`
  (21 passed), `pwnage44000` (full gate), app registry (0 problems),
  service graph (0 problems), boot-surface contract, A72 location/maps
  (30 passed), `pwnage42000` GNSS provider + geolocation shim, capability
  manifest (VALID), and `verify-installed-image.py` (PASS).
- **Whole-repo lockstep bump to `v0.7.4-beta`** across `VERSION`, device
  `APKBUILD`s, PWA/bridge manifests, bridge/notification/portal services,
  systemd pins, shell apps, OTA/VM tooling and documentation. Launcher cache:
  `v66-v074-release`.

## [v0.2.1] - 2026-10-30 - *Feature truth, confirmed Bluetooth and near-complete audio*

- **Bluetooth is confirmed working on the S10+.** `CONFIG_BT_HCIUART`/H4 plus
  `btattach -B /dev/ttySAC1 -P h4 -S 115200` register `hci0`; BlueZ reports the
  BCM4375 controller (`43:75:B1:00:1F:AC`) powered, and a 12-second
  `bluetoothctl scan on` discovers a peer. Settings exposes the real controller,
  rfkill, adapter and discovery state and supports bounded scan, list, pair,
  connect, disconnect, trust and remove; every action reports the actual BlueZ
  result. A specific headset/keyboard profile remains an owner check.
- **Bluetooth overlays are tri-state and truthful.** Quick Settings no longer
  defaults to OFF: `powered=true` shows ON, an explicit BlueZ false shows OFF,
  and a missing/unreadable provider field stays UNKNOWN. The tile names
  discovery and the concrete blocker when no adapter exists. The status bar and
  lockscreen add proof-only Bluetooth glyphs that light only for a powered
  adapter. The obsolete Settings paragraph claiming `CONFIG_BT_HCIUART` is not
  set has been removed.
- **Audio is almost complete.** The complete route is verified live: ABOX
  Calliope `MUB0`, both CS35L41 DSP1 protection images running, `ABOX RDMA1_EN=1`,
  the RDMA1→SPUS→SIFS1→UAIF1 crossbar, `Left/Right AMP PCM Gain=12/12`, the
  48 kHz `alsa_output.hw_0_1` default sink and an advancing `hw_ptr`. `pw-play`,
  the boot cue and Settings → Sound → Test Audio succeed. Physical audibility is
  still not owner-confirmed, so the API continues to report
  `audible=unverified`.
- **Wi-Fi boot/UI truth.** NetworkManager enables Wi-Fi after a normal boot and
  the helper verifies the readback; saved profiles autoconnect; a manual OFF is
  respected for the current session. Quick Settings separates radio ON from
  network connected, renders CHECKING/UNKNOWN while the bridge starts, and never
  converts a missing field to OFF.
- **Canonical feature documentation.** New `docs/features/README.md` records
  each function as `WORKING`, `ALMOST`, `PARTIAL`, `BLOCKED` or `NOT STARTED`
  with evidence anchors. The README readiness table, PWA manifest feature list,
  capability manifest and overlays now describe the same state.
- **Overlay/application limits documented honestly.** Camera capture, GNSS,
  cellular modem, external display and microphone/headset/USB-C audio remain
  blocked or unstarted; the UI reports the concrete blocker instead of a
  placeholder success.
- **Whole-repo lockstep bump to `v0.2.1`** across `VERSION`, device
  `APKBUILD`s, PWA/bridge manifests, service/version pins, shell apps, OTA/VM
  tooling and documentation. Launcher cache: `v58-p021-bluetooth`.
- **Verification:** Wi-Fi/Bluetooth Quick Settings mapper, status-bar and
  lockscreen indicator suites; system-indicator payload tests; PWNAGE-37000
  Bluetooth/audio and PWNAGE-40000 audio persistence suites; capability-manifest
  validation; and the A43 source-contract version lockstep.

## [v0.7.3-beta] - 2026-10-30 - *Release: PWNAGE-37000/38000 boot, Wi-Fi, audio and exact image parity*

- **PWNAGE-37000 Butterscotch.** Cold boot dropped from 1 min 22.5 s to
  58.9 s and `multi-user.target` from 1 min 18.1 s to 17.5 s: the ABOX
  firmware-reload unit no longer blocks the UI target, `nuxel-wayland` stops
  deterministically in 8 s instead of ~46 s in `final-sigterm`, and
  `nuxel-wifi.service` no longer serialises behind NetworkManager autoconnect.
  With the radio disabled by the owner, the boot script leaves it disabled.
- **PWNAGE-38000 audio.** The bridge, sound cue and Settings UI now share the
  real PipeWire default sink, and the S10+ static sink plus graph clock run at
  48 kHz — RDMA1 returns EIO and stalls `hw_ptr` at 44.1 kHz on this unit. The
  new Audio Settings **Test Audio** action plays `nuxel-pow.mp3` at a bounded
  volume and reports `audible=unverified` honestly. The ABOX Calliope
  core-firmware reload runs at boot with bounded, verified PM cycles.
- **PWNAGE-38000 first light.** `boot/initramfs/init.sh` never paints the A16
  diagnostic splash when the first-light asset is absent, and
  `tools/s10plus/a27/repack-splashfix.sh` packs the animation's frame 0 back
  into the ramdisk, so the first lit frame is the real boot animation.
- **PWNAGE-34000 connection modes.** Lockscreen transport/file-transfer
  indicators, the Charging/File Transfer selector and the safe USB state
  machine ship in the launcher and bridge.
- **Exact installed-image parity.** `release/s10plus/` was re-captured from the
  live handset on 2026-10-30: the boot image is the complete BOOT partition
  (`6e998acf…`, 57,671,680 bytes) and the userspace inventory covers 4,238
  entries. `tools/release/verify-installed-image.py` gates the release on those
  bytes; `tools/package-release.sh` now derives the published hashes from the
  manifest instead of hard-coding the retired A27 capture.
- **Whole-repo lockstep bump to `v0.7.3-beta`** across `VERSION`, device
  `APKBUILD`s, PWA/bridge manifests, service/version pins, shell apps, OTA/VM
  tooling and documentation. Launcher cache: `v56-v073-release`.
- **Verification:** the preload-cinema, connection-mode, PWNAGE-37000/38000,
  A69/A72/A80 pytest suites, the lockscreen/keyboard/indicator JS suites, the
  touch and A40 gates pass locally (the `/proc`-dependent preload tests are
  Linux-only and were run with a Linux-compatible temp path). The GitHub
  workflow rebuilds the S10+ image set from this merged commit and publishes
  the captured phone bytes alongside it.

## [v0.7.2-beta] - 2026-10-28 - *Release: PWNAGE-31000..36000 UI reliability + S10+ hardware fixes*

- **PWNAGE-31000 preload cinema.** The supplied 1080x1920 clip plays over the
  real lockscreen only after the wayland/web/display readiness gates pass.
  Startup services continue concurrently; a one-shot marker, a bounded
  `max_display`/`hard_timeout`, a 15 s fail-open cover and a `FALLBACK` receipt
  prevent a decoder failure, stale state or a later boot from blocking unlock.
- **PWNAGE-32000 keyboard, navigation and battery.** The intended
  grey/black/white keyboard is restored, including haptics and contenteditable
  fields; Back/Home/Recents work outside the browser; the lower screen band is
  a valid unlock surface; charger/LPM boots explain the missing touch device;
  battery 100%→0% flicker is debounced in both lockscreen and status bar.
- **PWNAGE-33000 app resurrection.** Contacts, Messages and Phone now launch
  through repaired native registration. Camera/Browser/Weather keep the system
  top bar and navigation. Files has a real breadcrumbed explorer with CRUD,
  copy/move, ZIP and upload; Mail gains settings and compact folder navigation;
  Photos is Gallery with playback; Recorder writes a 16-bit PCM WAV under the
  user home; Nuxtore keeps the empty-store state; desktop/drawer icons share
  one canonical set; the standard home folders and canonical console banner are
  installed.
- **PWNAGE-34000 connection modes.** The dock/navigation icons render through a
  deterministic path; serial, USB and WLAN consoles each show a live indicator;
  a file-transfer indicator reflects the real mode; the lockscreen
  Charging/File Transfer selector is usable without unlocking; the storage
  state machine refuses unsafe raw exports and preserves recovery transports.
- **PWNAGE-35000 Buttersmooth.** Idle lockscreen filters and redundant polling
  are removed, input/render work is bounded, global Back now follows app
  lifecycle before returning Home, reboot is bounded, and Wi-Fi startup,
  autoconnect and quick-settings actions use readiness-aware ordering.
- **PWNAGE-36000 S10+ reflash fixes.** The ABOX boot-done hard-IRQ panic is
  patched (`kernel/s10plus/patches/0004-nuxel-abox-boot-done-and-bt-hciuart.patch`).
  HCIUART/H4 plus `btattach` create `hci0` and pass a peer scan; RDMA1 audio
  routing produces advancing playback; charger/LPM recovery and early device
  permissions are installed; GPS remains `BLOCKED_FIRMWARE`; boot capture
  tooling is included.
- **Terminal.** New `nuxel-zsh` package with four prompt themes, validated
  system/per-user configuration, `nuxel-theme`, the canonical `/etc/banner`,
  nested/non-interactive suppression and rollback. Bash and recovery access are
  preserved; the default shell changes only with `--set-shell`.
- **Whole-repo lockstep bump to `v0.7.2-beta`** across `VERSION`, device
  `APKBUILD`s, PWA/bridge manifests, service/version pins, shell apps, OTA/VM
  tooling, release provenance and documentation. Launcher cache namespace:
  `v54-v072-release`.
- **Verification:** the PWNAGE-31000/33000 pytest suites, the zsh suite, the
  lockscreen/keyboard/navigation JS suites, the S10 hardware-fix checks and
  `tools/beta/run-all-tests.sh` were run locally. The GitHub release workflow
  rebuilds the S10+ image set from this exact merged commit. Physical
  touch/haptic/microphone and laptop-side file-transfer acceptance remain the
  owner's tests.

## [v0.7.1-beta] - 2026-10-27 - *Release: PWNAGE-30000 application suite + live USB deployment*

- **PWNAGE-30000 application suite.** Calendar, Clock, Contacts, Files, Mail,
  Notes, Weather, Gallery, Recorder and Nuxtore now have real, durable flows.
  Calendar/Notes/Contacts use an in-process, atomic file-backed store instead of
  the non-existent `CaldavList`/`StorageListDir`/`MailImapList` D-Bus methods;
  Files is a traversal-safe browser with CRUD, copy/move, ZIP and upload;
  Clock tabs switch; Weather uses live Open-Meteo; Gallery seeds real PNGs;
  Recorder writes a real 16-bit PCM WAV; Mail performs TLS-only IMAP/SMTP
  discovery and connection tests without storing passwords.
- **Shared theme, haptics and widgets.** New `pwa/nuxel-common/theme.css`,
  `theme.js` and `haptics.js` provide Nuxel Grove (default) / Test Theme,
  immediate same-origin theme propagation and the haptics FIFO client.
  `pwa/nuxel-home/js/widgets.js` adds a per-desktop widget registry and the
  Notes widget; the desktop-2 isolation test covers it.
- **Live USB deployment completed on the connected S10+.** The framed/
  acknowledged Live Console transport staged 43 files into
  `/usr/share/nuxel` and `/usr/lib/nuxel`, verified every target by SHA-256,
  installed atomically and re-ran the coalesced service restarts and health
  checks. A second 18-file pass pinned `v0.7.1-beta`, updated the bridge/
  notification/portal units and applied the PWA server ownership fix. Installed
  bytes match the repository; no partition or kernel flash was performed.
- **PWA server ownership race fixed.** `nuxel-web.service` is the single owner
  of `127.0.0.1:8000`. The launcher session's development fallback now binds
  `127.0.0.1:8001`, and `nuxel-wayland.service` is ordered after
  `nuxel-web.service`. A `nuxel-web` restart can no longer fail with
  `OSError: [Errno 98] Address already in use` because the session fallback
  already holds the port.
- **Launcher cache `v49-v071-release`** with `a81` cache-busters for the theme,
  haptics, widgets, launcher, home-settings, touch-keyboard, status-bar and
  `app.js` assets.
- **Whole-repo lockstep bump to `v0.7.1-beta`** across `VERSION`, device
  `APKBUILD`s, PWA/bridge manifests, services and systemd environment pins,
  shell apps, OTA/VM tooling, captured-image provenance and release docs.
- **Verification:** the PWNAGE-30000 pytest suite, the core-app suite, the
  theme/haptics/widgets/WAV JS tests, the live-tool offline subset and
  `tools/verify-pwa-assets.sh` were run locally; the deploy transaction
  recorded 43/43 changed files with zero rollbacks and two passing health
  checks. The full repository-wide gate still reports the pre-existing
  infrastructure-group failures documented in the release notes. Physical
  touch-driven app acceptance remains the owner's test.

## [v0.7.0-beta] - 2026-10-27 - *Release: Tri-Link consoles, real hardware providers, GPS/Maps truth*

- **25000 — Live Console++.** The serial Live Console keeps its exclusive lock,
  framed command transport, verified output and recovery path while the
  launcher gains the indicator truth that a real USB data link is required.
- **26000 — Tri-Link.** Adds explicit `serial`, `wlan`, `usb` and `auto`
  transports, pinned Ed25519 host-key verification, public-key SSH, SHA-256
  verified put/get, exit-code preservation and a cross-transport deployment
  guard. Wi-Fi SSH is physically verified; USB-NCM remains an honest
  `BLOCKED_KERNEL_PANIC` (teardown panics this 4.14.253 kernel).
- **27000 — GPS/GNSS truth.** Location keeps distinct provider-unavailable,
  disabled, searching, no-fix, stale-fix and fresh-fix states. Maps consumes
  the canonical location provider; pins and cached coordinates are never
  presented as a GNSS fix.
- **28000 — Tri-Link UI.** The Applications drawer registers
  `org.nuxel.LiveConsole`, `org.nuxel.USBSSHConsole` and
  `org.nuxel.WiFiSSHConsole` exactly once, with real launch handlers and the
  unlock-to-Home state-machine fix.
- **29000 — hardware providers.** Settings gains Bluetooth, Location/GPS,
  Audio and Displays pages backed by the same authoritative providers as Quick
  Settings. Audio uses the real ALSA inventory and a numid-based low-volume
  mixer control (`HPOUT1 Digital Volume`) so status returns in <0.1 s instead
  of hanging in the MADERA name-based sget path; Bluetooth power uses `rfkill`
  + `bluetooth.service`; Displays reports the missing DRM layer instead of
  inventing a monitor.
- **Corrected Bluetooth blocker.** The owner-supplied BCM4375 HCD is present
  and checksum-verified, but the running 4.14.253 kernel was built with
  `CONFIG_BT_HCIUART` **not set**. `bcm43xx_bluetooth` is only the power/rfkill
  driver, so no HCI transport can register `hci0`; scanning cannot return
  devices until a scoped kernel rebuild. The provider now reports
  `BLOCKED_KERNEL` with that exact evidence, not a stale firmware-only error.
- **Remaining hardware blockers, stated plainly:** GNSS firmware/reader is
  absent; the MADERA `HPOUT1 Digital` unmute path wedges in kernel D-state;
  USB-C HDMI needs `CONFIG_DRM` + a Type-C DP Alt Mode stack. No fake device,
  fix, monitor or audible-sound claim is made.
- **Release/tooling fixes.** The live-deploy plan now covers every new console,
  Settings, Maps, bridge-provider and diagnostics file and explicitly names
  repository-only tests/backups plus image-managed orientation/metrics sources.
  The reboot policy now refuses repeated reasons/diagnostics **before** issuing
  a reboot, and its offline evidence-directory/thread handling was repaired.
- **Whole-repo lockstep bump to `v0.7.0-beta`** across `VERSION`, APKBUILDs,
  PWA/bridge manifests, service/version pins, shell apps, OTA/VM tooling,
  launcher cache namespace (`v48-v070-release`) and release docs.
- **Verification:** `tests/` 56 passed; `tools/beta/live/tests` 187 passed;
  the bridge hardware/app suites, A34 touch suite, A40 launcher suite, A45
  lockscreen/unlock tests and the packages/registry checks were run locally.
  The GitHub workflow rebuilds the S10+ image set from this same commit.

## [v0.6.7-beta] - 2026-10-26 - *Release: green release gate + transactional Live Console deploy*

- **The red release gate from the last `main` run is fixed.** The
  v0.6.6-beta run failed in
  `tools/s10plus/a45/test-lockscreen-indicators.py`: GCC's
  `-Werror=format-truncation` rejected `ind_pid_holds_tty()` and the indicator
  path buffers in BOTH native host copies. The paths are now sized for the
  worst case (root + a 255-byte dirent + the `/state`/`/online` suffix) and
  truncation is checked before use. Both `a33` and `a45` sources compile clean
  under `-Wall -Wextra -Werror`; the release-gate compile no longer depends on
  the host compiler's warning heuristics.
- **A77 USB-detach truth ships in this release.** After a real cable pull the
  cyan PC penguin and the amber Live Console penguin now clear. The measured
  detach log shows this kernel leaves `typec/port0/data_role` and the UDC
  `state` stale at `host [device]` / `configured`, so A77 adds two independent
  detach signals to both truth providers: a non-connected UDC
  `current_speed` (`UNKNOWN`) and wired VBUS `online=0`. Wireless charging is
  excluded; absent signals stay neutral. `live_console.active` follows the
  corrected data link; the console daemon is never killed to hide the icon.
- **Live Console deploys are transactional.** `declared_reload` and
  `systemctl restart` now run once per deploy group instead of once per file;
  a failed group rolls its files back and re-runs the coalesced activation
  plan. Large payloads use an acknowledged block transfer with a bounded
  retry/rewind and the proven frame-per-chunk path as fallback. Offline
  coverage is in `tools/beta/live/tests/test_live_reload_and_transport.py`;
  the protocol is documented in
  `docs/beta-finalization/live/TRANSACTION-RELOAD-AND-BLOCK-TRANSPORT.md`.
- **Release visibility.** The workflow still publishes the beta as GitHub's
  **Latest** release (`--latest`), which is what puts it in the repository
  sidebar; the tag and title keep the `-beta` suffix.
- **Whole-repo lockstep bump to `v0.6.7-beta`** across `VERSION`, device
  `APKBUILD`s, PWA/bridge manifests, services and systemd `Environment=` pins,
  shell apps, OTA/VM tooling and release docs.
- **Release status:** all offline gates that the release workflow runs were
  executed locally before the tag; the workflow then builds the S10+ image set
  from the merged commit and publishes it. Hardware acceptance remains
  pending (see `docs/releases/v0.6.7-beta.md`).

## [v0.6.6-beta] - 2026-10-26 - *Unreleased: release workflow failed; superseded by v0.6.7-beta*

- **Ghost PC / Live Console penguins fixed.** After connecting to a PC and
  physically unplugging, the cyan PC penguin and the amber Live Console penguin
  now clear. Root cause proven from the phone's own detach log: on this
  SM-G975F 4.14.253 kernel `typec/port0/data_role` stays `host [device]` and
  `udc/10c00000.dwc3/state` stays `configured` after a real cable pull, so the
  A73/A74 Type-C veto could never fire. A77 adds two independent, safe detach
  signals to both truth providers: a readable non-connected UDC
  `current_speed` (`UNKNOWN`) and wired VBUS `online=0`. Wireless charging is
  excluded; absent signals stay neutral. Charging remains independent.
- **Live Console follows the corrected data link.** `live_console.active` is
  gated by `usb_data.pc_connected`, so one detach clears both icons in the same
  read; the console daemon is never killed to hide the icon. The indicator API
  now also reports `usb_data.vbus_present` and `usb_data.udc_speeds`.
- **Launcher cache `v46-a77-usb-detach`** with `a77.1` cache-busters, because
  `js/lockscreen-indicators.js`, `index.html`, the manifest and `sw.js` all
  changed. A v44 cache must not survive this release.
- **Release visibility fixed.** The release workflow now publishes the built
  beta as a normal release and explicitly marks it **Latest**, instead of
  publishing only a prerelease. Prereleases cannot be GitHub's "Latest
  release", which is why the sidebar still showed v0.6.0-beta while v0.6.3 and
  v0.6.5 were visible only on the Releases page. The tag/title still carry the
  `-beta` suffix and the notes state the beta status.
- **Whole-repo lockstep bump to `v0.6.6-beta`** across `VERSION`, device
  `APKBUILD`s, PWA/bridge manifests, services and systemd `Environment=` pins,
  shell apps, OTA/VM tooling, the animated-home `metainfo.xml` and release docs.
- **Installed-phone capture refreshed.** `release/s10plus/` now carries the
  SHA-256 inventory of the userspace actually running after the A77 live
  deployment (2,959 entries) plus the re-verified byte-exact installed BOOT
  image. The workflow publishes these with the CI-built image set.

## [v0.6.5-beta] - 2026-10-26 - *Released: A76 whole-repo lockstep + green release gate*

- Whole-repo lockstep bump to `v0.6.5-beta`: the `VERSION` file already said
  `v0.6.5-beta`, but the device `APKBUILD`s, PWA/bridge manifests, bridge,
  portal and notifications hosts, systemd `Environment=` pins, shell apps,
  OTA/VM tooling and Home `metainfo.xml` were still pinned to `0.6.3-beta`.
  `pwa/nuxel-common/bridge-version.json` `host_version` now agrees with the
  installed `NUXEL_BRIDGE_VERSION` pins, which `verify-app-registry.py` checks.
- Release gate repair — the reason every `main` release run went red:
  `tools/s10plus/a43/test-a43-source.py` and
  `tools/s10plus/a34/tests/test-qs-gesture.js` hard-coded `0.6.3-beta`, so the
  A43 source contract failed the moment `VERSION` moved. Both now derive the
  expected version from `VERSION`, so a future bump cannot break CI again.
  `tools/s10plus/a34/test-decon-presentation-contract.py` also asserted a
  pre-A65 brace layout; it now asserts the real invariant (every *changed*
  frame is committed) instead of one historical `else {` arrangement.
- Launcher cache advanced to `v44-a76-lockstep` (`sw.js` + manifest
  `nuxel.cache_version`) because `home-settings.js`, `status-bar.js` and
  `bridge.js` changed; a v43 cache must not survive this release.
- Radio/privacy truth: the PWA bridge no longer answers
  `permissions.request`, `network.wifi-*`, `bluetooth.*` or `location.*` with
  the development mock-success fallback — an unavailable provider now returns
  an explicit `offline` error. The bridge also bounds `RequestScan` to 5 s so a
  recovering radio cannot block the shared D-Bus handler, and grant loading
  ignores malformed/boolean/policy files instead of crashing at startup.
- Release path unchanged: the workflow builds `s10plus` on the merged `main`
  commit, verifies every gate, creates the annotated `v0.6.5-beta` tag and
  publishes the prerelease, including the captured installed-phone boot image.

## [v0.6.5-beta] - 2026-10-23 - *Operation Penguin Hyperfix 14000 (interim, unreleased)*

- A65-01: installed glib-networking (GnuTLS GIO backend) on the S10+ and added it
  to the Fedora rootfs build + essential-package manifest, so WebKitGTK/libpsoup3
  now performs real HTTPS with certificate verification (google.nl/example.org
  load; badssl rejected). Root cause: package was missing -> `GDummyTlsBackend`.
- A65-11: Calculator no longer evaluates while typing; result updates only on Equals.
- A65-08/15: native browser toolbar made compact/responsive and the redundant GTK
  titlebar removed; native camera made undecorated.
- A65-12/13: Camera PWA and native camera show concise status, a Retry action and a
  collapsible Technical diagnostics panel; native camera gained an explicit Close.
- A65-02/09: verified Wi-Fi and battery reporting are truthful end-to-end (live
  NM state 100/connectivity 4; battery 100%/Full) and deployed bytes match repo.
- A65-10: seven rotation modes remain selectable; sensor auto-rotation is
  BLOCKED_HARDWARE (BCM4773 exposes no IIO accelerometer channels on this kernel).
- Documentation and rollback runbook under `docs/a65-hyperfix-14000/`.

## [v0.6.4-beta] - 2026-10-23 - *Penguin launcher resurrection*

- Emergency UI-only repair: restored the on-device `launcher.css` bytes
  (`9d56a005…`, 12764 B) after the A63 partial deploy left it 0-byte, which
  broke the Home grid, app-icon scaling, status bar and bottom dock. No
  kernel/partition changes, no reboot, no factory reset.
- Hot-reloaded the WebKit launcher over the USB Live Console via the
  `/run/nuxel-pwa-host.cmd` control FIFO and recovered the blanked panel
  backlight (`bl_power` 4 -> 0).
- Added the A64 safety baseline, visual diagnosis, change map, test receipts,
  physical pass matrix and rollback runbook under
  `docs/a64-launcher-resurrection/`.

## [v0.6.3-beta] — 2026-10-23 — *Release ships the exact installed S10+ image*

- The GitHub release now publishes `nuxel-installed-s10plus-boot.img.gz`, the
  byte-exact A27 BOOT image read back from the owner's SM-G975F
  (`48ad61afa91b6fe50278443ecae0695724f706a80de383e0acb021d030620cea`,
  51,605,504 bytes), plus a hash inventory of the installed userspace and
  `INSTALLED-IMAGES.json` provenance.
- `tools/release/verify-installed-image.py` gates publication on the gzip
  stream, v1 `ANDROID!` header, raw arm64 kernel, load addresses and
  kernel/ramdisk hashes. The CI-built A25 image remains in the device archive
  but is explicitly labelled a source rebuild, not the installed image.
- Fixed the Fedora `-Werror=unused-result` build failure in
  `services/nuxel-metrics/nuxel-metricsd.c` that turned the previous `main`
  release run red.
- Aligned the A40 offline gates with the shipped sources (Back long-press
  threshold, display-off/lockscreen pause, backgrounded-app polling) and made
  the Home PWA cache version match `sw.js` (`v33-a59-rescue`).
- Marked the committed Toybox interpreter and asset tools executable so a clean
  checkout can build the shared initramfs.

## [v0.6.3-beta] — 2026-10-20 — *S10+ connectivity UI and beta release wiring*

- Restored the background layer's visibility for the four-shortcut dock and fixed
  responsive artwork sizing while preserving BG1/BG2 selection (BG2 default).
- Home gesture threshold and compositor-friendly shade/drawer/page transitions;
  prevent WebKit gesture zoom on the Home document, not on browser webpages.
- NetworkManager-backed Settings tab: Wi-Fi status, scan, radio power, D-Bus
  connection activation, and disconnect. No separate supplicant is launched;
  credentials are passed to NetworkManager and never written to command argv.
- Existing Nuxel Browser remains a WebKit page viewer with external navigation
  opt-in; websites that forbid iframe embedding still require a native top-level
  WebKit browser integration. No physical HTTPS browsing is claimed.
- Release workflow builds verified Fedora ARM64 S10+ artifacts on a main-branch
  VERSION bump or explicit version tag, and attempts annotated tag plus GitHub
  prerelease publication after the full artifact gate passes.
- **Not hardware verified:** actual Broadcom Wi-Fi association/internet, speaker,
  camera, Bluetooth, NFC, GNSS or S10+ image boot. `final.md` tasks are tracked
  as independent evidence gates, not all declared production-complete.

## [v0.6.1-beta] — 2026-10-20 — *haptic feedback, triple-button support and live A40 system monitor; whole-repo patch bump*

- **Whole-repo version bump to `v0.6.1-beta`.** `VERSION`, the device `APKBUILD`s
  (s10plus, g7power, google-pixel-10-pro-xl), PWA/bridge manifests
  (`package.json`, `manifest.json` + `pwa_version`, `bridge-version.json` host
  version), shell apps (Home metainfo / About Phone strings), bridge/notification/portal
  services, the OTA builder and VM tooling all move in lockstep. The PWA protocol pin
  (`NUXEL_BRIDGE_VERSION = '1'`) is intentionally left unchanged — only the host
  *implementation* version moves; historical changelog entries are preserved untouched.
- **Haptic feedback (A38).** Staged haptic patterns with distinct tap/scroll/long-press
  intensities and durations, a single `nuxel-haptics` writer unit, per-user intensity
  preferences and an on-device Haptics control surface. Intensity is reported honestly
  and falls back to unsupported rather than fabricating an amplitude the motor cannot do.
- **Triple-button support (A38).** Button handling extended beyond the previous two-button
  model so a third button state is wired through the existing input -> UI path, with the
  Bixby/shortcut default action preserved as the Terminal.
- **Live A40 system monitor.** `services/nuxel-metrics` (AArch64 `nuxel-metricsd`) reports
  CPU (`/proc/stat` deltas), RAM (`MemAvailable`), GPU (documented Mali node when exposed)
  and shared GPU memory that is reported unavailable rather than invented. Deployed via the
  socket-activated metrics service through the A40 live payload; device values remain
  UNVERIFIED on the phone until a Milestone A live deployment completes.
- **S10+ release image unchanged in build method.** The GitHub Actions `s10plus` job still
  compiles the current A34 TOUCHDOWN userspace from repo sources inside a Fedora 43 arm64
  container, embeds the repo-source initramfs in a RAW arm64 kernel Image (never Image.gz —
  S-Boot executes a gzip payload as code) and packs it into the legacy v1 boot.img with the
  merged board DTB. CI checks out this same source tree, so it reproduces exactly what ships.
- **Documentation sync.** README changelog headers, "What's new" section, release-tag link and
  CHANGELOG all reflect `v0.6.1-beta`; readiness percentages are carried forward from v0.6.0-beta
  unchanged (no new hardware verification landed in this patch — see honesty note below).

**Honesty about what is verified.** The haptic patterns, triple-button wiring and the A40
monitor are software staged in this release but have **not yet been exercised on physical
hardware**; they land on the phone through the A40 live payload pending a Milestone A
deployment. The CI build reproduces the committed sources bit-for-bit; nothing about the boot
chain, initramfs embedding or A34 userspace compile changed in this patch.

---

## [v0.6.0-beta] — 2026-10-19 — *touchscreen works: v0.5.2-beta live on the handset, image built exactly as shipped*

- **Touchscreen works.** The Operation Touchable A34 TOUCHDOWN pass (A34 Wayland
  framebuffer `bl_power=4` screen-off path + decon/frame-commit contract tests)
  that landed in v0.5.2-beta is the current, working state: real finger contacts
  reach evdev -> libinput -> phoc -> WebKit and taps are delivered. This release
  ships that exact runtime — no silent rollback to an older userspace.
- **The S10+ release image now builds exactly what runs on the phone.** The GitHub
  Actions `s10plus` job compiles the current A34 TOUCHDOWN userspace from repo
  sources inside a Fedora 43 arm64 container (`nuxel-wl-fb`, `nuxel-button-manager`,
  `nuxel-pwa-host`, libinput shim, `nuxel-wl-snapshot`) and embeds the repo-source
  initramfs in a RAW arm64 kernel Image (never Image.gz — S-Boot executes a gzip
  payload as code), packed into the legacy v1 boot.img with the merged board DTB.
  No developer-only `build/out/s10plus/a32` tree is copied; CI reproduces the
  handset bit-for-bit.
- **Whole-repo version bump to `v0.6.0-beta`.** `VERSION`, the device `APKBUILD`s
  (s10plus, g7power, google-pixel-10-pro-xl), PWA/bridge manifests
  (`package.json`, `manifest.json` + `pwa_version`/`cache_version`,
  `bridge-version.json` host version), shell apps (`meson.build`, Home metainfo,
  About Phone strings), bridge/notification/portal services, the OTA builder and
  VM tooling all move in lockstep. The PWA protocol pin (`NUXEL_BRIDGE_VERSION =
  '1'`) is intentionally left unchanged — only the host *implementation* version
  moves; historical changelog entries are preserved untouched.

---

## [v0.5.2-beta] — 2026-10-18 — *interaction and reproducible release candidate*

- Added explicit launcher application lifecycle states and common surface cleanup;
  failed PWA loads remain visible and escapable.
- Repaired Terminal Shift, symbols and Backspace history behavior while retaining
  the real PTY host bridge and `term_close_window()` lifecycle.
- Staged the existing Stevia keyboard configuration/applier/user units into the
  S10+ Fedora image and made the rootfs verifier gate current launcher/Terminal
  assets.
- Normalized release tags to exactly one leading `v`, rejected tag/`VERSION`
  mismatches, and pinned build, packaging and release creation to one source SHA.
- Added the v0.5.2 finalization evidence set. The A34 real-finger app launches
  remain proven; the longer owner navigation/keyboard sequence is explicitly
  still `NEEDS_OWNER_TEST` because this session could not open the USB console.

## [v0.5.1-alpha] — 2026-10-18 — *current-state cleanup + reproducible A34 image*

**The S10+ image chain is now reproducible from a clean checkout.** The release
workflow used to copy `build/out/s10plus/a32/*` binaries that only existed on a
developer machine, so a fresh CI run could not build the userspace the handset is
actually running. The Fedora 43 arm64 rootfs builder now compiles the **current
A34 TOUCHDOWN userspace from repository sources inside the container**:

- `nuxel-wl-fb` (A34 display bridge, `bl_power=4` screen-off path),
- `nuxel-button-manager` (A34 `SYN_REPORT` touch translation, 11-entry power
  menu with **Cancel first**, deferred Bixby cancelled by Power),
- `nuxel-pwa-host` (current terminal-surface close + host-action fixes),
- `libnuxel-libinput-path.so` (capability-based shim for the 4.14/udevd-less
  kernel), and
- `nuxel-wl-snapshot` (current screencopy diagnostic).

`tools/s10plus/verify-fedora-phone-rootfs.py` now rejects an image that lacks any
of those binaries or the current `button-fsm.json` / `reboot-gate.json` configs,
and the workflow runs the A34 and A33 touch regression suites before packaging.

**Current hardware truth on the S10+ (SM-G975F):**

- Nuxel boots: S-Boot -> raw arm64 `Image` with embedded initramfs -> Fedora 43
  ext4 rootfs -> systemd 258 PID 1 -> service graph `running`.
- The display path works: boot animation, Wayland screencopy bridge, launcher,
  single framebuffer owner.
- **The touchscreen works**: real finger contacts reach evdev, libinput, phoc and
  WebKit (`pointerdown`/`touchstart`). Touch coordinates and gestures are
  delivered.
- **Clickable interaction is still not signed off.** Taps are delivered, but
  reliable in-UI clicking/navigation is the remaining open owner test.
- **Sound should work but is not proven on the handset.** The ALSA/UCM routing
  and diagnostics are present and VM audio is proven, but the phone's audio
  cannot be exercised through the UI until clicking works reliably.

**Repository cleanup.** Removed the legacy top-level mission notes and scratch
captures (`yolo*.md`, `task*.md`, `35b.ms`, `ad.md`, `fb.md`, `heim*.md`,
`.ocean.dtb/.dts`, `report-workspace-context.md`), the obsolete `finish/` and
`finish2/` trees, the duplicate/stale flash guides, and the superseded
`S10PLUS-*` progress notes. Only the canonical currently-flashed image set is
kept under `build/out/` locally (S10+ BOOT + rootfs, G7 Power lk2nd + BOOT +
rootfs); all older candidate images and kernel build trees were deleted.

**Version bump to `v0.5.1-alpha`** across `VERSION`, the device `APKBUILD`s,
PWA/bridge manifests, services, shell apps, VM tooling, current docs and the OTA
builder.

---

## [v0.5.0-beta-rc1] — 2026-10-17 — *live service-graph repair + device evidence (task2 continued)*

**Version still unchanged:** same rationale as above; this pass repairs the live service graph and
timekeeping rather than adding feature surface.

* **Service graph brought to `systemctl is-system-running` = `running` with 0 failed units.** The
  hardened units for `nuxel-bridge`, `nuxel-http-bridge`, `nuxel-notifications` and `nuxel-portal`
  depended on identities/directories that had never been provisioned on the device.
  - Added idempotent `tools/s10plus/a33/nuxel-provision-services.sh` (users `nuxel-bridge`,
    `nuxel-notifications`; dirs `/var/lib/nuxel/permissions`, `/var/log/nuxel`).
  - Installed `python3-dbus`, `python3-gobject`, `python3-gobject-base`, `python3-cairo` on the
    phone (aarch64 Fedora 43 RPMs, verified over the console, `rpm -i`).
  - `services/nuxel-bridge/src/bridge.py`: replaced the non-existent `dbus.service.property` with a
    real `org.freedesktop.DBus.Properties` Get/GetAll implementation.
  - `org.nuxel.Bridge.conf`: removed the invalid `<limit name="log_level">info</limit>` that made
    dbus-daemon reject the whole policy file; added `nuxel-bridge` own-name policy. Added
    `nuxel-notifications` own-name policy to `org.nuxel.Notifications.conf`.
  - `nuxel-http-bridge.service` runs as root: the Samsung 4.14 vendor `ncm` module denies
    AF_INET/AF_INET6 socket creation to non-root UIDs (kernel limitation, documented).
* **Time/RTC repaired.** Device clock was ~1 month behind (`Sep 15`); set to real time
  (`date -s`), `hwclock -w -u`, timezone `Europe/Amsterdam` via `/etc/localtime`.
* **Reboot defect found + fixed.** `systemctl reboot` hung on logind D-Bus activation (boot_id
  unchanged). Default `--reboot-cmd` in `nuxel-live-reboot-verify.py` is now
  `systemctl reboot --force` (still a normal, non-recovery reboot).
* **Touch pipeline diagnosed.** `sec_touchscreen` (event2) -> phoc/libinput (phoc holds
  event2/event4) all present on a non-charger boot; real-finger proof remains `NEEDS_OWNER_TEST`.
* **Bounded soak sample** (two samples, 60 s apart): no reboot, 0 failed units, single fb owner,
  launcher 200, no unbounded RSS/CPU growth (preliminary, not the 8 h tier).
* Evidence: `docs/beta-finalization/live/{BASELINE-CAPTURE.md,DEPLOYMENTS.md}` and
  `docs/beta-finalization/live/evidence/{baseline,deploy,reboot-verify}-20261017T*`.

---

## [v0.5.0-beta-rc1] — 2026-10-16 — *live deployment cycle (task2)*

**Version unchanged on purpose:** this cycle does not add a new feature surface, it moves what was
already written onto the physical handset. The identifier stays `v0.5.0-beta-rc1` (no silent
renumber); the release engineering that justifies `-rc1` is unchanged, and the Beta verdict is still
`BETA_CANDIDATE_PENDING_HARDWARE_PROOF`.

**Landed on the phone (S10+ `beyond2lte`, from host `dextronux`):**

* **Root fix.** The deploy plan now resolves onto `/usr/share/nuxel` — the root the handset actually
  serves — instead of `/home/nuxel/nuxel`, which does not exist on the device. 440/624 targets were
  pointed at a tree nothing reads; that was why earlier passes produced "no difference on my phone".
  Manifest gains a `target_root_map`; `nuxel_live.build_deploy_plan` applies it before guarding.
* **Applied** the 16-group / 624-step plan (5 runs): launcher + safe zones (22/22), PWA app suite +
  shared runtime + registry (400/400), configs / a33 tools / services / native-shell sources /
  touch+buttons / audio+network (185/185), a33 runtime + session units + boot animation + packages
  (64/64, 4/4 health checks), animation handoff (2/2). Files hash-verified on-device; the served
  launcher hash equals the repository and 25 apps answer `HTTP 200`.
* **Boot mode.** Two normal OS reboots cleared the LPM/charger-mode boot and armed the touchscreen
  (`sec_touchscreen`, `INPUT_PROP_DIRECT`, `sec_ts` IRQ 431, all units active, 0 failed). A recurrence
  was traced to an 11.6 s hardware POWER-key hold; the offline bootmode guard stays `BLOCKED_KERNEL`.
* **Persistence.** The deployed userspace survived a reboot (served launcher hash unchanged).

**Live-tooling fixes (each blocked the deploy):** CRLF frame normalisation; sysfs hex `idVendor`
parsing (Linux console discovery found zero nodes); `MAX_WRAPPER_LEN` raised 480→3800 after measuring
the real tty limit; `chunk_size_for` now returns the largest fitting chunk; `install_script` no longer
reverts every successful install via a stray trailing rollback; group health checks run once per group
rather than inside every file's install; the flash-tool guard no longer matches `pit` inside base64;
`push_bytes` writes idempotent per-chunk part files and verifies the staged hash on-device; the deploy
plan validates `--only` against the full manifest; the apply loop auto-reconnects the console and skips
already-current files (resumable).

**Honest gaps recorded, not hidden:** human touch/audio/button/radio acceptance is `NEEDS_OWNER_TEST`;
`nuxel-portal`/`nuxel-bridge` are deployed but not enabled; the device clock is wrong
(`2026-09-15` vs the real `2026-10-16`); `flatpak` is still absent so NuXtore has no backend.

**New artefacts:** `docs/beta-finalization/live/BASELINE-CAPTURE.md`,
`docs/beta-finalization/live/DEPLOYMENTS.md`, evidence bundles under
`docs/beta-finalization/live/evidence/{baseline,deploy,reboot-verify}-*`.

---

## [v0.5.0-beta-rc1] — 2026-10-16

**Theme:** the alpha hardware bring-up becomes a *maintainable* beta candidate.
The device truth is now recorded per subsystem instead of asserted, the whole
programme runs through a resumable on-disk work queue, and the release gate has a
real test hierarchy, a bounded soak, a reboot policy and a rollback discipline
behind it.

> **This is a beta CANDIDATE (`-rc1`), not a beta release.** The identifier is
> justified because the *release engineering* (queue, gate, soak, rollback,
> capability manifest) now exists and is offline-tested — and because the
> hardware story is honest rather than finished: the phone boots Fedora 43 with
> systemd, the launcher runs on the panel through the Wayland→framebuffer
> bridge, the live console is proven, and the separate subsystems say plainly
> which of them are still unproven. Per-subsystem status is **not** in this file:
> it lives in [`docs/beta-finalization/release/DEVICE-CAPABILITY-MANIFEST.md`](docs/beta-finalization/release/DEVICE-CAPABILITY-MANIFEST.md)
> (machine-readable twin `.json`, cross-checked against the work queue by
> `tools/beta/validate-capability-manifest.py`). Words like "working" in this
> changelog mean "exists in the repository and passed its offline suite" unless a
> live capture is cited.

### Added — release engineering (this cycle's deliverable, `bg-09`)

- **`tools/beta/run-all-tests.sh` — the release gate.** One command runs every
  offline suite plus the A32 baseline regression guard, prints a per-suite table
  (`ID / TIER / STATUS / OWNER / CHECKS / SECS`) and exits non-zero on any hard
  failure. `CHECKS` is the number of PASS-shaped assertion lines the suite
  printed (a floor, never a coverage claim). `--list`, `--only REGEX`, `--strict`,
  `--external`, `--json -` (pure JSON on stdout, transcript on stderr), `--quiet`.
  The machine summary carries `gate` **and** `raw_gate`, `counts`, every
  `failures[]` entry attributed to its owning group, and `allowances_applied[]`.
- **`docs/beta-finalization/testing/TEST-STRATEGY.md`** — the L1–L6 hierarchy
  (static → unit → integration → UTM VM → live phone → owner physical),
  what each tier may claim, the hardware truth table that constrains those
  claims, and the rule that a metric the phone could not produce is reported
  unproven rather than assumed healthy.
- **`docs/beta-finalization/testing/SOAK-AND-PERFORMANCE.md`** + the extended
  harness. The soak is bounded (default ≤ 30 min for an autonomous run, 8 h on
  the device tier) and now measures, in addition to stability: **disk headroom,
  swap pressure, WebKit subprocess count and memory, Phoc CPU/RSS, the
  framebuffer bridge's CPU and commit volume, leftover animation processes,
  runnable-process count and the input-node inventory** — alongside the existing
  reboot / failed-unit / launcher-availability / single-framebuffer-owner /
  stack-CPU / RSS-growth / service-restart / thermal findings. Unreachable
  console ⇒ `BLOCKED_EXTERNAL_RESOURCE`, never a fabricated sample.
- **`tools/beta/rollback.sh`** — record previous hash → stage → verify sha256 →
  atomic install → restart only the smallest affected service → health-check →
  **automatic rollback** on failure. Per-task baselines under
  `/var/lib/nuxel/rollback/<briq-id>/` via the new `--briq` switch.
- **`tools/beta/reboot-policy.sh`** — the pre/post reboot checklist (live console,
  progress saved, logs flushed, systemd ready, no package transaction, known-good
  rollback, bounded reconnect) plus mechanical refusals: no reason, blind repeat,
  repeated reason, previous reboot never returned, no known-good rollback,
  3-reboot budget, and the mode-scoped **three-same-mode-failures** guard. It
  never reboots on its own initiative.
- **`docs/beta-finalization/release/REBOOT-ROLLBACK.md`** and **`ROLLBACK.md`** —
  the discipline, the component map, the backup paths and the rollback routes,
  including the time-bounded auto-rollback rule for security/network changes that
  could cut the only reachable console.
- **`docs/beta-finalization/release/DEVICE-CAPABILITY-MANIFEST.{md,json,schema.json}`**
  and **`tools/beta/validate-capability-manifest.py`** — 41 subsystem entries,
  each naming the work-queue record that authorises it; the validator rejects any
  verdict stronger than the record's (schema validation **and** cross-check).
- **`tools/beta/tests/test-rollback-reboot.sh`** — 22 mocked-failure scenarios
  that prove the rollback really triggers and the reboot path is inert.

### Changed

- **`VERSION`** → `v0.5.0-beta-rc1`, in lockstep with this entry.
- **`tools/beta/soak.sh` / `soak_lib.py`** — the probe emits a second short line
  (`SOAK2`) for the resource/performance metrics, and two sample families are now
  explicitly separated: *gated* (decides the verdict) and *recorded* (warns).
- **`tools/beta/run-all-tests.sh`** — the JSON emitter no longer writes invalid
  JSON for a suite that never ran (`"rc": -` → `null`), the external tier is
  reported as `EXTERNAL`/`BLOCKED_EXTERNAL_RESOURCE` instead of the meaningless
  `EXTERNAL_EXTERNAL`, and cross-group allowances are now **evidence-derived**:
  an entry is honoured only while its owning group still has an unfinished record
  in the work queue, so it stops working by itself when that group lands.
- Legacy alpha-cycle gates (`tools/s10plus/a27/*`) are precondition-gated with a
  `probe:` prerequisite: a missing alpha build artefact or host tool is a loud
  `SKIP` that names the missing piece, never a silent pass and never a fake
  failure.

### Fixed

- **Invalid machine-readable summary** (`"rc": -` for a suite that never ran)
  made `summary.json` unparseable whenever any suite was skipped. Fixed and
  covered by the release-tooling self-test.
- **`tools/beta/tests/test-release-tools.sh`** had a stray `from release_lib
  import` line that made the `release_lib.py` unit block die with a SyntaxError;
  the block now runs.
- **The release-tool self-test asserted the wrong stream**: with `--json -` the
  gate now keeps stdout pure JSON and moves the human transcript to stderr, and
  the test captures the two streams separately.

### Preserved from A32 (do not start over)

The A32 hardware-proven baseline is unchanged and still guarded, as hash pins and
behavioural invariants in `docs/beta-finalization/baseline-protection.json` plus
`tools/beta/regression-guard.sh` (passing in the release gate): Fedora 43 ARM64 +
Samsung Linux 4.14.253 with systemd PID1 and the USB CDC-ACM console, the DECON
framebuffer at 1440×3040, the XRGB8888→Samsung ABGR8888 screencopy translation,
Phoc headless + the Wayland→framebuffer bridge, the original MP4 boot animation
with a single framebuffer owner and receipt-driven handoff, the WebKitGTK Nuxel
Home PWA as the authoritative launcher, the A32 button manager, and the ten-zone
status-bar safe areas.

### Still open / not claimed (see the capability manifest for the full matrix)

- **No subsystem in this release is `VERIFIED_ON_S10PLUS` by this cycle.** The
  live preflight was read-only; the manifest caps every entry at its recorded
  offline/vendor ceiling, and no entry in it claims live verification from this run.
- The touch controller is present but **deliberately not initialised** while
  `androidboot.mode=charger` sets `lpcharge=1` (`sec_ts_init: Do not load driver
  due to : lpm 1`); touch is `BLOCKED_KERNEL` on the boot mode until a normal
  boot is performed, and the finger test is `NEEDS_OWNER_TEST`.
- Wi-Fi enumerates (`brcmfmac`, `wlan0`/`wlan1`, unblocked, **down**) but
  association/DHCP/DNS/reconnect are unproven; Bluetooth is soft-blocked;
  ModemManager reports `No modems were found` despite the Shannon `rmnet*`
  interfaces; `pipewire`, `wireplumber`, `alsa-utils` and `flatpak` are **not
  installed** on the phone.
- There is **no exposed battery-backed RTC** (`timedatectl`: *RTC time: n/a*); the
  device clock reads ~31 days behind the host and that already breaks RPM
  signature verification (`signature is not alive`). Time is therefore reported
  with its uncertainty rather than as a precise value.
- The 8 h device soak, the UTM tiers and every physical acceptance item are
  registered but **not executed** here: the soak and the VM tiers are
  `BLOCKED_EXTERNAL_RESOURCE`, and the physical items are `NEEDS_OWNER_TEST` in
  `docs/beta-finalization/BETA-MANUAL-PROOF-CHECKLIST.md`.
- The release gate is **RED** at the time of this entry for two suites owned by
  another build group (`U-baseline-a32-suite` and `U-boot-s10plus-gates`, both
  needing alpha-cycle build artefacts that the beta build host cannot produce:
  the aarch64 bridge binary and the A5 boot fixture). They are attributed in
  `build/reports/beta-tests/summary.json` as `failures[]`; nothing here hides
  them, and `--strict` reports the raw verdict.

---

---

## [v0.4.0-alpha] — 2026-10-15

**Theme:** the Galaxy S10+ **boots Nuxel** — and the release CI now builds the
exact image that runs on the handset. The earlier "bootloops on the Samsung logo"
status is **superseded**.

### Proven on hardware (SM-G975F), each step with a device marker

| Step | Evidence |
|---|---|
| S-Boot loads and executes the Nuxel ARM64 kernel | S-Boot record + `linux_banner` in the ram console |
| Embedded Nuxel initramfs executes | `NUXEL_MARKER INITRAMFS_EXECUTED` |
| Nuxel `/init` runs, USERDATA discovered | `USERDATA_FALLBACK /dev/sda31`, `USERDATA_DISCOVERED` |
| Fedora ext4 rootfs mounts | `ROOTFS_MOUNTED /dev/sda31 ext4` |
| `switch_root` → Fedora systemd 258 PID 1 | `systemd[1]: systemd 258.11-1.fc43 … arm64` |
| systemd builds its unit graph / services execute / cgroup2 / journald | `Reached target basic.target` (A15); A18 spawn-failure fix |
| Stable boot without spontaneous reset | A15 ran 1892 s (operator reset only) |
| Nuxel renders on the AMOLED panel; spinning penguin | A16 first light on the DECON fbdev path |
| Original MP4 boot animation, 24.00 fps, 0 skipped frames | A21/A22 measurements |
| Panel colour order | ABGR_8888 proven from the driver commit path (A23) |
| Interactive live root console over USB | A21 acceptance suite; A24/A25 disconnect survival (HUP-proof, respawning supervisor) |
| Fedora userspace UI process + real framebuffer commit | A24 `UI_STARTED`, `FIRST_FRAME_COMMITTED fbio_pan rc=0` |
| Animation → UI handoff | A24 `ANIMATION_STOP_SIGNALLED`, `PHONE_UI_READY` |
| A25 (single-instance UI + console-owned postboot supervisor) | flashed to BOOT with full 51,718,144-byte SHA-256 readback PASS; boot is the next observation |

### Added

- **`tools/s10plus/build-a25-initramfs.sh`** — builds the A25 initramfs **from
  repo sources** (no local candidate base): freestanding aarch64 binaries
  (`nuxel-ui`, `nuxel-anim-player`, `nuxel-fb-phone`, `nuxel-syscall-probe`),
  static-glibc binaries (`nuxel-console`, `nuxel-hwprobe`, `nuxel-verify`), toybox
  + applets, `/init`, the systemd units, the post-boot supervisor and the pinned
  `libsystemd-shared`. Every member is re-extracted and hash-compared before the
  script reports success.
- **`tools/s10plus/mkinitramfs-cpio.py`** — deterministic newc packer used by the
  builder (works on macOS and Linux; no host `cpio`).
- **`images/s10plus/build-a25-boot.sh`** — the A25 BOOT image pipeline: build the
  initramfs → merge the board DTB (`fdtoverlay`) → **rebuild the kernel with
  `CONFIG_INITRAMFS_SOURCE`** → pack a legacy v1 `boot.img` with the **raw arm64
  `Image`** → gate the result.
- **`tools/s10plus/verify-a25-boot.py`** — fail-closed verifier: container
  structure (delegated to `verify-boot-image.py`, including the partition budget),
  raw (non-gzip) arm64 Image, the initramfs really embedded, the embedded archive
  identical member-by-member to the built one, the pinned systemd payload, and the
  ramdisk copy carrying the same archive.
- **`boot/s10plus/payload/libsystemd-shared-258.11-1.fc43.so`** (+ provenance
  README) — the kernel-4.14 `pidfd_spawn`/`pidref` patched library `/init` installs
  into the Fedora rootfs, SHA-256 pinned (`848149cf…`) by both the payload README
  and `boot/initramfs/init.sh`.

### Changed

- **`.github/workflows/release.yml`**: the S10+ job now builds the A25 image
  (`images/s10plus/build-a25-boot.sh`) instead of the legacy
  `--boot-images-only` `Image.gz` + external-ramdisk boot image; the shared
  initramfs step is now g7power-only; the Fedora 43 ARM64 phone rootfs step is
  unchanged.
- **`tools/verify-artifacts.sh`**: the s10plus branch no longer requires
  `Image.gz`; it requires the A25 contract (`Image-A25` + `initramfs-A25.cpio` +
  `nuxel-beyond2lte-boot.img`) through `tools/s10plus/verify-a25-boot.py`.
- **Docs/README status + scoreboard** updated to the proven state: build system
  58% → 85%, S10+ bring-up 55% → 85%, flashable images 80% → 90%, overall
  ~45–50% → ~60%.
- **Version bump to v0.4.0-alpha** across `VERSION`, README/design/docs, the flash
  guides, the device `APKBUILD`s, the shell/PWA manifests, the VM tooling and the
  OTA builder.

### Still open (unchanged in kind)

- Touch input: every boot so far was `androidboot.mode=charger` (no touch device).
- Human-visible confirmation of the UI and of the animation colours.
- The Fedora boot graph stalls before `multi-user.target`; `bootreport.txt` now
  instruments which job stalls.
- Phosh/Phoc need DRM/KMS — this 4.14 vendor tree has `# CONFIG_DRM is not set`.
- Moto G7 Power still hangs at a black/flashy screen.

---

## [v0.3.3-alpha] — 2026-10-14

**Theme:** flashing is **proven** on the Galaxy S10+ — the full Nuxel image set
now writes to the handset and verifies on the device. The phone reaches the
Samsung logo and **bootloops**; boot-chain bring-up is the remaining work.

The S10+ **full image set** — the merged-DTB boot image
(`nuxel-beyond2lte-boot.img`) and the Fedora 43 aarch64 phone rootfs
(`nuxel-beyond2lte-rootfs-fedora-phone.img`, real Python / systemd / Phosh /
Phoc RPM binaries) — was written to **BOOT + USERDATA over ADB** and **read back
byte-for-byte** from the device. So flashing/transfer, partition sizing and the
storage handoff are no longer open questions: the device now **bootloops on the
Samsung logo**, which points at S-Boot handoff, kernel bring-up or the root
mount (systemd/init) rather than the flash.

### Added

- **S10+ bootloop debug pack** (`scripts/s10plus-debug-pack/`): a standalone,
  **read-only** observability toolkit (no `adb push`, `dd of=`, `flash`,
  `reboot`, `remount`, `mount`, `wipe` or `setprop`). It captures pstore /
  `/proc/last_kmsg`, TWRP recovery logs, partition/mount maps and an offline
  Android-boot-image + Fedora-rootfs inspection, produces an evidence-based
  `TRIAGE.md`, and ships an opt-in, best-effort redacted share bundle. See
  `docs/BOOTLOOP-DECISION-TREE.md`.
- **`images/s10plus/build.sh --boot-images-only`**: packs the S10+ boot image(s)
  and per-artifact checksums without invoking the (intentionally disabled)
  legacy shared rootfs bake, so the real Fedora rootfs can be built separately.

### Changed

- **The S10+ release job now builds the real image set.**
  `.github/workflows/release.yml` builds the merged board-DTB boot image (with an
  explicit board revision, `NUXEL_S10PLUS_BOARD_REV`) and the Fedora 43 ARM64
  phone rootfs via `images/s10plus/build-phone-rootfs-fedora.sh` in an arm64
  container, instead of the retired `images/s10plus/build.sh --device s10plus`
  path (which now fails closed rather than emit a skeleton/"incorrect-runtime"
  rootfs). Only the `s10plus` job changed; `g7power` is untouched.
- **`tools/verify-artifacts.sh` verifies the S10+ image set for what it is**:
  the merged board DTB, the `ANDROID!` boot image, and the Fedora ARM64 phone
  rootfs (via `tools/s10plus/verify-fedora-phone-rootfs.py --ext4`) — not the
  Plymouth-boot-splash payload that the legacy shared rootfs carried.

### Docs / version

- README status: **S10+ 38% → 55%**, **Flashable images 65% → 80%**, overall
  **~40–45% → ~45–50%**; S10+ row now states flashing is proven and the device
  bootloops on the Samsung logo. `S10PLUS-PROGRESS.md` updated to match.
- **Version bump to v0.3.3-alpha** across `VERSION`, README/design/docs, the
  flash guides, the device `APKBUILD`s, the shell/PWA manifests + meson, the
  services, the VM tooling and the OTA builder.

---

## [v0.3.2-alpha] — 2026-10-13

**Theme:** make the release CI build the **same complete rootfs** a local build
does — the boot splash is no longer silently dropped.

Reported symptom: the S10+ rootfs published by CI still held only ~20 MB of
content while a local build's staging tree was ~60 MB. Root cause:
`images/mkrootfs.sh` builds the Plymouth boot theme through
`tools/build-nuxel-boot-theme.sh`, which needs **`ffmpeg`** to extract the
animation frames. `.github/workflows/release.yml` never installed `ffmpeg`, and
that step is deliberately non-fatal, so it logged a warning and continued — the
rootfs shipped without the ~50 MB frame sequence (96 PNGs) and the
`nuxel.plymouth` / `nuxel.script` descriptors. `tools/verify-artifacts.sh`
passed because it never checked for the theme.

Verified against the artifacts: a local rootfs image carries 96 `frame-*.png`
files (99 PNG signatures incl. wallpapers) and a `plymouth/` payload; the
v0.3.1-alpha CI image carried 2 PNGs (wallpapers only) and no `plymouth` payload
at all — i.e. 19.9 MB of non-zero inode data vs ~88 MB locally.

### Fixed

- **CI installs `ffmpeg`.** The Release workflow build dependencies now include
  `ffmpeg`, so `images/mkrootfs.sh` -> `tools/build-nuxel-boot-theme.sh`
  produces the Plymouth theme (96 PNG frames + `nuxel.plymouth` / `nuxel.script`)
  in CI exactly as it does on a dev box. This closes the local-vs-CI rootfs gap.
- **`tools/verify-artifacts.sh` is fail-closed on the boot splash.** For both
  `g7power` and `s10plus` it now requires, inside the ext4 rootfs:
  - `/usr/share/nuxel/boot/nuxel-boot-animation.mp4` (size-checked via `debugfs`,
    must be >= 1 MB), and
  - the generated Plymouth theme
    (`/usr/share/plymouth/themes/nuxel/nuxel.plymouth` + `frame-0001.png`).

  A rootfs that silently lost its theme — the exact v0.3.1-alpha CI failure — is
  now a hard failure instead of a green build.
- **Version bump to `v0.3.2-alpha`** across `VERSION`, README/design/docs, the
  flash guides, the device `APKBUILD`s, the shell/PWA manifests, the VM tooling
  and the OTA builder. The device `APKBUILD`s and shell/PWA `meson.build`s, which
  the previous bump left at `0.3.0-alpha`, are now in lockstep.

### Notes

- No hardware/boot status changed: still **0 of 3 phones verified booting**.
- The G7 Power rootfs gains the boot splash in CI too (same shared builder), so
  both bring-up phones now ship the full userspace + theme.

---

## [v0.3.1-alpha] — 2026-10-13

**Theme:** make the bring-up rootfs **actually contain a userspace**, and make
the artifact gate stop a near-empty image from ever being published as
"complete".

Reported symptom: the S10+ release archive was only ~21 MB (a 22 MB boot image
plus a 26 MB rootfs holding a **44 KB / 10-file** overlay), while a local build's
rootfs was ~60 MB+. Root cause: `images/mkrootfs.sh` declared every userspace
step but **never called them** — the script was a no-op that exited 0, so every
"rootfs" was only the per-device config overlay.

### Fixed

- **`images/mkrootfs.sh` now actually builds the userspace.** Added the missing
  driver (`main`): clean -> Flatpak/fallback base -> core services -> native apps
  -> security configs -> assets -> Plymouth theme -> directory/permission setup
  -> optional dm-verity image -> summary. Previously none of these ran, so
  `/usr/bin/nuxel-bridge`, `/etc/nuxel/paths.conf`, the AppArmor/nftables/sysctl
  configs and the boot theme were absent from every rootfs image.
- **`tools/verify-artifacts.sh` is now genuinely fail-closed.** It no longer
  accepts an image on a magic number alone:
  - boot images must carry a real kernel + ramdisk + device tree (Android v1
    header sizes must be non-zero) — an empty/placeholder header fails;
  - rootfs images must contain the expected payload (per-device config plus the
    Nuxel userspace core `/usr/bin/nuxel-bridge`), verified by reading the ext4
    contents with `debugfs` — the 44 KB S10+ image that shipped in
    v0.3.0-alpha is now a hard failure;
  - `NUXEL_S10PLUS_UBOOT=1` makes `u-boot-beyond2lte.img` a required artifact.
- **Rootfs images are sized from real content.** The 512 MB minimum floor in
  both device builders, combined with a `resize2fs -M` that cannot always shrink
  a many-small-file filesystem, produced a **512 MB** G7 Power rootfs in CI. The
  floor is now 64 MB and the image is sized from the staging tree (content + 25%
  + slack).
- **The S10+ build no longer reports a phantom `INCOMPLETE`.** U-Boot is a
  mainline-stretch artifact; the supported Phase-1 downstream/heimdall set is
  `boot.img` + `rootfs.img`, exactly as the flash guide documents. U-Boot is
  built when present and only fails the build when explicitly required
  (`NUXEL_S10PLUS_UBOOT=1`).
- **Version bump to `v0.3.1-alpha`** across `VERSION`, README/design/docs, the
  flash guides, PWA/shell manifests, VM tooling and the OTA builder.

### Notes

- **There is no `userdata.img`** by design in Phase 1: the rootfs image *is* the
  userdata payload (G7 Power: shared `userdata`; S10+: `SYSTEM`/`userdata`), so
  the archive ships `nuxel-*-rootfs.img`, not a separate `userdata.img`.
- **`lk2nd` is G7 Power-only** (`msm8953`). The S10+ is Exynos and never uses
  `lk2nd`; its chain is stock `S-Boot` -> (optional `u-boot-beyond2lte.img`) ->
  `nuxel-beyond2lte-boot.img`.
- Device-proprietary vendor blobs (`firmware/*/blobs/vendor-*`) remain
  **unshippable** (gitignored): CI builds the rootfs from repo sources only, so a
  CI image is smaller than a local one that has pulled those blobs. The gate
  verifies the repo-provided payload, not the non-redistributable firmware.

---

## [v0.3.0-alpha] — 2026-10-13

**Theme:** make the release pipeline **fail-closed and genuinely green** for the
two bring-up phones (**G7 Power** `g7power`/ocean and **Galaxy S10+**
`s10plus`/beyond2lte). Every build/release step for both phones now actually
produces its artifact, and the workflow can no longer report success when a
kernel / initramfs / boot image / rootfs is missing or invalid.

### Changed

- **`mustang` (Google Pixel 10 Pro XL) removed from the release workflow** for
  now. The build matrix is `g7power` + `s10plus` only; the `prepare` job filters
  any other device key out (with a warning) and fails if nothing supported is
  requested. `images/build.sh` still refuses non-mustang devices except in the
  new initramfs-only mode.
- **Per-device `sha256sums.txt` in every release archive.**
  `images/g7power/build.sh` and `images/s10plus/build.sh` now emit
  `sha256sums.txt` alongside the images, so the flash guides can verify each
  flashed artifact (`nuxel-ocean-boot.img`, `nuxel-ocean-rootfs.img`, `lk2nd.img`
  / `nuxel-beyond2lte-boot.img`, `nuxel-beyond2lte-rootfs.img`) before writing
  it to the device.
- **Version bump to `v0.3.0-alpha`** across `VERSION`, README/design/docs,
  APKBUILDs, PWA/shell manifests, services and the OTA builder.

### Fixed

- **Release workflow no longer goes green on a failed build.** All
  `continue-on-error: true` flags were removed from the build matrix, the
  "Package device artifact" step is no longer `if: always()` + best-effort, the
  upload step uses `if-no-files-found: error`, and the `publish release` job now
  runs only when the whole build matrix succeeded (`if: needs.build.result ==
  'success'`). A device whose kernel/images fail leaves the run **red** and no
  GitHub Release is created.
- **New strict artifact gate `tools/verify-artifacts.sh`.** After the image
  build, CI verifies (per device) that the kernel `Image.gz` is a real
  gzip-compressed **ARM64 Linux Image** (`0x644d5241`), that the board DTB is a
  valid FDT (`0xd00dfeed`), that the boot image carries the `ANDROID!` header,
  that the rootfs is `ext4` (`0x53EF` superblock magic), and — on G7 Power —
  that `lk2nd.img` is present. Any miss fails the job with `::error::`.
- **S10+ boot image now builds in CI.** The downstream Exynos 9820 tree ships
  only the SoC base DTB (`dts/exynos/exynos9820.dtb`) plus per-revision overlays
  (`dts/samsung/exynos9820-beyond2lte_eur_open_<rev>.dtbo`); the previous build
  looked for a board `.dtb` that is never produced, so `images/s10plus/build.sh`
  aborted with "No beyond2lte DTB found". It now merges base + highest-revision
  overlay into `exynos9820-beyond2lte.dtb` with `fdtoverlay`
  (`device-tree-compiler`) before packing, matching the previously-built local
  artifact byte-for-byte (376101 bytes, rev 26).
- **Shared initramfs is now a first-class step.** `images/build.sh` gained
  `--initramfs-only`, which assembles the device-agnostic initramfs, mirrors it
  to `build/boot-artifact/` and exits 0 — instead of the old "mustang dispatcher"
  invocation that exited 3 whenever the (now-removed) mustang kernel was absent.
- **G7 Power `lk2nd.img` is now built in CI.** New
  `boot/g7power/lk2nd/build-lk2nd.sh` clones `msm8916-mainline/lk2nd` and builds
  `lk2nd-msm8953` with the `arm-none-eabi` toolchain, producing the
  `lk2nd.img` that `images/g7power/build.sh` copies into the release. Without it
  the G7 Power artifact set was silently incomplete.

### Notes

- `g7power` kernel build time varies with runner speed (~25–47 min for the full
  mainline `msm8953` tree: `Image.gz` + `dtbs` + `modules`); both bounds are
  normal. The `s10plus` downstream 4.14 kernel builds in ~15 min.

## [v0.2.2-alpha] — 2026-10-13

**Theme:** pre-release fix on top of v0.2.1-alpha — make the **S10+** and the
**Pixel 10 Pro XL (`mustang`)** kernel builds actually produce an `Image.gz` in
CI. No other behaviour changes; the readiness picture is unchanged.

### Fixed

- **S10+ kernel build (CI).** v0.2.1-alpha forced `CROSS_COMPILE` and dropped
  compiler-unsupported KCFLAGS, but the build still failed on the runner's GCC 13
  because the downstream 4.14 Exynos 9820 tree hard-codes `-Werror` in two places
  a `KCFLAGS` relaxation cannot reach:
  - **per-category promotions** in the top `Makefile`
    (`KBUILD_CFLAGS += $(call cc-option,-Werror=strict-prototypes)` and friends,
    `Makefile:935-947`). GCC's "the more specific option wins, independently of
    order" rule means the generic `-Wno-error` appended via KCFLAGS does **not**
    downgrade them, so the build died on
    `block/blk-crypt.c:213: error: function declaration isn't a prototype
    [-Werror=strict-prototypes]`;
  - **per-directory flags appended after `KBUILD_CFLAGS`** on the cc command
    line — the bcmdhd Wi-Fi driver's
    `DHDCFLAGS += -Wall -Werror -Wstrict-prototypes` → `EXTRA_CFLAGS` →
    `ccflags-y`. That re-enables a general `-Werror`, so the build died on
    `drivers/net/wireless/broadcom/bcmdhd_101_16/wl_android.c:12016: error: the
    comparison will always evaluate as ‘true’ … [-Werror=address]`
    (`cc1: all warnings being treated as errors`).

  `kernel/s10plus/build-kernel.sh` now runs the new
  `tools/kernel-relax-werror.sh`, which strips the `-Werror` /
  `-Werror=<diag>` / `-Werror-<diag>` tokens (and whole
  `$(call cc-option,-Werror=...)` expressions) from the scratch tree's **source**
  Makefiles — leaving `-Wno-error…` untouched and avoiding the kbuild-internal
  `scripts/Makefile.*` feature-probe helpers. `DEFAULT_KCFLAGS` also gains
  `-Wno-error=strict-prototypes`, `-Wno-error=date-time` and
  `-Wno-error=designated-init` (each still probed against the selected compiler
  and dropped if unsupported). Idempotent; the tree is a throwaway clone.
- **Pixel 10 Pro XL (`mustang`) kernel build — patch.** The committed
  `kernel/google-pixel-10-pro-xl/patches/0001-nuxel-phone-features.patch`
  declared `@@ -0,0 +1,108 @@` for a hunk that adds only 107 lines
  (`drivers/nuxel/nuxel-core.c`), so `git apply --check` failed
  (`error: corrupt patch`) and `kernel/build-kernel.sh` aborted with
  `error: patch not applied and does not apply` before it ever configured or
  built. The hunk header is corrected to `@@ -0,0 +1,107 @@`; the patch now applies
  cleanly to the `android16-6.12` GKI common tree.
- **Pixel 10 Pro XL (`mustang`) compiler-diagnostics relaxation.**
  `kernel/build-kernel.sh` now neutralises the GKI tree's global
  `CONFIG_WERROR=y` (which lands in `KBUILD_CPPFLAGS` via
  `scripts/Makefile.extrawarn`) with a probe-checked
  `DEFAULT_KCFLAGS="-Wno-error=parentheses -Wno-error"` — KCFLAGS is appended to
  `KBUILD_CFLAGS`, i.e. *after* the `-Werror`, so it wins — fixing e.g.
  `fs/fuse/dev.c:458: … [-Werror=parentheses]`. It also runs
  `tools/kernel-relax-werror.sh` to strip the per-directory `-Werror`
  (`arch/arm64/kernel/vdso32`, aic7xxx, lpfc). The generated asm/uapi headers are
  now produced before `archprepare` (`make asm-generic archprepare`) so the
  host-tool gate builds on a pristine tree.

### Added

- `tools/kernel-relax-werror.sh` — idempotent helper that strips hard-coded
  `-Werror` from a kernel source tree's Makefiles (used by the `mustang` and
  S10+ kernel dispatchers).

### Changed

- **Repository-wide version bump v0.2.1-alpha → v0.2.2-alpha** in: `VERSION`,
  `README.md`, `docs/*.md` and `design/*.md` headers, the shell apps
  (`shell/nuxel-shell`, `shell/nuxel-home-native` — meson project version,
  `__init__`, runtime banner, settings About label and AppStream metainfo with a
  new 0.2.2-alpha release entry), the PWA manifest
  (`pwa/nuxel-home/manifest.json` `bridge_version`), the device `APKBUILD`s
  (`pkgver`), the VM tooling (`vm/deploy-vm-manifest.txt`,
  `vm/nuxel-vm-snapshot.sh`) and the OTA builder (`images/build-ota.sh`).
- `README.md` gains a short *What's new in v0.2.2-alpha* section.

### Versioning

- Canonical version file: [`VERSION`](VERSION) = `v0.2.2-alpha`.
- Historical run logs (under `vm/logs/`) and the point-in-time VM recon report
  (`vm/utm-state-report.md`) are left untouched as record.

---

## [v0.2.1-alpha] — 2026-10-13

**Theme:** pre-release fix on top of v0.2.0 — make the **S10+ kernel build**
succeed in CI. No other behaviour changes; the readiness picture is unchanged.

### Fixed

- **S10+ kernel build (CI / any non-Samsung host).**
  `kernel/s10plus/build-kernel.sh` never overrode the downstream Samsung tree's
  hardcoded toolchain. The Exynos 9820 `Makefile` line 316 sets

  ```
  CROSS_COMPILE ?= $(srctree)/toolchain/gcc-cfp/gcc-cfp-jopp-only/aarch64-linux-android-4.9/bin/aarch64-linux-android-
  ```

  a tree-internal Android GCC that is **not** shipped with the source. A bare
  `make` therefore failed before compiling anything:

  ```
  make[1]: .../aarch64-linux-android-gcc: No such file or directory
  Cannot use CONFIG_CC_STACKPROTECTOR_STRONG: -fstack-protector-strong not supported by compiler
  make[1]: *** [Makefile:1267: prepare-compiler-check] Error 1
  ```

  which cascaded into `[nuxel-s10plus-build][error] Kernel image not found:
  .../arch/arm64/boot/Image.gz` and an empty `build/out/s10plus/` (the GitHub
  Actions job logged the kernel step as exit 2 and packaged nothing). The
  wrapper now sets `CROSS_COMPILE` (default `aarch64-linux-gnu-`, matching the
  `gcc-aarch64-linux-gnu` package CI installs) and passes it on **every** `make`
  invocation, so the command-line assignment overrides the tree's `?=` default.
  `--cross <prefix>` is now honoured (previously accepted and silently ignored),
  and `--cross ''`/`CROSS_COMPILE=` yields a native aarch64 host build.
- **S10+ kernel build, second toolchain bug: version-specific `KCFLAGS`.**
  With the toolchain path fixed, the build still died at the same
  `prepare-compiler-check` — but no longer because of a missing compiler.
  `DEFAULT_KCFLAGS` contained `-Wno-error=return-mismatch`, and `-Wno-error=<x>`
  is a **hard error** when the compiler has no `-W<x>` (GCC 13 does not know
  `-Wreturn-mismatch`; it is GCC >= 14). The downstream tree appends `$(KCFLAGS)`
  to `KBUILD_CFLAGS` (`Makefile:963`), so the unknown flag made **every**
  `cc-option` probe fail — producing the misleading
  `Cannot use CONFIG_CC_STACKPROTECTOR_STRONG: -fstack-protector-strong not
  supported by compiler`. The wrapper now probes each relaxation flag against the
  selected compiler (`echo | $(CC) <flag> -c -x c - -o /dev/null`) and keeps only
  the supported ones: GCC 13 drops `-Wno-error=return-mismatch`; GCC 15 keeps it.
  Verified against GCC 13.4 (probe fails before, passes after) and GCC 15.2.

- **S10+ kernel build, third issue: the tree's global `-Werror`.** With the
  probe flag fixed the kernel finally compiled (`CC arch/arm64/...`), then died
  on a real warning promoted to an error:
  `arch/arm64/mm/fault.c: ... error: format '%lx' expects argument of type
  'long unsigned int', but argument 5 has type 'phys_addr_t' ... [-Werror=format=]`.
  The downstream Makefile compiles with a global `-Werror` (`Makefile:428`), so
  any `-Wall` warning is fatal. `DEFAULT_KCFLAGS` now ends with a bare
  `-Wno-error`; because `$(KCFLAGS)` is appended **last** to `KBUILD_CFLAGS`
  (`Makefile:963`), it downgrades the tree's `-Werror` (and its earlier
  `-Werror=<...>` set) back to warnings - while the specific
  `-Wno-error=<diag>` relaxations still cover GCC 14+ default-errors.

### Changed

- **Repository-wide version bump v0.2.0 → v0.2.1-alpha** in: `VERSION`,
  `README.md`, `docs/*.md` and `design/*.md` headers, the shell apps
  (`shell/nuxel-shell`, `shell/nuxel-home-native` — meson project version,
  `__init__`, runtime banner, settings About label and AppStream metainfo with a
  new 0.2.1-alpha release entry), the PWA manifest
  (`pwa/nuxel-home/manifest.json` `bridge_version`), the device `APKBUILD`s
  (`pkgver`), the VM tooling (`vm/deploy-vm-manifest.txt`,
  `vm/nuxel-vm-snapshot.sh`), and the OTA builder (`images/build-ota.sh`).
- `README.md` gains a short *What's new in v0.2.1-alpha* section.

### Versioning

- Canonical version file: [`VERSION`](VERSION) = `v0.2.1-alpha`.
- Historical run logs (under `vm/logs/`) and the point-in-time VM recon report
  (`vm/utm-state-report.md`) are left untouched as record.

---

## [v0.2.0] — 2026-10-13

**Theme:** from a single mustang-only scaffold to a **three-target bring-up
repository**, with per-device orchestration, safety gates, consolidated device
docs, and a repository-wide version bump.

> ⛔ **Readiness headline (unchanged in spirit from v0.1.0):** Nuxel is still a
> **design scaffold + code prototype**. It is **not** a flashable phone OS. No
> target has booted Nuxel from a Nuxel-built image, and there is **no verified
> flashable artifact set** for any device.

### Added

- **Multi-device support with explicit selection.** `tools/nuxel-device-select.sh`
  resolves a device key (`--device` > `NUXEL_DEVICE` env > explicit error;
  aliases `s10plus|beyond2lte`, `g7power|ocean`) and every per-device script
  sources it and prints the resolved key before doing any work.
- **Per-device subtrees** for `firmware/`, `kernel/`, `device/`, `boot/`,
  `configs/` and `images/` for all three targets (`google-pixel-10-pro-xl`
  / mustang, `s10plus`, `g7power`).
- **Phase 0 device-inventory templates + build gates:**
  - `docs/g7power-device-inventory.md`
  - `docs/s10plus-device-inventory.md`
  - `docs/pixel10proxl-device-inventory.md`

  Every build/flash/firmware script refuses to run while load addresses or
  firmware filenames are still `PLACEHOLDER`/`UNKNOWN`.
- **G7 Power (Motorola Moto G7 Power, SDM632/msm8953, `ocean`) bring-up:**
  - On-device **stock-evidence** capture bundle —
    `phones/g7power/stock-evidence/` (partitions, props, dmesg, input devices,
    i2c, USB, firmware sysfs, vendor modules, etc.).
  - lk2nd chainloader docs and artifact — `boot/g7power/lk2nd/`.
  - QCDT boot-image packer `tools/build-qcdt-boot.py` (lk2nd-format DT table).
  - Boot-image cmdline patcher `tools/patch-boot-cmdline.py`.
  - Two-phase fastboot flash flow (`boot/g7power/flash.sh`), recovery
    (`boot/g7power/recovery.sh`), boot packer (`boot/g7power/pack-boot-v1.sh`),
    boot config (`boot/g7power/boot-config.txt`).
  - EDL (Qualcomm 9008) unbrick path documented.
  - Bring-up guide: `docs/g7power-bringup.md`; "do it now" checklist:
    `phones/g7power/g7power-go-guide.md`.
- **S10+ (Samsung Galaxy S10+, Exynos 9820, `beyond2lte`) bring-up:**
  - Exynos boot chain docs (S-Boot → U-Boot → Linux), the **no-fastboot**
    reality (TWRP + Download Mode / heimdall), Knox-tripped constraints,
    protected-partition list and anti-cross-flash rules.
  - Flash tooling: `boot/s10plus/flash.sh`, `flash-heimdall.sh`,
    `uboot-chainload.sh`, `pack-boot-v1.sh`, `recovery.sh`,
    `boot/s10plus/boot-config.txt`.
  - Firmware staging: `firmware/s10plus/` (`fetch-vendor-blobs.sh`,
    `gen-manifest.py`, `install-firmware.sh`, `verify-firmware.sh`, vendor
    firmware blob trees).
  - Bring-up guide: `docs/s10plus-bringup.md`; "do it now" checklist:
    `phones/s10plus/s10plus-go-guide.md`.
- **Pixel 10 Pro XL (mustang) prep:** Phase 0 inventory template + gate
  (`docs/pixel10proxl-device-inventory.md`) and reconciliation against the
  multi-device layout.
- **[`CHANGELOG.md`](CHANGELOG.md)** (this file).

### Changed

- **Repository-wide version bump v0.1.0 → v0.2.0** in: `VERSION`, `README.md`,
  `docs/*.md` and `design/*.md` headers, the shell apps
  (`shell/nuxel-shell`, `shell/nuxel-home-native` — meson project version,
  `__init__`, runtime banner, settings About label and AppStream metainfo with
  a new 0.2.0 release entry), the PWA manifest
  (`pwa/nuxel-home/manifest.json` `bridge_version`), the device `APKBUILD`s
  (`pkgver=0.2.0`), the VM tooling (`vm/deploy-vm-manifest.txt`,
  `vm/nuxel-vm-snapshot.sh`, `vm/utm-state-report.md`), and the OTA builder
  (`images/build-ota.sh`).
- **README** rewritten around the multi-device reality: a new
  *What's new in v0.2.0* section, a restructured *Project Structure* table
  (`phones/`, `prompts/`), an updated *Honest Status* table (per-target rows,
  per-area scores), corrected documentation links, and per-device "go-guide"
  links.
- Documentation cross-references updated to the new `phones/` layout.

### Fixed

- **G7 Power touchscreen.** Root-caused the "no touch driver" dead end: the
  controller (ILI2117) is handled by mainline **`ili210x`**
  (`CONFIG_TOUCHSCREEN_ILI210X`, OF match `ilitek,ili2117`); the config had
  requested the **nonexistent** `CONFIG_TOUCHSCREEN_ILI2117`, so no driver was
  ever built. Config fixed and kernel rebuilt
  (`kernel/g7power/defconfig`, `configs/g7power/libinput/`).
- **G7 Power lk2nd black-screen packaging bug.** The payload boot image's DT
  region must be an lk2nd-format QCDT v3 table (12-byte header, 40-byte
  entries) — a raw FDT or a 20-byte Qualcomm header fails validation. Fixed via
  `tools/build-qcdt-boot.py` (DTB bytes unchanged; only packaging corrected).

### Moved / reorganised

- Device **documentation bundles** consolidated under [`phones/`](phones/):
  - `g7power/` → `phones/g7power/`
  - `s10plus/` → `phones/s10plus/`
  - `pixel10proxl/` → `phones/pixel10proxl/`
- Loose planning / analysis prompts consolidated under `prompts/`.
- All in-repo references (docs, scripts, APKBUILDs, config READMEs) updated to
  the new paths.

### Versioning

- Canonical version file: [`VERSION`](VERSION) = `v0.2.0`.
- The historical provenance lines that describe an analysis *of the v0.1.0
  tree* (e.g. "Based on: Deep analysis of Nuxel v0.1.0 repo") are intentionally
  left at v0.1.0; run logs under `vm/logs/` are left untouched as historical
  record.

### Readiness assessment — v0.2.0

| Area | Score | Notes |
|---|---|---|
| Design/docs | 78% | Architecture, security model, PWA spec, three device doc bundles |
| Repo structure | 85% | Clean layout; device doc bundles consolidated under `phones/` |
| PWA apps | 45% | Manifests, SWs, JS exist — need integration testing |
| Native GTK apps | 25–35% | C source exists, not proven buildable on aarch64 |
| D-Bus bridge/portal | 30% | Python parses, dev-grade auth, not integration-tested |
| Sandbox/security | 20% | Configs exist, enforcement not wired end-to-end |
| Build system | 20% | Per-device dispatchers + inventory gates; still unproven on hardware |
| Flashable images | 0% | No verified boot artifact set produced |
| Pixel 10 Pro XL (mustang) | 5% | Public mustang Linux is UART/initramfs-level only |
| Galaxy S10+ (beyond2lte) | 10% | Bring-up: device package, gates, docs — no boot yet |
| Moto G7 Power (ocean) | 15% | Bring-up: touchscreen-driver fix, stock evidence, lk2nd/QCDT tooling |
| UTM VM | 25% | Scripts/docs exist, no VM image artifact produced |

**Overall: ~30–35% MVP scaffold. 0% verified flashable OS. ~40–45% patchable VM demo.**

### Still not done (honest gaps)

- **No target has booted a Nuxel-built image.** 0% verified flashable.
- **Phase 0 inventories are empty templates** — load addresses, firmware
  filenames and checksums remain `PLACEHOLDER`/`UNKNOWN` until filled from the
  physical devices. Every build/flash gate therefore stays closed.
- **Sandbox enforcement is not wired end-to-end** (namespaces + seccomp +
  Landlock + AppArmor + nftables configs exist; enforcement is not proven).
- **Native GTK4 apps are unproven on aarch64.**
- **No VM image artifact** is produced by the bootstrap (scripts/docs only).
- **Modem, camera and sensors are deferred** on both bring-up targets.

### Next (v0.3.0 candidates)

1. Fill the G7 Power and S10+ Phase 0 inventories from the real devices.
2. Produce real kernel + lk2nd + boot/rootfs images and attempt first boot.
3. Build a bootable UTM VM image artifact and run Phosh + bridge/portal.
4. Prove the sandbox enforces (namespaces/seccomp/Landlock/AppArmor/nftables)
   in an integration test.

---

## [v0.1.0] — 2026-05-10

**Baseline release: mustang-only design scaffold + code prototype.**

- Architecture blueprint, security model and PWA runtime specification.
- PWA shells (home, mail, calendar, notes, files, camera) with manifests and
  service workers.
- Python D-Bus services (bridge, portal, notifications) and native GTK4 C app
  source.
- Security configuration files (AppArmor, nftables, hardened_malloc).
- Build / flash / sign / recovery scripts as architectural planning material.
- UTM VM testing scripts for early validation.

Status at v0.1.0: ~25–30% MVP scaffold, **0% verified flashable**, ~35–45%
patchable VM demo. See [`docs/repo-audit.md`](docs/repo-audit.md) for the
measured code footprint and [`docs/milestones.md`](docs/milestones.md) for the
programme view.

---

## A39 — Smart dock / Home settings (2026-10-19)

- Default dock artwork now uses `assets/nuxel-bottom-bar2.png`; `Home Settings → Dock Background` switches BG1 JPEG / BG2 PNG instantly and persists across restarts. Both images are copied byte-for-byte to the PWA webroot and included in deployment checks.
- Added layout lock, independently assigned Home desktop pages (two by default), Home returning to primary page, drawer Add to Home interactions, 4-position stationary dock and fixed wallpaper, slim inert scrollbar indicators, and live battery display styles.
- Preserved A37 asset/haptics handling. Strengthened userspace manifest and included a separate hash-manifested A39 payload. Speaker output remains an on-device ALSA/UCM diagnostic blocker, not a tested success.
