# PERF14 — Final Report (documentation and regression acceptance)

## Commits

| Field | Value |
|---|---|
| Original baseline | `5f120dd7faf204a3fa009c42d13b71556fa8dd46` (PERF08, v0.9.18-beta) |
| Integrated baseline (main) | `9a05edb5` (PERF13 merged, v0.9.23-beta) |
| Candidate | `721e4e07d757c9d45c123dbe6ee9ec293019bbaa` (and follow-up test fixes) |
| Feature branch | `cs/perf14-docs-regression-tests` (re-based onto main) |
| PR | #89 |

## Scope of change

PERF14 is exclusively documentation and host-only test infrastructure. No
runtime file, build wiring, release, systemd enablement, timer, daemon,
firmware, kernel, radio or lock-policy change. No expected speedup or
persistent runtime overhead.

Changed files (vs baseline):

- `tests/perf14/run.py` (A) — explicitly selected offline fixture runner
- `tests/perf14/test_runner.py` (A) — harness contract tests
- `docs/performance/14-docs-regression-tests/README.md` (A)
- `docs/performance/14-docs-regression-tests/DEVICE-ACCEPTANCE.md` (A)
- `pwa/nuxel-home/tests/test-qs-wifi-state.js` (M) — stale fixture modernization
- `tests/pwnage110002/test_hotspot_dhcp_and_boot.py` (M) — stale assertion modernization

## Offline regression results

Toolchain: Python 3.11.9, pytest 8.4.2, Node.js v20.20.2, jsdom (isolated),
Apple clang 17.0.0 (C11), git 2.56.1. jsdom supplied via NODE_PATH into a
disposable directory; not installed on the phone.

| Job | Baseline `5f120dd7` | Candidate (integrated) |
|---|---|---|
| lock-provider | PASS | PASS |
| lock-rpc-auth | PASS | PASS |
| lock-home | PASS | PASS |
| lock-startup | PASS | PASS |
| lock-lifecycle | PASS | PASS |
| lock-pin-fallback | PASS | PASS |
| lock-keypad-rpc | PASS | PASS |
| systemd-order | PASS | PASS |
| boot-ownership | PASS | PASS |
| radio-audio-order | PASS | PASS |
| retired-services | PASS | PASS |
| radio-cadence-build | PASS | PASS |
| radio-cadence-run | PASS | PASS |
| network-provider | PASS | PASS |
| wifi-policy | PASS | PASS |
| hotspot-policy | **FAIL** (pre-existing) | PASS |
| wifi-ui | **FAIL** (pre-existing) | PASS |
| touch-hotpath | PASS | PASS |
| drawer-gesture | PASS | PASS |
| drawer-guard | PASS | PASS |
| edge-panel | PASS | PASS |

Contract tests (`test_runner.py`): 5/5 PASS on both.

### Test infrastructure defects corrected

Two fixtures failed **identically on baseline and candidate**, confirming
pre-existing blockers rather than PERF14 regressions:

1. `tests/pwnage110002/test_hotspot_dhcp_and_boot.py` — asserted a literal
   `data-hotspot` string and dedicated `[data-hotspot="…"] img.qs-icon` CSS that
   was intentionally removed. The hotspot QS tile now uses
   `dataset.hotspot` (semantic tri-state) plus the generic `[data-enabled]`
   color contract, while the owner-approved blue/green faces moved to the top
   status-bar sharing glyph `#status-hotspot[data-sharing="…"]`.
2. `pwa/nuxel-home/tests/test-qs-wifi-state.js` — its jsdom/vm sandbox was
   missing `document.querySelector` and the top-level `nuxelPerfDiag` helper the
   QuickSettings class now calls; label assertions referenced the old
   `innerHTML` "WiFi<br>on" text now expressed via `dataset`/`title`; and the
   StatusBar mock lacked `classList.toggle` and the extra provider element ids.

Each fix preserves the underlying behavioral invariant (tri-state distinct,
never fabricated OFF, icon color contract); no assertion was deleted to obtain
PASS, and no product source was changed.

## Physical device (read-only baseline)

Board: `beyond2lte` (Samsung Galaxy S10+ SM-G975F, Exynos 9820). Kernel
`4.14.253-gf7194c1d15ed-dirty`, 8 cores. OS identity is spoofed as "WIN-CLIENT"
(Windows); actual environment is native Android-free Nuxel Linux — spoofing
config left untouched.

- `systemctl --failed`: 0 units
- `systemctl list-jobs`: none
- `systemd-analyze time`: 4.679s kernel + 1min 9.886s userspace (1min 14.565s)
- Boot: `nuxel-abox-keepawake` 53.5s (known historical bottleneck, not a new cost)
- Memory: 7419 MB total, ~5865 MB available
- Thermal: BIG 43°C / MID 41°C / LITTLE 41°C / G3D 37°C / battery 28.9°C
- GUI: phoc Wayland compositor + nuxel-pwa-host (launcher) + notification/haptics/
  orientation/display/clock daemons all running
- Audio: full ALSA tree present (C0 ABOX codec; C1/C2 USB/BT), nuxel-soundd running

## Mobile networking

Native `Samsung Shannon LTE` (integrated; no ModemManager plugin). Read-only
evidence:

- CP: **ONLINE** (`nuxel-cp-status` state_code 4, node `/dev/umts_boot0`)
- LTE bearer: `rmnet0`/`rmnet1` IPv6 configured; `nuxclat` 192.0.0.2/32 CLAT default route
- Wi-Fi: `wlan0` 192.168.178.167 (DOWN at capture, lease present)
- Hotspot AP: `wlan1` 10.42.0.1/24
- USB gadget: `usb0` 10.100.10.1/24
- ZeroTier: `ztly5zthnf` 10.11.12.99/24

SIM readiness, PS registration detail, PDP, IMS, SMS and voice are **NOT_TESTED**
via independent read-only tooling: the Shannon CP integration does not expose a
live SIM/PS/IMS/PDN read to the available status tools, and
VoLTE/calls/SMS are reported "NOT implemented" by the modem diagnostic
(`docs/volte-carrier-strategy.md`). These require the owner's manual proof
procedure and are left outstanding; they are NOT claimed as passed merely
because CP is ONLINE.

## Acceptance summary

| Gate | Result |
|---|---|
| Normal boot (no TWRP) | PASS (owner-authorized reboot; fresh boot_id, multi-user.target) |
| systemd health | PASS (0 failed, 0 jobs) |
| Lock authority | NOT_TESTED (owner credential entry required) |
| Pattern / PIN / other unlock | NOT_TESTED |
| GUI / app launch | PASS (compositor + launcher + daemons running, read-only) |
| Physical touch / drag / long-press | NOT_TESTED |
| CP / LTE bearer | PASS (CP ONLINE; rmnet IPv6 + CLAT present, pre- and post-reboot) |
| Wi-Fi association / DNS / HTTPS | NOT_TESTED (active-state check not performed) |
| IMS / SMS / voice / two-way audio | NOT_TESTED |
| Hotspot client DHCP / NAT | NOT_TESTED |
| Speaker / mic / jack / USB-C / BT audio | NOT_TESTED (devices present, no listening test) |
| Radio policy toggle/persistence | NOT_TESTED |
| Other sensors / NFC / camera / GNSS / fingerprint | NOT_TESTED (NFC daemon present) |
| Performance (boot/GUI/CPU/RAM/thermal/soak) | NOT_TESTED |

## Post-merge reboot (owner-authorized)

A controlled reboot (`systemctl reboot`) was performed after the merge to confirm
the integrated release candidate boots cleanly and that no service regressed.

- Pre-reboot boot_id `25288615-...`, post-reboot boot_id `4f9e9b6b-...` (fresh boot confirmed).
- Boot target `multi-user.target` (normal Linux boot, NOT TWRP — success).
- Boot duration: 4.640s kernel + 1min 22.641s userspace (1min 27.281s total),
  comparable to the pre-reboot 1min 14.565s baseline.
- `systemctl --failed`: 0 failed units after boot (a transient
  `nuxel-audio-route-retry.service` timeout self-healed via its retry timer once
  the ABOX Calliope DSP firmware loaded; the retry then reported "route applied
  and verified").
- CP: **ONLINE** (state_code 4, `/dev/umts_boot0`).
- LTE bearer intact: `rmnet0`/`rmnet1` IPv6 + `nuxclat` 192.0.0.2/32 CLAT default.
- Wi-Fi `wlan0` UP (192.168.178.167), hotspot `wlan1` UP, USB `usb0` UP, ZeroTier
  `ztly5zthnf` UP.
- GUI healthy: phoc + nuxel-pwa-host + nuxel-soundd + nuxel-displayd running.
- Audio: ABOX ALSA card 0 present (22 PCM nodes); BIG core 42°C.

No network, telephony, lock, GUI or audio regression was observed. The version
markers on the running device remain `v0.9.23-beta` (the v0.9.24-beta bump is a
git release declaration; deploying cosmetic version markers and restarting
production services is deferred per the PERF14 deploy policy, which forbids the
broad live installer for a docs/test-only branch).

## Release readiness

Offline regression gate is green against the integrated release candidate
(PERF01–PERF13 merged into main). No product regression was introduced, and the
two corrected fixtures were pre-existing blockers, not regressions.

**Verdict: NOT FULLY_COMPLETE.** Mandatory physical acceptance checks remain
outstanding and require owner participation (credential entry, SMS, voice,
two-way audio, physical touch, active Wi-Fi/hotspot verification, and a
controlled performance soak). These are recorded NOT_TESTED, not PASS, and no
successful evidence was manufactured.

## Rollback

PERF14 adds no runtime artifacts; the only device-side change is the
non-runtime QA staging at `/var/tmp/nuxel-perf14/` (six files, SHA-256
verified). Rollback is simply removing that directory:

```
rm -rf /var/tmp/nuxel-perf14/
```

No production service, package, boot image, kernel, or user data was altered.
