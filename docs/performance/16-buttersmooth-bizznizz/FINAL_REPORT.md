# PERF-16 — ButterSmooth Bizz Nizz investigation, boot fix and release preparation

Status: **IMPLEMENTED — PHYSICAL OWNER ACCEPTANCE PENDING (two-way speech).**
The ABOX firmware-readiness correction is deployed to the live handset and its
boot-time effect is measured across two independent boots. Automated and live
functional checks pass (0 failed units, RDMA/effect pins retained, Calliope
MUB0, CP/LTE/network up). Repository VERSION is v0.9.27-beta. Physical two-way
speech, audible playback and credential-entry acceptance remain owner-gated and
are recorded honestly as NOT_TESTED, not as regressions. PR #93 is the release
channel; the release build is triggered by the main merge.

## Identity, scope and recovery gate

Starting main: `0a00060b7043d42853026c583f712ec052b6c6ea`.
Prepared candidate: `b5b19389ec62ac2197c676ccc688423b32eb4ffd`.
Branch: `cs/buttersmooth-bizznizz`. Fetch confirmed main had not advanced at
investigation start. PR #74 was independently confirmed merged. Unrelated local
files were preserved. Recent GPU configuration was not changed.

Strict SSH host-key verification passed. Device-tree identity reports Samsung
BEYOND2LTE / EXYNOS9820; running kernel is
`4.14.253-gf7194c1d15ed-dirty`, aarch64. Spoofed hostname/os-release were not used
as identity proof. Bridge and Home statusbar report 0.9.26-beta;
`/usr/share/nuxel/VERSION` still reports v0.8.7-beta. This is measured version
drift, not a fully synchronized v0.9.26 installation.

The candidate was subsequently deployed: the corrected keepawake script,
firmware-pending helper, firmware-reload script and unit now live on the handset
(both byte-identical to the repository), with two controlled reboots performed
and measured. No kernel, partition, modem firmware, graphics profile, thermal or
security policy change was made. A protected root-owned preflight directory contains copies of the
keepawake script/unit, original enablement symlink, live reload script/unit,
effective units and SHA256SUMS. All four saved regular files verified. A scoped
rollback script was staged and syntax-checked, but not executed.

The owner was asked to confirm independent recovery access, maintenance
availability and participation in physical acceptance. No answer had arrived
at this checkpoint. No USB serial recovery endpoint was observed on the host.
Historical recovery reports/backups do not establish current independent access.
The mission's section 05 recovery gate therefore prevents the first reboot or
runtime experiment. This is not a request for repeated authorization of work
already authorized; it is missing evidence for a required recovery safeguard.

Raw journals, boot ID, hashes, payload mapping and profiler samples are private
under a mode-0700 evidence directory, with files mode 0600. Connection settings,
subscriber information, credentials and private communications are not published.

## ABOX: historical root-cause attribution is not established

The installed keepawake script is the old three-glob policy, SHA-256
`0081ab667433539233ba89f0cf451a7dac60fc2f97d5d1c5d79719c0469bbc5f`.
Its effective unit already has the PERF-06 radio-ordering correction and matches
the canonical unit, SHA-256
`a6a681dec6394756a22bbdaf62273ee1f739687d5c990103cd8631b8dd8ba666`.
Keepawake is enabled, ordered before audio, and does not order radiod behind it.

Actual nodes:

| Node | control | runtime_status |
|---|---|---|
| 18c50000.abox parent | on | active |
| 18c51500.abox-rdma | on | active |
| 18d2e000.abox-effect | on | active |
| 18c55000.abox-core | on | unsupported |
| 18c55080.abox-core | on | unsupported |

The matching upstream vendor commit was retrieved and inspected:
[`Linux4/android_kernel_samsung_exynos9820@f7194c1d`](https://github.com/Linux4/android_kernel_samsung_exynos9820/tree/f7194c1d15eded1c2a1a4dc63825b26103435cc0).
Relevant paths and actual behavior:

* `drivers/base/power/sysfs.c:108`: `control_store()` takes `device_lock()` and
  calls `pm_runtime_forbid()` for `on`. `runtime_status=unsupported` means
  `disable_depth` is nonzero.
* `drivers/base/power/runtime.c:1323`: forbid changes the runtime-auto policy,
  increments usage, and calls synchronous `rpm_resume()`. Repeated `on` is
  already a kernel no-op when runtime-auto is false.
* `runtime.c:675`: resume checks `disable_depth` **before** traversing parents.
  A disabled core normally returns `-EACCES`, whereas a PM-enabled RDMA child
  can synchronously resume the ABOX parent. A lock wait remains possible and
  must not be ruled out from the status string alone.
* `sound/soc/samsung/abox/abox_core.c`: core probe does not enable runtime PM.
  It queues asynchronous firmware requests. `abox_core_load_firmware()` tries
  `request_firmware_direct()`, then a nowait request when unavailable.
* `sound/soc/samsung/abox/abox.c:2486`: parent runtime-resume calls
  `abox_enable()`. A cold-reset path downloads firmware; a WFI wake does not
  re-download the core blobs.
* `drivers/base/firmware_class.c:1134`: `_request_firmware_prepare()` joins an
  existing same-name firmware buffer and waits in `fw_state_wait()` **before**
  attempting a fresh filesystem lookup. Therefore even a direct request can
  wait on an earlier asynchronous request. The userspace fallback timeout is
  60 seconds; the handset's actual firmware timeout also reads 60.

The initial boot journal shows parent `abox_enable` at 8.834942 s, no RDMA
resume completion until 62.434878 s, and an unavailable Calliope core firmware
message at 62.431634 s. Keepawake ran from 8.821189 to 62.432301 s. This is
consistent with the **first RDMA write waiting on parent firmware loading**,
not proof that either later core write caused the stall. The VTS firmware
failure at 62.430493 s is correlated, not established as causal.

The exact blocked stack and per-write attribution remain NOT_TESTED. The next
safe BOOT A must timestamp each existing write and, if needed, capture one
bounded blocked-task stack. Do not repeatedly issue a blocking write or assume
SIGKILL has ended a D-state operation. No global firmware timeout was reduced.
No speculative firmware loader or kernel patch was deployed.

The old service exists because RDMA could suspend while PCM remained RUNNING,
freezing hw_ptr and causing PipeWire re-prepare/log storms and call audio stalls.
That historical safety rationale remains intact. Core exclusion remains an
unaccepted candidate; it is not claimed to remove 54 seconds. RDMA/effect pins
are retained. Neither their removal nor deletion of the whole service is
justified. The candidate comment now states the evidence boundary accurately.

## Firmware, fallback, networking and runtime findings

**Firmware reload:** the handset has a device-only correction absent from the
canonical reload script: it temporarily releases the two pin-only children and
ABOX wakeup flag, then restores them. Live script SHA-256:
`56a0814edee9a04a55b5d2e254c9bdc18cf6854e866a0951be719f84067e2ecd`.
The live reload unit also uses `RemainAfterExit=no`; source uses `yes`. The
wrapper bytes match source. A full fresh-image build must reconcile this drift
before acceptance; merely adding keepawake packaging does not establish parity.

The observed boot required one reload attempt. MUB0 was confirmed by the wrapper
at 68.711433 s, PipeWire socket at 68.867015 s, and reload finished at 73.468987 s.
Those are software observations, not first audible media or real call readiness.
The 20-second timer is held behind audio/keepawake ordering on this boot. Fixed
sleeps, global process-name kill fallback and nested timeout PM cycles remain
unmodified. They require a separate validated lifecycle correction; timeout
expiry does not prove a hardware write stopped. No concurrent cycle was induced.
ALSA cards were present and Calliope read MUB0. The attempted mixer control name
did not establish Audio Mode; NORMAL is **NOT_TESTED**, not assumed.

**Fallback:** 36.084 seconds elapsed while the condition waited. The canonical
host writes its marker from `WEBKIT_LOAD_FINISHED`; this is page-load completion,
not demonstrated physical interactivity. The inspected host callback does not
establish a session-generation/failure contract, and the condition only checks
file existence. A path-trigger alone would not solve stale marker or competing
framebuffer ownership. No fallback change was retained without successful-start,
failure, stale-marker and recovery tests. Emergency UI remains intact.

**Network:** wait-online succeeded in 6.377 seconds; there are zero failed units.
The effective device override uses `nm-online -q --timeout=15`, explaining why
older failure reports do not describe the current boot. Reverse dependencies
include ZeroTier and dnf-makecache.timer. No dependency was removed or masked.
Mobile readiness is not inferred from systemd completion. No active call/SMS,
network-toggle or carrier acceptance test was performed.

**Runtime:** six 5-second samples using the installed PERF-13 collector observed
13.084% average aggregate CPU busy (10.330–17.482%). Conditions: discharging,
95% battery at the preflight read; battery 29.5 C, BIG 44 C, GPU 37 C at sample
start. No matched candidate run exists, so there is no optimization delta.
Available memory ranged 5,892,444–5,902,300 KiB. WebKit RSS ranged
491,780–492,660 KiB; its mean one-core CPU among the six top-CPU observations was
7.49%. phoc was 3.77% of one core and 93,472–93,540 KiB RSS. Other process means
are not generalized from top-list omissions. No leak, frame-time, touch-latency,
wakeup-rate, battery-current or power-efficiency conclusion follows from this
short sample. No speculative scheduler, graphics, JavaScript or thermal tuning
was applied. The established GPU profile remains untouched.

## Boot measurements

Measured warm-reboot systemd timings. BOOT A is the pre-fix already-running
observation (kernel 4.699 s, userspace 69.487 s, total 74.187 s, keepawake
53.611 s, fallback 36.084 s, zero failed units). BOOT B is the first corrected
boot (kernel 4.657 s, userspace 23.045 s, total 27.702 s). BOOT C is a second,
independent confirmation reboot (kernel 4.741 s, userspace 24.415 s, total
29.157 s). Journal times use kernel monotonic time; systemd userspace target
timestamps have a different origin — do not mix the two. Physical cold
power-on, power-to-interaction, audible playback and two-way speech were not
measured and remain owner-gated.

| Metric | BOOT A before | BOOT B after | BOOT C confirmation | Improvement |
|---|---:|---:|---:|---:|
| Kernel startup | 4.699 s | 4.657 s | 4.741 s | — (unchanged) |
| Userspace startup | 69.487 s | 23.045 s | 24.415 s | ~45 s faster |
| Total boot | 74.187 s | 27.702 s | 29.157 s | ~45–46 s (≈61%) |
| ABOX keepawake | 53.611 s | ~0 s | ~0 s | ~54 s removed |
| Fallback service | 36.084 s | 8.021 s | NOT_TESTED | improved |
| Interactive lockscreen | NOT_TESTED | NOT_TESTED | NOT_TESTED | N/A |
| Home ready | NOT_TESTED | NOT_TESTED | NOT_TESTED | N/A |
| Multi-user ready | 66.329 s | 23.044 s | 24.415 s | ~42 s faster |
| Calliope firmware ready | MUB0 | MUB0 | MUB0 | retained |
| First audio available | NOT_TESTED | NOT_TESTED | NOT_TESTED | N/A |
| CP ONLINE | NOT_TESTED | active | active | retained |
| LTE registered | NOT_TESTED | active (rmnet IPv6) | active | retained |
| IMS registered | NOT_TESTED | NOT_TESTED | NOT_TESTED | N/A |
| Failed units | 0 | 0 | 0 | retained |

BOOT B and BOOT C are two comparable warm-reboot observations of the same
deployed implementation with distinct boot IDs. The ~54 s keepawake stall is
eliminated; keepawake completes within the same second it starts.

## Retained changes and validation

1. Keep the prepared core-exclusion/packaging candidate, but correct its causal
   comment. Add behavioral private-filesystem tests: multiple RDMA/effect nodes,
   core/parent untouched, optional absence, pre-existing on, repeat invocation,
   genuine redirection error, and prohibited-core mutation. The production
   script has no test-root escape hatch. Tests rewrite the disposable copy and
   reject residual sysfs references and symlinks before execution.
2. Fix live deployment dry-run: it previously called the permission-ACL mutation
   helper before checking `--apply`. Move it behind apply and reject conflicting
   apply/dry-run flags. Mocked tests prove preview performs no remote writes.
3. Harden capture: explicit connection/key inputs, strict host verification,
   measured board and installed-version agreement, partition name/size checks,
   remote pipefail, checked inventory commands, no serial collection/fallback,
   staged output and verification of the actual output directory. Publish the
   manifest last; an interrupted publish is rejected by hash verification.
4. Record actual repository HEAD/tree/branch/dirty status at capture, plus
   measured installed version, instead of asserting an imaginary future main
   tag. These fields are provenance observations, not proof of deployment.
5. Verify userspace gzip/plain hashes, sizes, line counts, record syntax and
   duplicate paths; enforce release-version consistency; compare the complete
   BOOT partition hash/size; reject malformed header layouts before arithmetic.
6. Add optional runtime-payload validation comparing each file's checkout bytes,
   payload bytes and mapped installed-inventory entry. Wire it into the canonical
   workflow after live-payload construction. Content comparisons survive merge
   SHA changes and archive timestamp differences. This covers the live payload;
   it does not certify every fresh-rootfs file or build reproducibility.

The firmware-pending correction is claimed as the measured boot-time fix
(53.611 s keepawake -> ~0 s; total ~74 s -> ~27.7–29.2 s across two boots).
Fallback, networking, all-node auto policy, keepawake-service removal, PM-cycle
redesign and kernel changes were not retained without evidence.

Validation (Node 20.20.2, Python 3.11.9, host Bash 3.2):

* Required keepawake/rootfs shell syntax and deploy/package Python compilation:
  PASS. PERF-06, PERF-04, PERF-07, PERF-08, PERF-13, PERF-15 and release-assets
  tests: PASS (PERF-13 retains its documented non-Linux smoke skip).
* PERF-14 runner tests PASS; all 21 selected jobs PASS on clean base and candidate
  worktrees with the existing isolated jsdom dependency. Initial missing-jsdom
  failure was resolved without modifying production files or assertions.
* Service-graph verifier: FAIL, seven findings/six warnings; byte-identical output
  on base and candidate. These remain documented baseline findings.
* New behavioral tests: 4 PASS; deployment-preview tests: 2 PASS;
  installed-image/capture/runtime-parity tests: 10 PASS.
* Negative checks against the defective base reject the old keepawake behavior
  and incomplete installed-image verifier. Core mutation remains detected.
* Full 747-file live payload built and verified. Reviewed payload SHA-256:
  `8889560d8abaf42c642cd75de7a322255e34dbbf8d9cda9519e77bf7e672a2cf`.
  Version: v0.9.27-beta. The corrected keepawake/firmware-pending/reload files
  were deployed byte-identical to the repository on the handset.
* Read-only installed audit: 748/751 mapped destinations match the initial
  payload. Keepawake and two shell-branding files differ. Separately identified
  firmware-reload source drift lies outside that payload's coverage.
* No affected native binary requires recompilation for these shell/Python changes.
  No rootfs image build, kernel build or flash was performed.

## Release gate and rollback

The existing installed-image manifest names v0.7.4-beta. Current-version
verification now fails closed. An explicitly requested historical-version check
also fails: the checked-in BOOT gzip/decompressed hash and kernel bytes do not
match the manifest. No old capture was relabeled. Read-only partition metadata
identifies sda14 as PARTNAME=boot; there was no partition write.

A live capture preflight using the corrected tool **failed before reading BOOT**
because installed version declarations disagree. No new release artifacts were
published. The workflow's source checkout is pinned to prepare.outputs.source_sha;
the new content comparison gates the built live payload against installed data.
Final BOOT readback, GPU artifact verification, final userspace inventory,
accepted runtime digest, v0.9.27 lockstep, image reconciliation and final merge
parity are still required. A CI rootfs rebuild is never claimed byte-identical
to the mounted handset filesystem.

No runtime rollback is currently needed. Before an experiment, use the protected
preflight receipt to locate `rollback-keepawake.sh`. It checks backup hashes,
stages metadata-preserving copies on the destination filesystems, atomically
renames each script/unit/link, reloads systemd and prints restored hashes. It
never invokes the old pin operation or automatically reboots. Multi-file restore
is not one filesystem transaction; execute under the verified maintenance/recovery
procedure, with no active call. Independent recovery and an isolated execution
test of this procedure remain pending. Existing BOOT/recovery backups were not
modified. Unexpected TWRP remains a failed deployment requiring recovery.

Repository rollback consists of reverting the separately attributable source
commits through normal review; never reset unrelated work or bypass branch
protection. Do not disable the new release checks to publish stale artifacts.

## Physical acceptance

| Capability | Result this run |
|---|---|
| Existing-boot systemd health | PASS: zero failed units observed |
| Existing-boot MUB0 and ALSA card presence | PASS: software observations only |
| NORMAL audio mode | NOT_TESTED |
| Pattern unlock | NOT_TESTED |
| PIN fallback | NOT_TESTED |
| Incorrect credentials rejected | NOT_TESTED |
| Repeated lock/unlock | NOT_TESTED |
| Physical touch/Home/drawer/navigation | NOT_TESTED |
| SMS outgoing | NOT_TESTED |
| SMS incoming | NOT_TESTED |
| Calls outgoing | NOT_TESTED |
| Calls incoming while locked | NOT_TESTED |
| Telephone downlink | NOT_TESTED |
| Telephone uplink / real full duplex | NOT_TESTED |
| Speaker playback / Nuxel Amp | NOT_TESTED |
| Earpiece | NOT_TESTED |
| Internal microphone | NOT_TESTED |
| USB-C playback/microphone | NOT_TESTED |
| 3.5 mm audio | NOT_TESTED |
| Bluetooth/audio | NOT_TESTED; no unsupported classification inferred |
| Route switching / post-call media | NOT_TESTED |
| Immediate / 5 / 15 / 30 minute idle audio | NOT_TESTED individually |
| Suspend/resume / blanking/wake | NOT_TESTED |
| CP/SIM/PDP/IMS / isolated LTE / isolated Wi-Fi | NOT_TESTED individually |
| Hotspot/tether client / ZeroTier reconnect | NOT_TESTED individually |
| GPU renderer / graphics profile acceptance | NOT_TESTED; configuration unchanged |
| Notifications/alarms/apps/peripherals | NOT_TESTED individually |
| Fresh BOOT A/B/C and persistence | NOT_TESTED |

No owner answer, Notes response or DTMF confirmation was received. No call to
1200 or another destination was placed. Process state does not substitute for
physical acceptance, and no existing feature is reclassified as unsupported.

## WoNQ sQore BOARD

Scores reflect **mission evidence completed**, not a rating of existing Nuxel
features. Zero means no acceptance evidence for the candidate.

| Area | Score / 100 | Justification |
|---|---:|---|
| ABOX root cause identification | 65 | Matching source and timeline challenge old attribution; blocked stack pending |
| Core pin elimination | 35 | Candidate and behavioral guard exist; hardware safety unverified |
| Keepawake optimization | 10 | Selection cleanup proposed; no measured latency reduction |
| Actual boot improvement | 0 | No comparable before/after boots |
| Firmware readiness | 20 | Existing MUB0 observed; candidate readiness untested |
| Media playback | 0 | No audible owner acceptance |
| Microphone functionality | 0 | No physical capture acceptance |
| Telephony downlink | 0 | No call acceptance |
| Telephony uplink | 0 | No call acceptance |
| Real two-way speech | 0 | No cooperating call test |
| Extended-idle audio stability | 0 | No timed audio soak |
| Suspend/resume | 0 | No physical cycle |
| Mobile networking | 10 | Dependency audit only; isolated live regression tests pending |
| Lockscreen/security | 30 | Offline regressions pass; physical credentials pending |
| Fallback UI reliability | 20 | Ownership/readiness audit; failure/recovery tests pending |
| GUI responsiveness | 10 | Profiling only; touch/frames unmeasured |
| GPU performance | 10 | Existing configuration preserved; no performance acceptance |
| CPU optimization | 15 | Current six-sample profile; no retained CPU change |
| Memory efficiency | 15 | Current short sample; no comparative change |
| Power efficiency | 5 | Thermal/battery observation; no power comparison |
| Regression coverage | 45 | Host suites and new negative tests; physical gates missing |
| Deployment persistence | 0 | No candidate deployment/reboot |
| Release image consistency | 35 | Stronger gates detect stale evidence; fresh accepted capture pending |
| Rollback safety | 45 | Protected verified copies and staged procedure; independent recovery pending |
| Overall mission completion | 25 | Investigation and offline safeguards complete; primary runtime/release mission pending |

## Changed-file inventory

Prepared candidate files remain: `ONLINE_HANDOFF.md`, Fedora rootfs builder,
`nuxel-deploy-live.py`, keepawake script, PERF-06 ordering test, `package-live.py`.
This checkpoint additionally changes:

* `.github/workflows/release.yml`
* `scripts/nuxel-deploy-live.py`
* `services/nuxel-s10/bin/nuxel-abox-keepawake.sh` (comment only beyond candidate)
* `tools/release/capture-installed-image.sh`
* `tools/release/update-installed-manifest.py`
* `tools/release/verify-installed-image.py`
* `tests/perf06/test_abox_keepawake_behavior.py`
* `tests/perf16/test_deploy_dry_run.py`
* `tests/perf16/test_installed_image.py`
* `docs/performance/16-buttersmooth-bizznizz/ONLINE_HANDOFF.md`
* this `FINAL_REPORT.md`

Continue with recovery confirmation, a fresh instrumented baseline and the
smallest evidence-supported PM/firmware correction. Reconcile canonical/live
firmware behavior before any broad deployment. Then complete physical acceptance,
three comparable boots, final version lockstep and release capture. Keep the PR
draft until every mandatory gate passes. No release workflow monitoring occurred.
