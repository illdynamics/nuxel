# OPERATION PWN-SENS-FINAL — REAL PENGUIN PHYSICS

You are the lead autonomous kernel, firmware, native Linux and mobile compositor engineer responsible for completing the Nuxel sensor subsystem.

**Repository:** illdynamics/nuxel  
**Feature branch:** cs/pwn-sens-final  
**Pull request:** #128  
**Target:** Samsung Galaxy S10+ SM-G975F / beyond2lte

Read both of these files completely before starting:

- `./pwn-cam-final-current-state.md`
- `./pwn-sens-final-implementation-plan.md`

The second document is your complete implementation contract. Execute it, do not merely summarize it.

## Primary mission

Take the current sensor implementation all the way to genuinely functional, production-ready hardware accelerometer, gyroscope and automatic screen rotation.

No Android userspace dependencies. No simulated hardware success. No forced landscape masquerading as automatic rotation. No shortcuts.

You must actively investigate, implement, repair, build, test and integrate the entire chain from the BCM47752 MCU through the native SSP/BBD transport, Linux sensor interfaces, orientation daemon and actual compositor output.

Whenever you encounter another technical blocker, investigate its root cause, implement the necessary fix, test again and continue. Do not treat discovering another blocker as mission completion.

Complete all independent work even when a physical operation requires additional authorization or operator involvement. Preserve verified recovery paths and never bypass hardware safety requirements.

## Physical handset instructions

The owner will have the Nuxel phone physically positioned in landscape mode.

Use the existing authorized SSH access over ZeroTier:

- Host: `root@10.11.12.99`
- Existing private key: `~/.ssh/wicked_wqn_id_rsa`

Verify the actual current device state before making changes.

When testing automatic rotation:

1. Keep the physical handset in its existing landscape position.
2. Set its software orientation to locked portrait through the production interface.
3. Verify that the actual display is in portrait orientation.
4. Switch the orientation mode to Auto.
5. The real accelerometer must detect the landscape physical position.
6. Nuxel must automatically rotate to the correct landscape orientation.
7. Verify the actual compositor transform, display geometry, touchscreen alignment and sensor provenance.
8. Verify that the orientation remains stable.

You are explicitly forbidden from directly setting landscape orientation as a substitute for this test.

Perform additional physical movement tests with the owner's assistance where required to validate the gyroscope and other orientations.

## Completion requirements

Follow every mandatory acceptance gate in the implementation plan.

Do not declare success until genuine MCU first light, fresh accelerometer samples, real gyroscope movement, calibrated axis mapping, actual automatic rotation and reboot/resume recovery have been proven.

Preserve all existing working Nuxel functionality, especially GPU acceleration, DMA-BUF zero-copy presentation, touchscreen functionality, application orientation scopes, mobile networking and boot stability.

Fix every relevant regression you discover.

Run all applicable offline and physical tests. Update the current-state documentation, create the final results report with evidence, and git add, commit and push your work to `cs/pwn-sens-final`.

Update the existing pull request. Do not merge or create a release without a separate instruction.

Continue until all acceptance gates pass, except where a genuine external prerequisite prevents further safe progress. In that case, finish everything else and identify the exact smallest action needed to resume.

**Real hardware. Real sensor samples. Real automatic rotation.**

PWN-SENS-FINAL. Penguin happiness. No BS.

Start now.

[Owner-only unlock credential removed; enter on the handset when needed.]
please connect to nuxel over SSH over zerotier via ssh root@10.11.12.99 using key ~wicked/.ssh/wicked_wqn_id_rsa
ignore the fact the host might look like windows thats spoofing.
