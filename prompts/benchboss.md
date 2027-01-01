# NUXEL — PENGUBENCH 30-MINUTE FINAL SPRINT
## Finish Current Category → v0.9.70-beta → Merge → Trigger Release → STOP

### Mission configuration

- **Repository:** https://github.com/illdynamics/nuxel
- **Feature branch:** `cs/release-rootfs-doc-pengubench-v0.9.70`
- **Open PR:** https://github.com/illdynamics/nuxel/pull/120
- **Worktree:** `/Users/wicked/x/nuxel-pengubench-v0970`
- **Previous benchmark worktree:** `/Users/wicked/x/nuxel-pengubench`
- **Device:** `ssh nuxel-s10`
- **Benchmark environment:** `/work/bench20261208/`
- **Official scoring file:** `./scores.md`
- **Mandatory release version:** `v0.9.70-beta`

## CRITICAL CHANGE OF SCOPE

The owner is ending the extended PenguBench campaign for now.

**DO NOT attempt to complete all remaining benchmark categories.**

**DO NOT start a new multi-hour benchmark campaign.**

**DO NOT spend hours debugging unsupported benchmarks.**

Your new objective is:

1. Identify the benchmark category currently in progress.
2. Finish that category within a maximum 30-minute benchmark-work budget.
3. Preserve all completed results.
4. Mark everything else as deferred.
5. Finalize the repository as v0.9.70-beta.
6. Verify the previously committed release repair.
7. Update documentation and clean README.
8. Commit and push everything to PR #120.
9. Merge PR #120 into `main` when required checks pass.
10. Confirm the GitHub release workflow has been triggered.
11. **STOP. The owner will monitor the release.**

---

## PHASE 1 — IDENTIFY AND FINISH THE CURRENT BENCHMARK CATEGORY

Inspect existing benchmark state, logs, scripts and processes.

Determine which benchmark category was being executed most recently.

Examples include:

- GFXBench onscreen.
- GFXBench offscreen.
- GLMark2.
- Native GLES2.
- WebKitGTK browser.
- DMA-BUF.
- UI endurance.
- Thermal endurance.
- Stremio.

**Only finish the current category.**

Do not automatically move on to the next category when the current one finishes.

If no category is currently running, use the latest incomplete category evidenced by the campaign logs. Do not guess from the order of this prompt.

If the latest category cannot be determined, preserve existing evidence and proceed directly to finalization.

### Time budget

Start a monotonic 30-minute timer when benchmark work begins.

Within this budget:

- Reuse already completed tests.
- Finish remaining short tests in the current category.
- Capture valid scores and logs.
- Verify benchmark methodology.
- Preserve individual measurements.
- Perform short compatibility fixes where practical.

**At 30 minutes, stop starting new benchmarks.**

Allow a running benchmark to terminate safely, or stop it gracefully if supported.

Do not corrupt existing results or kill unrelated processes.

If a test would exceed the budget, mark it DEFERRED.

If a benchmark is blocked for more than 5 minutes, record the blocker and move on.

Do not extend the budget to debug EGL, Wayland, WebKitGTK or Panfrost issues.

### Completed versus deferred

Record each test as:

- COMPLETED.
- PARTIAL.
- BLOCKED.
- DEFERRED.

Do not mark unexecuted tests as passed.

Do not fabricate measurements.

---

## PHASE 2 — PRESERVE EXISTING PENGUBENCH SCORES

Retain all valid previous benchmark evidence.

Previously reported results include:

| Benchmark | Existing result |
|---|---:|
| T-Rex 1080p offscreen | 57.86 FPS |
| T-Rex onscreen, 1920×1080 | 63.86 FPS |
| Manhattan offscreen | 29.40 FPS |
| Manhattan ES 3.1 offscreen | 15.78 FPS |
| Car Chase offscreen | 24.58 FPS |
| Aztec Ruins High offscreen | 11.18 FPS |
| GLMark2 ES2 | Score 297 |

These values must remain associated with their original benchmark configurations and evidence.

Do not rerun already-qualified tests without a specific reason.

Do not claim Nuxel beats Android based on the T-Rex onscreen result because the reported Android comparison used a different resolution.

If the current category is GFXBench onscreen, prioritize completing its remaining short onscreen scenes within the time budget.

If all tests cannot finish, document the unfinished ones.

---

## PHASE 3 — DEFER THE REST OF THE BENCHMARK CAMPAIGN

Do not start other benchmark categories.

Explicitly defer, where not already completed:

- Remaining GFXBench scenes.
- GLMark2 compatibility investigations.
- Native GLES2 reproduction.
- Speedometer 3.
- JetStream 2.
- MotionMark.
- WebGL Aquarium.
- DMA-BUF extended stress tests.
- ButterSmooth endurance.
- Thermal endurance.
- Stremio playback acceptance.

Create or update:

`benchmarks/REMAINING-QUALIFICATION.md`

Document:

- Completed categories.
- Current category and final status.
- Deferred tests.
- Existing blockers.
- Raw evidence locations.
- Exact commands needed to resume later.

Do not treat intentionally deferred tests as release failures unless they are actual mandatory repository release gates.

---

## PHASE 4 — VERIFY THE ALREADY-COMMITTED RELEASE FIX

The previous GitHub release failed with:

```text
FAIL: FEDORA PHONE RUNTIME NOT COMPLETE:
not a file: /usr/share/nuxel/doc/PWNAGE-31000.md
```

This issue was already repaired offline on the current feature branch.

Existing commits:

- `16ab3f1` — stage the required PWNAGE-31000 documentation.
- `499f75b` — add early release preflight regression checks.

Verify that the fix is still present.

The builder must install the genuine source document:

```bash
install -Dm0644 /nuxel/docs/pwnage-31000/IMPLEMENTATION.md \
    "$STAGE/usr/share/nuxel/doc/PWNAGE-31000.md"
```

Run the relevant checks:

```bash
python3 tests/pwnage90000/test_release_assets.py
python3 -m py_compile tools/s10plus/verify-fedora-phone-rootfs.py
bash -n images/s10plus/build-phone-rootfs-inside-fedora.sh
```

Fix any immediate regression in this repair.

Do not disable or weaken the rootfs verifier.

Do not launch a full multi-hour release image build during this phase.

---

## PHASE 5 — UPDATE scores.md ONLY

**All human-facing numerical benchmark scoring must be published exclusively in repository-root `./scores.md`.**

Update that file with:

- All previously validated scores.
- New results from the current category.
- Benchmark configurations.
- Render resolutions.
- Statistical methodology.
- GPU and renderer information.
- Android comparisons with appropriate limitations.
- Completed and deferred test counts.
- Known blockers.
- Reproduction commands.
- Raw evidence references.

Preserve historical results.

Do not invent or extrapolate missing measurements.

### README.md cleanup

Inspect the entire root `README.md`.

Remove any existing:

- Benchmark FPS values.
- Numerical GPU score comparisons.
- Benchmark leaderboards.
- Performance ranking tables.
- Claims that Nuxel beats Android based on unmatched results.

Do not add new scoring to README.

Keep unrelated README information intact.

A neutral link is permitted:

`Benchmark results and methodology: [scores.md](../scores.md).`

### Other documentation

Update affected documentation, including:

- Benchmark instructions.
- Qualification status.
- Changelog.
- Release notes.
- Version references.
- Reproduction commands.
- Release repair documentation.

Do not duplicate numerical benchmark scoring outside `scores.md`.

Raw machine-readable measurements and original test logs may retain their data.

---

## PHASE 6 — VERSION-BUMP THE WHOLE REPOSITORY TO v0.9.70-beta

**Mandatory final version: `v0.9.70-beta`.**

Inspect the latest repository state and existing tags.

If a newer version is already present, report the conflict rather than downgrading.

Otherwise update all authoritative version locations:

- Root `VERSION`.
- OS release metadata.
- Build configuration.
- Package metadata.
- Runtime version references.
- Deployment manifests.
- Release configuration.
- Version-dependent tests.
- Changelog.
- Release notes.
- Affected documentation.

Preserve historical release records.

Do not blindly replace old version strings in historical documentation.

Verify all active version references agree.

### Release provenance

Inspect the repository's installed-image provenance requirements.

Do not fabricate or relabel captured device images.

Do not modify checksums to hide inconsistencies.

If a genuine new capture is required, use the supported device workflow where feasible.

If a mandatory provenance gate cannot be satisfied, report the blocker rather than weakening it.

---

## PHASE 7 — FINAL VALIDATION

Run fast, relevant repository checks.

At minimum:

```bash
python3 tests/pwnage90000/test_release_assets.py
python3 -m py_compile tools/s10plus/verify-fedora-phone-rootfs.py
bash -n images/s10plus/build-phone-rootfs-inside-fedora.sh
git diff --check
```

Also run the existing benchmark runner tests, documentation validation and version consistency checks where available.

Confirm:

- Release rootfs fix remains present.
- No production GPU configuration was changed.
- No unrelated audio or networking files were modified.
- All completed benchmark evidence is preserved.
- Remaining tests are explicitly deferred.
- README contains no benchmark scores.
- `scores.md` contains the official results.
- Version is v0.9.70-beta.
- Documentation is updated.
- No secrets or unintended large generated files are staged.

Do not launch another long-running benchmark suite.

Do not claim tests passed without running them.

---

## PHASE 8 — GIT ADD, COMMIT AND PUSH

Use:

`/Users/wicked/x/nuxel-pengubench-v0970`

Branch:

`cs/release-rootfs-doc-pengubench-v0.9.70`

Fetch the latest remote state and reconcile changes safely.

Inspect the working tree.

Stage all intended changes:

```bash
git add -A
git diff --cached --stat
git diff --cached --check
git status
```

Review the staged changes.

Remove unintended files, secrets, caches and unrelated generated artifacts.

Commit:

```bash
git commit -m "release: finalize PenguBench sprint v0.9.70-beta"
```

Push:

```bash
git push origin cs/release-rootfs-doc-pengubench-v0.9.70
```

Update the existing PR:

https://github.com/illdynamics/nuxel/pull/120

Summarize:

- Release repair.
- Completed benchmark category.
- Deferred benchmark categories.
- Updated `scores.md`.
- README scoring cleanup.
- Documentation updates.
- v0.9.70-beta version bump.
- Validation results.

Do not create a new PR.

---

## PHASE 9 — MERGE PR #120 INTO MAIN

Fetch latest `main`.

Integrate it into the feature branch.

Resolve conflicts carefully.

Rerun affected checks.

Push any additional integration commits.

Verify required PR checks and branch protection.

When the PR is mergeable and mandatory checks pass:

**Merge PR #120 into `main`.**

The owner explicitly authorizes this merge.

Do not bypass required checks.

Do not force-push.

Record the merge commit SHA.

Do not delete worktrees or benchmark evidence.

---

## PHASE 10 — TRIGGER RELEASE AND STOP

The repository's real GitHub workflow is:

`.github/workflows/release.yml`

It triggers on pushes to `main`.

The workflow itself creates the annotated release tag only after successful build and verification.

**Target release: v0.9.70-beta.**

### Important

Do not manually create or push the release tag.

Do not bypass the release workflow.

Do not weaken release verification.

After PR #120 is merged:

1. Confirm the merge succeeded.
2. Confirm `main` contains v0.9.70-beta.
3. Confirm the `Release` workflow is enabled.
4. Confirm the merge caused a push to `main`.
5. Obtain the newly initiated workflow run URL or ID if immediately available.
6. If no run was initiated, use the supported manual dispatch on `main` after checking that no duplicate release run exists.

**STOP IMMEDIATELY AFTER CONFIRMING THE RELEASE WORKFLOW WAS INITIATED.**

Do not poll workflow status.

Do not wait for compilation.

Do not wait for artifacts.

Do not wait for tag creation.

Do not monitor the release.

The owner will inspect GitHub Actions personally.

Report the tag as pending until the workflow creates it.

---

## FINAL REPORT

Return:

1. Current benchmark category completed or partially completed.
2. Number of newly completed tests.
3. Total benchmark time spent.
4. Existing results preserved.
5. Remaining categories deferred.
6. Release rootfs fix verified.
7. README scoring removed.
8. `scores.md` updated.
9. Documentation updated.
10. Repository version v0.9.70-beta.
11. Final feature branch commit.
12. PR #120 merge status.
13. Main merge commit SHA.
14. Release workflow trigger status and URL/ID.
15. Tag status: pending workflow or already created.
16. Any outstanding blockers.

## NON-NEGOTIABLE RULES

- Maximum 30 minutes of new benchmark execution and troubleshooting.
- Finish only the current benchmark category.
- Do not start other categories.
- Preserve all valid scores.
- Publish scoring only in `./scores.md`.
- No benchmark scoring in README.
- Version-bump to v0.9.70-beta.
- Keep the existing release fix.
- Update affected documentation.
- Commit and push all intended changes.
- Merge PR #120 when mandatory checks pass.
- Trigger the GitHub release on `main`.
- Do not monitor the release.

# PENGUBENCH: SHORT SPRINT, BIG RELEASE. 🐧🔥
