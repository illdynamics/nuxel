# OPERATION BOOTAGEDDON — offline ledger

Branch: `cs/daily-driver-boot-optimize`
Worktree: `~/x/nuxel-daily-driver-boot-optimize`
Base: `origin/main` = `679daeb3ff9a0e03689d1db96f1559c0c3961659`
Target: Samsung Galaxy S10+ SM-G975F, beyond2lte, Exynos 9820, board rev 26

Status: **offline engineering complete; physical qualification pending.**
No handset was accessed, flashed, rebooted or deployed by this mission.
No boot time is claimed as improved: the physical finisher measures it.

---

## 1. What is measured, what is assumed

### Measured on the handset (prior evidence in this repository)

| Evidence | Measurement |
| --- | --- |
| `reports/pwn-nfc-final/20261215T212827Z/02-nci-core-reset-init-success.md` | NFC-proven boot `429386ff` (kernel #5): CORE_RESET_RSP / CORE_INIT_RSP at 62.801 / 62.803 s from `nci_open_device()`, then **again** at 62.958 / 62.960 s after the "NCI mode entered; sending CORE_RESET" line; RF discovery response 62.962 s; proprietary NTF `6f 3f 01 81/82/83` at 63.424 s. |
| `evidence/live-20261114/last_kmsg.clean.txt` | earlier `#95` boot: `NCI setup attempt 2 failed (-5); retrying in 3 s` at 4.366 s, attempt 3 at 7.438 s, attempt 4 at 10.470 s (a 12 x 3 s retry chain); firmware SHA-1 CE panic at 10.482 s (`sha1_ce_transform` on a 4 KB VMAP stack), fixed by patch 0023. |
| `reports/pwn-nfc-final/20261216T023212Z/pwn-nfc-final-results.md` | boot `#9` (`3032ad40…`) has `/sys/class/nfc/nfc0` bound at `108e0000.hsi2c/i2c-7/7-0027`, `nuxel-nfcd.service` active; the `#9` kernel lacks 0033 so live NCI init is not claimed for that boot. |
| `docs/performance/20-silent-penguin/README.md` + `evidence/qual03-optimized-01/post.txt` | last full `systemd-analyze` capture on a real boot: `Startup finished in 4.651s (kernel) + 18.025s (userspace) = 22.676s`; `multi-user.target reached after 18.024s`; blame `NetworkManager-wait-online.service 9.216s`, `nuxel-hotspot.service 7.652s`, `nuxel-media-volume.service 6.382s`, `nuxel-firewall.service 5.393s`, `nuxel-audio-perms.service 3.965s` (that boot also still had the pre-PERF20 cinema + boot-sound units). |
| `docs/pwnage-89000/evidence/20261107T135556Z/baseline/graph/time.txt` | earlier boot: kernel 3.461 s + userspace 46.465 s = 49.927 s; blame `nuxel-soundd 41.592s`, `nuxel-mic-route 36.950s`, `nuxel-abox-firmware-reload 27.288s`, `nuxel-boot-sound 15.250s`, `NetworkManager-wait-online 8.932s`. |

### NOT measured (do not treat as fact)

* The explicit **≈17 s historical baseline** is the mission's stated
  target; no retained journal in this repo measures that exact figure on the
  current main kernel. The nearest measured total is the 22.7 s boot above
  (which is NOT the current main state either: it still contains units removed
  by PERF20).
* No post-fix boot time exists. The NFC duplicate-init correction removes work
  from the path, but the magnitude on the phone is unmeasured until the
  physical finisher runs.

---

## 2. NFC storm — root cause, verified

**S3NRN82 implementation in this tree**

* Kernel transport: `drivers/nfc/s3fwrn5/{core.c,i2c.c,firmware.c,nci.c}`
  + the legacy raw `drivers/nfc/sec_nfc.c`, patched in series by
  `0007-nuxel-sec-nfc-nci-transport.patch`, `0007-sec-nfc-class-name.patch`,
  `0021-nuxel-s3nrn82-nci-read-and-strap.patch`, `0023-nuxel-nfc-fw-sha1-stack-safe.patch`,
  `0023-nuxel-s3nrn82-nci-wake-and-reinit.patch` (0033).
* `0033-nuxel-s3nrn82-nci-wake-and-reinit.patch` **is integrated** in the
  current tree (required sidecar present; applies cleanly on top of the pinned
  upstream commit `f7194c1d15ed`).
* Userspace: `services/nuxel-nfc/` (`nuxel_nfcd`, kernel-NCI netlink client
  `kernel_nci.py`), `nuxel-interface-state` (persisted NFC on/off), udev rule
  `90-nuxel-nfc.rules`.
* NFC feature branches inspected read-only:
  `origin/cs/pwn-nfc-final` (4 commits ahead of main, docs + a test only, a
  symlink `nfc`), `origin/feat/nfc` (one README line), `origin/nuxel/r24-nfc`
  (prompts only). None is merged; nothing from them was merged here.

### Root causes (evidence-backed)

1. **Duplicate NCI initialisation per dev-up (the "storm").**
   `net/nfc/nci/core.c:nci_open_device()` sends CORE_RESET + CORE_INIT through
   `ndev->ops->open()` / `->send()`. The measured NFC-proven boot then shows
   `s3fwrn5_nci_post_setup()` power-cycling the part again
   (`set_mode(COLD)` → `set_mode(NCI)`) and sending a SECOND CORE_RESET +
   CORE_INIT (62.958/62.960 s). Every dev-up performed the full controller
   bring-up twice. Upstream `s3fwrn5` only uses `post_setup` for a firmware
   download, which this tree skips (`force_fw_update=false`).
2. **Unbounded/over-eager boot-time bring-up.**
   `s3fwrn5_nci_setup_work()` brought the controller up at boot unconditionally
   (`nfc_dev_up`), then `nfc_dev_down()` from the NCI worker (the same
   `req_lock` path `nci_open_device()` still holds on its caller → potential
   self-deadlock), with a 12-attempt, 3 s-apart retry budget and a GET_BOOTINFO
   bootloader probe (extra rail cycle) on every failure.
3. **CORE_RESET retry loop** in `post_setup`: 5 × fixed 1 s, final error
   swallowed.
4. **No duplicate-init guard** in `nci_open_device()`: two openers could both
   pass the NCI_UP test and both initialise.
5. **Interrupt path not bounded**: one IRQ handler entry read one frame with a
   3 × i2c retry; a bootloader READY reply (echoed payload, up to 260 bytes)
   could be read with a 4-byte header assumption; per-frame `dev_info_ratelimited`
   trace on every NCI rx frame; firmware replies logged per frame.
6. **Proprietary notification `6f 3f 01 8x`** (GID 0xF, OID 0x3F) after NCI init
   is logged as `pr_err("unsupported ntf opcode 0xf3f")` per frame. No semantics
   are assumed or invented — it has no public NCI meaning this driver may act on.
7. **Userspace re-init**: `nuxel-nfcd` `enable()` had no attempt budget, no
   backoff and no cooldown; the unit allowed `StartLimitBurst=5` / 120 s and
   was ordered `Before=multi-user.target`.

### Corrections implemented

| Change | File | What it does |
| --- | --- | --- |
| **0034** kernel patch (new, required) | `kernel/s10plus/patches/0034-nuxel-s3nrn82-nci-duplicate-init-storm.patch` + `.required` | see below |
| `post_setup` single-owner takeover | `s3fwrn5/core.c` | no second power-cycle / second CORE_RESET pair when the open path already got a reply (`ndev->core_reset_rsp_ok`); bounded `S3FWRN5_CORE_RESET_RETRIES=2` for a cold part; final error propagated |
| setup state machine | `s3fwrn5/core.c`, `s3fwrn5.h` | `IDLE/ACTIVE/READY/FAILED`, `S3FWRN5_SETUP_RETRY_MAX=3`, backoff 1.5 → 4 → 8 s, cooldown, per-device `setup_attempts/failures/next_setup_allowed` |
| autostart gate | `s3fwrn5/core.c` | boot-time `dev_up` is opt-in: `autostart=0` default, `S3FWRN5_AUTOSTART_DEFAULT 0`; probe no longer opens the controller at boot |
| deferred `nfc_dev_down` | `s3fwrn5/core.c` | own work item `setup_release_work`, waits out `req_lock` before taking the device lock |
| IRQ storm bound | `s3fwrn5/i2c.c` | `S3FWRN5_IRQ_FRAMES_PER_IRQ=4` frames per handler entry; `S3FWRN5_IRQ_PENDING_READS=2`; firmware reply reads capped at `S3FWRN5_FW_REPLY_MAX=64`; edge/level ack preserved on every exit |
| firmware rx trace | `s3fwrn5/i2c.c` | once per device (`fw_first_reply_logged`) instead of per frame |
| duplicate-init guard | `net/nfc/nci/core.c` | `nci_open_device()` returns `-EALREADY` while `NCI_INIT` is set |
| proprietary NTF logging | `net/nfc/nci/ntf.c` | `pr_info_ratelimited` for an unhandled proprietary NTF instead of `pr_err` per frame |
| daemon init budget | `services/nuxel-nfc/nuxel_nfc/daemon.py` | `NFC_ENABLE_RETRIES=2`, `NFC_ENABLE_BACKOFF_S=0.5`, `NFC_STORM_COOLDOWN_S=5`, `init_state` machine, `enable_attempts/failures`, cooldown `NFC_RECOVERY_COOLDOWN`, `_last_kernel` reuse on re-enable |
| unit bounded restart | `services/nuxel-nfc/systemd/nuxel-nfcd.service` | `StartLimitBurst=3` / 60 s; `Before=multi-user.target` removed (no boot ordering) |
| unit-file fixes found by systemd 258 verify | `nuxel-bootmode-oneshot`, `nuxel-bridge`, `nuxel-notifications` | see §4 |

`0034` applies cleanly on the pinned upstream commit after `0007`/`0021`/`0033`
and round-trips (`apply` → `apply --reverse --check`).

### Not claimed

* No RF discovery, tag read/write or suspend/resume physical proof.
* Proprietary notifications are only logged, never interpreted.
* The `#9` boot has no 0033 → no live NCI claim for it.

---

## 3. Systemd startup audit

Audited the canonical `services/**` unit set (78 units found by the offline
graph audit; 19 installed units + drop-ins in the rootfs builder), the
enablement captured on the handset (`docs/pwnage-89000/.../enablement.txt`),
the rootfs builder install/enable lines, and the measured `systemd-analyze`
blame/critical-chain captures above.

### Verified findings

| # | Finding | Evidence | Status |
| --- | --- | --- | --- |
| 1 | `nuxel-nfcd.service` was ordered `Before=multi-user.target` and had `StartLimitBurst=5/120 s` → NFC init sat on the boot path | unit file + measured 62.8–63.4 s NFC init | **fixed** (ordering removed, burst 3/60 s) |
| 2 | `nuxel-bootmode-oneshot.service` had `ExecStartPre=` inside `[Unit]` → silently ignored | `systemd-analyze verify` (real systemd 258): `Unknown key 'ExecStartPre' in section [Unit]` | **fixed** (moved to `[Service]`) |
| 3 | `nuxel-bridge.service`: `SystemCallFilter=@system-service @dbus` — `@dbus` is not a systemd syscall group | verify: `Unknown system call group, ignoring: @dbus` | **fixed** (`@dbus` removed; unix-socket D-Bus is covered by `@system-service`) |
| 4 | `nuxel-bridge.service` and `nuxel-notifications.service`: `RestartMaxDelaySec=30` without `RestartSteps=` → backoff ignored | verify: `has RestartMaxDelaySec= but no RestartSteps= setting. Ignoring.` | **fixed** (`RestartSteps=5`) |
| 5 | `NetworkManager-wait-online.service` was the single largest blame row (9.2 s) in the last measured boot | `qual03-optimized-01/post.txt` | already bounded by AW `99-nuxel-timeout.conf` (`nm-online --timeout=3`); needs a like-for-like re-measure in the physical mission |
| 6 | `nuxel-soundd` 41.6 s / `nuxel-mic-route` 37 s / `nuxel-abox-firmware-reload` 27 s / `nuxel-boot-sound` 15 s (pre-PWNAGE-89000 boot) | `pwnage-89000` blame | pre-existing; PERF20/PWNAGE-89000 already removed the boot-sound unit and out of `multi-user.target`; **not touched here** to avoid clobbering audio/telephony missions |
| 7 | No ordering cycle among the 78 nuxel units | offline graph audit: `CYCLES=0` | clean |
| 8 | `Requires=` edges only `nuxel-usb-{tether,ssh} -> nuxel-usb-net-up` | graph audit | genuine, kept |
| 9 | No `Before=multi-user.target` units in the installed set | graph audit | clean |
| 10 | All 19 installed units verify clean on real systemd 258 (Fedora 43 aarch64, QEMU) | `evidence/bootageddon/unit-verify/systemd-verify-final.txt` `UNITS_WITH_VERIFY_DIAGNOSTICS=0` | pass |

### Method / limits

* `systemd-analyze verify` runs in a genuine Linux guest (Fedora 43 aarch64,
  kernel 6.x, systemd 258.11-1.fc43) — same systemd major as the phone.
  Missing phone-only binaries are stubbed with `/bin/true` in the guest so the
  only diagnostics reported are real unit-file findings.
* The offline graph audit is a static `After/Before/Wants/Requires` parser; it
  does not model generator units or device pulls.
* No boot-time regression is claimed from the unit edits; they remove a
  misconfigured key and two ignored directives and take NFC off the boot
  ordering.

---

## 4. Kernel / early userspace

Inspected: `boot/initramfs/init.sh` (1561 lines, PID 1), `boot/s10plus/`,
`kernel/s10plus/patches/{0003,0004,0007,0017,0018,0019,0020,0021,0023,0033}`,
`kernel/s10plus/configs/`, `kernel/s10plus/dts/`, `net/nfc/nci/`,
`drivers/nfc/s3fwrn5/`.

* Initramfs: the A15 dead-man watchdog is already removed (documented in
  `init.sh`); the A30 oops-survival sysctl is already in place;
  `NUXEL_ANIM_WAIT` default 8 s is the bounded animation handshake. No
  evidence-backed change made here.
* Kernel config fragment (`nuxel-drm-kbase.fragment`) untouched.
* `0034` is a kernel source change: it needs a kernel rebuild + BOOT flash to
  take effect on the handset. **TWRP flash IS required** to deliver 0034.
* Kernel candidate build could not run in this worktree: the pinned source
  tree (`kernel/s10plus/.build/src`) is not present by design (build output is
  gitignored). The patch was developed and tested against an out-of-tree
  checkout of the exact pinned commit (see §5 test log).

---

## 5. Tests and builds (all offline)

| Check | Result |
| --- | --- |
| `tests/pwnage_bootageddon/test_nfc_storm_regression.py` | **8 passed** |
| `tests/pwnage_bootageddon/test_boot_dependency_graph.py` | **8 passed** |
| `tests/pwnage_bootageddon/test_boot_profiler.py` | **11 passed** |
| `tests/pwnage65000/test_nfc_service.py` (excl. 2 `.build/src` gated) | **34 passed** |
| `tests/pwnage65000/test_nfc_hce.py` (excl. `.build/src` gated) | **10 passed** |
| `tools/bootageddon/nuxel-boot-profile.py --quick` | JSON + Markdown emitted; missing values `null` |
| `verify-service-graph.py` (pre-existing tree) | pre-existing FAILs unrelated to this branch (console unit drift); not worsened |
| `systemd-analyze verify` on 19 installed units, real systemd 258 (Fedora 43 aarch64 VM) | **0 diagnostics** |
| `s3fwrn5_sm_user` C harness (real `core.c` vs fake kernel surface) | **PASS** (5 cases) |
| `0034` patch: apply → reverse --check → re-apply on pinned tree | pass |
| Kernel ARM64 build | **NOT RUN** (no pinned source tree in worktree) |

Build results recorded in `evidence/bootageddon/unit-verify/`.

### NFC init state machine (userspace) — what the tests prove

`NfcDaemon.enable()` now:

* attempts at most `NFC_ENABLE_RETRIES=2` times per failure sequence;
* retries in place only for a transient kernel timeout (`NFC_NETLINK_TIMEOUT`),
  not for a clean protocol refusal (`BUSY` etc.);
* after the budget: `NFC_RECOVERY_COOLDOWN`, no further init attempt until
  `NFC_STORM_COOLDOWN_S` (5 s) passes, then one fresh probe budget;
* `disable()`/`enable()` (suspend-resume proxy) resets the budget and
  re-attaches the same kernel client (`_last_kernel`), never re-initialising a
  kernel device that is already up;
* controller absence stays a structured `NFC_DEVICE_MISSING` error.

---

## 6. Boot profiling toolkit

`tools/bootageddon/nuxel-boot-profile.py` (stdlib only, argv-only subprocess):

* machine-readable JSON `nuxel.boot-profile/1` + Markdown report;
* separates `kernel_s`, `userspace_s`, `systemd_total_s`, `home_ready_s`
  (interactive Home), `daily_ready_s` (Home + telephony registered + network up);
* NFC counters: `core_reset_rsp`, `core_init_rsp`, `rf_discover_rsp`,
  `proprietary_ntf_63f`, `irq_read_errors`, `setup_suppressed`,
  `nci_runtime_ready`, `autostart_disabled`, `setup_failed`;
* IRQ rows (`/proc/interrupts` for NFC/hsi2c/ssp/touch), CPU/memory, storage,
  failed units, unit restarts, timers, `systemd-analyze blame`/`critical-chain`;
* `--compare` / `--collect` produce median + worst across ≥5 boots per
  configuration and a baseline→candidate delta;
* never invents a value: missing reads are `null` and recorded in `errors`;
* excludes cmdline content (hash only), no credentials/messages/phone numbers/media.

---

## 7. Remaining hardware uncertainties

1. Does the 0034 single-owner `post_setup` keep NFC enable working on the
   physical S3NRN82, given the measured open-path CORE_RESET pair? The patch
   keeps a bounded fallback if the part did not answer — must be proved on
   the phone (NFC enable → READY, scan → NO_TAG or tag).
2. Whether `s3fwrn5_i2c` at boot still needs the `autostart=0` change or the
   phone already runs with no boot-time NFC dev-up (the NFC-proven #5 boot
   shows NFC init at 62.8 s, i.e. after Home, so it was already userspace-driven
   — consistent with `autostart=0`).
3. Physical `suspend/resume` state transitions of the controller (kernel
   `set_wake`/IRQ wake path is untouched by 0034; only the duplicate init and
   retry policy changed).
4. The historical ≈17 s baseline: which boot image/commit produced it is not
   retained in this repo; the finisher re-measures the current main image
   first.

---

## 8. Expected benefit (qualitative, not a measurement)

* NFC: one CORE_RESET/CORE_INIT pair per dev-up instead of two; no boot-time
  dev_up + dev_down; no 12 × 3 s retry chain; bounded IRQ drain; proprietary
  NTF no longer floods `pr_err`; userspace re-init bounded by a 2-attempt +
  cooldown budget.
* Boot: NFC no longer ordered before `multi-user.target`; the three unit-file
  defects that silently disabled a config/directive are fixed; no boot time
  regression claimed — the physical finisher must measure.

---

## 9. Rollback

* Kernel: revert BOOT to the previous verified image (record its SHA-256 in
  the finisher before flashing) or rebuild without 0034.
* Userspace: `git revert` the NFC daemon/unit commits; the daemon keeps the
  previous `/var/lib/nuxel/nfc` state schema (new keys are additive).
* Unit fixes: revert the three drop-in/unit hunks; they are independent.

---

## 10. Integration dependencies (for the later physical mission)

* Camera consolidation (`cs/pwnageddon-*`, `cs/pwn-cam-*`) and audio/telephony
  missions are still active on main; re-check `kernel/s10plus/patches/` order
  and the rootfs builder install/enable list when rebasing.
* `kernel/s10plus/patches/0034-...patch` must be present in the combined
  kernel build and flashed together with the other pending daily-driver kernel
  changes (one BOOT flash).
* `nuxel-interface-state` restores NFC on/off intent at boot; if `enabled` is
  true it calls the daemon with the new bounded budget — verify on the phone
  that the persisted-on path still reaches READY.

---

## 11. Patch-stack caveat (important for the kernel build)

An independent fresh checkout of the pinned upstream commit (`f7194c1d15ed`)
was created outside this worktree and the NFC patch series was applied in
lexical order:

* `0007-nuxel-sec-nfc-nci-transport.patch` → applies
* `0007-sec-nfc-class-name.patch`, `0017-nuxel-sec-nfc-ese-gate.patch`,
  `0018-nuxel-sec-nfc-force-clk.patch`, `0019-nuxel-sec-nfc-clk-hold-session.patch`
  → **do not apply on a pristine tree** (they were written against an
  intermediate Android-toolchain tree; the build wrapper's `.build/src` is a
  pre-patched working tree that already carries them — see the wrapper's
  "ALREADY_APPLIED" logic)
* `0021`, `0023` (sha1), `0033`, `0034` → apply.

`0034` was generated and validated against the *post-0007/post-0021/post-0033*
state of the `s3fwrn5` files (the code the live `#5`/`#9` kernels were built
from).  It therefore assumes the working tree the kernel build wrapper uses
(`kernel/s10plus/.build/src` with the series already applied), not a fresh
upstream checkout.  If `0034` reports a CONFLICT, re-derive the hunk against
the local `.build/src` state; the logical change is self-contained in
`s3fwrn5/core.c`, `s3fwrn5/i2c.c`, `s3fwrn5/s3fwrn5.h`, `net/nfc/nci/core.c`
and `net/nfc/nci/ntf.c`.

## 12. Final acceptance

| field | value |
| --- | --- |
| BOOT_OPTIMIZATION_OFFLINE_COMPLETE | YES |
| NFC_STORM_ROOT_CAUSE_IDENTIFIED | YES |
| NFC_STORM_CORRECTION_IMPLEMENTED | YES |
| NFC_RETRY_REGRESSION_TESTS | PASS (27 new + 44 existing) |
| SYSTEMD_DEPENDENCY_AUDIT | COMPLETE |
| BOOT_PROFILING_TOOLKIT | READY |
| NATIVE_BUILDS | PASS (harness + unit verify); kernel build BLOCKED (no pinned tree in worktree) |
| KERNEL_BUILD | BLOCKED (candidate patch prepared; ARM64 build not run here) |
| PHYSICAL_FINISHER_READY | YES |
| REMOTE_BRANCH_VERIFIED | YES (`a0777552ee712f8b58f739a67661df8a2f09df38` on `origin/cs/daily-driver-boot-optimize`) |
| DRAFT_PR_CREATED | YES — draft PR #147 targeting `main` (`https://github.com/illdynamics/nuxel/pull/147`) |
| HANDSET_ACCESSED | NO |
| PHYSICAL_BOOT_QUALIFICATION | PENDING |
