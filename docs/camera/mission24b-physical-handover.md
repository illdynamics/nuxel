# Mission 24B — Physical Qualification Handover

## v1.0.0 — 2026-12-31

The owner cleared release with suspend/resume and physical power-cycle qualification
**DEFERRED_BY_OWNER**. No reboot or cold boot pass is claimed. Earlier release
holds and test instructions below are historical.

M18 orders the approved camera runtime, bounded recovery and provider at startup.
M24A integrates permission checks, mirrored preview and saved media handling,
exposure controls and transactional camera switching across native and web clients.
M24B physical validation remains open. M12 remains deferred and hardware codecs
remain outside camera qualification.


M24A offline scope: COMPLETE (MISSION_24A_OFFLINE_PASS). Handset was off limits
tonight: zero SSH sessions, zero deployments, zero TWRP flashes, zero reboots.

## Verified integration base

- Pinned base `0d54e03c` (= origin/cs/camageddon-m22b-final), kernel tree
  `kernel/s10plus/.build/src` @ `f7194c1d15ed` (Linux 4.14.253).
- M24A commits on `cs/pwn-cam-m24`: `c2db1f14`, `fc127f3a`, `2e7efcb1`,
  `406174b0`, `48f3a996`, batch-6 docs/packaging commit (see checkpoint doc).

## Required final M22B reconciliation

- 3M3-A06 PDAF tail mismatch (open M22B item) — reconcile before tele requalification.
- MemFd guard caps 60 fps → 30 fps on affected paths — confirm final state; model
  records native FPS per row, runtime must not silently downgrade without disclosure.
- Do not chase moving targets: merge completed M22B revisions once, then freeze.

## Required M23 reconciliation

- M23 not started at handoff time. M23 owns S5K4HA (fifth eye) optical/FOV and
  physical qualification. Capability model exposes per-mode readout/capability/
  evidence fields for M23 to populate without redesign; 4HA-A01…A06 stay hidden
  until armed + qualified. No optical FOV claims exist offline.

## Source authorization hash

`camageddon-modes.md` SHA-256 `a32f85753c9d8824e8121071ba6ecb16e162f3e977c8fe0b0b7a13765018087c`
(§39 PRE24C matrix, 123 rows, all physically UNQUALIFIED). Capability model binds
this hash in `source_authorization`.

## Build artifact identities

- Capability model: SHA-256 `b7c3218ffb76af53dd30b692db7e3fb2990360a966bb2e433c69010fb1b7e908`
  (schema v2, 71 modes); PWA bundle copy byte-identical.
- Kernel: four camera driver objects compile cleanly (aarch64-linux-gnu-gcc 15.2.0);
  R2 left .ko packaging open; R3 completed it offline (genksyms + modpost host
  tools, full vmlinux link + 9983-symbol Module.symvers, mux-core exports, 4
  camera .ko with real MODVERSIONS CRCs/vermagic). Evidence:
  `docs/camera/mission24a-r3-kernel-packaging.log`, `mission24a-r3-kernel-build.sh`,
  `tools/s10plus/verify-kernel-modules.py`. M24B still owns physical load/insmod,
  CMA/DMA-BUF and sensor cadence.

## Required deployment actions (M24B)

1. Rebuild s10-camera-v4l2 modules on Linux; deploy s5k-cis.ko (+ csis/isppre/ak7374
   as changed) to beyond2lte rootfs; reboot per normal procedure.
2. Run `shell/nuxel-camera-portal/install-camera-provider.sh` (now also installs the
   capability model to /usr/share/nuxel/camera/) and `scripts/nuxel-deploy-live.py`
   (maps configs/nuxel/* → /etc/nuxel/*; loader/bridge accept both locations).
3. Deploy GTK app + PWA bundle (sw cache v6-m24a-config forces asset refresh).
4. Arm gates only after qualification: `rear_main_60` arms 2L4-A01@60;
   `maximum_modes` arms remaining gated rows incl. the ten new specials and 4HA A01–A06.

## Rollback requirements

- install script timestamps backups (`.bak-camera-provider-<stamp>`) for provider,
  unit, polkit rule and model — restore on failure.
- Preference store quarantines corrupt docs (`.corrupt-<ts>`/`.invalid-<ts>`) and
  rebuilds from model defaults; obsolete mode ids auto-drop.
- Kernel: previous module set retained in rootfs backup; mode-select CID
  (0x00a00001+0x1a82) is additive — old containers unaffected if not deployed.

## Pending physical qualification (original M24 acceptance, unchanged)

- 20 valid resolution/FPS transitions per sensor.
- 20 physical lens transitions across the system.
- 10 maximum-resolution photo/preview restoration cycles per applicable sensor.
- 10 recording start/stop cycles per applicable sensor (+ duration/thermal).
- All eight mirroring combinations per sensor (rendered + saved media + encoded video).
- GTK/PWA rendered verification incl. orientation layouts and async-transition responsiveness.
- Standard portal consumer verification (V4L2/PipeWire/XDG portal, third-party apps).
- GPU vs CPU fallback verification with real throughput numbers.
- Gallery navigation (trusted launch, rendered button states).
- Actual decoded media verification (JPEG stills, VP8/Opus WebM).
- Actual performance measurements; suspend/reboot preference persistence (with M18).

Reuse equivalent current M22/M23 physical evidence ONLY where configuration,
artifacts and test scope remain applicable — the ten new MODE_ENUM rows and all
gated rows have ZERO physical evidence tonight.

## Known offline-verified vs pending split

Offline PASS: source integrity, disposition matrix, preservation, implementation,
shared model, switching/rollback, profiles, independent config, mirrors, prefs,
GTK/PWA logic + parity wiring, branding, contracts, permissions, packaging.
Pending physical: everything above marked PENDING_PHYSICAL_QUALIFICATION in the
gates JSON and handover lists here.


## M24A R3 additions carried into M24B

- Kernel modules are now genuinely packaged (4 camera .ko, AArch64 ELF64 REL,
  vermagic `4.14.253-gf7194c1d15ed-dirty ... modversions`, s5k-cis depends=mux-core,
  159 CRC imports matching authoritative symvers). M24B must deploy the matching
  vmlinux + mux-core.ko + 4 camera .ko and verify load.
- Production switch now enforces permission-grant files, the fail-closed privacy
  document and recording state; verify on device that grants/privacy state map to
  the device paths used by ProductionPolicy.
- M24A modules + capability model are now packaged (package-live, deploy-live,
  rootfs, install-camera-provider); M24B should confirm the device files land at
  /usr/lib/nuxel/nuxel-camera-{portal,native}/ and /usr/share/nuxel/camera/.
- Actual mirror media evidence is offline-decoded only (synthetic source at the
  hardware boundary); real sensor->GStreamer->encode/decode -> saved file remains
  physical.

---

## M23B append (2026-12-29) — actual online results handed to M24B

Branch `cs/pwn-cam-m23`; fixes committed after this document (see
`docs/camera/mission23-front-wide-acceptance.md` M23B section). Handset
SM-G975F rev26, kernel `4.14.253-g73727632c863-dirty #2`, boot_id
`cbfbe345-e691-4050-bc43-3ca294fb8821` (unchanged; no reboot). Deployed:
M24A firmware containers (`bfbbda03…` 2L4, `966691a3…` 3J1, `c8fd5aed…` 3M3),
rebuilt on-handset `s5k-cis.ko` `d9420550…` (vermagic matched, `depends mux-core`,
4HA `model 0x48ab rev_reg[0x0018]=0x0004`), new runtime/approved SHAs, provider
with M23B fixes, GTK `de3f27eb…`, PWA camera-gallery assets. Backups:
`/root/m23b-live-backup`, `/root/m23b-live-build-backup`,
`/tmp/m23b-backup-20261229T140153`, `/tmp/m23b-backup-pwa-*`.

Physical evidence (device `/tmp/m23b-ev/`): 50/50 front↔front switches
(`switch-front-50b.log`), 50/50 front↔rear across all 3 rear lenses
(`switch-rear-50d.log`), 20/20 preview start/stop (`preview-cycles.log`),
20/20 unique 4HA-A00 photos (`photos.log`), one continuous 619.68 s VP8+Opus
recording with natural audio (`front-aux-recording.webm`, 326732460 B, sha
`3852ed1f…`, 14869 video frames @24fps, Opus 48 kHz stereo non-silent). 4HA A00
measured 24.2 fps, 3104×2326, GPU Panfrost DMABUF zero-copy. Paired optical
comparison INCONCLUSIVE (dark scene); neutral **Front auxiliary** label kept.
**Open for M24B/M12**: 4HA exposure/gain controls accepted (read back) but the
4HA raw image does not respond (mean ≈67/1023 across exp 20–2369, gain 32–512;
2L4 responds); needs controlled-lit scene + sensor/driver AE investigation
(two approaches parked). NOT RUN: portal/third-party/Snapshot/WebRTC, denial/
revocation/global-disable/crash-recovery, suspend/resume + reboot persistence
(no power window authorized — pending M18). `MISSION_23_BLOCKED`,
`MISSION_24_READY=NO`, `MISSION_24B_READY=NO`. Healthy idle state restored:
provider inactive, runtime active, role `rear_main`, boot_id unchanged.

---

## M24B R2 append (2026-12-29) — remaining qualification boundary

R2 did not change kernel/firmware or app selection semantics. The following
remain explicit blockers for M24B: S5K4HA exposure/gain physical response
(controlled RAW sweep still ~64–65 median, zero 1023 saturation), optical
relative coverage/FOV and Wide label (UNKNOWN; keep **Front auxiliary**),
physical portal/Snapshot/independent-app/WebRTC matrix, and all suspend/
resume/reboot/cold-boot persistence (reserved for M18B). GTK live preview and
production Gallery JPEG publication are now physically evidenced in this
worktree; no M24B advanced-mode qualification was performed.

---

## M24B R3 append (2026-12-29) — M23B partial progress

R3 added: standard camera portal + PipeWire consumer PASS (AccessCamera
granted, OpenPipeWireRemote socket fd, 8 frames), GNOME Snapshot 49.0
unmodified via portal PASS on both front roles (saved 1080x1920 JPEGs).
Still blocking M24B: S5K4HA exposure/gain physical response (measurement
invalid — whole scene dark; driver control path proven correct by
instrumented trace), optical coverage/FOV UNKNOWN (keep **Front auxiliary**),
browser/WebRTC not passed (Chrome GPU/keyring environment crash), PWA UI
not completed, and M18B power persistence pending. **MISSION_24B_READY=NO**.


## M23B R7 · 2026-12-30 · incomplete

M24B remains parked. Build #2 uses the verified M23B approval. Keep the
extended offline firmware and preserved #18 manifest separate. No power
qualification or M18B integration readiness.
See the [R7 checkpoint and gate matrix](mission23b-r7-checkpoint.md).
