# Triple Sweep issue ledger — v0.9.66-beta

Baseline: main `fa047643ec46f1d372dcc104c8bbcb95a851af8f`, VERSION v0.9.60-beta (2026-12-09).
Target: v0.9.66-beta. This is a scoped connector-based offline review, not a complete checkout or a live qualification. The recursive tree listed 24,914 entries; individual source files were inspected selectively. The local execution environment could not resolve github.com, so a full clone and repository-wide tests were unavailable. Do not mark the six-sweep mission complete from this ledger.

## Initial findings (recorded before fixes)

| ID | Sweep | Severity | Evidence / root cause | Disposition |
|---|---|---|---|---|
| TS-001 | 1 | High | .github/workflows/release.yml: manual publish can run from a feature branch; tag creation then publishes that branch's source. | OPEN |
| TS-002 | 1 | High | release.yml: manual tag checkout happens after prepare asset/version tests, so tests run against the dispatch ref instead of the selected source. | OPEN |
| TS-003 | 1 | Medium | release.yml: global contents: write grants build and prepare jobs publication privileges they do not need. | OPEN |
| TS-004 | 1 | Medium | release.yml: device input can contain duplicate keys, causing duplicate matrix artifact names. | OPEN |
| TS-005 | 1 | High | release/s10plus/INSTALLED-IMAGES.json still records v0.9.27-beta while VERSION is v0.9.60-beta. Existing verifier correctly rejects this; CI should fail before expensive builds. Actual fresh device capture required. | BLOCKED_DEVICE |
| TS-006 | 2 | High | apps/nuxel-book-player/packaging/deb/build_deb.py strips first tar path component then calls tar.extract without validating paths or link targets. Shell builder likewise extracts unchecked source archives. | OPEN |
| TS-007 | 2 | Medium | Book Player shell filename version validation compares basename-derived value to full source path, accepting malformed names containing a directory. Python fallback accepts malformed dotted versions and has an extra mandatory dependency not in native package. | OPEN |
| TS-008 | 2 | High | Vault and Authenticator sw.js activation deletes all other origin caches; fetch caches arbitrary same-origin GET responses. Existing PR #116 already contains overlapping repairs. | PENDING_INTEGRATION |
| TS-009 | 3 | Medium | tools/release/verify-installed-image.py: cmdline substring test accepts misleading tokens; empty ramdisk can pass hash/size checks. | OPEN |
| TS-010 | 3 | Medium | tools/package-release.sh: missing matching changelog section falls back to unrelated release notes. | OPEN |
| TS-011 | 3 | Medium | Repository root contains a tracked 42,480,660-byte file named --help and tracked scratch trees .a84-stage and .tmp-emu. Provenance/consumers not established; do not delete blindly. | NEEDS_CHECKOUT |
| TS-012 | 3 | High | Prior release run 48245333849 failed at Build kernel (s10plus); current run 48388169907 was still building. PR #116 has existing DECON patch repairs and additional hardening; reconcile qualified changes rather than duplicate or overwrite. | PENDING_INTEGRATION |

## Scope and evidence rules

Three targeted offline review lenses: release workflow, packaging/application security, provenance/repository hygiene. These are not three exhaustive full-repository passes. The agent must perform three fresh complete sweeps on a local checkout, after integrating qualified outstanding changes. Keep IDs stable; append discoveries and verification evidence. Statuses: OPEN, PATCHED_UNVERIFIED, VERIFIED, BLOCKED_DEVICE, PENDING_INTEGRATION, NEEDS_CHECKOUT, FALSE_POSITIVE (with evidence). No secrets or personal data in this file.

## Offline repair results

- Sweep 1 — commit `d32f8c1119ddc388828ab6d89c3798f07d64ce1a`: TS-001–004 PATCHED_UNVERIFIED. Manual publishing is main-only; explicit recovery tags must be in main history; selected source is checked before build; only publish job has write permission; device list is deduplicated and globbing disabled. TS-005 BLOCKED_DEVICE: added early fail-closed installed-image verification for S10+ (including nonpublishing qualification). Do not bypass it; capture genuine installed version and inventory after native deployment.
- Sweep 2 — commit `540bb5b1703ff23f2d449978fefe52383e59ae2f`: TS-006–007 PATCHED_UNVERIFIED. Shared source archive validation rejects traversal, absolute paths, unexpected roots, duplicate entries and links/special files; both builders use it; version syntax and fallback dependency corrected. The build still executes the source Makefile: use only trusted source archives. TS-008 PENDING_INTEGRATION: reconcile PR #116 and regenerate signed catalog using the legitimate signing key.
- Sweep 3 — commit `87ec3178f9e8b0ce3534c8ffec970feaf58985e5`: TS-009–010 PATCHED_UNVERIFIED. Exact unique boot device token and nonempty ramdisk checks; regression tests added. Missing exact changelog no longer substitutes another release's notes. TS-011 NEEDS_CHECKOUT; TS-012 PENDING_INTEGRATION.
- Local evidence: 10 isolated archive validation cases passed using a local copy of the new helper; 4 isolated Bash publication/device input cases passed; 4 isolated boot identity cases passed. Six structural assertions passed on the transformed release workflow. Full committed test suites, actionlint, native builds, catalog signatures, CI, live tests and actual release remain unverified. These isolated checks are not equivalent to executing the full workflows.
- Release policy: preserve the existing repository's main-push/annotated-tag mechanism; current workflow intentionally marks beta-tagged releases Latest rather than GitHub prerelease. Agent must confirm owner preference before changing that existing policy. No v0.9.66-beta tag existed at inspection. No version bump in this offline patch set.
- Existing PR #116 remains open; its qualified fixes must be integrated and conflicts resolved before release. Main was unchanged at final baseline recheck.
