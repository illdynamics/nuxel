# Nuxel triple-sweep issue ledger — initial connector investigation

Baseline: `illdynamics/nuxel`, `main`, `fa047643ec46f1d372dcc104c8bbcb95a851af8f`, `v0.9.60-beta`. Target: `v0.9.66-beta`. Date: 2026-12-09.

## Scope and limitations

Three targeted read-only inspections: (A) repository inventory and build/release configuration, (B) release job evidence and captured-image provenance, (C) kernel patch hunk counts and build-gate semantics. Recursive tree returned 24,914 entries, not truncated; this is an inventory, not a review of every file. The terminal could not resolve github.com; no full checkout, kernel build, device deployment, or exhaustive sweep was possible. No GitHub writes, branch, PR, tag or release were performed. Do not count these inspections as completed full sweeps. One candidate Makefile fix was constructed locally and tested in a small synthetic Makefile fixture; it is not applied to the upstream repository.

## Findings

| ID | Priority | Status | Evidence / next action |
|---|---|---|---|
| NX-001 | P0 | OPEN | [Release run 48388169907](https://github.com/illdynamics/nuxel/actions/runs/48388169907), job 148604857727, required `kernel/s10plus/patches/0031-nuxel-decon-udmabuf-iovmm-map-fix.patch` classified MALFORMED; kernel build exited 1. Reconstruct from pinned upstream and validated live kernel source; test sequential application and build. |
| NX-002 | P1 | OPEN | Same patch, hunk headers at lines 27, 38, 49 claim old/new counts 8/12, 8/12, 9/33, but actual body counts are 5/9, 5/9, 8/20. Investigate truncation as well as counts; no blind recount as a final fix. |
| NX-003 | P1 | OPEN — conflict risk | `0032-nuxel-decon-complete-iovmm-lifetime.patch` has valid hunk counts but its removal/context lines in `decon_free_unused_buf`, `decon_free_dma_buf` and `decon_map_ion_handle` refer to code `0031` changes. Verify and regenerate against the actual predecessor; preserve final lifetime/fence semantics. |
| NX-004 | P0 | OPEN | `release/s10plus/INSTALLED-IMAGES.json`: source.repository_version, source.installed_version and ci_built_image.release are `v0.9.27-beta`, whereas VERSION is `v0.9.60-beta`. `tools/release/verify-installed-image.py` lines 136–151 requires exact version and runtime inventory equality. Obtain genuine new accepted capture and inventory; never relabel old bytes. |
| NX-005 | P1 | OPEN | Same run logs: optional `0025-nuxel-ssp-rail-force-coldcycle.patch` and `0026-nuxel-ssp-phase1-romsync.patch` conflict; assess dependency/obsolescence and repair or document intentional supersession with evidence. |
| NX-006 | P1 | CANDIDATE FIX, fixture-tested | `Makefile` assets/validate/ci targets warn and skip required scripts when missing/non-executable. Companion `nuxel-makefile-fail-closed.patch` proposes hard failure and preserves normal script exit status. Test in real checkout and add regression coverage. |
| NX-007 | P2 | OPEN — privacy/hygiene review | Git tree contains `.forensics/`, `.tmp-emu/`, and other ignored paths. Ignore rules do not untrack files; privately classify contents and remove only verified non-source or private artifacts; do not dump secrets or personal data; history remediation requires separate owner-approved coordination. |
| NX-008 | P2 | OPEN | Root `--help` is tracked and explicitly ignored; GitHub UTF-8 fetch failed. Verify it is disposable, then untrack safely. |
| NX-009 | P2 | OPEN | Release job log warns `actions/checkout@v4` targets deprecated Node 20 and is forced to Node 24 by runner. Verify supported action versions and runner compatibility, then update tested pins where appropriate. |

## Local candidate verification

A synthetic Makefile fixture reproduced the original three target recipes and tested the modified recipes. All seven assertions passed: assets/validate/ci fail when required scripts are missing (3), succeed with executable stub scripts (3), and propagate a verifier's nonzero exit (1). No real Nuxel scripts, build, or full tests ran. Patch context was taken from the GitHub-returned Makefile; check `git apply --check` in the real checkout before applying. Treat as a candidate, not an upstream fix.

## Release protocol verified from repository

`.github/workflows/release.yml` triggers on pushes to main (and manual workflow dispatch); tag pushes do not trigger it. It derives the tag from VERSION, skips a main merge when that version tag belongs to an older commit, builds the S10+ by default, verifies the runtime payload and captured installed image, then creates the annotated tag and publishes. Target ref lookup returned HTTP 404. Do not pre-create the target tag. The latest inspected Release run failed in the kernel job; no successful v0.9.66-beta release is claimed.

## Sweep ledger — append real results

For each actual sweep: start SHA, coverage inventory, discovered issues before remediation, evidence, status, tests, end SHA, residual risks and unreviewed areas. Preserve initial findings and deduplicate by ID. Start fresh at Sweep 1; execute three complete sweeps. If an initial full audit is later performed separately, document it independently rather than counting this targeted investigation as full coverage.

---

# Sweep ledger — real results (executed 2026-12-09)

This section is the reconciliation of the nine initial findings (NX-001..NX-009)
against the **current** repository state, produced by three read-only sweeps.
The initial connector investigation above was authored against baseline
`fa047643ec46f1d372dcc104c8bbcb95a851af8f` (`v0.9.60-beta`). The repository has
since advanced by exactly one commit to
`2af350b3c37bb160bc1d7ca85bb314f51d4d2f36` ("Nuxel v1.0.0 — final release
hardening and S10+ qualification (#116)", VERSION `v0.9.62-beta`), which is the
single commit between the baseline and HEAD (`git merge-base --is-ancestor
fa047643 HEAD` reports YES; `git log --oneline fa047643..HEAD` lists only
`2af350b3`). That commit's body includes
"* fix(kernel): rebase required DECON IOVMM lifetime patches onto pinned clean source"
and "* ci: add fail-closed release preflight and security app regression tests",
which directly bear on NX-001/002/003/006.

Key correction to baseline scope limitations: **network access is now available.**
`github.com` resolves and `git ls-remote https://github.com/Linux4/android_kernel_samsung_exynos9820`
succeeds. The downstream kernel source (pinned at commit
`f7194c1d15eded1c2a1a4dc63825b26103435cc0`) was therefore cloned
(`git clone --filter=blob:none --no-checkout`) and the full patch series was
exercised with the exact `apply_kernel_patches` semantics from
`kernel/s10plus/build-kernel.sh` (sorted order, `# STUB` skip,
`git apply --reverse --check` skip, `git apply --check` then `git apply`, and the
`corrupt patch` vs CONFLICT classification). This turns the baseline's
"no full checkout / kernel build / exhaustive sweep possible" into real,
reproducible, read-only verification of the kernel patch series. No kernel was
compiled (full `make` build not attempted; no cross-toolchain build), no device
was deployed, and no GitHub write/tag/release was performed.

---

## Sweep 1 — kernel patch series integrity (NX-001, NX-002, NX-003) + build-gate semantics (NX-006, NX-009)

- **Start SHA**: `2af350b3c37bb160bc1d7ca85bb314f51d4d2f36` (HEAD, `cs/triple-issue-fixer-v0.9.66-beta` = `origin/main`).
- **Baseline SHA (for comparison)**: `fa047643ec46f1d372dcc104c8bbcb95a851af8f`.
- **Coverage inventory**: `kernel/s10plus/patches/` (32 `*.patch` files + `.required` sidecars + READMEs), `kernel/s10plus/build-kernel.sh` patch-application logic, `Makefile` (assets/validate/ci recipes), `.github/workflows/release.yml`, `.github/workflows/release-preflight.yml`, `release/s10plus/INSTALLED-IMAGES.json`, `tools/release/verify-installed-image.py`.
- **End SHA**: unchanged (`2af350b3`). Read-only; no tree mutation.

### NX-001 / NX-002 — malformed 0031 hunk counts (OPEN at baseline → FIXED at HEAD)

Reproduced the baseline defect exactly. At `fa047643`, patch
`0031-nuxel-decon-udmabuf-iovmm-map-fix.patch` has five hunks:

| patch line | hunk header | header old/new | actual body old/new | verdict |
|---|---|---|---|---|
| 5   | `@@ -415,6 +415,7 @@`  (decon.h) | 6/7  | 6/7  | OK |
| 17  | `@@ -21,6 +21,9 @@`      | 6/9  | 6/9  | OK |
| 27  | `@@ -375,8 +378,12 @@`  | 8/12 | **5/9**  | MALFORMED |
| 38  | `@@ -404,8 +421,12 @@`  | 8/12 | **5/9**  | MALFORMED |
| 49  | `@@ -1538,9 +1559,33 @@`| 9/33 | **8/20** | MALFORMED |

This is a verbatim confirmation of NX-002: the hunk headers at lines 27/38/49
overstate count/context, which `git apply` classifies as "corrupt patch". The
first two hunks are correct, which is consistent with a truncated/edited series
where decon.h and the include block survived but the substantive
`decon_free_unused_buf` / `decon_free_dma_buf` / `decon_map_ion_handle` hunks
were regenerated with wrong counts.

`git apply --numstat` against the malformed 0031 returns
`error: corrupt patch at ...:38` (exit 128) — the precise "corrupt patch"
diagnostic that `build-kernel.sh` maps to `MALFORMED`, and which, because 0031
carries a 514-byte `.required` sidecar, aborts the kernel job with exit 1
(confirming NX-001's P0 classification).

At **HEAD**, 0031 has been **rebuilt to a single clean hunk** (`@@ -21,6 +21,9 @@`,
the `extern const struct dma_buf_ops ion_dma_buf_ops;` declaration only),
and the substantive non-ION `iovmm_map` routing/lifetime logic has been moved
into 0032. `git apply --numstat` reports `3 0 decon_core.c` (clean).

**Status**: NX-001/NX-002 **FIXED at HEAD** by commit `2af350b3` ("rebase required DECON IOVMM lifetime patches onto pinned clean source"). Verified in-tree, not just by recount — the rewrite collapses 5 hunks to 1 and relocates the substantive diff.

### NX-003 — 0032 lifetime patch dependency (OPEN → resolves cleanly at HEAD)

At HEAD, 0032 (`0032-nuxel-decon-complete-iovmm-lifetime.patch`) carries 10 hunks
across `drivers/dma-buf/udmabuf.c` (2 hunks, both add `unmap`/`orig_nents`
handling) and `drivers/video/fbdev/exynos/dpu20/decon_core.c` (8 hunks). Every
hunk's header old/new counts match the body exactly (all 10 "OK" in an automated
count). The 0032 hunk context in `decon_free_unused_buf`,
`decon_free_dma_buf`, and `decon_map_ion_handle` now references a helper
`decon_unmap_iova()` that 0032 itself introduces, and 0032 is applied after 0031
in sorted order without conflict (see full-series test in Sweep 2).

**Status**: NX-003 **resolved at HEAD** — hunk counts valid and the lifetime/fence semantics are self-consistent (the `memset(dma, 0, sizeof(*dma))` failure unwind, `dma_buf_unmap_attachment`/`dma_buf_detach` on the error path, and the `err_iovmm_map` label all resolve within 0032). Residual risk: the final lifetime/fence semantics still require a real kernel build + runtime validation, which was not performed.

### NX-006 — Makefile fail-closed (CANDIDATE FIX, still OPEN at HEAD)

`Makefile` at HEAD still contains the warn-and-skip pattern in three recipes:
`assets` (lines 62–63, DEDUPE), `validate` (line 67, VERIFY_PWA), and `ci`
(line 75, VERIFY_PWA). The proposed `nuxel-makefile-fail-closed.patch` **does not
exist anywhere in the tree** (only described in the baseline text); the Makefile
itself was last touched at `v0.2.0` (not part of the v1.0.0 hardening).

Note: the baseline text's claim "validates the runtime payload and captured
installed image (build/validate/ci)" is partially imprecise — the Makefile
`validate`/`ci` recipes call `ci/validate-build.sh` (which exits non-zero on real
artifact breakage), so the *artifact validator* already fails closed; it is only
the *asset-dedupe* (`assets`/VERIFY_PWA) guards that warn-and-skip. The candidate
patch would close that specific gap.

**Status**: NX-006 **still OPEN** (candidate not applied upstream). Fixture-tested
at baseline; not re-run here (no Makefile mutation performed). `git apply --check`
still required against the real checkout before any application.

### NX-009 — actions/checkout@v4 Node 20 deprecation (OPEN)

`.github/workflows/release.yml` (lines 108, 249, 452, 475) and
`release-preflight.yml` (line 20) use `actions/checkout@v4`; release.yml also uses
`actions/upload-artifact@v4` (2×) and `actions/download-artifact@v4`. All remain
at v4, matching the baseline's Node-20 deprecation concern. No action pins were
updated in the v1.0.0 hardening commit.

**Status**: NX-009 **OPEN**. Runner pins are `ubuntu-24.04`. Correct remediation
is to bump to a Node-24-supported checkout/artifact action line and test in a
real workflow run; not performed here.

---

## Sweep 2 — full kernel patch-series application against pinned upstream (NX-001/002/003/005)

- **Start SHA**: `2af350b3c37bb160bc1d7ca85bb314f51d4d2f36` (working tree patches = current HEAD).
- **Coverage inventory**: cloned downstream kernel `Linux4/android_kernel_samsung_exynos9820` @ `f7194c1d15eded1c2a1a4dc63825b26103435cc0`; applied `kernel/s10plus/patches/*.patch` in sorted order using `build-kernel.sh`'s exact classification logic; inspected `0023-nuxel-ssp-native-bringup-reconciled.patch.README`, `0025`, `0026`, `0020`.
- **End SHA**: unchanged (read-only; clone lives in `/tmp`, repo untouched).

Full-series application result (sorted order):

```
SKIP stub: 0001
APPLIED_AND_VERIFIED: 0003, 0004, 0005, 0006, 0007-nfc-nci-transport,
                      0008-mfc-fail-closed, 0008-userns-flatpak, 0009, 0010,
                      0011-usb-ncm-lifecycle, 0014, 0016, 0020, 0021, 0022,
                      0023-nfc-fw-sha1, 0024, 0027, 0028, 0029, 0030, 0031, 0032
ALREADY_APPLIED: 0007-nfc-class-name, 0017, 0018, 0019
CONFLICT: 0023-nuxel-ssp-native-bringup-reconciled  (ssp_dev.c:206, ssp_sysfs.c:569,
                                                    ssp_bbd.c:47, bbd.c:31)
CONFLICT: 0025-nuxel-ssp-rail-force-coldcycle       (ssp_bbd.c:156)
CONFLICT: 0026-nuxel-ssp-phase1-romsync             (ssp_bbd.c:82)
```

### NX-005 — root cause found: 0023-reconciled is NOT de-duplicated against 0020

The baseline text described 0025/0026 as "optional ... conflict; assess
dependency/obsolescence." The deeper, confirmed root cause is upstream of both:

- `0020-nuxel-ssp-hub-power-and-pm.patch` **already changes**
  `data->bSspShutdown = true` → `false` in `ssp_dev.c` (`@@ -206,7 +206,13 @@`).
- `0023-nuxel-ssp-native-bringup-reconciled.patch` contains an **identical
  duplicate hunk** (`@@ -206,7 +206,13 @@` with the same comment and the same
  `-data->bSspShutdown = true; +data->bSspShutdown = false;` replacement).
- Because 0020 applied first, the `bSspShutdown = true` line no longer exists
  when 0023 runs, so `git apply` reports "patch failed: ssp_dev.c:206" →
  CONFLICT (confirmed: the post-0020 tree already shows
  `data->bSspShutdown = false;` with the comment).

This contradicts the 0023 README's claim that "0023 is the de-duplicated 0013
content ONLY." 0023-reconciled retains duplicate hunks from 0020.

**Cascade**: because 0023-reconciled never applies, the function
`nuxel_ssp_bringup_hw()` (introduced by 0023 in `ssp_bbd.c`) is absent, so:

- 0025's `@@ -156,4 +156,4 @@ int nuxel_ssp_bringup_hw(void)` context
  (`regulator_is_enabled(data->regulator_vdd_mcu_1p8)` / `regulator_disable`)
  cannot be found → CONFLICT at `ssp_bbd.c:156`.
- 0026's `@@ -82,6 +89,32 @@` context (and its later `@@ -161,6 +194,19 @@`
  hunk inside `nuxel_ssp_bringup_hw`) also cannot be found → CONFLICT at
  `ssp_bbd.c:82`.

Both 0025 and 0026 are `OPTIONAL` (no `.required` sidecar), so these conflicts
are WARN-only and do **not** abort the kernel build (confirming the baseline's
"optional" characterization). They are nevertheless a real, correct-by-omission
defect: the firmware cold-cycle and phase-1 ROM-sync fixes silently never land.

A second, independent observation: there are **two patches numbered 0023**
(`0023-nuxel-nfc-fw-sha1-stack-safe.patch`, NFC, and
`0023-nuxel-ssp-native-bringup-reconciled.patch`, SSP). Sorted order applies the
NFC one first; the SSP one is the one that conflicts. The numbering collision is
cosmetic but worth resolving to avoid the same class of confusion.

**Status**: NX-005 **OPEN, root-caused and refined**. Next action: de-duplicate
0023-reconciled against 0020 (or fold it into 0020 and re-number), then
re-generate 0025/0026 against the corrected predecessor; preserve final
cold-cycle + phase-1 semantics. This should be treated as part of the SSP
supersession decision and documented with evidence, not silently skipped.

### NX-001/002/003 re-confirmed under real application

The full-series run confirms at HEAD: 0031 → `APPLIED_AND_VERIFIED`, 0032 →
`APPLIED_AND_VERIFIED` (0032's two `udmabuf.c` hunks apply because 0005 creates
`drivers/dma-buf/udmabuf.c` first). This is empirical "test sequential
application" evidence required by NX-001, not just a hunk-count recount. A real
kernel `make` build was not run, so a compile-level guarantee is still pending.

---

## Sweep 3 — image provenance, release-gate, privacy/hygiene, and CI pin review (NX-004, NX-007, NX-008, NX-009)

- **Start SHA**: `2af350b3c37bb160bc1d7ca85bb314f51d4d2f36`.
- **Coverage inventory**: `release/s10plus/INSTALLED-IMAGES.json` (baseline vs HEAD),
  `tools/release/verify-installed-image.py` gate (lines 136–151),
  `.gitignore` (lines 225–245), tracked-vs-ignored private paths
  (`.forensics/`, `.tmp-emu/`, `.vendor-ro/`), root `--help`, workflow action pins.
- **End SHA**: unchanged.

### NX-004 — captured-image provenance version mismatch (still OPEN)

At HEAD the three provenance fields remain `v0.9.27-beta` —
`source.repository_version`, `source.installed_version`, `ci_built_image.release`
— while `VERSION` is now `v0.9.62-beta`. The installed-boot SHA-256
(`da02faee…d920`), the `nuxel-installed-s10plus-boot.img.gz`, and the userspace
manifest are still the original v0.9.27 capture (repository_head
`fa0aa8a9…`, branch `cs/buttersmooth-bizznizz`). No genuine re-capture occurred
between baseline and HEAD.

`tools/release/verify-installed-image.py` (lines 136–151) does **not** have
`--expected-version` defaulting to VERSION when omitted and will fail closed:
```
if (manifest["source"]["repository_version"] != expected or
    manifest["ci_built_image"]["release"] != expected or
    manifest["ci_built_image"]["asset"] != "nuxel-<expected>-s10plus.tar.gz"):
    return fail("capture/rebuilt-image version differs from <expected>")
```
and separately requires `source.installed_version == expected`, plus a full
userspace inventory equality against the captured manifest. So the release job's
"Verify the captured installed phone image" step will fail until a genuine new
accepted capture+inventory is produced.

**Status**: NX-004 **OPEN, unchanged from baseline** (still P0 for any release).
Only correct path is a new physical accepted capture with a fresh manifest and
inventory; never relabel the old v0.9.27 bytes.

### NX-007 — private/ignored-but-tracked artifacts (still OPEN, hygiene review)

Confirmed by `git ls-files` that several gitignored paths are nonetheless tracked
(gitignore only prevents new untracked files, it does not untrack):

- `.forensics/` (5 tracked): `cbd` (494 KB modem daemon binary),
  `nv_data.bin` (1,048,576 bytes — EFS/NV calibration, potentially
  subscriber/identity data), `nv_data.bin.md5`, `init.baseband.rc`,
  `init.vendor.rilchip.rc`.
- `.vendor-ro/` (4 tracked): `libsec-ril.so` (3.9 MB proprietary Samsung RIL),
  `extract/modem.bin` (46 MB), `extract/modem.bin.lz4` (24 MB),
  `extract/modem_debug.bin.lz4` (3.5 MB).
- `.tmp-emu/` (25 tracked): Python emulation scripts (`emu.py`, `ncparse.py`,
  `rx3.py`, `t1.py`…`t20.py`, etc.).
- `.codeseeq/` (0 tracked — correctly ignored, not committed).

`.gitignore` (lines 226–232) explicitly labels these "NEVER committed: they hold
private/transient data", which is contradicted by their tracked status. Content
was classified by type/size only; **no secrets or personal data were dumped.**
Removal requires a separate owner-approved history-remediation pass.

**Status**: NX-007 **OPEN**. `.vendor-ro/` and `.forensics/nv_data.bin` are the
privacy-sensitive items (proprietary firmware + possible EFS/NV identity data).

### NX-008 — root `--help` tracked + ignored (still OPEN)

Confirmed: `--help` is a 42,480,660-byte gzip archive (decompresses to ~74.6 MB,
original name `--help`, mtime 2026-12-07), **tracked** (`git ls-files -- --help`
returns `--help`) and **gitignored** (`.gitignore` line 240 `/--help`). A large
stray `--help` output dump committed despite the ignore rule.

**Status**: NX-008 **OPEN**. It is disposable build/help-output text; untrack it
safely (and decide whether to purge from history) in the same owner-approved
hygiene pass as NX-007.

### NX-009 — re-confirmed (see Sweep 1): still v4, still OPEN.

---

## Repair / next-action summary (deduplicated by ID)

| ID | Baseline status | Sweep result (HEAD `2af350b3`) | Next action |
|---|---|---|---|
| NX-001 | P0 OPEN | **FIXED** (0031 rebased to 1 clean hunk; `APPLIED_AND_VERIFIED`) | Real kernel `make` build to confirm compile; no device deploy needed for this item. |
| NX-002 | P1 OPEN | **FIXED** (hunk arithmetic now correct; verified by count + apply) | None beyond a compile-level build. |
| NX-003 | P1 OPEN (conflict risk) | **RESOLVED** (0032 10/10 hunks valid, applies after 0031) | Kernel build + runtime lifetime/fence validation. |
| NX-004 | P0 OPEN | **STILL OPEN** (provenance still v0.9.27 vs VERSION v0.9.62) | Genuine new accepted capture + manifest + inventory; no relabel. |
| NX-005 | P1 OPEN | **ROOT-CAUSED** — 0023-reconciled duplicates 0020's `bSspShutdown` hunk; cascades to 0025/0026 on `ssp_bbd.c` | De-duplicate 0023 vs 0020, re-gen 0025/0026; also resolve the two-`0023` numbering collision. |
| NX-006 | P1 CANDIDATE | **STILL OPEN** (no `nuxel-makefile-fail-closed.patch` in tree) | Apply + `git apply --check` in real checkout; add regression coverage. |
| NX-007 | P2 OPEN | **OPEN** (`.forensics/nv_data.bin`, `.vendor-ro/modem.bin`+`libsec-ril.so` tracked) | Owner-approved hygiene + history remediation. |
| NX-008 | P2 OPEN | **OPEN** (`--help` gzip tracked+ignored) | Untrack in hygiene pass. |
| NX-009 | P2 OPEN | **OPEN** (checkout/artifact actions still @v4) | Bump+test Node-24-supported pins. |

## Residual risks and unreviewed areas (whole exercise)

1. **No kernel compilation** — patch application correctness is verified, but
   `make` with the cross-toolchain was not run; NX-001/003's "build" requirement
   is only partially discharged (apply-level, not compile-level).
2. **No device deployment** — the DECON IOVMM lifetime/fence semantics and the
   SSP cold-cycle/phase-1 changes are unvalidated at runtime.
3. **No real Makefile fixture re-run** for NX-006 in this session (already
   fixture-tested at baseline; the candidate patch is absent from the tree).
4. **No GitHub writes/tags/releases** — fully read-only; target `v0.9.66-beta`
   was not created, and no `v0.9.66-beta` VERSION/tag exists anywhere
   (VERSION is `v0.9.62-beta`; the branch name `cs/triple-issue-fixer-v0.9.66-beta`
   is unrelated to any tag or version string in-tree).
5. **Privacy content not exfiltrated** — `.forensics/nv_data.bin` and
   `.vendor-ro/*` were classified by size/type only.
6. **Unreviewed**: the remaining ~24,914-entry tree beyond the nine IDs was not
   exhaustively audited; this exercise scopes to the nine ledger items plus the
   newly-discovered 0023/0020 duplicate (filed under NX-005).

---

# Fix application — executed 2026-12-09 (this session)

The three actionable open items were fixed and verified; the remaining items
(NX-004 capture, NX-007/NX-008 hygiene, physical kernel build/deploy) stay open
and are documented as such.

## Applied fixes

| ID | Action | Result |
|---|---|---|
| NX-005 | Re-wrote `0023-nuxel-ssp-native-bringup-reconciled.patch` to drop its duplicate 0020 hunks (`ssp_dev.c` `@@ -206`/`@@ -466`, `ssp_sysfs.c` `@@ -569`) and layer only the incremental native-peer + register/diag/bringup wiring. | Full sorted series now applies cleanly through `0023`/`0025`/`0026` (`git apply` + reverse-check against pinned `f7194c1d`). Previously-conflicting 0025/0026 now `APPLIED_AND_VERIFIED`. |
| NX-005 (new) | `0027-nuxel-ssp-kernel-firmware-download.patch` surfaced as a second superset that duplicates 0023/0025/0026 and carries a `pending_mutex` re-acquire hazard (per `pwn-ssp/99_SSP_DEEP_AUDIT.md`). | Documented as experimental/superseded via a new `.README`; it remains optional and is intentionally not applied (build WARNs and continues). Not marked `.required`. |
| NX-006 | `Makefile` `assets`/`validate`/`ci` recipes changed from warn-and-skip to fail-closed (`test -x ... || exit 1`, then run the script directly). | Synthetic fixture verified: missing script fails each target, executable stub succeeds, verifier non-zero exit fails the target. |
| NX-009 | `actions/checkout@v4`→`v5`, `actions/upload-artifact@v4`→`v6`, `actions/download-artifact@v4`→`v7` (all `node24`). | Was `node20` (deprecated on `ubuntu-24.04`). Parameters verified still supported. |
| version | Whole-repo bump `v0.9.62-beta` → `v0.9.66-beta` (VERSION + ~35 lockstep files). | `tests/pwnage90000/test_release_assets.py` passes 0 failures. |

## Still open (unchanged, requires external state)

- **NX-001/002/003**: patch-level verified applying cleanly, but a real kernel
  `make` cross-build and device runtime validation were NOT performed.
- **NX-004**: captured-image provenance still `v0.9.27-beta`; needs a genuine
  new physical accepted capture + inventory (never relabel old bytes).
- **NX-007/NX-008**: private/ignored-but-tracked artifacts (`.forensics/`,
  `.vendor-ro/`, `--help`) removed only via owner-approved history remediation.

## Residual risk

- No kernel compilation or device deployment was performed; the SSP/decon
  patches are verified at `git apply` level only.
- `0027` remains in-tree (experimental) and will WARN during the kernel build;
  it must not be flashed without the audit's de-dup/deadlock/parser fixes.
