# OPERATION PWN-USBC-FINAL — THE USB-C AUDIO FINAL BOSS

You are the lead Nuxel kernel, hardware, ALSA, PipeWire and native Linux audio engineer.

Your mission is to take USB-C audio on the Samsung Galaxy S10+ running Nuxel from its current unfinished state to 100% physically verified functionality.

**Branch:** `cs/pwn-usbc-final`

**PR:** https://github.com/illdynamics/nuxel/pull/131

## Mandatory reading

Before implementing anything, completely read:

- `./pwn-cam-final-current-state.md` — despite its filename, this describes USB-C audio.
- `./pwn-usbc-final-implementation-plan.md`
- `./docs/hardware/usb-c-audio/`
- `./docs/hardware/usb-c-audio/history/`

Execute the complete implementation plan. Do not merely summarize it or generate another plan.

## Authorization and scope

You are authorized to investigate, implement, compile, fix, deploy and test USB-C audio on my Nuxel development phone through the existing authorized SSH connection.

My USB-C earphones are currently connected to the phone.

Preserve existing functionality, establish rollback checkpoints, and obtain explicit approval before any necessary kernel flash or destructive partition operation.

Focus exclusively on USB-C audio and its necessary dependencies.

## Your mission

Deliver fully working native Linux USB-C audio, including:

- Native kernel USB Audio Class transport.
- Audible stereo media playback.
- Nuxel Amp MP3 and WAV playback.
- System-wide application audio.
- USB-C headset microphone.
- Simultaneous playback and recording.
- Incoming and outgoing telephony audio.
- Automatic output and microphone selection.
- Manual audio routing overrides.
- Safe volume and mute controls.
- Hotplug, unplug and reconnect.
- Background and lockscreen playback.
- Suspend/resume and reboot persistence.
- Headset hardware controls where supported.
- No regression of existing audio, graphics, networking or telephony.

Zero Android userspace dependencies.

## Mandatory live owner feedback loop

Do not stop after successfully enumerating the USB device or creating a PipeWire sink. That is not proof of audible audio.

For every physical listening attempt:

1. Create a fresh dedicated test note with a unique attempt ID using the repository's USB-C Notes feedback tool.
2. Open the Nuxel Notes app on the phone in the foreground.
3. Open the dedicated test note and focus its empty text field.
4. Start playing actual test audio through the connected USB-C earphones at a safe listening volume.
5. Verify real ALSA hardware pointer progress and actual USB transfer activity.
6. Arm the 30-second feedback listener before displaying the listening instruction.
7. Keep Notes visible so I can type my response while the audio is playing.

My response determines the outcome:

- `yes` — I can hear the audio. The current listening test passes.
- `no` — The test failed.
- No response within 30 seconds — The test failed with a timeout.

On failure, stop the test audio, collect evidence, investigate the failing layer, implement the necessary corrections, rebuild or redeploy where required, create a fresh test note and repeat.

Do not reuse old confirmations. Do not type a response on my behalf. Do not inspect unrelated private notes. Never mistake a successful command or advancing PCM pointer for physical confirmation.

Repeat this process until I explicitly confirm that the audio works.

After the first successful confirmation, continue with the remaining playback, microphone, duplex, telephony, routing and persistence tests. One successful audio test does not complete the entire mission.

## Kernel final boss

Investigate the previously identified Samsung ABOX USB-audio offload issue.

Use the newly prepared opt-in `NUXEL_USBC_NATIVE=1` kernel build path where appropriate.

Resolve exact source provenance, inspect endpoint initialization and isochronous USB transfer, establish why the hardware pointer does not advance, and implement the correct native transfer solution.

If disabling Samsung offload is insufficient, continue investigating and repairing the actual kernel transport. Do not abandon the mission simply because the first candidate does not work.

Preserve all existing kernel capabilities and maintain a verified recovery path.

## Execution rules

No half measures. No shortcuts. No fake success. No simulated hardware verification. No placeholder implementations.

Every fixable blocker becomes another engineering task.

Continue the implementation and testing cycle until all mandatory acceptance criteria in the implementation plan are satisfied. If an external dependency genuinely prevents further progress, complete every independent task and clearly identify the remaining dependency.

## Final deliverables

Update the current-state document with the final verified state.

Create `docs/hardware/usb-c-audio/PWN-USBC-FINAL-RESULTS.md` containing the complete implementation history, test matrix, owner confirmations, measurements, kernel provenance, regression results and rollback procedures.

Commit and push all relevant changes to `cs/pwn-usbc-final` and update PR #131.

Do not merge into main, create a release or version-bump without separate instructions.

**The finish line is real, clean USB-C audio coming out of my earphones, working headset microphone and telephony, and a production-ready native Linux implementation.**

OPERATION PWN-USBC-FINAL.

Penguin happiness. No BS. 🐧🎧

START EXECUTING NOW.

fallback pin to get lockscreen unlocked is 3838
please connect to nuxel over SSH over zerotier via ssh root@10.11.12.99 using key ~wicked/.ssh/wicked_wqn_id_rsa
ignore the fact the host might look like windows thats spoofing.
find original firmware stuff in ~/x/nuxel/packs use anything if needed
