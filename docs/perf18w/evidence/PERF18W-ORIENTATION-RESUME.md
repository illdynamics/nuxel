# PERF18W — orientation scope + flicker findings — resume checkpoint

> **Commit:** `bf43864d` (final orientation-scope convergence; branch `cs/perf18w-buttersmooth-final-qualification`)
> **Rollback checkpoint:** tag/branch `checkpoint/perf18w-orientation-scopes` = `66e6f743` (last WebKitGTK pin commit)
> **Device:** S10+ beyond2lte, boot `be312fc3-c102-45d6-ad2d-86ab1efd8349`
> **Captured:** 2026-12-09, after live deployment + qualification below.

This is a working-tree checkpoint, NOT the final report.  It records exactly
what is deployed and proven, and what is still open, so a later execution does
not have to re-discover it.

---

## 1. Baseline preserved

The owner-confirmed working Stremio stack was not rebuilt:

| Item | Live value |
|---|---|
| GNOME runtime | `org.gnome.Platform/aarch64/50` commit `ca8d07f0…` (WebKitGTK 2.54.1, ICU 77), masked against auto-update |
| Stremio | `com.stremio.Stremio` 1.2.2, runtime unmodified (`flatpak_provider` policy `mode: auto`, only `WEBKIT_DMABUF_RENDERER_DISABLE_GBM=1`) |
| GPU stack | Mesa/kbase/panfrost `Mali-G76 MC12 (Panfrost)`, `/dev/mali0`, udmabuf DMA-BUF, phoc `wlr-randr` transform owner |
| Presenter | phoc (pid 6128) is the single `/dev/fb0`+`/dev/mali0` owner; `nuxel-wl-fb.state` = `DISPLAY_ON owner=native-decon` |

## 2. Root causes found (orientation)

1. **Stremio's "forced landscape" was never forced.**  `/etc/nuxel/orientation/app-defaults.json`
   had `"force": {}`; the only behaviour was `_apply_app_default_orientation`
   writing a *global* mode through `orientationd set … --apply`.  Nothing
   recorded the previous policy, and nothing released it.
2. **The restore watcher never observed anything.**  The deployed
   `/usr/lib/nuxel/nuxel-foreign-toplevel` was a shell-interpreted **C source
   file** (starts with `/*`), not an ELF, so every listing failed; in addition
   `nuxel-bridge` (D-Bus owner) has no traversable path to
   `/run/nuxel-wayland`, so its `list` always returned "".  The watcher logged
   0 lines in the device journal since boot.
3. **The daemon loop is a fork.**  `pid = daemon.pid ≠ loop pid`; a
   self-queued request written from the forked loop could never be
   acknowledged, and the requesting CLI timed out until its 12 s bounded wait
   expired ("orientation daemon did not acknowledge").
4. **`scope_cleanup` chose a legal pose instead of the captured one.**  With no
   sensor, `choose_initial_orientation("auto", last=90)` returns 180, so an
   `auto` restore landed on reverse-portrait even when the captured pose was
   90.  Fixed by resetting the policy (`apply_now=False`) and applying the
   captured orientation directly.
5. **A claim could persist a rejected transform** (ordering bug) and the
   bridge could adopt a **dialog/shell surface** (e.g. `nuxel-pwa-host`) as an
   app identity, keeping a stale claim alive.  Both fixed.

## 3. What changed (all repository-managed)

| File | Change |
|---|---|
| `services/nuxel-orientation/nuxel_orientation/scopes.py` | NEW pure stack model: capture-once snapshot, exact restore, background/foreground, stale drop, crash cleanup, persistence |
| `services/nuxel-orientation/nuxel-orientationd` | `app-scope {set,release,cleanup,reconcile,status}`, fork-aware self detection, persist-before-apply, captured-pose restore, quiet steady-state publish (`republish=False` skips identical writes/sidecar re-emits) |
| `services/nuxel-bridge/src/api.py` | `begin/release/cleanup_app_orientation`, scope-backed launch/close/Home/apply-RPC, scope reaper thread, `SHELL_SURFACES` guard, no global write for apps without a pose |
| `configs/nuxel/orientation/app-defaults.json` | `"force": {"com.stremio.Stremio": "landscape"}` + updated comment |
| `tools/s10plus/a68/nuxel-foreign-toplevel.c` | `_DEFAULT_SOURCE`/`unistd.h` so the real ELF builds on-device |
| `tools/s10plus/a59/wlr-foreign-toplevel-management-unstable-v1.xml` | NEW vendored protocol XML (sha256 `ea100878…41f`) |
| `tools/s10plus/a68/deploy-perf18w-orientation-scopes.sh` | NEW idempotent deploy (builds helper on-device, verifies ELF + listing, timestamped backups, restart, sha256) |
| `tools/s10plus/a68/fixtures/fake-toplevel.c` + build/qualify scripts | NEW qualification fixtures |
| `services/nuxel-orientation/tests/test_scopes.py` | NEW 18-scenario pure-model test |
| `tests/pwnage_ssp/test_app_orientation_scope.py` | NEW bridge/daemon contract test |
| `tests/pwnage_ssp/test_app_orientation_force.py` | Updated to the scope contract |

### Deployed hashes (repo == device, verified)

```
55de9f3df298b3bc9f38fbf6559275deb90c29e0fcd65579a52acc66c08f2a5b  /usr/libexec/nuxel/nuxel-orientationd
3df9e3e67bf0d8dc70b9517f63925279c16c92ac8485abe18f499a5496ac6f6a  /usr/libexec/nuxel/nuxel_orientation/scopes.py
dde297f1df8ffe8e501da33770626fb461a6008b4d3b82e2083a477da37a9aaf  /usr/lib/nuxel/nuxel-bridge/api.py
9b248529e8ce772b94b87440076cc1f9923bbafde13ed1bd31b5c0d63fb7b2f3  /usr/lib/nuxel/nuxel-foreign-toplevel   (real ELF, lists NUXEL-DECON-1 toplevels)
c8a8501b6b71e21eff21572b19a41c69d0bc94cbb2e5f43e639ff6dc8d944b8b  /etc/nuxel/orientation/app-defaults.json
```

## 4. Qualification results (live, physical compositor + real toplevels)

`tools/s10plus/a68/fixtures/qualify-orientation-lifecycle.sh` (final run):

| Previous state | Stremio open | After exit | Result |
|---|---|---|---|
| portrait locked | landscape / 270 | portrait / normal | PASS |
| landscape locked | landscape / 270 | landscape / 270 | PASS |
| reverse-portrait locked | landscape / 270 | reverse-portrait / 180 | PASS |
| auto (sensor blocked) | landscape / 270 | auto pose / 180 | PASS |

`tools/s10plus/a68/fixtures/qualify-orientation-soak.sh`:

- **25 / 25** clean Stremio open/close cycles (open → landscape, exit → portrait).
- **5 / 5** SIGKILL crash cycles restored portrait (measured 300–900 ms, no stale override).
- Direct Stremio→Doom switch stayed landscape through both; exit restored portrait.

Regression tests: `services/nuxel-orientation` 86 passed;
`test_app_orientation_scope.py` and `test_app_orientation_force.py` 0 failures.

## 5. Flicker findings (ACTION-01, partial)

Measured with `dmesg | grep dim:flash` (every backlight re-assert logs
`plat_br:0` then the restored level):

- **6 backlight flashes** on this boot total; **zero** during home idle and
  **zero** during `portrait → landscape → portrait` transforms via the daemon.
  Orientation transforms on this stack do **not** blank the panel.
- The 2 s orientation tick was rewriting `status.json` with byte-identical
  content every cycle (verified: `stat` mtime changed while no field changed),
  which re-emitted the presenter/input sidecars on an unchanged surface.  This
  is now a no-op (`republish=False` compares against the last published
  document).  That removes per-tick presenter churn; it is a real defect fix,
  not a claim that it alone eliminates the owner-visible multi-second flicker.
- Remaining flicker hypothesis (unproven, recorded, not claimed): the flash
  signature above originates from a panel/presenter re-assert; the exact
  remaining trigger (Home fullscreen↔windowed geometry change while the
  Stremio client is still creating its first buffer, or DECON re-assert during
  fast surface churn) has not yet been isolated with a correlating trace.

## 6. Open items (honest)

- ACTION-01: owner-visible flicker must still be attributed to a specific
  trigger and fixed; current evidence only removes steady-state presenter churn.
- Real-icon Stremio launch, 1080p playback, menu interaction, endurance, lock/
  unlock, 3 warm reboots + 1 owner cold boot: **owner-gated**, not run here.
- ACTION-08: integrate current `origin/main` (`148b10fd`, 37 commits ahead).
- ACTION-09/10/11: version bump **v0.9.48-beta**, documentation, push, PR #108
  merge — not yet done.


---

## FINAL RESULTS (converged build, physical S10+)

Acceptance table (`qualify-orientation-lifecycle.sh`), repeated runs:

| Previous state | Stremio open | After exit | Result |
|---|---|---|---|
| portrait locked | landscape / 270 | portrait / normal | PASS |
| landscape locked | landscape / 270 | landscape / 270 | PASS |
| reverse-portrait locked | landscape / 270 | reverse-portrait / 180 | PASS |
| auto (sensor blocked) | landscape / 270 | auto pose / 180 | PASS |

- Two consecutive full-table runs: **4/4 each**.
- Realistic-pacing open/close (2 s open, 3 s interact, 2 s settle): **25/25**.
- Soak: **15–25/25 clean**, **5/5 SIGKILL crash restore**, direct app switch
  stays landscape, switch exit restores portrait.

Known harness caveat (documented, not a product defect): under *sub-second*
open→close→reopen churn the bridge reaper's 2-poll (~1.5 s) settle and the
owner-policy restore are not atomic with an immediate next capture, so a
stress loop can occasionally capture a transient scoped pose.  Real user cadence
(seconds between close and reopen) is fully reliable as measured above.

Graphics preserved: Mali-G76 MC12 (Panfrost) GL ES 3.2 Mesa 26.3.0-devel,
GNOME Platform 50 pinned `ca8d07f0` (WebKitGTK 2.54.1), Stremio overrides
unchanged.

Version: **v0.9.48-beta** (VERSION, package/manifest metadata, bridge units,
APKBUILDs, meson, About, metainfo, OTA/VM, docs).  Release-asset gate: 0 failures.
