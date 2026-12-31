# MISSION 18B — THE FINAL SEAL
## PERSISTENCEAGEDDON × RELEASEAGEDDON
### NUXEL v1.0.0 — THE END OF BETA

**EXECUTION MODE: STRICT ACTION ONLY — HYPERFOCUS — FINAL FINISHER**

Repository: https://github.com/illdynamics/nuxel

Target handset: Samsung Galaxy S10+ SM-G975F / beyond2lte / rev26.

Target release: **v1.0.0 — STABLE, NON-BETA.**

## 0. MISSION OBJECTIVE

Finish the remaining M18B physical persistence acceptance gates, qualify the fully integrated daily-driver system, permanently deploy all necessary corrections, and publish the first official stable Nuxel v1.0.0 release.

This is the final integration and release mission, not another exploratory engineering campaign.

## 1. STRICT EXECUTION RULES

- ACTION ONLY. Inspect, execute, measure, correct, validate and finish.
- No endless planning, speculative research or unnecessary architectural redesign.
- No repeating previously accepted lengthy test matrices without a concrete regression or changed dependency.
- Preserve all accepted M18A, M21, M22, M23 and M24A work.
- Do not silently downgrade capabilities or disable functionality to manufacture a PASS.
- Do not fabricate physical evidence, test results or release success.
- Use bounded commands, retries and recovery procedures.
- No VM dependency.
- Use the existing M18B worktree and branch if present. Otherwise create `cs/pwn-m18b-final` from latest main.
- Exclusive handset ownership is mandatory during this mission.
- Necessary reboots, recovery operations, live deployments, commits, pushes, PR creation, merging, tagging and release publication are authorized.
- Physical owner interaction must be requested when genuinely necessary.
- Do not overwrite EFS, modem identity, calibration data or unrelated partitions.

## 2. RECONCILE THE EXISTING CHECKPOINT

Read:

- `docs/camera/mission18a-offline-handover.md`
- `docs/camera/mission18-persistence-acceptance.md`
- `docs/camera/CAMAGEDDON-CURRENT-STATE.md`
- `docs/camera/CAMAGEDDON-CONSOLIDATION-LEDGER.md`
- M23B R14 final acceptance and physical handover documents.
- Latest acceptance reports from all other daily-driver missions.

Known checkpoint:

- M18A integrated at `33fdfbba`.
- M18B checkpoint `d8017bb3`.
- 199 focused tests recorded.
- 10/10 selected installed files verified.
- Healthy current idle recorded.
- M23B six non-power gates merged through PR #171.
- Three warm reboots and one physical cold boot outstanding.

Reconcile these facts against current main and the actual handset.

Do not restart M18A from scratch.

## 3. INTEGRATE THE FINAL DAILY-DRIVER BASELINE

Fetch latest main and reconcile all completed mission branches and deployed artifacts.

Verify applicable accepted changes from:

- CAMAGEDDON
- USBCAGEDDON
- EARPIECEAGEDDON
- TELEPHONAGEDDON
- BOOTAGEDDON
- SMOOTHAGEDDON
- Bluetooth audio
- SCOOP01, SCOOP02 and SCOOP03
- Any additional missions completed before this execution.

Confirm that the handset is running the intended integrated release candidate.

Resolve genuine source/runtime drift before beginning final power qualification.

Do not merge unfinished unrelated experimental features.

## 4. RECOVERY AND PRE-POWER GATES

Restore and verify reliable recovery access.

Verify:

- SSH connectivity and correct handset identity.
- Known-good recovery artifacts and rollback manifests.
- Boot image and kernel/module compatibility.
- TWRP/Download Mode recovery procedure.
- Camera boot service and startup checker.
- Systemd ordering, dependencies and retry limits.
- Fail-closed behavior when camera prerequisites are unavailable.
- No orphan ISP processes, stale camera leases or unexpected active sensors.
- Native launcher startup and camera application discovery.
- GTK and PWA launch, Home, close and reopen.
- Camera role selection and all five sensors.
- Real photo capture, decoding and gallery visibility.
- Real video recording with microphone audio.
- Portal and camera privacy enforcement.

Finish only outstanding or invalidated acceptance gates.

Persist all corrections in tracked source, installation logic and packaging. No device-only fixes.

## 5. SUSPEND/RESUME QUALIFICATION

Execute the existing M18B suspend/resume acceptance contract.

Verify:

- Idle suspend/resume.
- Camera lifecycle recovery across suspend/resume.
- Camera resource release and reacquisition.
- Audio and microphone recovery.
- Display, touch, orientation and compositor recovery.
- Network reconnection.
- No stale locks, leaked buffers, stuck workers or kernel faults.

Capture evidence and correct genuine failures before proceeding.

## 6. THE FINAL FOUR POWER CYCLES

Complete the outstanding physical acceptance matrix:

1. Warm reboot #1.
2. Warm reboot #2.
3. Warm reboot #3.
4. Genuine physical cold boot from powered-off state.

A service restart, SSH reconnect or simulated power cycle does not count.

For every cycle:

- Record pre/post boot IDs and kernel identity.
- Measure boot-to-usable-shell time using the BOOTAGEDDON acceptance method.
- Verify automatic startup without manual repair commands.
- Verify camera boot gate and runtime readiness.
- Verify all five camera roles with bounded physical checks.
- Verify launcher and application lifecycle.
- Capture and decode real media.
- Verify microphone and audio functionality.
- Verify accepted daily-driver service persistence.
- Check failed units, kernel warnings, pstore, resource leaks and unexpected recovery activity.
- Restore healthy idle state.

Confirm previously accepted boot-time and graphics performance targets have not regressed.

If a power cycle fails, diagnose and correct the root cause. Requalify affected gates against the corrected final candidate.

Do not count historical boots performed before the final integrated baseline.

For the physical cold boot, request owner assistance when required.

## 7. WHOLE-SYSTEM DAILY-DRIVER SEAL

Use the M18B qualification window to confirm the final integrated system retains accepted functionality:

- Camera and media.
- Native Nuxel Phone application.
- Cellular registration and telephony.
- Earpiece and microphone full duplex.
- USB-C audio.
- Speaker and Bluetooth audio.
- Wi-Fi and networking.
- GPU acceleration and DMA-BUF/MemFd negotiation.
- Launcher, shell, display and touch.
- Power menu, shutdown and reboot.
- Suspend/resume.
- Boot performance.
- Privacy and permissions.
- Previously accepted device-specific functionality.

Reuse existing physical acceptance evidence where valid.

If a real inbound/outbound call or accessory interaction is required, request a short owner-assisted test rather than fabricating a result.

Do not introduce GNOME Calls as a dependency.

Do not expand scope into deferred M12 artistic calibration, unstarted M24B, experimental hardware codecs or unrelated unfinished features. Document these honestly.

Any issue that invalidates the agreed stable daily-driver release scope is a release blocker.

## 8. PERMANENT DEPLOYMENT AND PARITY

Ensure every accepted correction is:

- Tracked in Git.
- Included in the correct installation and packaging paths.
- Permanently installed on the handset.
- Automatically activated on boot.
- Protected by appropriate recovery and rollback mechanisms.

Verify installed artifact hashes against the final source/build manifest.

Remove temporary diagnostic overrides and experimental services created by this mission.

Preserve acceptance evidence and recovery artifacts.

Final handset state must be healthy, usable and persistent.

## 9. VERSIONAGEDDON — v1.0.0

Once the physical and integration gates pass, version-bump the entire Nuxel release consistently to **v1.0.0**.

Audit and update all applicable:

- VERSION files.
- Package metadata and manifests.
- Build and installation scripts.
- Runtime version reporting.
- Settings/About screens.
- Application release metadata.
- Distribution manifests.
- Release workflows.
- Device image names.
- Artifact naming and checksum generation.
- Documentation and README badges.
- Release notes and changelog.
- Upgrade and installation instructions.

Remove obsolete beta labels from current release metadata.

Preserve historical beta release references and historical acceptance evidence.

Do not blindly replace independent third-party dependency versions.

Verify that the version displayed by the installed Nuxel system is v1.0.0.

If versioning or packaging changes alter qualified runtime behavior, repeat affected physical acceptance checks.

## 10. DOCUMENTATIONAGEDDON

Update all affected documentation to reflect the actual final state:

- README.
- CHANGELOG.
- Installation and recovery guides.
- Device compatibility matrix.
- Architecture and feature documentation.
- Daily-driver readiness.
- Camera acceptance documentation.
- M18B implementation plan.
- M18B final run ledger.
- Current-state and consolidation documents.
- Known limitations.
- v1.0.0 release notes.

Explicitly distinguish physically qualified beyond2lte functionality from beyond1ltexx build compatibility.

Do not advertise unverified features or claim universal hardware support.

Record actual power-cycle results, boot times, test counts, installed hashes and remaining non-release-blocking limitations.

## 11. FINAL REGRESSION AND GITHUB PR

Run the appropriate focused and release regression suites.

Verify:

- No unresolved release-blocking failures.
- `git diff --check` passes.
- No accidental secrets or private handset data in committed evidence.
- Clean and consistent release metadata.
- Both supported S10 device build targets remain valid.
- Release workflow correctly handles all required artifacts.

Git add, commit and push all mission-owned changes.

Create the final PR targeting main:

**NUXEL v1.0.0 — Final Persistence Qualification & Stable Release**

Include physical acceptance results, regression results, release scope, known limitations and source/runtime parity evidence.

Wait for required CI checks.

Resolve failures and merge the PR into main once all required gates pass.

Merge is explicitly authorized.

## 12. RELEASEAGEDDON — PUBLISH v1.0.0

Ensure the final v1.0.0 tag points to the qualified merged main commit.

Use the repository's existing release workflow and avoid duplicate tag/release creation.

Verify:

- Tag: `v1.0.0`.
- Release name: `Nuxel v1.0.0`.
- Draft: false.
- Prerelease: false.
- Published stable release.
- Marked latest where appropriate.
- beyond2lte release artifacts present.
- beyond1ltexx release artifacts present.
- Complete and correct checksums for both devices.
- Release assets are downloadable.
- No missing, overwritten or incorrectly named artifacts.
- Release notes match the actual supported functionality.

Do not report completion while release workflows are pending or failed.

If the final release fails, correct the root cause without rewriting published tags or release history unsafely.

## 13. CLEANUP AND FINAL REPORT

After successful merge and verified publication:

- Synchronize local main.
- Confirm all mission changes are safely merged.
- Remove the completed M18B worktree if clean.
- Remove temporary mission resources.
- Preserve final evidence and recovery files.

Report:

```text
MISSION_18A_COMPLETE=
MISSION_18B_COMPLETE=
CAMERA_PERSISTENCE=
SUSPEND_RESUME=
WARM_REBOOTS_PASSED=/3
PHYSICAL_COLD_BOOT_PASSED=/1
POWER_QUALIFICATION=/4
BOOT_TIMES=
DAILY_DRIVER_REGRESSION=
SOURCE_RUNTIME_PARITY=
LIVE_DEPLOYMENT=
VERSION=v1.0.0
DOCUMENTATION_UPDATED=
GIT_COMMITTED=
GIT_PUSHED=
FINAL_PR=
MERGED_TO_MAIN=
RELEASE_TAG=
RELEASE_PUBLISHED=
RELEASE_PRERELEASE=FALSE
BEYOND2LTE_ARTIFACT=
BEYOND1LTEXX_ARTIFACT=
CHECKSUMS_VERIFIED=
WORKTREE_CLEANUP=
KNOWN_LIMITATIONS=
RELEASE_URL=
BAM_O_METER=/10
```

Only declare `MISSION_18B_COMPLETE=YES` and `NUXEL_V1_RELEASE_COMPLETE=YES` when all applicable acceptance and publication gates genuinely pass.

If blocked, report the exact blocker and smallest necessary next action.

**FINISH IT. SEAL IT. SHIP IT.**

**NO MORE BETA. BAMALAM.**
