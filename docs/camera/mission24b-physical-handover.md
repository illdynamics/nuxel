# Mission 24B — Physical Qualification Handover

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
