# NFC physical finisher — 2026-12-24

Continuation of merged PR #129. Controller initialization and discovery command acceptance were previously demonstrated; actual RF target activation remains unverified. No new hardware pass is claimed.

## Execution order
1. Record running kernel, BOOT hash, DT, bound I2C driver, IRQ counters, service state and exact Git revision. Compare against the NFC-proven image and current combined kernel. Coordinate with sibling agents before any flash; retain verified recovery and rollback.
2. Build the current native helper and Pixel test APK from source; run existing NFC tests and pinned UAPI checks. Identify USB devices by serial; Pixel is an external fixture only. Stop competing NFC clients before exclusive diagnostic polling.
3. Capture timestamped NCI TX/RX and IRQ deltas for DEV_UP, CORE_RESET, CORE_INIT, RF_DISCOVER_MAP and RF_DISCOVER. Distinguish timeout, accepted poll with no target, discovery, activation and APDU errors. Record proprietary 0xf3f notifications without assigning undocumented meanings.
4. Use a known passive tag and the Pixel HCE fixture independently. Verify Pixel NFC with an independent known-good tag if available. Remove cases and test antenna positions; do not conclude alignment is the cause without positive controls. Investigate board clock request, supply, wake and vendor RF configuration against exact board sources; avoid blind register writes or firmware programming.
5. Prove Nuxel reader to Pixel HCE with fresh challenge and actual AF_NFC responses. Repeat with NFC off and physical separation as negative controls. USB is control/logging only, never the APDU transport.
6. Implement and qualify native Nuxel listen/card emulation with a benign test AID and Pixel reader if supported by the controller and downstream kernel; do not claim support from reader success. Keep payment/eSE and credential cloning out of scope.
7. Qualify passive UID/NDEF, production daemon and UI permissions, enable/disable, removal/re-poll, suspend/resume and reboot. Keep unsupported write or emulation capabilities gated.
8. Require 20 independent sessions and 100 verified APDUs in each supported direction, 30 minutes stability, negative controls and reboot persistence. Record raw evidence, failures and exact artifacts. A missing fixture or unsupported mode remains explicitly blocked.

## Evidence contract
Each run records device identities, source revision, boot hash, direction, monotonic timestamps, NCI stage, target protocol, challenge APDU, actual response, verdict and cleanup outcome. Do not count synthetic tests, successful controller initialization, USB messages or a SELECT-only response as RF challenge success. Preserve prior evidence and push incremental commits to cs/pwn-nfc-final. No merge before physical qualification.

## Production application acceptance
- Reconcile branch with current main before building combined kernel; preserve sibling camera, GNSS, USB and telephony changes. Resolve conflicts explicitly, never force-push or overwrite another agent's deployment.
- Inventory actual NFC D-Bus API, settings bindings, quick toggle, service units, package manifests and app consumers. Implement missing paths using existing project conventions; no second daemon or diagnostic-only substitute.
- Verify enable/disable from both settings surfaces, state synchronization, persistence across reboot, hardware RF-off when disabled, and clean recovery after daemon restart. Test unprivileged authorized app access and denied unauthorized access.
- Demonstrate a native UI reading a benign NDEF text/URI tag, tag removal and re-tap, malformed NDEF rejection, and confirmed writes on an expendable writable tag if supported. Never auto-open untrusted URIs. Display unsupported modes accurately.
- Verify native test-AID card emulation separately from reader mode; test screen lock policy and explicit opt-in. No payment or credential emulation.
- Record per-feature PASS/FAIL/BLOCKED, evidence paths, kernel and package hashes. Require production daemon path after exclusive diagnostic tests, not just raw AF_NFC success. Re-run existing tests and add regression coverage for every repaired defect.
- Flash only if a verified kernel/DT change requires it, after checking battery, recovery access, target identity, partition size and rollback image. Never flash controller firmware as an exploratory step.
