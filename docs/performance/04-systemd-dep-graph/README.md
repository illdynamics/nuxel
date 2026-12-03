# PERF-04 — systemd dependency graph

Base: b337154d92844e7090a8514440cf8d7f8bf359fb (main after PERF-03).

## Verified defect and change

The repository declares portal -> bridge -> permd -> portal (arrows are ordering prerequisites to consumers). The unprivileged bridge consumes the portal; permd's Python serve path initializes its local store/listener independently, with no startup call to the bridge. Remove only permd's reverse After=nuxel-bridge.service edge. Retain After=dbus, Before=portal, Wants=bridge, ExecStart, account, sandbox, grant policy and installation directives. Ordering is not a readiness guarantee for Type=simple; permission checks remain fail-closed. Confirm all three services, grant enforcement and consent on the device.

## Candidate rejected after testing

The initial source scan suspected that the ABOX timer's display ordering might conflict with basic.target. The native systemd 257 transaction test disproved that assumption for its standard boot targets: basic.target pulls timers.target in with Wants but does not order after it, and timers.target has DefaultDependencies=no. Upstream basic.target corroborates this (https://github.com/systemd/systemd/blob/main/units/basic.target). The original timer transaction verifies successfully. Both ABOX unit files were restored byte-for-byte in the follow-up commit. This is intentionally NOT an audio timing change. The installed Fedora target/drop-ins still must be checked on the actual device.

## Evidence

- 13 relevant base unit blobs and all initial candidate unit blobs reproduced from a previous archive and checked against exact GitHub blob SHA-1s.
- Directly fetched branch/base unit declarations: corrected 13-unit source-ordering model detects one cycle witness in base (permd/portal/bridge), none in final candidate. 17 assertions pass, including old-edge injection, retained touch/seatd/GUI/notification ordering, timer schedule/order preservation and explicit hypothetical timer-barrier mutation. All non-After directives in the only changed unit match base.
- Native systemd-analyze verify 257.9-1~deb13u1: projected dependency fixtures with harmless /bin/true ExecStart and required co-start target. Original permission transaction rc=1, unfixable ordering cycle; patched rc=0. Original and final timer transactions rc=0. These are native transaction simulations, not a real handset boot.
- Run node tests/perf04/test_dependency_graph.js plus the existing python3 tools/s10plus/a33/verify-service-graph.py and mutation suite. Native projection test is documented below / in the deployment handoff.
- Existing a33 validator has a selected 17-unit source list excluding permd; its existing builder/ownership/user-manager checks are unchanged.

## Guardrails and remaining work

Only one runtime unit changes in final diff. No service activation policy, timer schedule, dependencies for Wi-Fi/LTE/ModemManager/radiod, display/input, boot fallback, security settings, authentication, audio commands, kernel or firmware changed. Do not mask units or use a drop-in attempting to reset ordering lists. App prewarm, wait-online, fallback timeout and other slow-looking units require installed-graph/timing evidence before editing; the modem and parallel-boot changes belong to later stages.

Source discovery found 139 unit/drop-in-like paths, including historical/VM units. The new test is a scoped model, not an exhaustive audit of the effective installed graph; it does not resolve all package dependencies, mount/device jobs, generator outputs, aliases, conditional units, or live drop-ins. The actual device systemd version and graph must be checked. Capture systemctl cat/show, list-unit-files, systemd-analyze verify and critical-chain on the handset. Compare three comparable baseline/candidate boots, service health, functional regression and rollback. No measured boot acceleration or physical verification claimed; leave PR draft until owner acceptance. If permd is absent or not boot-enabled, do not introduce new enablement; report that the fix has no demonstrated boot impact on that image.
