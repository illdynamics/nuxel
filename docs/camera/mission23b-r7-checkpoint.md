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
