# M23B R7 · 2026-12-30 · incomplete

Entry ff4925bad0bea23d853362c5ff642952477cc121 matched origin. No R6 checkpoint file.
Kernel 4.14.253-g73727632c863-dirty #2, boot 880653a7-9087-4cf1-991d-251343bf9b37.
R6 left two apps, two compositors and a manual user bus. Preserved cammon4.log
and rollback copies in /root/m23b-r7. Stopped the two apps and manual phoc,
restarted nuxel-wayland on wayland-0. Production lock screen visible.

## Privacy and native matrix

* Snapshot had a canonical deny with devices/camera=yes. Client 84 had portal
  app_id org.gnome.Snapshot and Camera role despite unrestricted access class.
  XDG no destroyed its video stream. A video node was still visible afterward.
* COSMIC client 68 had sec.flatpak=true and its app_id without media_roles.
  Neither process held a video device FD. All 13 video devices were root 0600.
  Fix persistent canonical decisions for system Flatpaks in permd and check
  selected camera targets before linking. Handle direct Flatpak camera permissions
  separately from audio and process removal of grants.
* R7 tests used --nodevice=all --device=dri. COSMIC front_main physical
  seq 114 d2b2583e to 599 02b41ad5. Deny destroyed client 57 video stream
  at 08:30:58 CET, audio remained, STREAMOFF after 5s. Both apps restarted
  denied with unchanged 599/hash and no camera link. Snapshot explicitly
  reported permission denied. Grant Snapshot alone produced a link and fresh
  1824x1368 RAW generation, then idle after only seq 0. Sustained recovery,
  live Snapshot revoke, simultaneous isolation and full app matrix remain open.
  R6 captures retained. No orientation inference from dimensions.
* Python permission suite 30/30, both Lua hooks parsed and loaded on target.
  Sync scope excludes delegate and temporary grants, user-only installations,
  host identities and out-of-band JSON edits. An unavailable store can leave
  decisions divergent. No general sandbox enforcement claim.

## Follow-up

Direct Flatpaks always take the camera-only path even with portal role metadata.
The Lua regression exercises deleted grants, isolation, direct video teardown,
audio survival, explicit relinking and missing store. Passed locally. Reloaded
the two final scripts on the handset. The previous physical run covered direct
clients without roles. No physical rerun with additional role metadata.
Global blocked startup exited 1 with "camera privacy policy blocks capture",
no verified marker. Exact policy restored. Provider restarted with Panfrost,
12 RAW DMA-BUF exports at pitch 3648 and idle STREAMOFF. Session remains locked.

## Runtime manifest alignment

The packaged approval file still named build #18. Replaced with the exact
approved handset #2 manifest after runtime verify_loaded() checked the kernel,
config, overlay, four loaded module identities and five firmware hashes.
Preserved build #18 in evidence/m23b-r7/runtime-approved-build18.json.
The offline M24A extended 2L4, 3J1 and 3M3 containers under pwn/s5k-firmware-out
remain separate. Do not mix them with the #2 approval. No firmware or kernel
changes on the device.

## Browser diagnosis

Firefox 157.0.1-1.fc43.aarch64. Rechecked R5 compressed core SHA256
4b943cb50290874b5367e0a75aa29591cda9fcc7bf7b1703ab0db9db8d749a13.
All-thread GDB trace in /root/m23b-r7/ff.r7.bt. LWP 96697 StopStream →
StopCapture → hook_removed → loop_invoke waiting in eventfd_read. LWP 96718
do_loop → impl_node_process_input → OnStreamProcess → FatalLog. Teardown
overlapped processing. The main-loop lock did not exclude that callback.
[Firefox 157 source](https://github.com/mozilla-firefox/firefox/blob/FIREFOX_157_0_1_RELEASE/third_party/libwebrtc/modules/video_capture/linux/video_capture_pipewire.cc#L257)
takes the serialization guard before removing the hook. [PipeWire 1.4.11](https://github.com/PipeWire/pipewire/blob/1.4.11/src/pipewire/stream.c#L1741)
removes callbacks synchronously on the data loop. The candidate patch moves
that barrier before the guarded teardown and retains both runtime checks.
Patch dry-run only against release tags FIREFOX_157_0_1_RELEASE and
FIREFOX_161_0_RELEASE. The latter has the same teardown sequence.
No RPM rebuild, Fedora patch-set comparison or live validation. Free space
was 2.6 GiB on target and 7 GiB on host. Signed Firefox 161.0 and Chrome
159.0.8154.112 RPMs downloaded to /root/m23b-r7, neither installed.

Chrome 157.0.8103.50-1. card0 reports vgem. The normal user Wayland EGL probe
with the production kbase environment created EGL 1.5 and GLES 3.2 Mali-G76
Panfrost. Chrome with the same environment reported GET_GPUPROPS errno 25,
dri2 failure and GPU exit. A fresh ordinary profile triggered gcr-prompter
and never fetched the loopback document. An isolated Chrome guest profile
fetched HTTP 200 and rendered the JS title R7 secure=true media=true.
This separates navigation from GPU initialization. No permission override,
no WebRTC success inferred. Next run requires normal session unlock, keyring
availability and browser consent. Neither browser has both-role physical proof.

## Exit checks and remaining gates

All six R7 gate groups remain open. No new engineering or physical percentage
is inferred. Resume with owner unlock. Production phoc and launcher are active
but locked=1 and lock enforcement hid non-home apps. Do not bypass the lock.
R6 manual session bus remains in use. Replaced the transient camera backend
with normal D-Bus activation and verified introspection. R6/R7 test units
stopped, no browser or independent app processes, no camera links. COSMIC
shutdown required bounded service termination. Restore/reopen and graceful
quit still require UI proof. Restored both app JSON and state files exactly.
Kept XDG Snapshot=no aligned with the original Nuxel deny instead of reverting
to the conflicting yes. COSMIC=yes. Global policy hash unchanged.
No matching camera errors in kernel error journal since 08:27 CET. Same boot,
SSH connected. Provider idle front_main, no verified marker, STREAMOFF.
On-target provider tests 14/14, host 10 plus four GI skips, portal ownership
and fail-closed suite passed. Host permissions 30/30 and Lua regression passed.

| Component | R7 disposition |
|---|---|
| Privacy | Partial direct revoke, denied opens and global startup block. Live Snapshot revoke, restoration and concurrent isolation open |
| Native apps | Preserve R3 Snapshot and R6 COSMIC both-role captures. Saved orientation and mirror, recovery and release open |
| Production PWA | R5 launcher and auxiliary preview retained. Interactive capture, recording, playback, Gallery, privacy and lifecycle open |
| Firefox | Stop race localized. Candidate unbuilt |
| Chrome | Secure navigation isolated. Ordinary profile, ANGLE and WebRTC open |
| Regressions | R1–R6 endurance retained. Five-role, GTK, ownership, crash recovery and end-to-end checks after policy changes open |

R6 physical exposure and gain evidence retained. Front auxiliary remains the
production name. Paired comparator inconclusive, supplementary matches favor
wider front_main. Angular FOV unknown. Artistic work deferred to M12.
M18B integration blocked. No power or M24B readiness claim.

### SHA256 on device

| Artifact | Digest |
|---|---|
| `/etc/nuxel/privacy/camera.json` | `8be2e3e586db36cb81c88df5c35f08f0ddebb1710375152ff3aa68a366684f97` |
| `/etc/nuxel/camera/runtime-approved.json` | `852fd36f2ca86a6a411aa5ef96287f8f8d94742e44101cc634b3d8a968c392d1` |
| `/usr/lib/nuxel/nuxel-camera-runtime` | `cfb1e3f1d8d8f40055d8c513770260cd254ec3f8a8c2b65add7a6f839be9c69e` |
| `/usr/libexec/nuxel/nuxel_camera_provider.py` | `69fc7cff7aa56eb9fec1b7f5cb8641042bebf17622f031a402216e791043f232` |
| `/usr/libexec/nuxel/nuxel-isp` | `8e3626b4c8cd4f6428b9377b8d61472a6c6e3257c293f3d444d655e2665b1300` |
| `/usr/lib/nuxel/nuxel-permissions/nuxel-permd.py` | `6971230f57b0fcd588ff9b0b22fc03981029506301ee8d0f6c153ff69918b375` |
| `/usr/share/wireplumber/scripts/linking/find-explicit-target.lua` | `48f8f9f9b6d6ca7a9de8b35b119e85efab7fcac6916bff6547eb083bf211d7ea` |
| `/usr/share/wireplumber/scripts/client/access-portal.lua` | `bdd874384834d1239a7d584c7f553e3218be1214995bdc3173090aa87adcf0d8` |
| `/lib/modules/4.14.253-g73727632c863-dirty/extra/s5k-cis.ko` | `c329e07d496e9d6dbdd51973d975b5be59cb33464ecdfa3756368b250d06c623` |
