# CAMAGEDDON — Authoritative Current State (single source of truth)

**Last updated: 2026-12-27 (FLASHBANG physical-entry checkpoint).**

This is the single authoritative current-state document for the CAMAGEDDON
camera programme. Historical mission ledgers (`pwn-cam-final-current-state.md`,
`pwn-cam-final-implementation-plan.md`, `pwn-cam-final-run-ledger.md`,
`docs/camera/mission21-r9-acceptance-ledger.md`, per-mission acceptance docs)
are preserved unchanged and remain the detailed evidence record. Where they
disagree, this document + `docs/camera/CAMAGEDDON-CONSOLIDATION-LEDGER.md` win.

## Where the work lives

- **Authoritative baseline:** `main` (after the CAMAGEDDON consolidation merge).
- Consolidation source branch: `cs/camageddon-consolidated`.
- **M22B continuation:** branch `cs/camageddon-m22b-final`, worktree
  `~/x/nuxel-cam-m22b-final`, prompt
  `docs/camera/MISSION-22B-CONTINUATION-PROMPT.md`.
- Original camera branches/worktrees preserved (not deleted):
  `cs/pwn-cam-final` (PR #126 head), `cs/pwn-cam-m22` (M22A + M22B checkpoint),
  `cs/pwn-cam-sherlonq` (research), `cs/pwn-cam-m16`, `cs/m21-finish-offline`.

## One-paragraph status

The camera foundation (M01–M13), M21 GPU/DMA-BUF zero-copy certification (R9
18/18), and the M22A offline 61-mode native S5K sensor stack are all integrated
into `main` through the CAMAGEDDON consolidation. SHERLOCK PRE-24 sensor-mode
research is consolidated into the single authoritative `./camageddon-modes.md`
(SHA-256 `a32f8575…`, 4714 lines). **Mission 22B physical qualification is
BLOCKED / 0%** — read-only USB-SSH entries on 2026-12-27 found an active camera
app/V4L2 lease and `nuxel-s10` unreachable, so no candidate was deployed or
captured. An R5 read-only check (17:10–17:20 CET, same boot ID
`62b9d790…`, no device change) reconciled the kernel ABI: the M22A-rerun
forced-vermagic candidate modules match the live kernel release string and all
imported symbol CRCs (81/32/37/7 imports; 0 mismatches vs live `__versions`
and pinned `Module.symvers`), so the loadable-module path is viable and no
boot-image contingency is indicated. The forced-vermagic M22A module candidate
and the M22B handover package remain ready for an uncontended guarded session.
No M22B deployment, flash, TWRP or reboot occurred.

## Mission state summary

| Mission | Impl | Offline | Physical | State |
|---|---|---|---|---|
| M01–M13 foundation | 100 | 100 | 100 | complete (preserved) |
| M21 GPU + zero-copy | 100 | 100 | 100 | certified R9 18/18 |
| M22A offline implementation | 100 | 100 | 0 | complete w/ documented blockers |
| M22B physical qualification | 0 | 0 | 0 | blocked: active camera lease, no safe entry (handover ready) |
| SHERLOCK PRE-24 research | 100 | 100 | n/a | handoff complete (research only) |
| M23 front ultrawide | 0 | 0 | 0 | not started |
| M24 Camera Freedom / UX | 0 | 0 | 0 | not started |
| M12 / M14 / M15 / M16 finishers | ~96 / ~94 / ~97 / ~97 | — | — | historical estimates |
| M17–M20 final acceptance | 0 | 0 | 0 | not started |

Engineering-weighted CAMAGEDDON estimate: **≈ 68–72%**. M22A is ~75% of the
Mission 22 offline scope; M22B is 0% → Mission 22 combined ≈ 37–40%.

## Authoritative documents

- `docs/camera/CAMAGEDDON-CONSOLIDATION-LEDGER.md` — full consolidation record.
- `./camageddon-modes.md` — authoritative sensor research (PRE24/PRE24B/PRE24C).
- `docs/camera/mission22a-offline-acceptance.md` — M22A acceptance.
- `docs/camera/mission22b-physical-handover.md` — M22B handover package.
- `docs/camera/mission22b-physical-acceptance.md` — M22B entry evidence and open gates.
- `docs/camera/mission22-kernel-candidate-manifest.md` — kernel candidate + hashes.
- `docs/camera/mission22-capability-matrix.json` — 61-mode matrix.
- `docs/camera/mission21-r9-acceptance-ledger.md` — M21 certification.
- `docs/camera/MISSION-22B-CONTINUATION-PROMPT.md` — ONYX resume prompt.
