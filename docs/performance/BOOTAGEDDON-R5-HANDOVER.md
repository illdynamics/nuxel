# BOOTAGEDDON R4 → R5 handover (offline, 2026-12-31)

**R4 performed no handset action.** No SSH/ADB, no deployment, no service
restart, no reboot, no flash. Everything below is host-side source, captured
evidence or offline artifacts. R5 owns all physical operations and must not be
started automatically.

* Baseline: 3 reusable warm profiles (R3); 0/5 cold baselines.
* Optimized live timing: **none measured**.
* Candidate kernel/modules: built and structurally verified (`candidate.img`
  SHA-256 `d3cc82f7…`), **not qualified** for the camera runtime.

## 1. What R4 finished offline

| Item | Result |
| --- | --- |
| Main reconciliation | Merged `origin/main` `a1d343b6` (13 commits, tooling/docs only; only conflict: `.gitignore`). No boot-critical source drift. |
| EFS source prerequisite | Validated by tests: shared read-only oneshot (`nuxel-efs-readonly`), no `RequiresMountsFor`, drop-in re-pointed to the oneshot. |
| EFS standalone payload | `evidence/bootageddon/payloads/r4-efs/` — userspace-only, existing kernel, install + rollback tarballs with SHA-256, temp-root round trip passed. |
| Remaining userspace | R4 preflight ten-file payload (`proposed-r4.tgz` / `rollback-r4.tgz`, private) covers the 5 unit + 4 session changes plus Wi-Fi start-join; supersedes the separate R3 unit/session tarballs. |
| Graphical | Native DECON submit/retire instrumentation exists (mock-tested); no live frame-color proof — see §4. |
| NFC | Patch stack, candidate BOOT, module ABI and provenance verified; live behaviour still to prove on handset. |
| Camera | Requalification procedure written below; the candidate fails the installed camera version pin. |
| Tests | `pytest tests/pwnage_bootageddon tests/pwnage37000/test_wifi_owner_controlled.py` → **65 passed** (R4). |

## 2. Ordered R5 sequence

1. **Preflight + recovery proof** (per `BOOTAGEDDON-PHYSICAL-FINISHER.md`).
   Identity rev26, boot ID, battery 40–80 %, thermals, root ext4 error counters,
   independent recovery (TWRP or Heimdall) verified; BOOT readback still equals
   the R9D camera-qualified image `a9697b31…`.
2. **Finish the 5 cold baseline boots** with the *current* kernel and userspace
   (no changes yet). Reuse the 3 warm profiles. Cold boots require a verified
   shutdown and 60 s continuously off; charger-mode boots are excluded.
3. **Deploy EFS-only userspace payload** (`evidence/bootageddon/payloads/r4-efs/`).
   No kernel change. Retire the legacy mount unit without stopping a live mount.
4. **Deploy remaining userspace payload** (the R4 ten-file plan). Order:
   EFS first, then the rest, so a failure isolates to one payload.
5. **Requalify the camera runtime against the new kernel or defer the kernel.**
   The installed camera runtime pins `#2 SMP PREEMPT Tue Dec 29 11:34:37 CET 2026`.
   Either keep the existing camera-qualified kernel and apply userspace only,
   or complete the requalification procedure in §5 before flashing `candidate.img`.
6. **Only if the kernel is deployed:** flash verified BOOT alone after
   independent recovery is proven, compare the full readback hash, boot, capture
   a preliminary profile, verify NFC behaviour.
7. **Re-profile**, then run the 5-cold + 3-warm candidate matrix on the final
   stable configuration. Targets: cold worst ≤20 s, median ≤17 s (preferred
   ≤15 s, stretch ≤12 s); smooth splash→lockscreen; no regressions.

## 3. Expected effects (hypotheses — never measured)

* EFS: removing the `dev-sda3.device` job timeout should recover the ~44.6 s
  spent before `local-fs.target`. The mount helper itself must still verify the
  read-only source before modem or fingerprint starts.
* Wi-Fi: `systemctl start` join (14b110d1) avoids the ~15 s SIGTERM stop
  timeout and the ~21.3 s interface restoration seen when the oneshot is
  interrupted.
* Call-audio/consent/portal: user-bus ordering (c9b9608d) removes the
  `root session bus not reachable` retries.
* Bluetooth OFF: no BlueZ wait when there is no HCI controller (8939d018).
* WebKit build, media volume, Pulse/audio permissions, firewall, wait-online,
  USB console, animation detection and Phoc configure timeouts **overlap**;
  they must not be summed.

## 4. Splash / black / white handover (analysis, not a confirmed cause)

Evidence (R3 warm profiles + diagnostic boot):

* Early painters stop before acquiring `fb0`; the GTK window is shown before the
  PWA load request. Native DECON reported 7,768 buffers with no fence timeout.
* The PWA host contains the lockscreen; it may show a window before WebKit
  commits its first frame. The DECON backend retires early painters before
  opening `fb0`.
* Instrumentation added: `nuxel-decon.c` now records first non-black buffer
  submission and confirmed completion in `/run/nuxel-zc-present.json`
  (per-instance reset). It **cannot** tell black content from a missing frame,
  panel brightness or touch response.
* Phoc logs a 3000 ms configure timeout in every warm run; the pending surface
  is unknown.

Confirmed vs hypothesis:
* **Confirmed:** the ~44.6 s sda3 timeout precedes Wayland; the animation wait
  in init polls; the Phoc configure timeout is logged; no frame trace retained
  proving color or duration.
* **Hypothesis:** the black/white frames come from the GTK window/WebKit first
  commit or a compositor default background. Requires R5 external recording
  correlated with `/run/nuxel-zc-present.json` timestamps.

R5 must not remove painter exclusion, secure wake authorization or fence
checks. A content buffer can itself be black or white — submission is not
visible proof.

## 5. Camera runtime requalification (legitimate, no bypass)

The installed `/usr/lib/nuxel/nuxel-camera-runtime` and
`/etc/nuxel/camera/runtime-approved.json` pin the exact kernel `release` and
`version` plus config, four modules (with loaded build-ID identity) and five
firmware/overlay hashes. Requalification means producing a new approval that
matches what the new kernel actually is — never editing the old timestamp or
relaxing checks.

1. Take a fresh clean boot on the candidate kernel (modules unloaded) and
   confirm/config-check `OF_OVERLAY`, `OF_DYNAMIC`, `OF_RESOLVE`,
   `MEDIA_CONTROLLER`, `VIDEO_V4L2_SUBDEV_API`, `MODULES`; no vendor
   `CONFIG_VIDEO_EXYNOS_FIMC_IS2`, no built-in `CONFIG_VIDEO_S10_CAMERA=y`.
2. Run the runtime's `manifest()` path to produce candidate `release`,
   `version`, config hash, module hashes and firmware/overlay hashes.
3. Only if every module ABI import and the five firmware hashes match and the
   five-sensor stack initialises, install the new `runtime-approved.json` with
   the exact values and re-run the runtime's verify path (`verify_loaded`):
   module loaded build IDs must match the installed files, overlay and firmware
   must match.
4. If any check fails, restore the previous approval + BOOT and stop; do not
   patch the check.

## 6. R5 outstanding prerequisites

* Valid cold baselines (5/5) on the unchanged configuration.
* Recovery proof at the moment of deployment (independent TWRP/Heimdall).
* EFS payload deployment + one candidate reboot proving the timeout is gone.
* Remaining userspace payload deployment (ten files).
* Camera requalification, or kernel deferred and userspace only.
* NFC live behaviour (persisted ON/OFF, single reset/init per device-up, discovery).
* Graphical recording for black/white durations, touch responsiveness.
* Candidate 5-cold + 3-warm matrix, regression matrix, final PR update.

## 7. Private artifacts (not committed)

Under `~/x/nuxel-recovery/beyond2lte/bootageddon-r3/886b6632/`:
`BOOT.img` (rollback), `candidate.img`, `Image`, `modules-new.tar`,
`proposed-units.tgz`, `rollback-units.tgz`, `online/proposed-session.tgz`,
`online/rollback-session.tgz`, `online/rollback-extra.tar`,
`online/r4-preflight/{proposed,rollback}-r4.tgz`, `camera-rollback.tar`,
`efs-units.tar` (original live EFS unit set, superseded by
`evidence/bootageddon/payloads/r4-efs/`).
