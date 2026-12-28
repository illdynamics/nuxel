# M22B R8 delta ledger

## Recovery, 2026-12-28

- Start: local/remote/PR #148 `909e094d9984298cc97ddf34732c3cfc9b73b5a1`; both PR checks successful. Owner worktree edits and untracked files were left untouched.
- Live boot `c4bcc91e-3323-4bed-a2a1-3fc748b4a965`, kernel `4.14.253-g73727632c863-dirty`. Installed CIS `c329e07d496e9d6dbdd51973d975b5be59cb33464ecdfa3756368b250d06c623`, CSIS `29bd4fcdc0c61f259ff466b867a6970df658d67094ddedc8e058a7650a94d01f`, ISP `8e3626b4c8cd4f6428b9377b8d61472a6c6e3257c293f3d444d655e2665b1300`; five firmware hashes match R5. Provider, runtime, bridge active; four receivers suspended. Rollback `/root/m22b-r5-rollback-20261228T1604` present. Host free 4.1 GiB; handset free 548 MiB; thermal 26.5–46 C; `CmaFree` fell from 104 KiB to 0 KiB while idle, with `CmaTotal` 360448 KiB and no rawcap worker.
- Private reset evidence retained outside Git: `/tmp/m22b-r8-reset-evidence/pstore.tar` SHA-256 `9ac9e6a17c4c3f6bd0314573ecf739e41fd5c02771c9ec4662369ecc93e1004c`, previous kernel journal SHA-256 `25e4834e03f6faf0ff8512874aa96f6752e1b7fe48ec87dccb8c9f9e36d6f108`.

## Reset timeline and disposition

Persistent journal identifies R7 boots `de7985ac...` (20:46:56–20:49:16), `2c143ff8...` (20:49:47–20:51:51), `dd3d0812...` (20:52:21–20:54:27), and current `c4bcc91e...` (20:54:56 onward). Thus the R7 report of three unexpected resets is supported by three boot transitions after `de7985ac...`; the intermediate `2c143ff8...` was omitted from its abbreviated boot-ID list. The earlier `7e55a02b...` to `de7985ac...` transition needs separate attribution. Retained ramoops begins `Panic#2 Part1`, shows `a06-sustain.sh`/`rawcap3-r7` active and panic handler at uptime 136 s, but the available portion contains no initiating fault or camera stack trace. Prior journal tails contain camera DMA activity and watchdog keepalives, without a demonstrated specific kernel fault. Reset root cause remains **unproven**. Further A06 sustained load is **SAFETY_BLOCKED** pending fault isolation and recovered CMA headroom; no R8 reboot was induced.

## Implemented offline

- `mission22-raw-matrix.py`: historical A06 FAIL applies to its old geometry. R7 A06 continuation requires exact experimental CIS/CSIS hashes before live capture; current baseline artifacts fail closed. R7 bounded short gates can be reused only on the matching experimental pair. This corrects the runner's absolute A06 prohibition without promoting the mode.
- `mission22-matrix-status.py`: checks 61 unique matrix IDs, 5 unique baselines, 56 unique candidates and exactly one primary disposition per candidate; emits machine-readable per-mode gates pending live identity verification. Counts: 55 PARTIAL, 0 FAIL, 1 SOURCE_GATED, 0 fully qualified candidates. A06's historical failed subtest is retained separately from its R7 PARTIAL disposition. This does not claim a live artifact match or new physical pass.
- `py_compile`, matrix count generation, and `git diff --check` passed. No R8 physical RAW or recording gate attempted while CMA was below the existing runner's 16 MiB threshold.
- The host GStreamer test was previously skipped because macOS `find_library` missed an installed Homebrew dylib. Its exact library was found and the parser then exposed a native production graph defect: `fdkaacenc` feeding `webmmux`. The native source now uses `opusenc` and the WebM audio pad. The host actually parsed, ran, finalized and ffprobed a VP8/Opus WebM clip; all three native tests passed. The installed native script was backed up at `/root/nuxel_camera_native-r8-rollback.py` (old `9e243ccb...`) and replaced with the syntax-checked tracked source SHA-256 `806cb51d6f7b72d8315c7adce40678708a5a46b5599458eb0ece948f70e24fc0`; boot ID stayed unchanged. Physical application recording remains unqualified.

## Remaining gates

| Objective | Status | Exact gate |
| --- | --- | --- |
| Reset cause and correction | SAFETY_BLOCKED | Recover initiating panic evidence or isolate with a safe supported approach; present ramoops part lacks cause. |
| A06 60 s, 10 cycles, regression, handoff | SAFETY_BLOCKED | Do not redeploy high-load candidate with zero CMA headroom and unresolved panic. |
| RAW matrix | PARTIAL | Identity-check historical gates on live artifacts, then execute missing gates; source-gated 2L4-A00 stays unavailable. |
| 1080p30/60 recording endurance | PARTIAL | Native WebM graph correction passed host end-to-end mux test and was deployed; existing R7 five short REST cycles reused. R8 physical endurance and encoding qualification require safe physical capacity. |

R8 physical pass count: 0. Official RAW streamability remains 59/60, full RAW qualification remains unproven, and no new BAM is claimed.
