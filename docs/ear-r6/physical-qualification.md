# S10+ receiver qualification, 2026-12-31

**Deployed userspace, no calls placed.** PR #132 stays draft. The production
radio source unit defaults to `earpiece`; the qualification drop-in temporarily
overrides the older saved speaker-default drop-in while the scoped test window
is active.

## Provenance

The existing cs/pwn-ear-final checkout contained c7306024 and 3fcca810.
811a18ed integrated a1d343b6 from main. The native candidate is
`1272ae1567fb8f1d84184ecb620a302ca96efcd3`. All 192 entries in the build
input manifest matched that Git tree. Its SHA-256 was
`07e7a6fd4a1f6ca5c3c5e93ed99f4fbd9ed08a30e654f5a1e7c143d5cd44117f`.

The existing radiod exports A-law frame symbols. Handset build sources for
call_manager.c, sdp.c/h and rtp_media.c/h matched 17a77f26 byte for byte.
The candidate retains that SDP and RTP implementation, so pcm_codec.c is now
a required link input. The manager preserves the receiver branch's deferred
incoming audio open, waiting-leg cleanup and no-speaker-fallback behavior.
No incoming branch merge or SIP transport replacement was performed. The
available device source directory alone cannot prove the provenance of the
installed executable. Its running image matched the installed SHA-256.

## Physical preflight

| Check | Observation |
| --- | --- |
| Identity | Samsung BEYOND2LTE EUR OPEN 26, Exynos9820, Android boot revision 26, S10+ target SM-G975F |
| Runtime | Fedora 43 aarch64, kernel `4.14.253-g73727632c863-dirty`, boot `623918ba-5840-4cb2-9fa5-08af82cabb29` |
| Health | systemd running, zero failed units, battery full, root filesystem 9.8 GiB available, two default routes and successful DNS and Flathub lookup |
| Telephony | CP ONLINE, radio on, SIM present and ready, registered, IMS registered, VoLTE available, zero calls, no call markers |
| Ownership | radiod PID 7584 on compositor and system buses with audio lease, Radio1Bridge and Radio1Control PID 7597 on system bus, CallAudio PID 8486 on user bus |
| GNOME Calls | No org.ofono owner. Bridge disabled and inactive. No installed Calls Flatpak or native executable. Desktop launcher points at a missing wrapper. AArch64 Flathub ref resolves. |
| Idle media | PipeWire, Pulse and WirePlumber running. Default alsa_output.hw_0_1, 65% each channel, unmuted. RDMA1 owner PID 8540, hw_ptr 17027126 then 17042462. WDMA1 closed, zero Pulse source outputs. |
| Physical topology | beyondmadera card 0. Live DT connects RECEIVER to Left AMP SPK and SPEAKER to Right AMP SPK. Both CS35L40 devices present at 0x40 and 0x41. No acoustic inference from DT. |
| Idle readback | All 32 numeric route controls resolved. Both amp enables on, both mute enums 1 (unmuted), PCM gains 12, digital volumes 817. SPKDAT1 and both HPOUT switches off/off. RDMA1_EN and SPKAMP_EN 1. Audio mode 0. These are pre-call observations only. |
| Crossbar | SPUS IN1/OUT1 0/0, SIFS1 1, UAIF1 SPK 2, both switches on, 48000 Hz, 16 bits, two channels. NSRC0 8, NSRC1 0. Both enumerate UAIF0 at 8 and UAIF1 at 9. SIFM1 0 means WDMA, WDMA1_EN 1 means On. |

The installed closed device policy only listed modem nodes. The candidate
explicitly allows card 0 mixer and WDMA1 capture while retaining the closed
policy. Legacy tracing and SDP dumps are disabled by the qualification drop-in.
The audio-session script already matched. Preserve the camera bus handling, the
existing bounded-stop drop-in and the PipeWire WDMA1 source. Check actual PCM
ownership during calls before attributing silence to NSRC0. The board graph
contains an independent NSRC1 -> SPUM ASRC2 -> SIFM1 -> WDMA1 microphone path;
the R4 receiver route now selects it alongside NSRC0/UAIF1 feedback by default
and restores the ordinary NSRC0/UAIF0 microphone route on teardown. No kernel,
camera, boot, peripheral or mixer changes were made.

## Native build and verification

The [26-path baseline](installed-before.sha256) and [19 staged files](candidate.sha256)
include all binary hashes. **Deployed inventory is empty.** The staging inventory
contains 15 changed paths and four temporary unit drop-ins. Its SHA-256 is
`6f03b8bf1b9342a592c2727a6d2a7e16d0b671a85b1badf497308216a1b76414`.
The two installed Python bridge files differed from main in version defaults
and a blank line. The installed route unit combined dependency lines and soundd
lacked main's route ordering. None were overwritten.

Built natively in a fresh private directory using the Fedora 43 target libraries,
the canonical build-sms-userspace.sh with NUXEL_SKIP_MESSAGES=1, and direct GCC
builds of the GTK dialer and incoming watcher. Every output was ELF64 AArch64
with /lib/ld-linux-aarch64.so.1. The target loader resolved every dependency.
The staged units passed systemd-analyze verify, including a separate load with
the test overrides. Effective production units have not changed.

- 23/23 acceptance tests passed on the phone with private buses and mock radio;
the new exact-`1200` dialer guard contract passed as well.
  The guarded bridge test refused CLI requests even for the permitted destination.
  The permit fixture uses a temporary directory. No real permit was issued.
- The native one-shot guard test, codec/SDP vectors, software duplex and
  resampler test, mock mixer failure and isolation test passed. The host ran
  39 USB-C tests, the staging test and architecture guard successfully.
- The observer cannot originate, set routes or send decisions. The malformed
  journal event was repaired. Acceptance checks include GUI origin, exact leg,
  initial trim, fresh amp and headphone readback, moving PCM and idle cleanup.
  A matching real owner decision is still required. A Flatpak proxy with no
  verifiable app identity will be refused.
- Historical offline sanitizer results belong to the earlier checkpoint.
  No fresh sanitizer claim for the integrated stack.

GNOME Calls was absent at preflight. It was restored user-scoped from Flathub
at version 51.1 with the existing `org.mobian_project.CallAudio=talk` and
`org.ofono=talk` permissions, `autoload-plugins=['mm', 'ofono', 'sip']`, the
branch wrapper at `/usr/lib/nuxel/nuxel-flatpak-calls`, and the matched oFono
bridge enabled and active. The bridge reports the native modem online.

## Remaining physical gates

The operating window was confirmed idle and the userspace deployment is live.
Operator voicemail destination, plan charges and per-call approval remain
outstanding. No test calls, owner decisions, genuine inbound offers under
test, route transitions or reboot occurred. Both GUIs, top audibility, bottom
isolation, uplink, true network duplex, mute, volume, hangup, media
restoration, accessories, service recovery, persistence and final parity are
unverified. A voicemail greeting cannot certify speech intelligibility. See
the [deployment and rollback procedure](deployment.md).

## R4 candidate (2026-12-31)

The matched candidate was rebuilt natively only for the affected ARM64
`nuxel-radiod` after the board-source audit. The DAPM graph in the pinned
`abox_cmpnt_v20.c` exposes `NSRC0 -> SPUM ASRC1 -> SIFM0 -> WDMA1` and
`NSRC1 -> SPUM ASRC2 -> SIFM1 -> WDMA1`; `NSRC1` enumerates UAIF0 at value 8 and
`SIFM1` selects WDMA at value 0. The receiver route now configures NSRC0=UAIF1
for class-D feedback and NSRC1=UAIF0 -> SIFM1=WDMA -> WDMA1 for microphone
capture, with read-back checks for all five controls. The old opt-in
`NUXEL_NSRC0_DUPLEX_CANDIDATE=1` is no longer needed; an explicit `0` retains
an investigation-only escape hatch. The route does not alter gains, protection
registers, timings or fallback behavior.

Live read-back before deployment remained idle, registered, zero calls, with
NSRC0=8, NSRC1=0, SIFM0=0, SIFM1=0 and WDMA1_EN=1. The affected binary was
backed up at `/var/tmp/ear-r4-backup.VCUawJbj/nuxel-radiod` and deployed by
same-directory rename. Installed hash is
`b1a2122e92bf35b49bcd6828c497ac46de1cf70562187639104b258126f267dc`.
The service re-registered, reported `audio_route=earpiece`, zero failed units
and the same scoped `1200-only` guard. No physical call or reboot has yet been
performed; this is not acoustic proof. The saved `98-speaker-default.conf`
drop-in still needs coordinated retirement for permanent receiver-default
persistence. See the [deployment and rollback procedure](deployment.md).
