# NUXEL — OPERATION ROCK-SOLID CONNECTIVITY
## Persistent Wi-Fi, Hotspot & Mobile Networking Finalization Mission

**Repository:** https://github.com/illdynamics/nuxel

**Feature branch:** `cs/hotspot-connectivity-stability`

**Existing PR:** https://github.com/illdynamics/nuxel/pull/105

**Target:** Live Samsung Galaxy S10+ running native Nuxel Linux.

## PRIMARY OBJECTIVE

Completely resolve the intermittent Wi-Fi hotspot and connectivity instability whereby connected mobile devices randomly disconnect, lose Internet connectivity or reconnect repeatedly.

The final result must be a production-grade, persistent, reliable networking implementation.

This is an ACTION AND IMPLEMENTATION mission. Do not finish with just an audit, theoretical recommendations, diagnostic scripts or a list of outstanding problems. Investigate, implement, build, deploy, reproduce, test, correct and repeat until the networking stack is demonstrably stable.

Use the available on-device build chain, existing deployment infrastructure and scripts in `./scripts`.

All necessary repository modifications, builds, deployments, controlled service restarts, normal reboots and Git operations required for this mission are authorized. Preserve a verified rollback and independent USB/local recovery connection before performing networking changes.

## 1. NON-NEGOTIABLE GUARDRAILS

Preserve all existing working functionality:

- Native S5000AP mobile networking.
- LTE, APN, IPv4, IPv6 and CLAT.
- IMS, VoLTE, SMS and telephony audio.
- Normal Wi-Fi connectivity.
- Wi-Fi hotspot.
- USB tethering and USB SSH.
- Bluetooth tethering.
- ZeroTier, VPN functionality and firewall security.
- Existing graphics acceleration and DMA-BUF zero-copy implementations.
- ButterSmooth performance improvements.
- Lockscreen, pattern unlock, PIN fallback and suspend/resume behavior.
- All existing applications and systemd services.

Do not introduce Android userspace dependencies.

Do not globally flush firewall rules, reset the modem unnecessarily, replace working networking components wholesale or disable security mechanisms to make a test pass.

Do not flash the kernel or modem firmware unless a proven hardware-level root cause requires it and a verified recovery path exists.

## 2. REVIEW AND COMPLETE THE OFFLINE FIXES

The feature branch already contains offline fixes addressing:

- Failed NAT reconciliation on unchanged uplinks.
- Stale upstream state after route loss.
- Incorrect uplink detection based on arbitrary IPv4 addresses.
- Unnecessary dependence of hotspot startup on upstream connectivity.
- Concurrent start/stop/watchdog operations.
- Potential NetworkManager and hostapd ownership conflicts on wlan1.
- Persisted hotspot SSID recovery.
- Missing NetworkManager configuration in the canonical live deployment payload.
- Additional regression tests.

Review these changes for correctness and complete anything necessary.

Ensure the patched configuration actually gets installed to:

`/etc/NetworkManager/conf.d/10-nuxel-s10plus-wifi.conf`

And the patched helper to:

`/usr/libexec/nuxel/nuxel-hotspot`

Verify the effective NetworkManager configuration rather than merely checking that the file exists.

## 3. CAPTURE THE REAL DISCONNECTION ROOT CAUSE

Before restarting existing networking services, capture the current and previous boot journals.

Inspect all available evidence from:

- NetworkManager.
- wpa_supplicant.
- hostapd.
- dnsmasq.
- nuxel-hotspot.
- nuxel-hotspot-watchdog.
- nuxel-radiod.
- nuxel-cellular-compat.
- nuxel-cellular-clat.
- nuxel-cellular-lock.
- Kernel Broadcom Wi-Fi driver.
- cfg80211 and nl80211.
- RFKill.
- Power management.
- System suspend/resume.
- Firewall and routing services.

Use journalctl with monotonic timestamps, kernel logs, `iw event -t`, `ip monitor`, hostapd station events, NetworkManager state transitions and appropriately scoped connectivity probes.

Correlate every observed disconnection against these events.

Determine whether the actual failure is:

1. Client disassociation or deauthentication.
2. Hotspot beacon transmission stopping.
3. AP interface disappearing.
4. Shared Wi-Fi PHY reset.
5. NetworkManager competing for the AP interface.
6. RFKill state changes.
7. Wi-Fi firmware power-saving behavior.
8. Device suspend.
9. DHCP lease loss or renewal failure.
10. DNS failure.
11. NAT or firewall rule disappearance.
12. LTE bearer loss.
13. CLAT process or interface loss.
14. Default-route changes.
15. Watchdog-induced AP restart.
16. Hostapd or dnsmasq crash.
17. Shared PHY channel conflicts.
18. Kernel or firmware resource exhaustion.

Distinguish genuine Wi-Fi disconnections from Internet outages while Wi-Fi remains associated.

Do not assume the offline findings explain every live failure.

## 4. IMPLEMENT PERMANENT FIXES

### A. Single ownership of networking interfaces

Ensure:

- NetworkManager owns wlan0.
- Hostapd exclusively owns the dedicated hotspot interface wlan1.
- NetworkManager does not attach wpa_supplicant to wlan1.
- Neither interface unnecessarily resets the shared physical radio.
- Starting the hotspot never takes ownership of an active station interface.
- Concurrent AP and station operation respects the actual firmware interface/channel capabilities.

Inspect the vendor Broadcom driver and its supported interface combinations.

If station scans, roaming or channel changes disrupt the hotspot, implement the correct supported coexistence policy.

### B. Persistent hotspot lifecycle

Separate these states:

- Owner requested hotspot ON.
- AP operational.
- DHCP operational.
- Clients associated.
- Upstream available.
- NAT operational.
- Internet reachable.

Loss of an upstream connection must NOT automatically tear down the local hotspot.

Connected devices must retain their local association, IP address and access to Nuxel's local network during temporary cellular outages wherever technically possible.

Restore Internet connectivity automatically when the uplink returns.

### C. NAT, firewall and route reliability

Ensure NAT reconciliation handles:

- Same-interface route loss and return.
- Interface recreation with the same name.
- Changed interface index.
- Wi-Fi-to-cellular transitions.
- Cellular-to-Wi-Fi transitions.
- CLAT restarts.
- Temporary route disappearance.
- NAT installation failure.
- Firewall service reloads.
- Missing or stale dedicated NAT rules.

Validate actual kernel rules rather than trusting cached JSON state.

Use atomic or non-disruptive scoped rule updates wherever supported.

Preserve unrelated firewall rules, application isolation and VPN kill-switch policies.

Do not restart hostapd or dnsmasq merely because NAT needs reconciliation.

### D. Watchdog reliability

Make the watchdog genuinely idempotent and non-disruptive.

A healthy hotspot must not be restarted periodically.

Ensure:

- Serialized lifecycle mutations.
- No overlapping recoveries.
- No stale locks.
- No restart storms.
- No watchdog resurrection after explicit owner OFF.
- No destructive intervention based on a single ambiguous observation.
- Appropriate bounded retry/backoff behavior.
- Accurate health checks using actual daemon and interface state.
- Correct systemd timeout budgets.
- Recovery after daemon failure or a proven PHY reset.

Inspect the existing 30-second watchdog interval and determine whether event-driven route reconciliation can provide faster recovery without introducing redundant polling.

### E. Power management and screen-lock stability

Investigate:

- Wi-Fi firmware power saving.
- AP runtime power management.
- WoWLAN.
- Runtime PM of the underlying physical device.
- PCIe/SDIO power state as applicable.
- Screen-off policy.
- Suspend inhibitors.
- Lock/unlock transitions.

If the hotspot cannot operate during full system suspend, use an appropriately scoped inhibitor while hotspot functionality is requested and requires it.

Release the inhibitor when the hotspot is disabled.

Do not globally disable power management or suspend without evidence.

### F. Mobile networking continuity

Investigate LTE bearer and CLAT continuity.

Ensure that temporary mobile network loss is recovered correctly without:

- Unnecessary modem resets.
- Continuous service restarts.
- Loss of IMS registration.
- Destruction of valid routing state.
- Breaking telephony or SMS.

If the current cellular implementation contains a reproducible recovery defect, fix it at the actual source.

### G. DHCP, DNS and credentials

Verify DHCP discovery, offers, acknowledgments, renewal and reassociation.

Preserve valid leases during upstream changes.

Confirm upstream DNS recovers automatically.

Ensure persisted hotspot credentials and SSID are handled correctly during every recovery and reboot.

Never expose actual credentials, IMSI, IMEI, private IP information or client MAC addresses in committed evidence. Inspect any existing plaintext hotspot credentials in the repository and address their exposure without unexpectedly invalidating the owner's active configuration.

## 5. BUILD AND DEPLOY EVERYTHING TO THE LIVE DEVICE

Do not leave changes merely committed in the repository.

Execute the complete appropriate build and deployment procedure.

- Back up currently deployed networking components.
- Establish and verify the independent recovery connection.
- Build all affected native components on the device.
- Run Python compilation and regression tests.
- Validate systemd unit syntax.
- Generate canonical deployment payloads.
- Verify payload manifests and SHA-256 hashes.
- Deploy all modified components using the established Nuxel deployment infrastructure.
- Reload systemd and NetworkManager configuration where required.
- Restart only the affected services in the correct dependency order.
- Verify the live files match the newly built and committed source.
- Confirm the phone is actually executing the new implementation.

Do not accidentally deploy stale binaries or configurations from an earlier branch.

## 6. EXECUTE THE FULL CONNECTIVITY STRESS TEST

Run the following minimum acceptance matrix:

| Test | Required result |
|---|---|
| Hotspot continuously enabled for 60 minutes | PASS |
| Extended hotspot idle test, minimum 120 minutes | PASS |
| Connected mobile client continuously transferring data | PASS |
| Screen off with clients connected | PASS |
| Repeated screen on/off, minimum 20 cycles | PASS |
| Repeated lock/unlock, minimum 20 cycles | PASS |
| Hotspot toggle, minimum 20 cycles | PASS |
| Multiple simultaneously connected clients | PASS |
| DHCP renewals | PASS |
| DNS resolution | PASS |
| Sustained HTTPS traffic | PASS |
| Sustained video streaming | PASS |
| Wi-Fi station scanning while AP is active | PASS where supported |
| Wi-Fi station disconnect/reconnect | PASS |
| LTE uplink interruption and recovery | PASS |
| CLAT recovery | PASS |
| Same-name uplink recreation | PASS |
| NAT failure and reconciliation | PASS |
| Firewall reload | PASS |
| USB tethering alongside hotspot | PASS |
| ZeroTier connectivity | PASS |
| Owner OFF persists | PASS |
| Normal reboot persistence | PASS |
| Three reboot cycles | PASS |
| Telephony and IMS regression checks | PASS |
| Lockscreen and GUI regression checks | PASS |

Where an external mobile client is available, use it for the actual association, DHCP, gateway, DNS and Internet probes.

If a physical client or owner interaction is required but unavailable, explicitly mark that gate pending and keep the PR unmerged.

Never substitute internal connectivity tests for real external hotspot client tests.

## 7. MEASURABLE SUCCESS CRITERIA

Record:

- Total test duration.
- Unexpected client disconnection count.
- Unnecessary AP restart count.
- DHCP failures.
- DNS failures.
- NAT failures.
- Packet-loss percentage.
- Gateway latency.
- Internet latency.
- Uplink recovery time.
- CPU and RAM overhead.
- Battery and power-management impact.
- Hostapd and dnsmasq process continuity.
- Systemd failure count.
- Wi-Fi firmware errors.
- Cellular bearer and CLAT recovery events.

Targets under stable radio and upstream conditions:

- Zero unexplained client disconnections.
- Zero unnecessary hotspot restarts.
- Zero DHCP failures.
- Zero unexpected service failures.
- Zero persistent DNS or NAT failures.
- Less than 0.1% local gateway packet loss during sustained testing.
- Automatic Internet recovery within five seconds of a usable upstream route returning, where supported.
- No regression in mobile networking, telephony, USB connectivity or GUI performance.

Controlled upstream interruptions must not be counted as unexplained Internet failures, but they must demonstrate correct automatic recovery.

If any target fails, investigate and fix the cause, then repeat the relevant tests.

## 8. AUTOMATED REGRESSION TESTS

Run:

`python3 -m pytest -q tests/pwnage110002/test_hotspot_dhcp_and_boot.py`

Run all relevant existing Wi-Fi, network manager, mobile networking, USB tethering, firewall, power-management and Quick Settings regression suites.

Add behavioral tests for every additional root cause discovered.

Include a regression reproducing the exact failure sequence whenever possible.

Tests must validate behavior, not merely search source files for strings.

## 9. DOCUMENTATION AND EVIDENCE

Create:

`docs/connectivity-stability/FINAL_REPORT.md`

Include:

- Confirmed root causes.
- Before/after behavior.
- Changed files.
- Architectural changes.
- Build and deployment results.
- Redacted live evidence.
- Stress-test results.
- Recovery-time measurements.
- Regression-test results.
- Known hardware limitations, if any.
- Rollback instructions.
- Final acceptance verdict.

Update relevant existing documentation and changelog entries.

Do not publish a success verdict based solely on static analysis.

## 10. GIT, PR AND FINALIZATION

Remain on:

`cs/hotspot-connectivity-stability`

After implementation and successful validation:

1. Review the complete Git diff.
2. Ensure no credentials, secrets, temporary files or unrelated changes are staged.
3. Git add all relevant mission changes.
4. Git commit with descriptive messages.
5. Git push to the existing feature branch.
6. Update PR #105 with the actual root causes, implementation details and test evidence.
7. Verify CI and all required checks.
8. Mark the draft PR ready for review.
9. Merge PR #105 into main ONLY when the live stability gates are satisfied.
10. Fetch main and verify the final merge contains all intended changes.

Do not bypass failing required checks or force a merge.

Do not merge if external client testing or another mandatory stability gate remains outstanding.

## FINAL MISSION VERDICT

The desired final result is:

`ROCK_SOLID_CONNECTIVITY — LIVE_VERIFIED — PR_MERGED`

Nuxel must maintain a reliable hotspot connection through screen locking, normal use, extended idle time, upstream transitions and temporary cellular connectivity interruptions.

No cosmetic fixes. No watchdog restart loops disguised as stability. No false success claims. No unnecessary regressions.

Fix the underlying causes, build everything, deploy everything, demonstrate the results on the actual device and finalize the PR.

Execute the mission now.
