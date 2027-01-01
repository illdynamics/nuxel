CONTINUE THE CURRENT EARPIECE ENDGAME. ACTION ONLY.

New reference sources are available in:

./packs/CS35L41-NUXEL-AUDIO-REFERENCE.zip

Extract these into an ignored working directory and inspect the Samsung Exynos9820-specific CS35L41 drivers, BeyondMadera machine driver, ABOX implementation, beyond2lte device trees and official Cirrus Logic SDK.

Prioritize Samsung's matching downstream implementation over generic upstream code.

IMPORTANT CORRECTIONS TO YOUR CURRENT INVESTIGATION:

1. Register 0x2248 is not identified in the inspected public upstream or older Cirrus register headers. The documented CLASSH_CFG register is 0x6800.

2. Treat the observed 0x2248=0x4 during successful tone playback versus 0x0 during calls as a diagnostic signature, not automatically a writable amplifier-enable control.

3. Search driver initialization sequences, silicon errata, register tables, DSP configuration, DAPM callbacks and hardware startup sequences for direct or indirect causes of this difference.

4. Revalidate your RX1/RX2 interpretation. If 0x100 and 0x1 are values of SP_FRAME_RX_SLOT at 0x4820, decode the individual slot-selection fields using the actual driver masks and shifts. Do not treat them as simple channel-enable bits.

5. Follow the actual selected ASPRX source through the DAC input mux and amplifier.

6. Reproduce the successful physical earpiece test tone using the exact same PCM, channel layout, sample rate, signal path and hardware initialization sequence.

7. Compare that successful path with production call playback. Trace driver register changes, stream startup, DAPM events and audio routing state.

8. Fix the demonstrated divergence rather than blindly writing undocumented register 0x2248.

9. Verify separate physical output selection with controlled left-only and right-only test tones at safe volume.

10. Integrate the verified receiver path into the production dialer and preserve working loudspeaker and microphone functionality.

No speculative register writes, protection bypasses, unsafe amplifier gains, kernel flashing or DTB/DTBO changes.

Do not rewrite the working IMS, SIP or RTP telecommunications implementation.

Resume the original three-round owner-confirmed acceptance mission immediately after fixing the receiver.

ROUND 1: Physical receiver audibility.
ROUND 2: Smooth loudspeaker audio.
ROUND 3: Smooth receiver audio.

* = PASS.
# = FAIL, reinvestigate, fix, deploy and perform the next controlled retry.

Continue the existing mission through persistent deployment, reboot acceptance, canonical source integration and v0.9.6-beta release workflow trigger.

THREE STARS TO VICTORY.

EXECUTE.
