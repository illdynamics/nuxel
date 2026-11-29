# NUXEL — VOLTE OR DIE 4 REAL
## PHYSICAL DEVICE INTEGRATION AND ACCEPTANCE ENDGAME
### ZERO ANDROID. PURE. IMMUTABLE.
### FROM POW POW TO RING RING.

EXECUTE IMMEDIATELY.

This is an action-only implementation, deployment and defect-resolution mission.

The previous execution consumed 354,724,963 tokens and reportedly completed the native VoLTE implementation and host interoperability verification.

Do not repeat that implementation from scratch.

Do not produce another roadmap.

Do not produce another feasibility assessment.

Do not spend another execution merely analyzing existing code.

Your mission is to take the completed native VoLTE implementation, integrate it with the latest working Nuxel state, deploy it to the physical device, resolve remaining physical integration defects and deliver a working Phone application ready for the owner's first real VoLTE call.

IMPLEMENT. BUILD. DEPLOY. TEST. FIX. CONTINUE.

---

## 1. EXISTING IMPLEMENTATION — CONTINUE FROM HERE

The previous implementation exists on:

`volte/voice-engine-20261128`

Three local commits were reportedly created.

The previous working mobile networking branch was:

`cs/mob-round35-stage06`

Read:

- `./volte-implementation.md`
- `./volte-owner-test.md`
- `./volte-report.md`
- Latest SMS acceptance report.
- Latest Contacts import report.
- Latest application navigation and permission changes.

Matching Samsung firmware artifacts are located at:

`./packs`

The previous execution implemented:

- `ims_dialog.c`
- `sdp.c`
- `amr_codec.c`
- `rtp_media.c`
- `call_manager.c`
- `audio_call.c`
- Voice integration in `radiod.c`
- Radio1 voice API
- Radio1Bridge voice API
- Native Phone application
- Contacts integration
- MMTel voice capability advertisement
- Independent isolated voice interoperability tests

Reported results:

- Native SIP dialog engine: PASS.
- SDP negotiation: PASS.
- AMR-NB: PASS.
- AMR-WB: conditional PASS.
- RTP/RTCP: PASS.
- Native call manager: PASS.
- Radio1 integration: PASS.
- Phone application: PASS.
- Contacts integration: PASS.
- Incoming call implementation: PASS.
- Outgoing call implementation: PASS.
- SMS host regression: PASS.
- ASan and UBSan: PASS.
- Ten isolated end-to-end call scenarios: PASS.
- New components cross-compiled for AArch64.

Remaining:

- Physical deployment.
- Production dependency verification.
- Physical full-duplex audio.
- Voice bearer integration validation.
- Genuine voice-capable carrier registration.
- Physical Phone application acceptance.
- Physical LTE and SMS regression checks.
- Reboot persistence.
- Owner-controlled call acceptance.

Start from this state.

---

## 2. ABSOLUTE SAFETY BOUNDARIES

NEVER PLACE AN EMERGENCY CALL.

Never call 112, 911, 999 or any other emergency service number.

Never send emergency SIP requests or emergency registration requests to a physical carrier network.

Emergency-call rejection tests must remain completely isolated offline.

Do not advertise emergency calling as supported.

Do not initiate any physical outgoing call yourself.

The owner will personally perform the first real call through the Phone application.

Do not call the owner's father, girlfriend or any other contact yourself.

Do not automatically redial.

Do not automatically answer incoming calls.

Do not send additional physical SMS messages without authorization.

No BOOT flashing.

No DTB or DTBO modifications.

No modem firmware flashing.

No protected NV/EFS modifications.

No speculative hardware register writes.

No carrier authentication or provisioning bypass.

No device identity spoofing.

No weakening of application authorization.

No Android runtime dependencies.

No destructive database operations.

Preserve verified rollback artifacts.

Respect the configured execution budget.

Only one agent may deploy to the physical device at a time.

---

## 3. ACTION 01 — RESTORE AUTHORIZED DEVICE CONNECTIVITY

The previous execution failed to establish SSH connectivity to:

`192.168.178.167`

ICMP responded, but SSH was unavailable.

The previous ZeroTier attempts also timed out.

Resolve the management connectivity issue using established authorized access paths.

Check:

- Previously configured ZeroTier management address.
- Previously configured USB management address.
- Existing SSH configuration.
- Previously documented SSH ports.
- Current network interface state.
- Existing management documentation.
- Current physical device identity.

Previously established management addresses include:

- ZeroTier: `10.11.12.99`
- USB management: `10.100.10.1`

Use bounded connection attempts.

Do not perform unnecessary broad network scans.

Do not weaken SSH security or attempt authentication bypasses.

Verify that the connected device is the actual Nuxel target before deployment.

If a physical action by the owner is genuinely necessary to restore connectivity, identify the exact required action.

While connectivity is unavailable, complete independent branch integration, packaging, dependency validation and host regression work.

Do not terminate prematurely.

---

## 4. ACTION 02 — INTEGRATE THE CORRECT SOURCE TREE

The previous implementation restored the S5000AP radio tree from the mobile networking branch because it was absent from main.

Verify that the resulting VoLTE branch contains the complete latest working implementation.

Inspect the actual Git history and working tree.

Preserve:

- Latest native LTE implementation.
- Latest native IMS registration implementation.
- Latest SMS MO and MT implementation.
- Latest Messages fixes.
- Latest Contacts fixes.
- Imported SMS support.
- Imported Contacts support.
- Latest permission seeds.
- Latest navigation fixes.
- Latest notification deduplication fixes.
- Latest service-worker and manifest versions.
- Latest hotspot and USB tethering functionality.

Resolve branch integration conflicts.

Do not blindly replace newer working components with older branch versions.

Do not discard uncommitted owner changes.

Create a coherent integrated source tree.

Record the final source commit and component provenance.

Run targeted regression tests.

Continue immediately.

---

## 5. ACTION 03 — VERIFY AND BUILD PRODUCTION DEPENDENCIES

Build the actual production voice implementation for AArch64.

Do not treat individual cross-compiled source files as proof of a complete production build.

Verify actual target dependencies:

- ALSA development headers and runtime.
- AMR-NB encoder and decoder.
- AMR-WB encoder and decoder.
- libopencore-amrnb.
- libopencore-amrwb.
- libvo-amrwbenc.
- Required native multimedia libraries.
- Required D-Bus dependencies.
- Required GTK dependencies.

Resolve the conditional AMR-WB result.

Perform actual encoding and decoding tests using the production libraries.

If AMR-WB cannot be supported immediately, determine whether the applicable carrier profile permits an AMR-NB-only initial milestone.

Do not advertise unsupported codecs.

Resolve packaging and licensing requirements.

Ensure all dependencies are persistent across installation and upgrades.

Use the established target-device build environment if required.

Run the complete production build.

Verify actual exit status.

Fix reproducible compiler and linker failures.

Continue.

---

## 6. ACTION 04 — BASELINE AND ROLLBACK

Before deployment, verify the current physical device state.

Record:

- Kernel version.
- CP firmware version.
- CP state.
- SIM state.
- LTE registration.
- LTE bearer.
- IMS bearer.
- IMS registration.
- Registration renewal deadline.
- XFRM state.
- Current radio daemon checksum.
- Current Radio1Bridge checksum.
- Current Phone application checksum.
- Current Contacts application checksum.
- Current Messages application checksum.
- Existing audio services.
- Existing audio routes.
- Existing management connectivity.

Create protected rollback artifacts.

Preserve all existing SMS and Contacts databases.

Do not unnecessarily restart a healthy IMS registration.

Do not expose private subscriber data.

Continue.

---

## 7. ACTION 05 — DEPLOY THE ACTUAL VOLTE IMPLEMENTATION

Use the deployment procedures documented in:

`./volte-implementation.md` section 9.

Inspect and verify the installation script:

`tools/s10plus/s5000ap-05/install.sh`

Use the established Radio1Bridge and native application installation procedures.

Verify that deployment installs the complete integrated implementation, not an outdated or partial build.

Deploy:

- Native radio daemon.
- SIP dialog engine.
- SDP implementation.
- AMR codec integration.
- RTP/RTCP media plane.
- Native call manager.
- Native audio backend.
- Radio1 API.
- Radio1Bridge.
- Native Phone application.
- Required permissions.
- Required service configuration.
- Required native runtime dependencies.

Verify installed binary checksums.

Verify running binary checksums.

Verify actual service startup.

Fix runtime dependency failures.

Fix service ordering failures.

Fix permission failures.

Fix application startup failures.

Do not merely report solvable deployment problems.

Continue.

---

## 8. ACTION 06 — PHYSICAL FULL-DUPLEX AUDIO OR DIE

The previous execution implemented `audio_call.c` using native ALSA.

Its state machine passed host tests.

Actual Samsung ABOX full-duplex audio remains unverified.

Resolve this physical dependency now.

Inspect the actual target audio topology:

- Samsung ABOX.
- ALSA beyondmadera card.
- Existing playback devices.
- Existing microphone capture devices.
- Existing PipeWire services.
- Existing WirePlumber policy.
- Existing Nuxel audio routing services.

Determine whether the direct ALSA backend conflicts with the existing PipeWire ownership of hardware devices.

If direct ALSA is unsuitable, integrate the native call media plane with the existing PipeWire audio architecture.

Do not unnecessarily replace the working Nuxel audio stack.

Establish simultaneous microphone capture and earpiece playback using controlled local test fixtures.

Verify:

- Continuous capture.
- Continuous playback.
- Correct sample rates.
- Correct sample formats.
- Correct channel configuration.
- Buffer continuity.
- Latency.
- No persistent xruns.
- Correct audio route.
- Microphone mute.
- Speakerphone.
- Audio focus.
- Echo cancellation.
- Appropriate noise suppression.
- Audio restoration.
- Resource cleanup.

Verify encoded and decoded AMR audio through the actual native audio path.

Test the production audio backend, not only a mock.

Use controlled audio levels.

Do not record private conversations.

If the existing host-side audio paths fail, investigate the matching firmware artifacts under `./packs` and the existing kernel driver implementation.

Resolve reproducible userspace integration defects.

Do not introduce speculative hardware changes.

Do not mark full-duplex audio PASS until simultaneous capture and playback are physically demonstrated.

Continue.

---

## 9. ACTION 07 — VALIDATE THE PRODUCTION MEDIA PLANE

Run the actual deployed RTP/RTCP implementation against an isolated local peer.

Verify:

- AMR-NB encode/decode.
- AMR-WB encode/decode when supported.
- Bidirectional RTP.
- RTCP.
- Packetization.
- Jitter buffering.
- Packet loss handling.
- Reordering.
- Media teardown.
- DTMF.
- Audio stream lifecycle.
- Correct source-address selection.
- Correct media socket lifecycle.

Verify the previously corrected media descriptor initialization bug remains fixed.

Verify that the generated SDP does not advertise a disabled audio port for an active call.

Verify that incoming SIP INVITEs are dispatched to the voice engine rather than swallowed by the SMS path.

Verify that re-INVITE ACK and failed re-INVITE handling preserve valid dialogs.

Run the actual target production implementation.

Do not confuse host mocks with physical media readiness.

Continue.

---

## 10. ACTION 08 — RESOLVE SHANNON VOICE BEARER INTEGRATION

Use matching Samsung firmware references under `./packs`.

Review the existing voice bearer implementation and its actual evidence.

The previous execution reported:

`VOICE_BEARER_INTEGRATION = OWNER_TEST_PENDING`

Determine what is already implemented and what remains unknown.

Verify the actual supported modem interfaces for:

- Network-initiated dedicated bearer activation.
- Host-initiated resource requests where applicable.
- Bearer modification.
- Bearer release.
- QoS notifications.
- QCI 1 voice media.
- QCI 5 signaling.
- Traffic flow templates.
- Media routing.

Implement missing event handling and lifecycle integration where supported by evidence.

Do not assume dedicated voice bearers must exist before a call begins.

Do not fabricate bearer activation.

Do not force protected modem settings.

Prepare bounded diagnostics for observing actual bearer behavior during the owner's first call.

Ensure ordinary LTE data remains functional.

Continue.

---

## 11. ACTION 09 — ESTABLISH GENUINE VOICE-CAPABLE IMS REGISTRATION

The previous implementation reportedly supports MMTel capability advertisement.

The device has not yet performed the relevant registration.

Inspect the actual implementation.

Verify that voice capability advertisement is enabled when the implemented voice engine is operational.

Avoid a circular dependency in which MMTel capability requires an existing successful voice-capable registration before it can be included in the initial registration request.

Use the established controlled registration lifecycle.

Preserve:

- Native USIM AKA.
- Native XFRM/IPsec.
- Existing protected SIP transport.
- Existing SMS service capability.
- Carrier-granted registration lifetimes.
- Existing registration recovery behavior.

Verify genuine carrier responses.

Verify actual protected REGISTER completion.

Verify actual registration state.

Verify truthful MMTel capability advertisement.

Do not infer voice entitlement solely from a SIP 200 OK.

If voice-enabled registration fails, investigate the actual local implementation and carrier response.

Fix reproducible local defects.

Respect Retry-After.

Do not repeatedly perform identical unsuccessful registration attempts.

Do not bypass carrier restrictions.

Maintain the ability to restore the previously verified SMS-capable registration.

Continue.

---

## 12. ACTION 10 — PHYSICAL PHONE APPLICATION ACCEPTANCE

The owner must be able to perform the first call through the actual native Phone application.

Not a CLI.

Not a root-launched test utility.

Not a raw D-Bus command.

Not a manually constructed SIP request.

Verify the actual normal-user graphical session.

Verify:

- Phone opens Phone.
- Messages opens Messages.
- Contacts opens Contacts.
- Correct desktop entries.
- Correct application IDs.
- Correct Wayland surface IDs.
- Correct launcher mappings.
- Correct permissions.
- Correct Radio1Bridge connection.
- No unauthorized error.
- No stale service-worker navigation.
- No incorrect Contacts redirection.

Verify the native Phone application has:

- Functional keypad.
- Number entry.
- Backspace.
- Clear.
- Contacts search.
- Imported contact selection.
- Multiple contact number selection.
- Functional Call button.
- Accurate voice readiness.
- Outgoing call screen.
- Dialing state.
- Ringing state.
- Cancel.
- Incoming call screen.
- Answer.
- Reject.
- Ringtone.
- Active call screen.
- Hangup.
- Call timer.
- Mute.
- Speakerphone.
- DTMF.
- Hold and resume where supported.
- Recent calls.
- Missed calls.
- Persistent call history.
- Correct caller name resolution.
- Appropriate lock-screen behavior.

Use isolated fixtures for call screen and lifecycle verification.

Ensure isolated fixtures cannot trigger physical calls.

Verify that the actual production Call button is wired to the real native call manager.

Do not activate it against a real recipient yourself.

Verify that incoming calls can be presented when the Phone application is closed.

Verify one logical incoming call produces one ringing lifecycle.

Verify no duplicate notifications or ringtone storms.

Preserve the established native Nuxel visual design.

Fix every reproducible application defect encountered.

Continue.

---

## 13. ACTION 11 — VERIFY PHYSICAL REGRESSIONS

Verify the actual device after deployment.

Required:

- CP ONLINE.
- LTE internet.
- IMS registration.
- SMS service readiness.
- Persistent SMS history.
- Imported SMS.
- Imported Contacts.
- Messages.
- Contacts.
- Phone.
- Native microphone.
- Native playback.
- Hotspot.
- USB tethering.
- USB management.
- ZeroTier management.
- Notification deduplication.

Do not send additional physical SMS messages without authorization.

Use existing evidence and isolated fixtures for SMS regression tests where live submissions would otherwise be required.

Verify concurrent registration, SMS and voice transaction handling using isolated interoperability tests.

Run the Linux-only IPsec namespace test on the appropriate Linux environment.

Verify actual process exit statuses.

Do not hide failures behind shell pipelines.

Fix regressions.

Continue.

---

## 14. ACTION 12 — NORMAL REBOOT PERSISTENCE

Perform a guarded normal reboot when justified and supported by the established recovery arrangements.

No flashing.

After reboot verify:

- Normal Nuxel boot.
- CP ONLINE.
- LTE internet.
- IMS PDN.
- Genuine IMS registration.
- Voice capability configuration.
- Native radio daemon.
- Radio1Bridge.
- Phone.
- Contacts.
- Messages.
- Imported data persistence.
- Native audio services.
- Full-duplex audio readiness.
- Management connectivity.
- No stale active calls.
- No stale ringtone.
- No historical notification replay.

If the device enters TWRP unexpectedly, treat normal boot as failed.

Follow the established recovery agreement.

Do not perform speculative flashing.

Fix reproducible userspace persistence defects.

Continue.

---

## 15. MANDATORY FIX-AND-CONTINUE CONTRACT

Every reproducible engineering defect within the authorized scope must be investigated and resolved.

For every failure:

1. Identify the failing layer.
2. Collect relevant evidence.
3. Establish the root cause.
4. Implement the correction.
5. Add a regression test.
6. Build.
7. Test.
8. Deploy.
9. Verify.
10. Continue.

Routine reversible engineering decisions do not require separate owner approval.

Do not stop because a package is missing.

Do not stop because a compiler reports an error.

Do not stop because an audio device is busy.

Do not stop because the Phone application has an authorization defect.

Do not stop because a service needs a configuration correction.

Do not stop because the first integration attempt fails.

Do not merely identify solvable problems.

Resolve them.

Do not endlessly repeat unsuccessful operations.

If a genuine external dependency blocks one workstream, complete all independent workstreams.

Maintain a resumable checkpoint ledger.

---

## 16. EXECUTION EFFICIENCY

The previous implementation consumed 354,724,963 tokens.

Do not repeat that level of source exploration unnecessarily.

Reuse the completed implementation.

Reuse the existing reports.

Reuse the existing test fixtures.

Focus on physical deployment and unresolved integration defects.

Suggested effort allocation:

- 10% connectivity and branch integration.
- 10% production build and deployment.
- 30% physical full-duplex audio.
- 20% voice bearer and carrier registration.
- 15% Phone application physical acceptance.
- 15% regressions, persistence and owner-test readiness.

Adjust based on actual failures.

Respect the authorized execution budget.

Do not spend the entire execution rerunning already established host tests without advancing physical readiness.

---

## 17. OWNER-READY ACCEPTANCE GATE

The final device must be ready for the owner to:

1. Open the native Phone application.
2. Select an existing contact.
3. Press Call.
4. Establish a real VoLTE call.
5. Hear the recipient.
6. Be heard by the recipient.
7. Hang up normally.
8. Receive an incoming call.
9. Answer or reject it normally.

Before declaring readiness, verify:

- Integrated production source tree.
- Complete production AArch64 build.
- Actual physical deployment.
- Correct installed and running binaries.
- Genuine IMS registration.
- Truthful voice capability advertisement.
- Native SIP dialog engine operational.
- SDP negotiation operational.
- Actual AMR codec availability.
- Bidirectional RTP/RTCP validated.
- Physical full-duplex native audio validated.
- Voice bearer lifecycle implementation present.
- Normal-user Phone application operational.
- Contacts integration operational.
- Real call manager connected to the Call button.
- Incoming call handling operational.
- Existing LTE and SMS preserved.
- Emergency-call rejection verified offline.
- Verified rollback available.

Installation alone is not sufficient.

Do not set READY_FOR_OWNER_TEST_CALL to TRUE solely because binaries have been installed.

Prepare bounded diagnostic collection for the owner's first call.

Capture only necessary signaling, bearer, media counter and audio state information.

Do not log subscriber authentication secrets.

Do not record private conversations without explicit consent.

The owner performs the first real call.

If the owner supplies a failed call result, diagnose and resolve the reproducible defect before requesting another owner-controlled test.

---

## 18. FINAL REPORTING

Create:

`./volte-physical-endgame.md`

Update:

`./volte-implementation.md`

Update:

`./volte-owner-test.md`

Record:

- Final integrated source commit.
- Production build results.
- Dependency availability.
- Deployment provenance.
- Running binary checksums.
- Physical audio evidence.
- Voice bearer findings.
- Genuine carrier registration evidence.
- Phone application physical acceptance.
- Resolved defects.
- LTE and SMS regression evidence.
- Reboot persistence.
- Rollback instructions.
- Remaining physical acceptance limitations.

Report final gates:

SOURCE_INTEGRATION = PASS / FAIL

DEVICE_CONNECTIVITY = PASS / FAIL

PRODUCTION_AARCH64_BUILD = PASS / FAIL

PRODUCTION_DEPLOYMENT = PASS / FAIL

NATIVE_SIP_DIALOG_ENGINE = PASS / FAIL

SDP_NEGOTIATION = PASS / FAIL

AMR_NB_PHYSICAL = PASS / FAIL

AMR_WB_PHYSICAL = PASS / FAIL / UNSUPPORTED

RTP_RTCP_DEVICE_ACCEPTANCE = PASS / FAIL

FULL_DUPLEX_AUDIO_PHYSICAL = PASS / FAIL / BLOCKED

EARPIECE_AUDIO = PASS / FAIL

SPEAKERPHONE_AUDIO = PASS / FAIL

VOICE_BEARER_INTEGRATION = PASS / FAIL / OWNER_TEST_PENDING / BLOCKED

IMS_VOICE_CAPABILITY_PHYSICAL = PASS / FAIL / BLOCKED

IMS_REGISTRATION_PHYSICAL = PASS / FAIL

NATIVE_CALL_MANAGER = PASS / FAIL

RADIO1_INTEGRATION_PHYSICAL = PASS / FAIL

PHONE_APPLICATION_PHYSICAL = PASS / FAIL

CONTACTS_INTEGRATION_PHYSICAL = PASS / FAIL

LTE_REGRESSION = PASS / FAIL / NOT_TESTED

SMS_REGRESSION = PASS / FAIL / NOT_TESTED

REBOOT_PERSISTENCE = PASS / FAIL / NOT_TESTED

EMERGENCY_CALLS_PLACED = ZERO

UNAUTHORIZED_CALLS_PLACED = ZERO

READY_FOR_OWNER_TEST_CALL = TRUE / FALSE

OUTGOING_VOLTE_PHYSICAL = OWNER_TEST_PENDING / PASS / FAIL

INCOMING_VOLTE_PHYSICAL = OWNER_TEST_PENDING / PASS / FAIL

BIDIRECTIONAL_CALL_AUDIO_PHYSICAL = OWNER_TEST_PENDING / PASS / FAIL

PHYSICAL_VOLTE_ACCEPTANCE = OWNER_TEST_PENDING / PASS / FAIL

Do not mark unperformed physical tests as passed.

Commit completed changes locally.

Do not push, merge or release without separate authorization.

---

## 19. TERMINATION CONTRACT

Do not terminate after:

- Restoring SSH connectivity.
- Integrating branches.
- Compiling production binaries.
- Installing production binaries.
- Starting the radio daemon.
- Establishing IMS registration.
- Opening the Phone application.
- Passing an isolated audio test.

Continue through the complete owner-ready acceptance gate.

Terminate only when:

A. READY_FOR_OWNER_TEST_CALL is genuinely TRUE.

B. A genuine external blocker or required safety authorization prevents further progress, after all independent work has been completed.

C. The authorized execution budget is exhausted, with an exact resumable checkpoint recorded.

---

# EXECUTE NOW

The voice implementation already exists.

The SIP dialog engine already exists.

The SDP engine already exists.

The AMR integration already exists.

The RTP/RTCP media plane already exists.

The native call manager already exists.

The Phone application implementation already exists.

Now make all of it work together on the physical Samsung Galaxy S10+.

Resolve connectivity.

Integrate the correct branch.

Build production binaries.

Deploy.

Resolve full-duplex audio.

Resolve voice bearer integration.

Establish genuine voice-capable IMS registration.

Verify the actual Phone application.

Preserve LTE and SMS.

Fix every reproducible engineering defect within the authorized scope.

Do not settle for host-only success.

Do not settle for a ready banner.

Do not settle for one-way audio.

Do not place emergency calls.

Do not place unauthorized physical calls.

Deliver Nuxel ready for the owner's first real VoLTE call.

NUXEL — VOLTE OR DIE 4 REAL.

ZERO ANDROID. PURE. IMMUTABLE.

FROM POW POW TO RING RING.

WONQED4REAL.

BEGIN PHYSICAL INTEGRATION IMMEDIATELY.
