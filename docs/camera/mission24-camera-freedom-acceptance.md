# Mission 24 — Camera Freedom Acceptance (M24A offline pass)

Status: **MISSION_24A_OFFLINE_PASS** (offline implementation + mandatory offline gates).
Physical qualification: NOT performed (handset off limits tonight); M24B owns it.

## Foundation

- Pinned integration base: `0d54e03c` (= origin/cs/camageddon-m22b-final). No moving-target merges; unfinished M22B/M23 work isolated behind the shared interface where it touches M24A.
- Branch: `cs/pwn-cam-m24`. Commits: `c2db1f14` (batch 1), `fc127f3a` (batch 2), `2e7efcb1` (batch 3), `406174b0` (batch 4), `48f3a996` (batch 5), batch 6 docs/certification commit follows.
- Authoritative source: `camageddon-modes.md`, SHA-256 `a32f85753c9d8824e8121071ba6ecb16e162f3e977c8fe0b0b7a13765018087c` (4714 lines; §39 PRE24C matrix, 123 rows, all physically UNQUALIFIED). The R2 prompt's `24-camageddon-camera-freedom-final.md` is absent from the worktree; §06–§21 of the M24A R2 prompt is the controlling functional spec.
- Capability model artifact: `configs/nuxel/camera/capability-model.json`, SHA-256 `b7c3218ffb76af53dd30b692db7e3fb2990360a966bb2e433c69010fb1b7e908` (schema v2, 71 modes); PWA bundle copy byte-identical.

## Gate summary (A01–A24)

See `mission24a-offline-gates.json` for the authoritative per-gate record
(identifier/status/revision/files/test command/evidence/dependency/next action).

| Gate | Subject | Offline status |
|------|---------|----------------|
| A01 | Authoritative source integrity | PASS |
| A02 | Complete stable mode disposition matrix (71 modes) | PASS |
| A03 | Existing working mode preservation | PASS |
| A04 | Authorized native-mode implementation (10 new MODE_ENUM rows) | PASS (kernel .ko packaging on M24B Linux CI — host toolchain blocker documented) |
| A05 | Shared capability architecture (schema v2, one document) | PASS |
| A06 | Transactional switching + deterministic rollback (17 boundaries) | PASS |
| A07 | Seven capability-aware profiles | PASS |
| A08 | Independent preview/photo/video configuration + max-still capture | PASS |
| A09 | Three independent mirroring controls × 5 cameras | PASS |
| A10 | Persistent per-camera preferences (schema v1) | PASS (physical reboot persistence pending M24B/M18) |
| A11 | GTK Camera implementation | PASS offline (rendered verification pending M24B) |
| A12 | PWA Camera implementation | PASS offline |
| A13 | GTK/PWA parity | PASS offline (rendered parity pending M24B) |
| A14 | Gallery branding + trusted navigation | PASS offline (rendered verification pending M24B) |
| A15 | GPU/DMA-BUF contract integrity | PASS offline (physical throughput/thermal pending M24B) |
| A16 | Standard Linux compatibility contracts | PASS offline (third-party physical qualification pending M24B) |
| A17 | Software recording integrity | PASS offline (endurance/thermal pending M24B) |
| A18 | Privacy + permission enforcement | PASS |
| A19 | Offline regression coverage | PASS (final suite results in checkpoint doc) |
| A20 | Durable packaging | PASS (all changes committed/pushed; kernel packaging caveat above) |
| A21 | Integration readiness for M24B | PASS |
| A22 | Complete M24B physical handover | PASS (`mission24b-physical-handover.md`) |
| A23 | SherloNQ second-pass certification | see checkpoint doc §second pass |
| A24 | Durable remote Git checkpoint | PASS (origin/cs/pwn-cam-m24) |

## Unauthorized modes introduced: ZERO

Every mode id in the model traces to a `camageddon-modes.md` §39 row or an
existing M21/M22A qualified slot. No synthesized PLL/MIPI/voltage/clock values;
the ten new MODE_ENUM entries carry exact source-backed pllinfo/setfile from
§39 (register audit: EXACT=70, CONFLICT=1 stock, FACTORY=2 for 2L4 A18/A19,
SETB=50 across 123 rows).

## Physical acceptance requirements (unchanged, all pending M24B)

20 valid resolution/FPS transitions per sensor; 20 physical lens transitions
system-wide; 10 max-resolution photo/preview restoration cycles per applicable
sensor; 10 recording start/stop cycles per applicable sensor; all eight
mirroring combinations per sensor; GTK/PWA rendered verification; standard
portal consumer verification; GPU and CPU fallback verification; Gallery
navigation; actual decoded media verification; actual performance measurements.
