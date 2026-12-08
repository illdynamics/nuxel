# NUXEL — PROJECT T-REX: FINAL BENCHMARK & MERGE MISSION

## 1. Mission

Finalize our native GFXBench benchmark implementation for Nuxel on the Samsung Galaxy S10+.

Repository: https://github.com/illdynamics/nuxel

- Feature branch: `feat/benchmarks`
- Pull request: https://github.com/illdynamics/nuxel/pull/111
- Local worktree: `/Users/wicked/x/nuxel-benchmarks`
- Live device: `nuxel-s10`
- Existing benchmark build environment: `/work/bench20261208/`
- Official results document: `./scores.md`

This is an action and finalization mission. Reuse everything we have already built, patched, configured and deployed.

Do not restart the entire implementation from scratch.

The owner authorizes the necessary benchmark execution, compatibility fixes, documentation updates, Git commits, pushes and final merge of PR #111 into main.

## 2. Preserve our existing implementation

Inspect the current worktree, existing benchmark artifacts, previous execution logs and live device state.

Preserve all successful work completed during this mission, including:

- Native ARM64 GFXBench compilation.
- Poco compatibility fixes.
- Modern compiler and C++17 compatibility fixes.
- zlib compatibility fixes.
- EGL and libepoxy compatibility fixes.
- Wayland protocol integration.
- CMake dependency discovery and linking fixes.
- Native benchmark launch scripts.
- EGL pbuffer offscreen rendering support.
- All existing benchmark results and diagnostic evidence.

Ensure every necessary compatibility patch and build step is captured reproducibly in the repository.

Do not leave essential implementation changes exclusively inside temporary directories on the Samsung.

Do not modify the actual benchmark shaders, geometry, textures, scene complexity or rendering workload to improve scores.

## 3. Prepare the clean benchmark environment

The Samsung has previously been running multiple development missions simultaneously. Those measurements must be treated as preliminary.

Before the official benchmark:

- Confirm that no WebKitGTK compilation remains active on the Samsung. That build is being moved to our Mac buildstreet.
- Confirm that other agents are not compiling, deploying or running heavy tests on the Samsung.
- Coordinate with the owner before stopping unrelated processes or services.
- Preserve the currently deployed production graphics stack.
- Verify that the phone is thermally stable and not experiencing significant thermal throttling.
- Allow the phone to cool naturally if required.
- Record battery level, charging status, CPU utilization, available memory, thermal sensor readings and GPU frequencies where available.

Do not reboot unnecessarily. The owner may already have rebooted and cooled down the device before starting this mission.

Do not disable thermal protection, overclock hardware or artificially manipulate benchmark results.

## 4. Verify the active graphics stack

Confirm the actual renderer used by the GFXBench process.

Expected hardware:

- Samsung Galaxy S10+.
- Exynos 9820.
- Mali-G76 MP12.
- Mesa/Panfrost.
- Native Linux ARM64.
- Hardware-accelerated EGL/OpenGL ES.

Verify and record:

- GL_VENDOR.
- GL_RENDERER.
- GL_VERSION.
- EGL vendor and version.
- Active graphics backend.
- Actual rendering resolution.
- Actual graphics API used by each benchmark.
- Relevant GPU device nodes.
- Current Nuxel version.
- Kernel version.
- Mesa version.
- Benchmark source revision.

Reject software-rendered results as hardware benchmark results.

Verify that no llvmpipe, softpipe or unintended software rendering fallback is active.

## 5. Resolve or characterize the suspected 60 FPS ceiling

Earlier preliminary measurements were approximately 59.5 FPS.

Determine whether this is caused by:

- VSync.
- EGL swap interval.
- Benchmark-internal FPS limiting.
- Frame pacing or timer behavior.
- Accidental onscreen presentation.
- EGL backend behavior.
- CPU submission bottlenecks.
- Thermal throttling.
- Genuine GPU workload limitations.

Inspect the previous 1280×720 diagnostic run and compare it with the 1920×1080 result.

Use the existing EGL pbuffer backend where appropriate:

```bash
./bin/testfw_app -b . --gfx eglpb -w 1920 -h 1080 -t gl_trex_off
```

Adapt this command to the verified existing launch environment and executable configuration.

Verify that the actual offscreen rendering target is 1920×1080 and that the benchmark is not unintentionally synchronized to the physical display refresh rate.

If a platform integration issue causes an artificial FPS ceiling, fix it without modifying the benchmark workload or timing methodology.

If the ceiling cannot be resolved within a reasonable bounded effort, document it accurately. Do not spend another several hours pursuing speculative optimizations.

Never fabricate an uncapped score.

## 6. Execute the official T-Rex benchmark

Run the original GFXBench T-Rex OpenGL ES 2.0 1080p offscreen benchmark.

Perform:

1. One warm-up run.
2. Five official measured runs.
3. Appropriate cooldown between runs to maintain comparable starting temperatures.

Record for each run:

- FPS.
- Rendered frame count.
- Elapsed benchmark time.
- Rendering resolution.
- Graphics API.
- Graphics backend.
- Starting and ending temperatures.
- GPU frequency information where available.
- CPU and memory utilization.
- Exit status.
- Rendering errors.
- Any evidence of throttling or frame limiting.

Calculate:

- Minimum FPS.
- Maximum FPS.
- Mean FPS.
- Median FPS.
- Standard deviation.
- Percentage difference against stock Android.

Use the median of the five valid measured runs as the primary official score.

Preserve every raw result, including failed or invalid runs, but exclude invalid runs from the official aggregate with a documented explanation.

## 7. Stock Android comparison

Use the following historical reference values, verifying their provenance and benchmark equivalence before presenting them as directly comparable:

| Device | Reference T-Rex 1080p offscreen FPS |
|---|---:|
| Apple iPhone XS Max | 226 |
| OnePlus 7 Pro | 166 |
| OnePlus 6T | 152 |
| Samsung Galaxy S9+ | 147 |
| Google Pixel 3 XL | 140 |
| Huawei Mate 20 Pro | 120 |
| Samsung Galaxy S10+ stock Android | 96 |
| Samsung Galaxy S10+ Nuxel | MEASURED RESULT |

The primary comparison is against the equivalent Exynos Samsung Galaxy S10+ running stock Android.

Explicitly distinguish different graphics APIs, benchmark revisions, hardware variants and test conditions wherever applicable.

Calculate the performance difference using:

```text
((Nuxel FPS / Android FPS) - 1) × 100
```

Do not claim that Nuxel is faster unless the measured, comparable results support that conclusion.

A lower score is still a valid and valuable engineering baseline.

## 8. Additional benchmarks

If the existing implementation supports them without another substantial porting mission, execute:

- GFXBench Manhattan 1080p offscreen.
- GFXBench Manhattan ES 3.1 1080p offscreen.
- GFXBench T-Rex onscreen.
- GLMark2 OpenGL ES 2.0.
- Existing native Nuxel GLES2 benchmark.

For the native Nuxel GLES2 benchmark, reproduce the exact workload and configuration associated with our previous 218.8 FPS result where possible.

Do not compare the custom GLES2 benchmark directly against GFXBench FPS as though they represent equivalent workloads.

Preserve any additional benchmark results already collected during this mission.

Browser-specific benchmarks requiring the new WebKitGTK implementation can be deferred to the ButterSmooth mission.

Do not block finalization on unrelated browser, audio, telephony or application development.

## 9. Finalize scores.md

Create or update the repository-root `./scores.md`.

Include:

- Executive summary.
- Nuxel version and device specifications.
- Benchmark environment.
- Graphics stack verification.
- Benchmark implementation and compatibility changes.
- Official T-Rex results.
- Individual measured runs.
- Statistical summary.
- Stock Android comparison.
- Historical device comparison.
- Additional benchmark results.
- Preliminary versus official results.
- Thermal conditions.
- FPS ceiling investigation and conclusions.
- Known limitations.
- Reproduction instructions.
- Raw evidence locations.
- Final qualification status.

Use clear Markdown tables.

Include the exact commands necessary to reproduce the benchmark on the Samsung without repeating the entire development and debugging process.

Clearly label unavailable, unverified, deferred or non-comparable measurements.

## 10. Preserve the benchmark infrastructure

Ensure that future Nuxel developers can reproduce this work.

Commit all relevant:

- Benchmark scripts.
- Build scripts.
- Compatibility patches.
- Dependency configuration.
- Launch scripts.
- Environment setup scripts.
- Result parsing tools.
- Documentation.
- Raw benchmark evidence.
- Machine-readable benchmark results.
- `scores.md`.

Use the existing benchmark directory structure wherever possible.

Do not commit enormous generated build directories, compiled third-party libraries, unnecessary binary artifacts, caches, credentials, private device identifiers or proprietary assets that cannot legally be redistributed.

Document how generated binaries and benchmark assets can be recreated or obtained.

Ensure third-party source and asset licensing requirements are respected.

## 11. Final non-regression verification

Before merging, confirm that the Samsung remains operational.

Verify:

- Nuxel Home remains functional.
- Touch input remains functional.
- Hardware graphics acceleration remains active.
- Existing DMA-BUF graphics infrastructure remains operational.
- No unintended graphics-safe fallback was introduced.
- No production graphics services were unnecessarily modified.
- No unrelated audio, mobile networking or application changes were introduced by this benchmark mission.

Run relevant repository tests and script validation.

Do not interfere with other agents' worktrees or feature branches.

## 12. Git finalization and PR merge

Work exclusively from:

```bash
cd /Users/wicked/x/nuxel-benchmarks
```

Verify the active branch is:

```text
feat/benchmarks
```

Inspect all changes:

```bash
git status
git diff
git diff --stat
git diff --check
```

Review all untracked files before staging.

Stage all intended benchmark implementation changes, documentation and results:

```bash
git add -A
git diff --cached --stat
git diff --cached --check
```

Ensure nothing unrelated or sensitive has been staged.

Commit:

```bash
git commit -m "feat(benchmarks): finalize native GFXBench port and Samsung S10+ benchmark baseline"
```

Push:

```bash
git push origin feat/benchmarks
```

Update PR #111 with:

- Implementation summary.
- Native GFXBench compilation status.
- Official benchmark results.
- Stock Android comparison.
- Graphics backend verification.
- Reproduction instructions.
- Known limitations.
- Test results.
- Link to `scores.md`.

Fetch the latest main branch and check for integration conflicts.

Resolve conflicts carefully without overwriting changes from the other Nuxel development missions.

Verify required CI checks and repository protections.

Once the implementation is reproducible, the benchmark results are honestly documented, relevant tests pass and PR #111 is mergeable, merge PR #111 into main using the repository's supported merge method.

The owner explicitly authorizes this merge.

Do not bypass required CI checks or branch protection rules.

Do not introduce a Nuxel version bump or create a release tag for this benchmark-only mission.

Do not delete the local benchmark worktree or live benchmark build artifacts. We want to reuse them later.

Verify that the PR is merged and that `scores.md` and the benchmark infrastructure are present on main.

## 13. Definition of done

This mission is complete when:

- Native GFXBench execution is reproducible on Nuxel.
- The clean T-Rex 1080p offscreen benchmark has been executed.
- Actual results and limitations are documented.
- The suspected FPS ceiling has been investigated and either resolved or accurately characterized.
- Benchmark implementation and results are committed.
- Feature branch is pushed.
- PR #111 is updated and merged into main.
- The production graphics stack remains operational.
- No unrelated development work has been disturbed.

If a mandatory requirement cannot be satisfied, report the exact blocker rather than falsely declaring completion.

## 14. Final report

Return a concise final report containing:

- Official T-Rex median FPS.
- Best measured FPS.
- Stock Android reference FPS.
- Percentage difference.
- Whether rendering was uncapped.
- Actual renderer and graphics API.
- Additional benchmark results.
- Tests passed.
- Final commit SHA.
- PR merge status.
- Link to scores.md on main.
- Outstanding limitations, if any.

This is a benchmark qualification and finalization mission, not another graphics optimization marathon.

We are establishing a reliable performance baseline for future Nuxel development.

Execute the mission, preserve the evidence, finish the PR and close this chapter.

PROJECT T-REX — BENCHMARK BIZZNIZZ.

LET THE PENGUIN RACE THE DINOSAUR. 🐧🦖
