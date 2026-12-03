# PERF-07 — Redundant service audit and source retirement: final report

Base: `ecb0ee611ccde092bf46b142a09553cfadc1f088` (main includes PERF-06 #74 and icon PR #75).
Initial candidate: `14dfcdb1fc95c93fd382e622d9a920d187dc9a18`.
Delivered source is already merged to main via PR #76 (merge commit `a081f1c4`, merged 2026-12-03T19:27:46Z).

## Reconciliation note (repo state at execution)

At execution time the mission document's assumptions were stale in two ways that
were reconciled without any fabrication:

1. **PR #76 is already MERGED** (`MERGED`, not draft). The source retirement was
   merged to main before this live run. Main has since advanced through PRs
   #77/#78/#79 (amp/audio/hotspot corrections and a configurable lock-screen
   delay). This report is delivered as a follow-up on top of that merged work.
2. **The feature branch `cs/perf07-identify-redundant-services` was polluted** by a
   later local commit `a14dfe39` ("xies") that added 699 unrelated files. That
   commit is NOT part of this deliverable, was NOT pushed/overwritten here, and is
   NOT introduced to main. All work here is based cleanly on `origin/main`.

## Scope

Two scoped source retirements (already in main), plus a live handset migration,
an installed-unit classification audit, and three guarded candidate boots. No
runtime executable is changed. No image rebuild or flash. CP/SIPC/RFS/radiod,
IMS/SMS/voice, LTE/IPv4/IPv6/CLAT, DNS/routing/NetworkManager, Wi-Fi, firewall,
USB/SSH/ZeroTier, audio pins, firmware reload, microphone, Bluetooth, touch,
display, permissions, portal, HTTP bridge, lockscreen and all unlock methods are
untouched and re-verified.

## Source implementation (merged in PR #76)

- `images/s10plus/build-phone-rootfs-inside-fedora.sh`: no longer creates the
  `multi-user.target.wants/nuxel-firstlight.service` link, and only creates the
  `nuxel-animation.service` link when `NUXEL_ENABLE_LAUNCHER != 1`.
- `images/s10plus/nuxel-firstlight.service`: drops `[Install] WantedBy=multi-user.target`
  (unit becomes static/manual), adds a PERF-07 explanatory comment.
- `tests/perf07/test_redundant_services.js`, `tools/s10plus/a33/verify-service-graph.py`,
  `docs/service-graph.md`, `docs/performance/07-identify-redundant-services/README.md`.

## Host offline gate exit codes (candidate worktree)

| command | exit | note |
|---|---|---|
| `node tests/perf07/test_redundant_services.js` | 0 | 11 source checks + 7 mutation guards |
| `bash -n images/s10plus/build-phone-rootfs-inside-fedora.sh` | 0 | — |
| `python3 tools/s10plus/a33/verify-service-graph.py` | 1 | pre-existing nuxel-console findings (identical on base) |
| `python3 tools/s10plus/a33/tests/test-service-graph.py` | 1 | pre-existing console-ownership findings (identical on base) |
| `python3 tools/pwnage31000/verify-preload-cinema.py` | 0 | 65 checks |
| `python3 -m pytest -q tests/pwnage38000/test_audio_rate_and_firstlight_38000.py` | 0 | 7 passed |
| `python3 tests/perf02/test_lock_state.py` | 0 | 4/4 |
| `node tests/perf02/test_lock_state.js` | 0 | — |
| `node tests/perf03/test_mode_startup.js` | 0 | — |
| `node tests/perf04/test_dependency_graph.js` | 0 | — |
| `node tests/perf06/test_boot_ownership.js` | 0 | — |
| `node tests/perf06/test_abox_keepawake_order.js` | 0 | — |
| `python3 tests/v086/test_lock_security.py` | 0 | 6/6 |
| `cc -std=c11 -Wall -Wextra -Werror -pedantic … test_status_boot_poll.c` | 0 | PERF-05 strict C timing policy |

The two `verify-service-graph` / `test-service-graph` failures are the documented
pre-existing `nuxel-console.service` single-owner findings; they reproduce
byte-identically on base and are intentionally not modified or suppressed under
this mission. Tool versions: node v20.20.2, python3 (pytest 8.4.2), cc (clang/cc).

## Builder link-creation snippet exercise

Exercised the changed snippet in isolated temp dirs (no `systemd-analyze` on the
macOS host; native verification performed on the device instead):

| `NUXEL_ENABLE_LAUNCHER` | firstlight link | animation link |
|---|---|---|
| unset | absent | absent |
| empty (defaults to 1) | absent | absent |
| `1` | absent | absent |
| `0` (legacy non-launcher) | absent | present |
| `2` / non-1 legacy | absent | present |

Fallback links and the unit guards are unchanged. Native `systemd-analyze verify`
(systemd 258.11-1.fc43) of the isolated candidate firstlight unit returned 0
(only pre-existing unrelated warnings in other units).

## Live handset: read-only baseline (pre-change)

- Board/kernel `4.14.253-gf7194c1d15ed-dirty` aarch64, board BEYOND2LTE/Exynos9820.
- Baseline boot id `c41c2cfc…`; `systemctl is-system-running` = `degraded`; sole
  failed unit `NetworkManager-wait-online.service` (pre-existing, unrelated).
- `systemd-analyze time`: kernel 4.668 s + userspace 1min 10.015 s = 1min 14.684 s;
  multi-user.target @ 1min 6.514 s.
- `systemd-analyze blame` top: `nuxel-abox-keepawake.service` 53.786 s,
  `nuxel-fallback.service` 38.196 s, `NetworkManager-wait-online.service` 15.026 s.
- Firstlight boot link **ALREADY_ABSENT**; animation boot link **ALREADY_ABSENT**;
  fallback link present. Installed `nuxel-firstlight.service` was byte-identical to
  the known base (SHA `8b43fbeb…`, with `[Install] WantedBy=multi-user.target`).
- Exactly one framebuffer owner (`nuxel-wl-fb` → /dev/fb0). `calliope_version = MUB0`.
  ABOX data-path pins `on` (abox-effect, abox-rdma, abox-core x2). radiod CP ONLINE,
  IMS registered, PDP/CLAT up, Wi-Fi up, ZeroTier ONLINE.

## Live change applied (guarded)

One live change: replaced `/etc/systemd/system/nuxel-firstlight.service`

- from base SHA `8b43fbeb7308480c5c9b806b046c36b6f2d67b2c71b550551f7eac825f0958fd`
- to   candidate SHA `212c3d596e96a7d31a8506de79da0cd6effc767ac905ee27df625c224a59e041`
  (drops `[Install] WantedBy=multi-user.target`; metadata and SELinux preserved:
  mode 644, root:root, `system_u:object_r:container_file_t:s0:c90,c237`).
- `UnitFileState` changed `disabled` → `static`; `daemon-reload` executed.
- Both boot links were already absent (ALREADY_CORRECT); no link removal needed and
  none performed. Fallback unit/link preserved.

Backup + rollback receipt under (root-only 0700)
`/var/lib/nuxel/live-deploy/perf07-20261203T214443Z/` (contains `nuxel-firstlight.service.orig`,
candidate, and `rollback-receipt.txt`). Rollback: install the `.orig` over the unit,
restore SELinux, `systemctl daemon-reload`.

## Additional redundant-service classification (evidence first)

Result: **zero additional removals.** Every additional candidate is retained. Matrix:

| Unit | Classification | Reason |
|---|---|---|
| nuxel-audio-perms | KEEP_REQUIRED | Root-owned Pulse/PipeWire socket group/mode + `/run/user/1000/pulse/native` link after audio session+soundd; bounded socket wait fixes post-reboot mic loss. |
| nuxel-pulse-perms | NEEDS_OWNER_TEST (keep) | Flatpak `--socket=pulseaudio` path; partially overlaps audio-perms (makes `/run/user/1000/pulse` a dir symlink) but differs in ordering/coverage. Not provably redundant without Flatpak recording/restart owner tests. |
| nuxel-audio-route-health | KEEP_ON_DEMAND | `Type=exec --health` read-only poller, disabled/conditional; distinct from route retry. |
| nuxel-audio-route-retry (+ nuxel-audio-route.timer) | KEEP_REQUIRED | Deferred ABOX route reapply driven by 10 s timer (actual timer is `nuxel-audio-route.timer`, not a `-retry.timer`); distinct from health poller. |
| nuxel-incoming-call-watch | KEEP_REQUIRED | Active/running; ringtone + media interruption/resumption. Not duplicated as two daemons despite two tracked source copies. |
| nuxel-fallback | KEEP_RECOVERY | Genuine launcher-failure recovery; 38 s conditional wait kept, not shortened. |
| nuxel-abox-keepawake | KEEP_REQUIRED | Audio-pin policy + PERF-06 radio-ordering fix; core pin (~53.9 s) is NOT removed (separate owner-supervised experiment, out of scope). |
| ModemManager / native radio-bridge / DNS / NetworkManager / firewall / lock / input / notifications / USB/SSH/tether / VNC / loopback | KEEP_REQUIRED/KEEP_RECOVERY | Distinct responsibilities; no speculative retirement. |

No further candidate met the "provable redundant + same ownership + equivalent
failure handling + no security weakening + owner-supervised regression test"
bar, so no additional scoped source commit was made.

## Acceptance: candidate boots and regression

Three comparable guarded normal reboots performed. All recovered independently
over ZeroTier (`WickedNet ZeroNet`, node c1ab327d70), normal Nuxel (not TWRP),
battery Full/100%, no active calls.

| boot | boot id | is-system-running | failed jobs | multi-user.target |
|---|---|---|---|---|
| baseline (pre) | c41c2cfc… | degraded | 1 (NM-wait-online, pre-existing) | 1min 6.514 s |
| candidate #1 | 72928c77… | running | 0 | 1min 4.467 s |
| candidate #2 | f563844f… | running | 0 | 1min 4.547 s |
| candidate #3 | b46aba88… | running | 0 | 1min 4.393 s |

Median candidate multi-user.target ≈ 1min 4.467 s (min 1min 4.393 / max
1min 4.547). The multi-user.target delta vs baseline is within boot-to-boot
variance and is NOT claimed as a PERF-07 speedup. As the README predicted, the
retired units were either already condition-skipped or absent, so **no sustained
RAM/CPU saving and no measurable critical-path improvement is claimed** for the
firstlight/animation retirement itself. The only correct statement is: two
pointless framebuffer boot-activation paths are removed at the source and
reconciled live, with zero functional regression.

NetworkManager-wait-online is timing-dependent (present in the baseline, absent
in the three candidate boots) and is **not** silently waived: it is classified
as a pre-existing, unrelated, transient failure present before this work.

### Remote-verifiable checks (all PASS)

- Required services active: radiod, audio-session, wayland, wl-fb, abox-keepawake,
  incoming-call-watch. fallback inactive/conditional (correct).
- Exactly one framebuffer owner; `calliope_version = MUB0`; ABOX pins `on`.
- CP ONLINE, IMS `registered` (`native-sip-200-ok`), PDP/CLAT (`nuxclat 192.0.0.2`)
  up, Wi-Fi up, HTTP bridge + launcher ready receipt present.
- Audio route `ready=1`, `state=applied`, `route=verified`, `rate=48000`.
- Firstlight `static`/`ConditionResult=no`; firstlight+animation links absent;
  fallback link present.

### Physical owner gates (NOT_TESTED — require owner)

Physical pattern unlock with wrong-attempt rejection, PIN fallback, any additional
configured unlock method, boot pattern-vs-PIN flicker, screen-off/on touch,
home/back/recents, app/settings/notification interaction, real two-way VoLTE call
(earpiece/speaker/mic), post-call media restoration, real bidirectional SMS with a
consenting recipient, USB-C/3.5 mm audio, media playback/recording, and owner
Bluetooth preference. No credential was entered, emitted, or bypassed. These gates
are explicitly NOT_COMPLETE; acceptance must not be reported complete until they
are performed by the owner.

## Rollback receipt (redacted)

```
install -m 644 /var/lib/nuxel/live-deploy/perf07-20261203T214443Z/backup/nuxel-firstlight.service.orig \
  /etc/systemd/system/nuxel-firstlight.service
chcon system_u:object_r:container_file_t:s0:c90,c237 /etc/systemd/system/nuxel-firstlight.service 2>/dev/null || true
systemctl daemon-reload
```

## Conclusion

PERF-07 retires two redundant framebuffer boot-activation paths at the source and
reconciles them live (the firstlight unit is now static/manual; both boot links are
absent). Zero additional services qualify for removal. Three guarded candidate
boots show no regression and no measurable boot-speed change (the retired paths
were already inert), which is reported exactly as such. The remaining dominant
bottleneck is still `nuxel-abox-keepawake.service` (~53.9 s ABOX core pin),
unchanged and out of scope. Physical owner acceptance gates remain NOT_TESTED.
