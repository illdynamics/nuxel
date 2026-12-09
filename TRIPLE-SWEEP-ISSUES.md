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
