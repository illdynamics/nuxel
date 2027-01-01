# OPERATION TELEPHONAGEDDON R3 — ONLINE FINAL BOSS

**Branch:** `cs/pwn-tel-in-final`
**PR:** https://github.com/illdynamics/nuxel/pull/133 (draft, not merged)
**Source repair:** `fe23108dc4d5c8062dc8f3ba4a892db0a4a0ecaa`
**EAR deployment base:** `2025f7fb721bed47a637453d568bc8e1fb267e06`
**Status:** live userspace deployed; physical qualification pending owner call

## Root cause and corrective implementation

The earlier R2 diagnostic proved that the inbound KPN/Lucent IMS offer included
AMR-NB/AMR-WB without `octet-align=1` and PCMA/8 first.  The prior answer path
forced octet-aligned AMR and the Lucent MGW did not ACK the 200 OK.

The PCMA/G.711 A-law implementation already existed, but the exact pre-call
SDP path still had defects discovered by source inspection and synthetic tests:

- an offer containing an explicit `a=rtpmap:8 PCMA/8000` alongside the static
  PT 8 was not validated because PT 8 was already marked PCMA;
- fmtp parsing accepted only one literal space after the payload type and
  rejected multiple spaces or a tab;
- the answer emitted `a=rtpmap:8 PCMA/8000/1`, whereas the canonical static
  PCMA spelling is `a=rtpmap:8 PCMA/8000`.

`fe23108d` corrects `sdp.c` and adds regressions in `test_ims_voice.c` and
`test_volte_call.c`.  The answer now selects PCMA alone when offered, emits
`a=rtpmap:8 PCMA/8000` with no AMR fmtp, and accepts explicit PT 8 and flexible
fmtp whitespace.  It never selects a codec absent from the offer and never
emits `octet-align` for PCMA.

## Integration with EAR

The EAR branch had already deployed a matched receiver userspace candidate at
`2025f7fb` (PR #132 draft).  That deployment remains the basis for all shared
call/audio files.  The R3 integration was prepared in a private target-side
tree from `5ef963e3` plus `2025f7fb`'s matched userspace, then overlaid only
the five telephony source/test files needed for the PCMA repair.  No EAR
source or rollback artifact was overwritten.  The integrated binary was built
on the handset with the target compiler and Fedora 43 libraries, then replaced
only `/usr/libexec/nuxel/nuxel-radiod` atomically after idle checks.

EAR-compatible facts preserved:

- `NUXEL_CALL_DEFAULT_ROUTE=earpiece`
- `NUXEL_EAR_TEST=1` and the existing `1200` guard remain active
- no `NUXEL_SIP_TRACE`, `NUXEL_DUMP_SDP`, `NUXEL_VOICE_FIXTURE` or
  `NUXEL_NSRC0_DUPLEX_CANDIDATE`
- GNOME Calls, watcher, radio bridge, oFono bridge, callaudio bridge, soundd,
  audio session and audio route units remain active
- the EAR R6 exclusive window was observed finished before deployment; its
  lock file is stale metadata and no EAR process was running

## Artifact and live deployment

- Source SHA256 (`sdp.c`, integrated candidate):
  `c481025e856718d9e87c05a15e21961369e3aa63e23fcffa01200bdb566ec3f1`
- Installed `nuxel-radiod` SHA256:
  `a89960e505c669de5b366b071ddaa7619926373712778f3093bbfeb0414239d6`
- ELF: ELF64 little-endian AArch64, interpreter
  `/lib/ld-linux-aarch64.so.1`; build ID
  `8f67a05a0155ddd6bafecbcfa5155cecc0004ae7`
- Required symbols present: `pcm_linear_to_alaw_frame`, `sdp_parse`
- The previous installed EAR candidate was backed up at
  `/var/tmp/telin-backup.mAtcIp/ear-radiod.tar` (sha256
  `9bd9de42d143d60c832a4d699bc6b7f02863bf9d0574552b1887bba923bd9065`).
- The candidate source/build directory is private on the handset under
  `/var/tmp/telin-r3final.QgUeI0` and is not part of the repository.

## Verification executed

Target-side isolated tests using the final combined source:

- `test_ims_voice` — **PASS**
- `test_volte_call` scenarios `kpn-pt`, `pcma-only`, `codec-488`,
  `answer-timeout`, `ack-identity`, `duplicate-answered`, `hangup-noack`,
  `answer`, `established` — **all PASS**

Live post-deployment checks (read-only):

- `GetCalls`: `a(ussb) 0` (no active or cached call)
- `GetVoiceStatus`: `registration=registered`, `volte=available`, `calls=idle`,
  `call_list=empty`, `pending=false`, `audio_route=earpiece`
- All eight affected services and `nuxel-wayland` are **active**; no failed
  units
- `nuxel-radiod` restarted cleanly and IMS registered after restart
- no call was placed, answered, rejected, or ended by this run
- no audio route transition or acoustic acceptance was inferred from idle state

## Physical qualification still required

No physical evidence has been collected in this R3 run.  The live handset is
ready for an owner-initiated inbound call, but each of the following remains
**UNVERIFIED**:

- incoming INVITE presentation, ringing and owner-visible Phone UI
- manual Answer and authentic 200 OK → matching ACK → ACTIVE transition
- PCMA negotiation on the live carrier path
- receiver audio, explicit speaker switch and return to receiver
- microphone uplink and remote-caller confirmation
- mute/unmute, volume, local/remote hangup, decline, CANCEL, timeout and stale
  cleanup
- consecutive calls, locked/suspended screen and registration recovery
- native Phone sole-presenter policy, outgoing/SMS/data/SSH regressions and
  reboot persistence

The existing EAR dialer is restricted to `1200` and requires a fresh owner
permit for outgoing attempts.  Do not remove those guards or merge PR #133
until the physical matrix is completed.  Raw SIP traces and subscriber data
remain private and are not included here.

## Rollback

1. Confirm no active call and stop `nuxel-radiod` (and any owner observer).
2. Restore the saved EAR candidate atomically:
   `tar -C / -xpf /var/tmp/telin-backup.mAtcIp/ear-radiod.tar`
3. Restore the previously verified `nuxel-radiod` mode (`0755`) and verify its
   SHA256 is `0650be7bfaf866e0be9886fbac1128825bfbb020498e59c33705d1cafc4d7688`.
4. Restart `nuxel-radiod.service`, verify all eight telephony/audio units and
   `nuxel-wayland` are active, and require `GetCalls` to be empty before
   further work.  The existing EAR rollback bundle and its drop-ins stay in
   place; no kernel, modem, partition, TWRP or boot-image operation is involved.
