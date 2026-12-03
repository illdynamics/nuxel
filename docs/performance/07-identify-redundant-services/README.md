# PERF-07 — Redundant service audit and source retirement

Base: `ecb0ee611ccde092bf46b142a09553cfadc1f088` (main includes PERF-06 #74 and icon PR #75).
No runtime executable is changed. No physical phone access from this review.

## Evidence and decisions

The recursive repository tree has 24,187 entries; this is a targeted audit of
tracked service definitions, relevant activation paths, selected scripts and
previous live reports, not a line-by-line audit of every entry or an inventory
of the installed system.

| Candidate | Evidence | Decision |
|---|---|---|
| nuxel-firstlight.service | The builder creates its boot want; boot/initramfs/init.sh nuxel_install_ui already removes the exact link with FIRSTLIGHT_PAINTER_RETIRED. The service runs /usr/bin/nuxel-fb-phone, whose tracked source maps and paints fb0, including an 11 x 250 ms fallback animation if the first-light asset is absent. This is not a read-only probe. | Remove fresh-image link and [Install] autoenable metadata. Retain the unit and binary for exclusive manual maintenance. Keep existing initramfs retirement for old images. |
| nuxel-animation.service | Unit has negative ConditionPathExists for the installed launcher bridge, ExecCondition ownership check, Conflicts with nuxel-wl-fb. Builder previously added its want on all images even though it cannot run on the shipping launcher. | Add want only in the existing legacy non-launcher mode, leaving unit, conditions, executable and legacy path intact. No removal of real fallback. |
| nuxel-preload-cinema.service | PERF-06 already removed duplicate activation; handset link absent. | Keep session ownership, do not repeat. |
| nuxel-fallback.service | PERF-06 observed 38.108 s, but it is genuine recovery if launcher fails. | Keep; inspect readiness timing separately, never remove. |
| nuxel-audio-perms / installed nuxel-pulse-perms | Audio session script also maintains Pulse socket permissions and user link, but the live unit/script and ordering are not reconciled; there may be an early readiness contract. | Audit on handset, no removal. |
| nuxel-audio-route-health / route-retry.timer | Both can reapply audio route; timer has 45/90/150 s startup attempts and 600 s interval; health service has its own recovery policy. | Keep until proven equivalent across boot, call and DSP reset. |
| nuxel-incoming-call-watch.service (two sources) | Both have same installed name/ExecStart but different ordering, restart and hardening; builder chooses services/nuxel-incoming-call/ variant. Not proof of two active daemons. | Preserve and reconcile live provenance; no deletion. |
| nuxel-usb-net-up / restore / monitor / mode-monitor / USB tether | Different USB configuration ownership, transitions and independent recovery obligations. | Keep; no changes to USB/SSH/recovery. |
| nuxel-remote-vnc / loopback | Different external and XRDP-local endpoints/security contracts. | Keep. |
| nuxel-wl-fb-ext / displayd | External display on-demand bridge versus display manager. | Keep. |
| nuxel-bootmode-guard / bootmode-oneshot | Charger/LPM classifier versus one-shot boot flag consumer. | Keep. |
| nuxel-metrics.service / socket | Socket activation is intentional; service is not autoenabled. | Keep. |
| nuxel-abox-keepawake | PERF-06 retained audio barrier and pin policy; report identifies ~53.9 s core pin write. | Not a redundant service; no policy edits. Owner-supervised audio experiment belongs in separate scoped work, not this retirement. |
| ModemManager, CP, radiod, radio-bridge, IMS, DNS, NetworkManager, firewall, permissions, lock, input, notifications | Native and fallback interfaces and security/boot contracts. | Protected; no speculative retirement. |

## Source implementation

The fresh staging tree no longer creates the firstlight boot link. Existing
initramfs migration remains. The legacy animation link is created only for
NUXEL_ENABLE_LAUNCHER != 1 (same existing mode selection as the launcher
branch); the existing negative bridge condition still applies, and no new
claim is made that the legacy image can run animation with the bridge present.
No mask, new timer, extra process, dependency override, or firmware change.
The firstlight unit is static, still manually startable with exclusive panel
ownership. The actual launcher fallback remains untouched.

The source graph validator now rejects firstlight autoenablement in the
builder. A separate regression asserts legacy-only animation activation,
original display ownership guards, initramfs first light, and real fallback.
Updated service-graph documentation. Existing validator's pre-existing console
findings are not fixed or hidden.

## Validation

11 source assertions and seven negative mutation checks passed in-memory
against retrieved base and candidate source. Run the committed
node tests/perf07/test_redundant_services.js on the actual checkout;
run bash -n on the builder, native systemd verification and the prior
PERF-02 through PERF-06 tests. Full release/image build and live tests pending.
No actual current handset inventory is available here.

## Expected outcome

On the latest handset firstlight is likely already unlinked, and animation
likely skips; direct savings may be zero. If stale animation link remains,
removing it eliminates a pointless job/conflict, not a 53.9 s audio wait.
If a legacy painter actually runs, avoiding its diagnostic painting can
save some boot work (the source includes 2.75 s of animation sleeps on
fallback), but not necessarily critical-path time. No persistent RAM or
CPU savings claimed for these oneshot/condition-skipped units. Measure
before/after, only attribute a speedup to a changed active path.

## Handset migration

Verify actual boot graph and file provenance first. Record independent
recovery, baseline hashes, symlink destinations/metadata, unit state, real
framebuffer owners and first-light/launcher receipts. Only remove exact
stale firstlight and (on verified launcher image) animation boot symlinks.
If absent, do nothing. Install the revised firstlight unit only if the
existing file matches the known base or is semantically reconciled with
no unknown local changes; preserve metadata. Do not stop or start a painter,
restart the compositor, disable a broad target, or rebuild/flash BOOT.
Run daemon-reload only if changed; normal reboot and verify real screen,
touch, pattern/PIN fallback, all supported unlock methods, real LTE and Wi-Fi,
IMS, owner-confirmed SMS and full-duplex audio, and independent recovery.
Keep exact protected backups and rollback if any regression. Additional
retirements require independent evidence and separate commits. Main stays
unchanged; no merge or release until owner accepts.
