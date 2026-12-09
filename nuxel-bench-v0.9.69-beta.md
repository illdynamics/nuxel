# NUXEL — OPERATION BOOMING PENGUBENCH BIZZNIZZ BOSSMAN
## THE FULL MONTY — v0.9.69-beta

**ACTION MISSION. EXECUTE, MEASURE, QUALIFY, DOCUMENT AND MERGE.**

Repository: https://github.com/illdynamics/nuxel

Feature branch: `cs/pengubench-v0.9.50-full-monty`

Existing draft PR: https://github.com/illdynamics/nuxel/pull/115

Local worktree: `~/x/nuxel-pengubench`

Physical device: Samsung Galaxy S10+ SM-G975F, beyond2lte, Exynos 9820, Mali-G76 MP12.

SSH host: `nuxel-s10`

Existing benchmark workspace: `/work/bench20261208/`

Final release target: **v0.9.69-beta**

Primary deliverable: root-level `./scores.md`

## 1. Mission authority

The owner authorizes all necessary benchmark-related investigation, downloads, isolated dependency installation, compilation, compatibility corrections, execution, telemetry collection, documentation, Git commits, pushes and final PR merge within the safety boundaries of this mission.

Execute the original Operation Booming PenguBench Bizznizz Bossman mission in its entirety, with the following overrides:

- Use the new dedicated feature branch.
- Use existing PR #115.
- Final version is v0.9.69-beta.
- Do not reopen or duplicate the completed ButterSmooth graphics PR.
- Do not rebuild WebKitGTK or the production graphics stack unnecessarily.
- Do not modify unrelated production components to improve benchmark scores.
- Preserve all concurrent Nuxel development.
- Time and token consumption are not reasons to abandon the mission.

## 2. Reuse the completed offline preparation

Read and inspect:

- `tools/benchmarks/PENGUBENCH.md`
- `tools/benchmarks/pengubench.py`
- `tools/benchmarks/pengubench-plan.json`
- `tools/benchmarks/pengubench-gfx.py`
- `tests/benchmarks/test_pengubench.py`
- `tools/benchmarks/trex1080p.py`
- `tools/benchmarks/trex-campaign.sh`
- `tools/benchmarks/nuxel-sys-sample.py`
- `benchmarks/trex1080p/README.md`
- `bench.md`
- `benchboss.md`
- Existing graphics qualification documentation and receipts.

The offline preparation contains 55 benchmark configurations and 26 prepared launch configurations, including all twelve pinned upstream GFXBench descriptors.

Do not rewrite working tooling unnecessarily.

First run all offline tests, Python compilation checks, shell syntax checks and dry runs. Fix any issues discovered.

Complete the remaining live-dependent adapters and verify every executable and environment before launching the campaign.

## 3. Reconcile latest main and live device

Fetch origin and merge the latest origin/main into the feature branch.

Inspect the actual deployed Nuxel version and graphics component hashes.

Preserve all newer mobile networking, telephony, boot optimization, graphics and application improvements.

If another mission is using the physical Samsung, coordinate exclusive access. Never run competing official benchmarks or interrupt unrelated processes.

Verify the actual Mali-G76 Panfrost renderer, EGL/GLES stack, Phoc, wlroots, DMA-BUF transport, native DECON backend and installed WebKitGTK runtimes.

The benchmark target is the latest qualified production implementation, not an obsolete runtime.

## 4. Prepare every benchmark for automatic execution

Reuse the existing GFXBench compilation and native launch wrapper.

Recover and preserve all required compatibility patches.

Prepare all twelve standardized GFXBench configurations:

- T-Rex onscreen and 1080p offscreen.
- Manhattan onscreen and 1080p offscreen.
- Manhattan ES 3.1 onscreen and 1080p offscreen.
- Car Chase onscreen and 1080p offscreen.
- Aztec Ruins Normal onscreen and 1080p offscreen.
- Aztec Ruins High onscreen and 1440p offscreen.

Use the actual pinned upstream descriptors already recorded in the campaign manifest.

Do not modify shaders, geometry, textures, scene complexity, timing or workload quality.

Use the existing strict T-Rex offscreen qualification protocol, including validation, two warm-ups, ten valid measured runs and 30 minutes of repeated sustained testing.

Investigate the historical approximately 60 FPS offscreen ceiling. Determine whether it is a synchronization artifact, actual GPU throughput, CPU overhead, bandwidth limitation or another measured bottleneck.

Prepare GLMark2 ES2 Wayland, native GLES2, BrowserBench, WebGL Aquarium, DMA-BUF stress, UI performance and endurance adapters.

Use isolated benchmark dependencies. Preserve the production graphics stack.

## 5. Execute all benchmark phases

Execute all applicable cases in the PenguBench manifest and original mission.

Perform the required warm-ups and repeated measured runs.

For browser benchmarks, test GTK3 and GTK4 WebKitGTK separately wherever applicable.

For each run record:

- Exact source and runtime identity.
- Benchmark version and workload.
- Actual renderer and graphics API.
- Effective rendering dimensions.
- Individual scores.
- CPU/GPU utilization and frequencies.
- Thermal behavior.
- Battery state and power measurements where validated.
- Memory usage.
- GPU faults and synchronization errors.
- Raw output and rendering correctness evidence.

Retain failed attempts and record exclusion reasons.

Never fabricate data or convert unsupported configurations into zero scores.

Use the median as the representative benchmark result.

Continue independent tests when individual workloads remain technically unsupported, provided device safety and scientific validity are preserved.

## 6. Thermal and system safety

Keep all standard thermal protection active.

No overclocking, voltage changes, refrigeration or artificial cooling.

Use comparable starting temperatures, stable power, consistent brightness and controlled test conditions.

Do not use cooldown intervals during continuous endurance workloads.

Monitor battery health, thermal warnings, GPU faults and system stability in addition to the automated runner's GPU temperature threshold.

On a genuine safety issue, terminate the affected workload, preserve evidence and restore safe production conditions.

Never flash or replace BOOT, DTB, DTBO, modem firmware or recovery as part of this benchmark mission.

## 7. Real-world performance and zero-copy qualification

Measure at least 100 UI transitions and sustained UI performance.

Measure presentation timestamps, frame pacing, P95/P99 frame times, missed deadlines and stalls wherever supported by actual instrumentation.

Execute DMA-BUF import and render stress campaigns at 3,000, 10,000 and 50,000 operations.

Verify buffer reuse, lifecycle, FD growth, memory growth and GPU errors.

Distinguish GPU rendering, DMA-BUF transport, GPU composition, native presentation, direct scanout, overlays and CPU readbacks.

Do not describe every GPU-rendered surface as strict end-to-end zero-copy without evidence.

Verify the final Ron Swanson Stremio acceptance receipt against the deployed graphics hashes. Reuse valid matching evidence instead of unnecessarily repeating playback.

If graphics changed, repeat actual 1080p playback qualification and verify application orientation restoration, startup behavior and playback stability.

Do not bypass authentication or disturb owner-only security controls.

## 8. Establish the ultimate leaderboard

Create root-level `scores.md`.

Preserve historical evidence, including the previous 218.8 FPS native GLES2 result and preliminary T-Rex results.

For each benchmark report:

- Minimum.
- Maximum.
- Mean.
- Median.
- Sample standard deviation.
- Coefficient of variation.
- Valid and invalid run counts.
- Actual renderer.
- API.
- Resolution.
- Exact workload version.
- Qualification status.

Compare Nuxel against independently verifiable results for:

- Stock Samsung Android on the identical Exynos Galaxy S10+.
- Other Android smartphones.
- Apple iPhones.
- Ubuntu Touch.
- postmarketOS.
- Mobian.
- Sailfish OS.
- Droidian.
- PureOS.
- PinePhone and PinePhone Pro.
- Librem 5.
- Other relevant native Linux mobile hardware.

Verify reference provenance, API, benchmark version, resolution and device variant.

Do not conflate different hardware performance with operating system efficiency.

Do not compare native synthetic GLES2 FPS directly with T-Rex FPS or GLMark2 aggregate scores.

Clearly distinguish controlled same-device comparisons from historical published comparisons.

## 9. Complete PenguBench as reusable tooling

Finish the orchestration engine so future Nuxel ports can reuse the campaign.

Support:

- Benchmark discovery.
- Preflight.
- Individual benchmarks.
- Full campaign.
- Dry-run.
- Resume.
- Telemetry.
- Results validation.
- Statistical analysis.
- Markdown report generation.
- Machine-readable result export.
- Explicit unsupported and blocked states.

Ensure future campaigns on the Motorola G7 Power, Google Pixel and other devices can reuse generic components, while retaining Nuxel-specific instrumentation as an extension.

Preserve raw evidence with unique campaign identities and checksums.

Do not commit restricted benchmark assets, credentials, personal information or unnecessary compiled artifacts.

## 10. Final production regression checks

Restore all temporary benchmark settings.

Verify:

- Home screen and app drawer.
- Touch and lockscreen.
- Wi-Fi and mobile networking.
- Existing telephony and audio.
- Browser functionality.
- Stremio.
- Mali hardware rendering.
- DMA-BUF transport.
- Native DECON presentation.
- Phoc stability.
- No unexpected GPU faults.
- No uncontrolled memory growth.
- No remaining benchmark processes.

Do not leave the Samsung in a benchmark-only configuration.

## 11. Version-bump the entire repository

Only after all applicable benchmarks have been completed, mandatory qualification has passed and unsupported cases are transparently documented:

Version-bump the entire repository to:

**v0.9.69-beta**

Update every canonical current-version location, deployment metadata, manifests, release notes, package metadata and changelog according to repository conventions.

Update all relevant documentation, including README, graphics architecture, performance documentation, benchmark methodology, scores.md and reproducibility instructions.

Preserve historical version references.

Do not downgrade if main has advanced beyond the requested release.

Deploy the final qualified version and verify actual installed component identities. Do not merely update the version string.

## 12. Git add, commit, push and merge

Fetch latest origin/main again.

Merge it into the feature branch, carefully preserving concurrent development.

If production graphics changed, repeat affected qualification tests.

Run all relevant tests and checks.

Run:

    git status
    git diff --stat
    git diff --check
    git lfs status
    git lfs fsck

Stage all mission-related changes. Use git add -A only in a clean, mission-exclusive worktree.

Commit:

    git commit -m "feat(bench): complete PenguBench Full Monty qualification v0.9.69-beta"

Push:

    git push -u origin cs/pengubench-v0.9.50-full-monty

Update PR #115 with the final complete scorecard, measured evidence, engineering conclusions, version bump and regression results.

Mark the draft PR ready for review.

Resolve relevant CI failures and merge conflicts.

Merge PR #115 into main after all mandatory acceptance criteria pass.

Verify the actual merge commit and final main version.

Follow the established release workflow procedure from the original mission, targeting v0.9.69-beta and the exact qualified main revision. Never overwrite an existing published tag or release.

## 13. Final mission report

Return:

- Complete benchmark leaderboard.
- Android comparison.
- Mobile Linux comparison.
- Browser performance.
- GPU and DMA-BUF results.
- Thermal endurance.
- Battery and power observations.
- Frame pacing results.
- Remaining technical bottlenecks.
- Verified unsupported configurations.
- Ron Swanson acceptance.
- Final live-device version.
- Final commit SHA.
- PR merge status and URL.
- Release and workflow status where applicable.

Clearly distinguish actual measured success from pending work.

Do not claim full completion when mandatory acceptance gates remain pending.

**MEASURE → VALIDATE → RANK → DOCUMENT → VERSION-BUMP → COMMIT → PUSH → MERGE → VERIFY.**

**BOOMING PENGUBENCH BIZZNIZZ BOSSMAN.**

**LET THE MALI ROAR.**
