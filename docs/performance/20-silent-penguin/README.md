# PERF20 — Operation Silent Penguin

**Status: implementation complete and deployed to the live handset; performance
gate NOT met (see "Qualification verdict"). The release is complete in source
and disabled-by-state on the device (see "Live device state"). PR #114 is
deliberately not merged.**

Base: `40920be06f8052c03925197219f9d3333c5ef9a6` (main v0.9.45-beta).
Branch: `cs/perf20-silent-penguin`. Prepared offline HEAD before this mission:
`98fd666a050dd0fff93ce15208df85426cb7fc4c`. Final source version:
`v0.9.47-beta`.

---

## 1. What was removed from the product

| Item | Source |
| --- | --- |
| Pre-lockscreen cinema controller | `services/nuxel-preload-cinema/` (deleted) |
| Dedicated preloading MP4 | `assets/nuxel-preloading-screen.mp4` (deleted) |
| Startup cue assets (3 copies) | `assets/nuxel-boot-audio.mp3`, `assets/nuxel-sounds/…`, `assets/nuxel-sounds 2/…` |
| Boot cue service + path trigger | `services/nuxel-session/systemd/nuxel-boot-sound.{service,path}` and its drop-ins |
| Session cinema launch + overlay claim | `tools/s10plus/a45/nuxel-session.sh`, `release/s10plus/gpu/nuxel-session.sh`, `tools/s10plus/a29/nuxel-session.sh` |
| Launcher preload poster, polling, cover CSS | `pwa/nuxel-home/{index.html,js/app.js,css/style.css}` |
| Settings boot-up sound action | `pwa/nuxel-apps/settings/sound-settings.js`, `services/nuxel-sound/*` |
| Sound-cue `boot` verb | `tools/s10plus/a33/nuxel-sound-cue.py`, bridge `sound` action allowlist |
| Cinema exceptions in native chrome | `tools/s10plus/a45/nuxel-statusbar.c`, `tools/s10plus/a59/nuxel-foreign-toplevel.c` |
| Cinematic test fixture reference | `tools/s10plus/a61/{mfc-test-media.json,nuxel-mfc-diag}` |
| Service-policy allowlist entry | `configs/nuxel/services/service-policy.json` |
| Obsolete verification/installer behaviour | `tools/s10plus/a37/*`, `tools/s10plus/a40/*`, `services/nuxel-s10/bin/nuxel-verify-pwnage36000.sh`, `tools/beta/run-all-tests.sh` |

Preserved deliberately: the initramfs boot animation and its framebuffer
handoff, `nuxel-boot-locked`, pattern/PIN unlock, Phoc/wlroots/native DECON,
Mali G76 + Panfrost GLES2, linux-dmabuf, ButterSmooth, PipeWire/WirePlumber/
ABOX/Calliope, audio route initialization, normal sound actions, and telephony.

Historical assets needed to build a pre-PERF20 comparison image
(`services/nuxel-preload-cinema/*`, `configs/nuxel/boot/preload-cinema.json`,
`tools/s10plus/a34/tests/test-sound-cues.py`) can be read from
`git show origin/main:<path>`; they are not checked out in the working tree.

## 2. Existing-device migration

`scripts/nuxel-live-install.py` now runs a guarded, idempotent exact-path
transaction on every real apply:

* inventories the retired paths with hash/owner/mode/symlink target,
* removes a path only when its content still belongs to the retired feature
  (known basenames, retired cue bytes `cbacfcf7…`, or a retired-unit
  marker); owner-created files and unrelated media are left untouched,
* backs every removal up under
  `/var/lib/nuxel/live-deploy/rollback-<stamp>/perf20/<absolute path>`,
* stops only the `nuxel-preload-cinema` controller (never a blanket `mpv`
  kill), clears preload cache entries, runs `systemctl daemon-reload`, and
* does **not** mask: the two retired units and their enablement links are
  deleted outright.

First real run: 39 retired paths removed, 1 kept (a volume-capable
`nuxel-sound-cue` copy), rollback
`/var/lib/nuxel/live-deploy/rollback-20261209T002236Z`. Second run: 0 removed.

The canonical deployer also (a) uploads through real `scp` with a framed
fallback, (b) supports `--only-source` for scoped deploys, (c) compiles
`nuxel-statusbar`/`nuxel-foreign-toplevel` on the handset via
`scripts/nuxel-phone-build.py`, (d) installs the payload's `VERSION`, and
(e) refuses a payload whose `VERSION` disagrees with the repository.
`scripts/nuxelc_shaper.py` line-buffers host output so console/RPC streams
cannot interleave with reboots.

## 3. Native build and deployment verification

On the handset (aarch64, gcc 15, wayland/panfrost runtime):

| Component | Result |
| --- | --- |
| `nuxel-statusbar` | ELF 64-bit ARM aarch64, 79 696 B, sha256 `6cad8f66…` (build), installed `bd5c836e…` = source hash |
| `nuxel-foreign-toplevel` | ELF 64-bit ARM aarch64, 75 880 B, sha256 `51ff9434…` (build), installed `56ffa196…` = source hash |
| `nuxel-session.sh` | installed sha256 `32aae77d…` = repo / GPU manifest / SHA256SUMS |
| PWA (`app.js`, `sw.js`, `manifest.json`, `index.html`, `style.css`) | installed sha256 equals repository bytes |
| `service-policy.json`, bridge `api.py`, `nuxel-soundd` | installed sha256 equals repository bytes |
| `install-sound-library` | installed = source (`12338b59…`) and removes only the retired `boot` action from the owner's store |

Evidence: `evidence/build/`. The full raw boot journals are kept
(gzip) under `evidence/raw-journals/<run>.journal-boot.txt.gz`. Release-asset lockstep gate:
`python3 tests/pwnage90000/test_release_assets.py` → **0 failures**.

## 4. Boot qualification (raw, no fabricated values)

Measurement: one canonical `systemctl reboot`, primary endpoint = kernel boot →
first visible, responsive, locked launcher (`NUXEL_HOME_COMMITTED` +
`lockscreen:boot-locked`). State stamps are epoch seconds; the kernel-boot
epoch is measured on-device (`date - %uptime`, cross-checked against
`/proc/stat btime` within 0.6 s on every run). systemd timings are listed
separately and were never substituted for the endpoint.

| Run | Boot ID | Interactive lockscreen | kernel / userspace / systemd | Cinema |
| --- | --- | --- | --- | --- |
| BASELINE-00 | `2dc150f1-09e5-4903-814e-dd548799eb94` | **10.877 s** | 4.616 / 17.289 / 21.905 s | played 8 s |
| OPTIMIZED-01 | `7562266f-aebc-41e9-a150-5f38991cc25c` | 17.43 s | 4.627 / 24.007 / 28.635 s | none |
| OPTIMIZED-02 | `5d3b803e-29a2-45d2-8d00-6b02260b4e82` | 19.12 s | 4.630 / 17.334 / 21.964 s | none |
| OPTIMIZED-03 | `e2cbc53c-19f0-4f8e-9c31-a64fb5b78046` | 17.93 s | 4.603 / 17.094 / 21.697 s | none |

`qualification_pass = OPT-01<BASE AND OPT-02<BASE AND OPT-03<BASE` →
**FALSE** (all three optimized runs are slower than BASELINE-00).

Supporting comparison under the final harness, on a device where the legacy
units/controller had been reinstated from the rollback:
`pre-final-baseline-01` boot `60d5e1d3-…` measured **19.34 s** with the cinema
controller active, versus 17.43–19.12 s optimized. That pair passes, but it is
NOT a like-for-like rerun of BASELINE-00 (the clock model had stepped in
between), so it is reported as context only and is not used to claim the gate.

Why there is no trusted post-hoc baseline: this handset has no dependable
wall clock without time sync. Between 00:34 and 00:46 the device RealTime
clock stepped ~19 s (kernel monotonic untouched). That step made the retired
controller's configured asset (checked against wall-clock video duration)
self-disable itself in one restored-legacy boot, and a nominal "restore" boot
on 01:12 returned only one lock line with the legacy controller idle. Repeating
more restore/measure cycles would only produce more contaminated baselines, so
they were stopped. Every discarded attempt is kept in `evidence/` (see
`evidence/benchmark.json → invalidated_runs`); none is deleted.

## 5. Functional regression (live, v0.9.47-beta)

Verified after the final release deploy (`evidence/regression-*.txt`):

* passes/gates: 0 failed units; `nuxel-boot-locked`, pattern mode, 2 lock
  lines per boot; no `mpv`/controller process; GPU probe ready with
  `Mali-G76 MC12 (Panfrost)` and no fallback file; native DECON owns the
  framebuffer; touch armed; Wi-Fi/ZeroTier/USB networks up; SSH listening;
  audio route `default=alsa_output.hw_0_1` + ready receipt; mic route applied;
  PipeWire/PipeWire-pulse/WirePlumber alive with a running sink; ABOX and
  radiod active; alarms/volume/message assignments intact; Flatpak apps and
  relay present; WiFi profile reconnected after every reboot; no reboot loops
  (`NRestarts=0`); retired assets/units/cover return 404/not-found.
* owner-only checks still required (no synthetic input is sent): pattern and
  PIN unlock by finger, audible speaker/mic/Bluetooth/USB-C/3.5 mm audio,
  outgoing Calls/LTE call and SMS delivery, sleep/wake.

## 6. Release version

`VERSION` = `v0.9.47-beta`, live `/usr/share/nuxel/VERSION` =
`v0.9.47-beta` (sha256 `84268013…`), with lockstep updates to PWA manifests,
service-worker cache `v0947-perf20-silent-penguin`, bridge version, systemd
pins, APKBUILDs, meson files, metainfo, VM/OTA metadata, README and CHANGELOG.

## 7. Gate status — definition of done

| Requirement | Status |
| --- | --- |
| Unchanged baseline measured before the change | ✅ BASELINE-00 |
| Obsolete startup media removed from source | ✅ |
| Existing installations migrated (idempotent, rollback kept) | ✅ |
| Affected components built + deployed and hash-verified | ✅ |
| Three optimized reboots each faster than the baseline | ❌ 17.43/19.12/17.93 vs 10.877 |
| Secure lockscreen / graphics / audio / networking / telephony preserved | ✅ (owner-only items listed above) |
| Live version v0.9.47-beta | ✅ |
| Documentation + evidence updated | ✅ |
| Merged to main | ❌ withheld — performance gate failed |

**Verdict: NOT QUALIFIED FOR MERGE.** The removal, migration, build, deploy
and version work is complete and documented. The mandatory performance gate
cannot be honestly passed against BASELINE-00: before the time-sync step that
boot exposed the locked launcher at 10.877 s while the cinema was still
playing over it, and the optimized release exposes it at 17.4–19.1 s. The
release is therefore left unmerged on `cs/perf20-silent-penguin`, and the
device state is documented below so it can be reconciled deliberately.

## 8. Live device state

At the end of the mission the handset runs v0.9.47-beta with the PERF20 PWA,
session script, native binaries and service policy installed and hash-verified.
The retired controller, units, assets and cover are absent. The retired
cinema/startup-sound units, controller, cue helper and boot cue were reinstated
from the guarded rollback during the baseline-equivalence work, then had their
unit files, enablement links and the dedicated cue path removed by the final
installer run (inert leftovers: `/usr/lib/nuxel/nuxel-preload-cinema` and
`/usr/share/nuxel/preload/nuxel-preloading-screen.mp4` were re-removed on the
last apply; only a legacy `nuxel-sound-cue` copy remains, which the bridge no
longer invokes because the `boot` action was retired). Every rollback stays in
`/var/lib/nuxel/live-deploy/rollback-20261209T*/` with the inventoried hashes.
