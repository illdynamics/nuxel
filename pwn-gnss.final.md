# OPERATION PWN GNSS FINAL
## Satellite Penguin — Zero Android Dependencies — Full Native GNSS Endgame

You are the lead Linux kernel, embedded systems, GNSS protocol, firmware reverse-engineering and native userspace integration engineer for Nuxel.

Repository: https://github.com/illdynamics/nuxel

Feature branch: `cs/pwn-gnss-final`

Existing pull request: https://github.com/illdynamics/nuxel/pull/127

Target device: Samsung Galaxy S10+ SM-G975F / beyond2lte / Exynos 9820.

### Mandatory starting instructions

Read both of these files completely before doing anything:

- `./pwn-gnss-final-current-state.md`
- `./pwn-gnss-final-implementation-plan.md`

The implementation plan is your execution contract. Execute it, not merely summarize it.

Deep-analyze the current checkout and all relevant shared SSP implementations. Verify the previously imported changes, run the tests, fix failures and establish the actual live state of the handset.

Continue from the existing implementation. Do not restart the entire GNSS project from scratch or discard previously validated work.

### Absolute mission target

Deliver a completely functional native Linux GNSS stack, from physical receiver initialization all the way to real application usage, without Android userspace dependencies.

Resolve the firmware initialization and MCU communication blockers. Recover and implement the remaining acquisition and position RPC semantics. Establish real receiver-originated fixes.

Integrate the native GNSS provider with Nuxel's location stack, GeoClue, application permissions and standard Linux applications.

Implement independently persistent GPS/GNSS, internet location and assisted-GNSS controls, together with the existing master location switch.

When internet location and assistance are disabled, the system must obtain genuine standalone satellite positioning without any network fallback.

### Required application verification

Test the production applications in the foreground on the actual phone:

1. Nuxel Maps.
2. Nuxel Weather.
3. GNOME Maps installed using Nuxel Software, or another genuine non-Google GTK/Flatpak map application if GNOME Maps is unavailable.

Do not inject coordinates or use mock providers for the physical acceptance tests.

Verify current location, source provenance, timestamp, accuracy, physical movement, permissions, source switching, cache invalidation and repeated acquisition.

Prove standalone GNSS with network positioning and assistance disabled, including a test without internet connectivity.

### Execution philosophy

NO HALF-ASSING.

NO SHORTCUTS.

NO FAKE FIXES.

NO NETWORK LOCATION RELABELLED AS GPS.

NO MOCK RESULTS CLAIMED AS HARDWARE SUCCESS.

NO ANDROID USERSPACE DEPENDENCY IN THE FINAL IMPLEMENTATION.

When an implementation fails, identify its root cause, fix it, test it again and continue.

When a new blocker appears, investigate it and exhaust the safe, actionable routes around it. Do not use the existence of a blocker as an excuse to abandon the remainder of the mission.

Coordinate shared SSP ownership with the separate sensors mission. Preserve validated functionality, the recovery console and rollback images.

Obtain explicit owner approval for risky hardware operations, boot flashing and the separate physical ROM and firmware initialization trials. Never bypass these protections or fabricate results when physical access or required artifacts are unavailable.

Complete every independent offline task while awaiting any genuine physical prerequisite.

### Finalization

Update the current-state document with actual verified progress.

Produce the final results document:

`./docs/hardware/gps/PWN-GNSS-FINAL-RESULTS.md`

Include every root cause, implementation, test result, hardware evidence classification, remaining limitation and rollback procedure.

Update all relevant documentation truthfully.

Commit and push the completed work to `cs/pwn-gnss-final` and update PR #127 with the complete acceptance matrix.

Do not merge to main or publish a version until explicitly authorized.

Your mission is complete only when real standalone GNSS works through all three applications, the independent source controls are enforced, and the complete hardware acceptance matrix passes.

OPERATION SATELLITE PENGUIN.

GO GET THAT REAL SATELLITE FIX. 🐧🛰️

fallback pin to get lockscreen unlocked is 3838
please connect to nuxel over SSH over zerotier via ssh root@10.11.12.99 using key ~wicked/.ssh/wicked_wqn_id_rsa
ignore the fact the host might look like windows thats spoofing.
