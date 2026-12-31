# OPERATION BOOTAGEDDON — offline ledger

## R9 stable configuration

The owner froze the working kernel and restored graphics. Earlier deployment and flash steps below are historical. Install the EFS gate and ZeroTier helper through the image builder. Keep main's native graphics binaries. Do not deploy R7 archives or flash BOOT. For rollback use the matching pre-change backup and check every restored file against its manifest before restarting the session.

See [R9 acceptance](BOOTAGEDDON-PHYSICAL-ACCEPTANCE.md#r9-stable-configuration) for evidence and owner deferrals.


Branch: `cs/daily-driver-boot-optimize`
Worktree: `~/x/nuxel-daily-driver-boot-optimize`
Base: `origin/main` = `679daeb3ff9a0e03689d1db96f1559c0c3961659`
Target: Samsung Galaxy S10+ SM-G975F, beyond2lte, Exynos 9820, board rev 26

For the live checkpoint see [R4 physical acceptance](BOOTAGEDDON-PHYSICAL-ACCEPTANCE.md)
and section 21. Historical R2 status follows.

Status: **R2 offline engineering complete — full ARM64 kernel built; physical
qualification pending.**
No handset was accessed, flashed, rebooted or deployed by this mission.
No boot time is claimed as improved: the physical finisher measures it.

> **R2 addendum (2026-12-27):** the R1 checkpoint below is preserved; the
> R2 results (full production kernel build, compile fixes to 0034, header
> tests now run, systemd 258 re-verify, candidate boot image, integration
> findings) are in §13–§17 at the end of this ledger.  The R1 "kernel build
> BLOCKED" line in §12 is superseded by §13/§18.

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
| **0037** kernel patch (new, required) | `kernel/s10plus/patches/0037-nuxel-s3nrn82-nci-duplicate-init-storm.patch` + `.required` (renumbered from 0034 after main took 0034/0035 and 0036 for camera) | see below |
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

> **R2 note**: §11 described the R1 tree (no pinned checkout in the worktree).
> In R2 a pristine clone of the pinned commit was used and the full series
> (27 patches applied + the documented optional 0027 conflict + stub/ALREADY
> skips) was compiled successfully; the caveat below is kept for history.
> The `0034` patch was corrected in R2 to compile against the pinned tree
> (see §13).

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
| REMOTE_BRANCH_VERIFIED | YES (`48a0bd6a` head on `origin/cs/daily-driver-boot-optimize`) |
| DRAFT_PR_CREATED | YES — draft PR #147 targeting `main` (`https://github.com/illdynamics/nuxel/pull/147`) |
| HANDSET_ACCESSED | NO |
| PHYSICAL_BOOT_QUALIFICATION | PENDING |

---

## 13. R2 — production kernel build (closes the R1 build gap)

Everything below was **run in R2** in an isolated ARM64 Linux guest
(Alpine 3.24 aarch64 under Lima/vz, GCC 15.2.0, GNU ld 2.45.1) on a pristine
checkout of the pinned production source.

### 13.1 Authoritative inputs

| input | value |
| --- | --- |
| kernel source | `Linux4/android_kernel_samsung_exynos9820` @ `f7194c1d15eded1c2a1a4dc63825b26103435cc0` (Linux 4.14.253) |
| defconfig | `exynos9820-beyond2lte_defconfig` |
| capability fragment | `kernel/s10plus/configs/nuxel-drm-kbase.fragment` (the live S10+ set) |
| patch stack | `kernel/s10plus/patches/*.patch` in lexical order (incl. the corrected `0034`) |
| compiler | `gcc (Alpine 15.2.0) 15.2.0`, `GNU ld (GNU Binutils) 2.45.1`, native aarch64 (CROSS_COMPILE=) |
| build prefs | `KCFLAGS` = the `build-kernel.sh` DEFAULT_KCFLAGS set, `-j6` |

### 13.2 Patch stack application (pristine tree, lexical order)

Result of applying every `*.patch` to the pristine pinned tree:

* `STUB` skipped: `0001-nuxel-phone-features.patch` (documentation stub)
* `ALREADY` (already contained in the pinned base): `0007-sec-nfc-class-name`,
  `0017-nuxel-sec-nfc-ese-gate`, `0018-nuxel-sec-nfc-force-clk`,
  `0019-nuxel-sec-nfc-clk-hold-session`
* `APPLIED`: **27** patches, including `0005-nuxel-udmabuf-kbase-buffers`,
  `0021`, `0023` (NFC sha1), `0023` (SSP native), `0030`–`0033` and the
  corrected **`0037-nuxel-s3nrn82-nci-duplicate-init-storm.patch`** (formerly 0034; renumbered after main's 0034–0036)
* `CONFLICT` (intentional, documented in `0027-...patch.README`): only
  `0027-nuxel-ssp-kernel-firmware-download.patch` — an experimental,
  superseded, non-required patch that deliberately overlaps 0023/0025/0026
  and must NOT be flashed.  **No required patch failed or was silently
  omitted.**  Log: `evidence/bootageddon/r2/prod-patch-apply.txt`.

### 13.3 Compile errors found in R1's 0034 and fixed in R2

R1 prepared 0034 but could not compile it (no pinned tree in the worktree).
The first real ARM64 build surfaced four compile errors in 0034; all were
fixed in the patch itself (no functionality disabled):

| error | fix |
| --- | --- |
| `'S3FWRN5_BOARD_VEN_WAIT_MS' undeclared` (it is `#define`d in `i2c.c`, private to that TU) | the post_setup CORE_RESET retry sleep uses a core.c-local `S3FWRN5_CORE_RESET_RETRY_MS 20` (same value) |
| `'S3FWRN5_AUTOSTART_DEFAULT' undeclared` | defined in `core.c` as `0` next to the other NUXEL defines |
| `struct device has no member 'dev'` on `&info->pdev->dev` (5 sites) | `info->pdev` is already a `struct device *` → log with `info->pdev` |
| `s3fwrn5_setup_suppressed()` defined but unused | wired into the userspace open path `s3fwrn5_nci_open()` (real cooldown/budget gate: refuses a re-open with `-EBUSY`/`-EHOSTDOWN` during the backoff window or after the retry budget is spent). The boot retry chain keeps its own `schedule_delayed_work()` backoff. |

The corrected 0034 forward-applies and reverse-applies cleanly on the
post-0019/0021/0033 pinned state (`git apply --check` + `--reverse --check`).

### 13.4 Build result

```
== build start 2026-12-27T19:53:12Z ==
== build done  rc=0 2026-12-27T19:57:50Z ==
```
Full `Image.gz dtbs modules` from a fresh output dir; **0 compile errors**
(the only `error:` text match in the log is a `scnprintf` string literal).
Outputs and SHA-256 (full manifest in `evidence/bootageddon/r2/prod-image-hashes.txt`
and `prod-dtbo-hashes.txt`):

| artifact | bytes | sha256 |
| --- | --- | --- |
| `arch/arm64/boot/Image` | 45 848 584 | `55b55b63fb0bbb557a3cf36684db551126053ce8055cee01f8cb63babfe546ef` |
| `arch/arm64/boot/Image.gz` | 16 403 929 | `ca1f383de72d114b9cc65faf73b227ce099717908ba987f90c45649144c3598d` |
| `vmlinux` | 308 651 176 | `489b30d31dcadaf52859d5e67cd3ee3039463dd0dbf29554269e545b1731d6cb` |
| `arch/arm64/boot/dts/samsung/exynos9820-beyond2lte_eur_open_*.dtbo` ×10 | — | see `prod-dtbo-hashes.txt` |

Kernel release: `4.14.253-gf7194c1d15ed-dirty` (LOCALVERSION_AUTO on the
patched pinned tree — the expected pinned-build release).

`nm vmlinux` confirms the new code is in the image: `s3fwrn5_autostart`,
`s3fwrn5_nci_open`, `s3fwrn5_nci_post_setup`, `s3fwrn5_i2c_irq_thread_fn`;
`strings Image` contains the 0034 log lines ("autostart=0" bring-up notice,
"NCI runtime ready (CORE_RESET + CORE_INIT)", "post_setup takeover budget").

**Modules**: the authoritative defconfig is monolithic — 0 `CONFIG_*=m`
entries, so the `modules` target produces 0 `.ko`.  Everything (incl. NFC,
USBNET, kbase, UDMABUF, userns) is built-in, exactly as the live kernel is.
The "modules" gate is therefore trivially satisfied by the built-in layout.

### 13.5 ABI / config gates (fail-closed)

| gate | result |
| --- | --- |
| `tools/s10plus/verify-kernel-config.py` | **PASS** 54/54 live capabilities (`CONFIG_NFC`, `NFC_NCI`, `S3FWRN5`, `S3FWRN5_I2C`, `DRM_VGEM`, `UDMABUF`, `USER_NS`, …) |
| `tools/s10plus/verify-kernel-nfc.py` | **PASS** — built-in NCI driver, `s3fwrn5_i2c.o` present, 10 DT sources carry `sec-nfc@27` at 7-0027 |
| `tools/s10plus/verify-kernel-usbnet.py` | **PASS** — ECM/ECM-subset/EEM/NAT, NCM teardown guard |
| `tools/s10plus/verify-kernel-userns.py` | **PASS** |

(`evidence/bootageddon/r2/kernel-gates.txt`.)

---

## 14. R2 — tests re-run (header-dependent tests now executed)

The R1 exclusions were two tests that read headers from the pinned tree
(`kernel/s10plus/.build/src/...`).  In R2 the built tree supplies those
headers (gitignored `.build/src` symlink to the production build tree), and
**all tests now run**:

| suite | R1 | R2 |
| --- | --- | --- |
| `tests/pwnage_bootageddon/` | 27 passed | **32 passed** (+5 new R2 storm cases) |
| `tests/pwnage65000/test_nfc_service.py` | 34 passed (+2 excluded) | **36 passed** (0 excluded) |
| `tests/pwnage65000/test_nfc_hce.py` | 10 passed | **10 passed** |
| `tools/bootageddon/s3fwrn5-sm/run.sh` (real `core.c` vs fake kernel surface) | 5 cases PASS | **5 cases PASS** |
| total executed | 76 | **83** |

R2 added 5 storm-regression cases (`test_nfc_storm_regression.py`):
malformed/truncated kernel reply → structured `ENETLINK` error + state READY
+ no re-init; controller non-response → bounded `NO_TAG` (no loop);
concurrent `enable()` from 4 threads → single open (only poll re-arm);
25× enable/disable toggling → bounded calls, no attempt growth; `cancel()`
during a scan → structured `CANCELLED`, state READY, prompt return.

`tools/bootageddon/nuxel-boot-profile.py --quick` re-run: JSON
`schema=nuxel.boot-profile/1`; `timings` separate `kernel_s`, `userspace_s`,
`systemd_total_s`, `home_ready_s`, `daily_ready_s`; absent device reads
honestly `null` (not 0).

---

## 15. R2 — systemd 258 re-verification (target version)

The handset runs **systemd 258.11-1.fc43** (journal: `systemd 258.11-1.fc43
running in system mode`).  Re-verified the 21 canonical units (19 installed
set + `nuxel-metrics.socket` + `seatd` as in R1) in a fresh Fedora 43
aarch64 guest (Lima, kernel 6.17.1-300.fc43.aarch64, **systemd 258**), with
phone-only executables stubbed `/bin/true`:

```
UNITS_WITH_VERIFY_DIAGNOSTICS=0
```

(`evidence/bootageddon/r2/systemd-verify-r2.txt`.)  No ordering cycles, no
`Before=multi-user.target`, restart limits honoured.  Essential ordering
(modem/incoming-call, NetworkManager, ZeroTier, audio, Home, lockscreen,
security, camera, suspend/resume) was not changed: NFC is off the boot path
ordering and the three unit defects stay fixed.

---

## 16. R2 — integration analysis (read-only; not merged)

Current `origin/main` = `6929974e` is **332 commits** ahead of this branch
(merge-base `679daeb3`).  Read-only inspection of the camera, USB-C,
earpiece, telephony and smoothness branches and main:

### 16.1 Patch-number collision (real, must be resolved on rebase)

Main has taken **0034 and 0035** for SSP:
* `kernel/s10plus/patches/0034-nuxel-bbd-nonsensor-rx-demux.patch` (+.required)
* `kernel/s10plus/patches/0035-nuxel-ssp-reset-peer-ownership.patch`

Our branch's `0034-nuxel-s3nrn82-nci-duplicate-init-storm.patch` therefore
**collides** with main's 0034 numbering.  The merged tree renumbers it to
**`0037-nuxel-s3nrn82-nci-duplicate-init-storm.patch`**, applied after main's
0034–0036 (the R2 combined-validation scratch copy used 0036 before the
camera patch took that number).  (No other branch inspected declares a `0034`.)

### 16.2 Combined stack validated in a disposable tree

In a disposable copy of the pinned source (`/tmp` scratch, not merged):
main's patch stack **+** our 0034 renamed `0036` applied cleanly in the R2 scratch tree (the merge now uses `0037` because main's SSP/MAX77705 patches occupy `0034–0035` and the camera patch occupies `0036`):

* `0034-nuxel-bbd-nonsensor-rx-demux` → APPLIED
* `0037-nuxel-s3nrn82-nci-duplicate-init-storm` → APPLIED in the merged stack (R2 scratch validation used 0036; no overlap with 0034/0035: SSP vs NFC)
* `0027` → documented intentional conflict (as on main)
* `0035-nuxel-ssp-reset-peer-ownership` → **MALFORMED on main** (`corrupt
  patch at line 49`; the first hunk's old-count is 7 but the body has 6
  context lines).  It is NOT `.required` on main, so the wrapper logs it and
  continues.  This is a main-side defect to flag, not caused by this branch.

Log: `evidence/bootageddon/r2/combined-patch-apply.txt`.

**Combined compile (disposable tree, not merged)**: the combined stack
(main's `0034-nuxel-bbd-nonsensor-rx-demux` + our renumbered `0036` +
everything else) was then compiled full (`Image.gz dtbs modules`, `-j6`,
same GCC 15 / fragment) in the VM:

```
== combined build start 2026-12-27T20:11:26Z ==
== build done  rc=0 2026-12-27T20:16:01Z ==
Image    sha256 c4278f41a3e48172443fe0c1669ec945d0018a5262c19448064ad804fce63cbc
Image.gz sha256 47dcac7b7b033020c85d03c7f52b3479dd77639318d1d3002e0a083a5b67eb2d
```
0 compile errors (only the `scnprintf` "error: buffer is full" literal);
`bbd_nuxel_peer_active` (main 0034) and `s3fwrn5_nci_post_setup` (our 0036)
both in `vmlinux`.  This confirms the combined kernel builds; the branch
itself is **not** merged and main's malformed 0035 is still excluded.

### 16.3 Other integration conflicts

| item | finding |
| --- | --- |
| `services/nuxel-nfc/nuxel_nfc/daemon.py` | main already merged equivalent NFC daemon hardening (`daac0198 nfc: bound daemon recovery, isolate discovery replies ...`, PR #129).  Rebasing this branch conflicts in daemon.py; take main's version and re-apply only any remaining delta. |
| `services/nuxel-nfc/systemd/nuxel-nfcd.service` | identical on main (bounded restart already merged). |
| unit fixes (`nuxel-bridge`, `nuxel-notifications`, `nuxel-bootmode-oneshot`) | still additive vs main — no conflict. |
| camera / usbc / ear / tel / smoothness branches | no kernel patch number conflict with our 0034 (they do not ship 0034); they share the common 0001–0033 series.  Camera work (cs/pwn-cam-*, cs/camageddon-m22b-final) adds DTBO/driver files, no ABI clash found. |
| moving-branch dependency | 332 commits behind main at R2; the merge takes main's 0034–0036 and renumbers ours to 0037; re-run the kernel gates after re-merging. |

---

## 17. R2 — candidate boot image (beyond2lte), gate PASS

Authoritative packaging: `boot/s10plus/build-candidate.sh` with the last
hardware-proven boot container as `--base` and the R2 production raw arm64
`Image` as `--kernel`:

```
bash boot/s10plus/build-candidate.sh \
  --base ~/x/nuxel/.recovery/perf18d/boot-kernel6-c14943d7.img \
  --kernel <prod Image, sha256 55b55b63…> \
  --no-dev-nodes --force \
  --out <candidate>/nuxel-beyond2lte-boot-bootageddon-r2.img
```

(`--no-dev-nodes`: the base ramdisk already carries `dev/console` and
`dev/null`; inserting them again produced a duplicate-member gate failure
on the first attempt — the gate correctly refused.)

| field | value |
| --- | --- |
| candidate | `nuxel-beyond2lte-boot-bootageddon-r2.img` |
| size | 57 671 680 (== BOOT partition; `partition_slack: 0`) |
| sha256 | `aea86bb758315caba6014fc66b1acb90af44327894da2834b21f86ebb4ecbe72` |
| base image sha256 | `c14943d7b450d9a502b1846fc0f53c13170c940ccf6489426d8fbf4e8ee392b3` |
| kernel | R2 prod Image `55b55b63fb0bbb557a3cf36684db551126053ce8055cee01f8cb63babfe546ef` (verified by unpack) |
| DTB (appended) | unchanged from base `49e9aba181b05fa1107d396a6b85ea2a2eb31628bf2fddb09a0de0220a6cc1c7` |
| ramdisk | lzma-alone, 2 424 832 B, same cpio as base (`0164497a…`) — /init is byte-identical to `boot/initramfs/init.sh` |
| cmdline | unchanged: `buildvariant=userdebug nuxel.device=s10plus root=/dev/block/platform/13d60000.ufs/by-name/userdata rootfstype=ext4 rootwait rw` |
| `verify-boot-image.py --partition-bytes 57671680` | **PASS** (rc 0) |

Report: `evidence/bootageddon/r2/candidate-boot-report.txt`; hash:
`candidate-boot-sha256.txt`.  The artifact itself is **not committed**
(gitignored build output, ~55 MiB).  Do not flash without the physical
mission.  Known-good rollback: the base image above (or `.recovery`
backup), readable on the host.

**Combined-kernel flash plan (separate)**: if the owner later flashes the
combined daily-driver kernel (main's 0034–0036 + our 0037), rebuild the
candidate from the merged stack and flash BOOT once; DTBO partition is
never overwritten.

---

## 18. R2 — CI, attribution and final gates

### 18.1 CI

PR #147's `Release preflight` (run 52126817339) failed on
`tests/pwnage_a84/test_a84_security_presets.py` →
`FAIL no plaintext PIN on disk`.  Root cause: the test did a naive
`'3838' not in json.dumps(d)` over a credential doc whose salted scrypt
salt/verifier are random hex strings.  A random hex value coincidentally
containing the digits `3838` occurs with p ≈ 0.13 % per run (measured by
sampling: `3838` appears in ~1/750 simulated docs); 300 local runs passed.
It is a **pre-existing flaky test** (unchanged since v1.0.0 on main), not
caused by this branch.  **Fixed forward** in this branch: the check now
asserts no stored field equals the PIN and no hex blob decodes to bytes
containing it (60/60 repeat runs, + sanity cases).  Baseline: current main's
`Release` workflow is also red (unrelated: "unpublished tag v0.9.90-beta
points to 8a9d0a1a…; bump VERSION") — so main is NOT green as a baseline.

The same flaky substring-on-hex pattern also existed in the Release preflight
pytest set: `tests/pwn-finger/test_fail_closed.py::test_req6_credentials_never_leaked`
(`assert pin not in raw`, pin `4829`) hit it on the R2 local run.  Fixed
forward the same way (parse the doc, no field equals the PIN / no hex blob
decodes to it).  After the fix: `65 passed`.

A local `tests/pwnage_a80/test_a80_lockscreen.py` run reports `keypad press
simulation (jsdom) passes` FAIL — a missing-node/jsdom environment issue in
this host, not exercised by this branch's changes (baseline).

### 18.2 Mandatory final gates

| gate | status | evidence |
| --- | --- | --- |
| production patch stack | **PASS** | 27 applied, only documented optional 0027 conflict, 0 required missing (§13.2) |
| full ARM64 kernel | **PASS** | rc=0, 0 compile errors, vmlinux linked (§13.4) |
| modules and DTBs | **PASS** | monolithic config → 0 .ko (by design); 10 beyond2lte .dtbo built (§13.4) |
| header-dependent tests | **PASS** | 36 NFC service + 10 HCE + 32 bootageddon + 5 harness (§14) |
| NFC regressions | **PASS** | 78 pytest cases + 5 harness cases = 83 executed (§14) |
| systemd validation | **PASS** | systemd 258, 21 units, 0 diagnostics (§15) |
| boot image | **PASS** | build-candidate + verify-boot-image rc 0 (§17) |
| checksums | **PASS** | image/dtbo/candidate sha256 recorded (§13.4, §17) |
| integration conflicts | **RECORDED** | 0034–0036 now owned by main; NFC patch renumbered to 0037, daemon.py merged preserving both sides, main 0035 malformed (§16) |
| physical finisher | **READY** (not run) | `docs/performance/BOOTAGEDDON-PHYSICAL-FINISHER.md` |
| CI | **FIXED-FORWARD** | a84 flake fixed; main Release red for an unrelated tag reason |
| remote parity | see §19 | |

### 18.3 Explicit state

* `HANDSET_ACCESSED=NO`
* `HANDSET_FLASHED=NO`
* `PHYSICAL_BOOT_QUALIFICATION=PENDING`

### 18.4 Offline completeness

* Offline **implementation**: ~100 % (kernel built + gated, boot image
  built + gated, unit + NFC code audited/tested, docs/finisher updated).
* Offline **qualification**: ~100 % of what can be proven without hardware
  (build, ABI/config gates, unit verify, NFC/regression tests, candidate
  gate).  The remaining copy of the checklist is the physical boot itself.
* **Overall**: implementation evidence-complete, physical qualification
  still pending — do not claim a boot-time win until the finisher measures.
* **BAM-O-METER**: 9.5/10 offline (not 10 while the BOOT flash/physical
  boot is unproven).

### 18.5 Remaining blockers

1. Physical handset (flashing the candidate + ≥5 comparable cold boots,
   NFC discovery/toggle, modem/network/audio/camera/suspend/thermal checks).
2. Rebase onto current main (`6929974e`): renumber our 0034 → 0036, take
   main's daemon.py, re-verify gates.  Main's 0035 patch is malformed and
   needs a main-side fix.


---

## 19. R2 — remote parity

* Branch pushed: `origin/cs/daily-driver-boot-optimize` head at R2 end
  (this ledger is committed on top, so the remote head is one commit later;
  verify with `git ls-remote origin refs/heads/cs/daily-driver-boot-optimize` —
  at R2 close: `dc8f822bc6624566b021b6db6b2b4fd2a4e54d92`, PR #147 headRefOid
  tracks it).
* PR #147 (`https://github.com/illdynamics/nuxel/pull/147`) still OPEN and
  authoritative, `headRefOid` = the pushed head; targets `main`.
* `mergeable: CONFLICTING` on GitHub: main advanced 332 commits since the
  branch base (`679daeb3`) and took patch numbers 0034/0035; the pull_request
  workflow (Release preflight) does not run while the PR is conflicting.
  The conflicts and exact resolution plan are in §16 (renumber our 0034 →
  0037, take main's daemon.py changes).  Per the mission, main/unrelated branches
  were NOT merged into this feature branch; standalone buildability is
  preserved (full kernel + candidate boot image built from this branch's own
  stack).
* R2 commits on top of `b1774a43`:
  `bde75e0f` 0034 compile fixes · `5af9a0fa` storm tests + a84 de-flake ·
  `2dc6e6bd` docs/evidence · `4c73d4bb` fail_closed de-flake.  The integration
  merge renames the NFC patch to `0037-nuxel-s3nrn82-nci-duplicate-init-storm.patch`
  (without changing its contents).

## 20. R3 integration and live preflight, 2026-12-31

[Physical acceptance](BOOTAGEDDON-PHYSICAL-ACCEPTANCE.md) supersedes all
earlier deployment advice and tracks the pending physical gates. Sections
1–19 describe historical engineering. The old standalone patch was 0034.
The existing local merge ccba5d8c had already moved it and its required
sidecar to 0037. Merge 022448bc integrated origin/main 988f4c1b, retained
main's bounded NFC daemon and repaired the SSP 0035 hunk count (6 old lines,
18 new). Both SSP changes are required. The camera-qualified handset uses
a modular config, a separate DT layout and strict camera build approval.
Do not deploy the R2 image. R3 recovered the exact live BOOT. At this
first checkpoint, no reboot or deployment had occurred.

## 21. Online R3 evidence and R4 staging, 2026-12-31

The online R3 session collected three normal warm profiles, one excluded
charger startup and one diagnostic recovery reboot. Changes 8939d018 and
c9b9608d address Bluetooth OFF restoration, user D-Bus startup for call
audio and consent, and portal ownership. The original 83 session regression
results and staging logs remain private. Main 988f4c1b was already integrated.

R4 verified the private captures and read the unchanged handset. The
[physical report](BOOTAGEDDON-PHYSICAL-ACCEPTANCE.md) gives the measured
Wi-Fi restart race behind 14b110d1 and the ten-file installer round trip.
Profiler ff3a0e3f rejects unverified cold intervals and records the original
early kernel markers. Focused native tests passed for Wi-Fi policy, restore
persistence and boot profiling (30 tests across the final files). No new
kernel build. The battery exceeded the test band and USB remained attached.
The next observations are baseline cold boots. No candidate deployment,
physical savings, acceptance, merge or release.

## 22. R4 offline engineering (2026-12-31)

**R4 accessed no handset.** Source, captured evidence and offline artifacts
only; no SSH/ADB, deployment, live restart, reboot, flash or VM. R5 owns all
physical operations and is not started automatically.

* Reconciled `origin/main` `a1d343b6` (13 tooling/docs commits, no
  boot-critical drift; `.gitignore` conflict only). No merge of PR #147.
* **EFS standalone userspace payload** (existing kernel, no partition/EFS
  write): `evidence/bootageddon/payloads/r4-efs/` —
  `efs-standalone.tgz`, `efs-rollback.tgz` (restores the captured live legacy
  drop-in `b519dd3b…`), `MANIFEST.json`, `README.md`, `SHA256SUMS`.
  Built by `tools/bootageddon/r4/build-efs-payload.py` (deterministic gzip).
  Captured live legacy state: `evidence/bootageddon/r4/efs/`.
  Temp-root install + rollback via `scripts/nuxel-live-install.py --root`
  passed (`tests/pwnage_bootageddon/test_efs_payload_dryrun.py`).
* R4 tests: `pytest -q tests/pwnage_bootageddon tests/pwnage37000/test_wifi_owner_controlled.py`
  → **65 passed** (R4). systemd 258.11 unit verification from R3 (24 units, 0
  diagnostics) still applies — the EFS oneshot is unchanged.
* Graphical handover, NFC candidate verification and camera requalification
  procedure are in [the R5 handover](BOOTAGEDDON-R5-HANDOVER.md).
* No savings measured; no candidate deployed; physical qualification pending.

## 23. R5 online deployment and warm measurements (2026-12-31)

R5 was executed on `nuxel-s10` (ZeroTier pinned alias). **Kernel unchanged**
(camera-qualified `a9697b31…` BOOT, running `4.14.253-g73727632c863-dirty`).
EFS legacy mount retired without stopping the active read-only mount;
`nuxel-efs-readonly.service` verified; R4 ten-file userspace payload installed
with 10/10 hashes matching the R4 stage; `location_source_policy.py` updated
to branch HEAD (`--no-block try-restart`); `nuxel-perf18s-webkit-build.service`
deferred off the boot path (rollback: `/var/lib/nuxel/live-deploy/`).

Warm `systemd-analyze` results after the fixes: kernel 4.509–4.549 s,
userspace 15.384–23.722 s, total 19.934–28.231 s; `local-fs.target` at
7.40 s (was ~52 s, the 44.6 s `dev-sda3.device` timeout is gone); Wayland
active at ~9.0 s (R3 warm median 55.4 s); multi-user reached 19.55–19.61 s.
No failed units; all launcher/EFS/NFC/audio/consent units active.

Open: first mapped launcher window at 29.64 s (≈19.6 s after the animation
stops at 10.07 s) — the owner's white/black gap; physical power-on timing,
cold boots, touch and NFC live behaviour remain unmeasured. Details:
[physical acceptance](BOOTAGEDDON-PHYSICAL-ACCEPTANCE.md#r5-online-run-20261231-warm-boots-only).

## R7 native checkpoint, 31 December 2026

38baa5ae integrates main through #133. defb8d47 packages the native player
handoff protocol, secure launcher, Phoc and wlroots, and address monitoring.
The earlier Phoc binary failed first presentation. The corrected build
retains the lock checks and gates mapped shields throughout the fade.
The [R7 record](BOOTAGEDDON-PHYSICAL-ACCEPTANCE.md#r7-interrupted-qualification-and-rollback)
and its manifests supersede earlier handset status. Keep the worktree.
