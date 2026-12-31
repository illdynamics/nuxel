# M23B R12 · 31 December 2026

## Entry and recovered evidence

At entry local and live origin cs/pwn-cam-m23 both pointed to
8703713ffaf2e157019b3c37eda1a4f3b7d5a5d2. No tracked changes. Owner notes,
R6 JPEG and r11-urlbar-test.png left untracked. The owner reboot moved
6895605d-1404-4842-ab16-ec3b53b5be90 to 88f0728b-1744-4c4e-bef5-2b2ae0afbc0d.
Kernel 4.14.253-g73727632c863-dirty. Handset times below are CET.

* 09:42:23 [observer](../m23b-r9/observe.py) found front_aux owner 8926,
  S5K4HA 0x48ab, source 64, zero peers, all four CSIS suspended, no marker.
  Provider active, STREAMOFF 09:19:16, zero failed units. Torch brightness 0.
  NUXEL-DECON-1 360×760, transform, presenter and effective rotation all 0.
  R11 left never=true after reboot. Original /root/m23b-r11/screen-timeout.json.orig-20261231T005924
  verified 300000 ms, never=false, lock after 5000 ms. No logind idle inhibitor.
* verify_loaded passed. runtime-approved.json 852fd36f… unchanged.
  [R9 manifest](../m23b-r9/README.md#installed-files) latest hashes matched
  14/14, including f8da3bca. camera.json SHA256
  0383a9f0d303690dd56447d115687809a8373679159ced9f60d3988717aeb092
  matches R11. All six grant/state files matched /root/m23b-r8. UID 1000
  XDG camera host and COSMIC yes. Snapshot **yes** despite Nuxel deny and
  [R10 baseline](../../mission23b-r10-final-acceptance.md) no. Reconcile at exit.
* 8703713f changed ISP fallback framerate only compared with bd08cf23.
  No geometry change in that diff. Handset /root/m23b-r11/isp-build/nuxel-isp.c
  matches Git ed6784c0ad6610e058ad55f8b2abdd275e8d4378708b5efd09357f21dfcc7a1c.
  nuxel-isp.new and installed /usr/libexec/nuxel/nuxel-isp both
  932d6149d23b5b3cc98a3a395ee10df1dca8cc21d5b044c1a1794334d1ffaae6.
  Rollback /root/m23b-r11/nuxel-isp.bak-8e3626b4.
* [R11](../m23b-r11/README.md) PWA saves, Gallery, COSMIC GUI and rescan
  evidence retained. System Flatpak m23b-r9 c6484af8 deployment
  77670cff748dc25814714a89a19a22e97f104544185fe18f450e0541ea4922f8,
  /root/m23b-r10/cosmic-m23b-r9.flatpak SHA256
  140d0af70587f4e6280eba6f1491df5b92d6f6e7db2306b13bb49da4846faf78.
  Stable rollback c290b236dd35. R11 Pictures and Wayland overrides
  are root-only. Provider stop did not exercise per-app denial.
  R11 reports build 52870140499 at 1eca0e54, distinct from installed bundle.
  Snapshot stable ea4d2863b393. Chrome matches R9 65eab002… with First Run
  present. UID 1000 Secret Service default and login aliases both /, session only.

## Firefox recovery

Run 52828975942 input ff893bef. Local artifact and handset /root/m23b-r11/
firefox-157.0.1-1.fc43.nuxel.r8.1.aarch64.rpm SHA256
b8688e4f0fd26fc6131357e54510ea2499e292dcea438ec97caf59276111d8b3.
Unsigned candidate installed, rpm -V clean, libxul.so
3ef18e4b379ea6d1e27c00785cfccd5d33eaef5f7e54bd9d6c8ff40e75aa268d.
Artifact patch e0c46940… moves listener removal before the retained checker.
Signed /root/m23b-r8/firefox-157.0.1-1.fc43.aarch64.rpm
c29695e35d7a6ee97ccc63886437321c313c7d9625ec7ca8a60e129f959eefc0
passed rpmkeys -K.

Previous boot provider journal, PID 842891, showed 2→3 at 09:02:34,
ten 3→2→3 pairs from 09:04:07 to 09:04:50 and 3→2 at 09:17:40.
Matches retained /root/m23b-r11/r11-cycles.sh timing. No Firefox crash or
RaceDetected found in that journal window. R11 reported 10/10, ~20 fps,
9,922 frames and zero fatal markers. Volatile /tmp/ff-results.jsonl and
ff-r11h.log did not survive reboot. Exact counts remain reported only.
No repeat endurance run. R11 seed script sets permissions.default.camera,
so use fresh normal browser prompts to prove consent.

## Quarter-turn correction and Firefox

Production privacy file /etc/nuxel/privacy/camera.json is unblocked and
matches R9 8be2e3e586db36cb81c88df5c35f08f0ddebb1710375152ff3aa68a366684f97.
The separate 0383a9f0… file above describes camera hardware.

09:46:44 Firefox S5K3J1, owner 61710 source 5279 peer 5433, normal portrait
output, --rot ccw --mirror, negotiated MemFd. Live face and room were
sideways and stretched at 1080×1920. No personal screenshots committed.
fd27bf9f crossed the CPU crop axes in demosaic_nv12_scaled. The GPU shaders
already map output x to the first crop coordinate and y to the second.
R11 compiled this older source defect into 932d6149… with new framerate caps.
Restored the pre-fd27bf9f quarter-turn math, left caps, mirrors, GPU,
sensor registers and applications unchanged. Corrected the matching test
oracle and added an independent full raster rotation of decoded 8×6 luma.
That test failed on 8703713f (byte 1 got 16, expected 111) and passed with
the patch. Orientation 6/6, provider 12 passed and four GI skips on host.

Built once on handset in /root/m23b-r12 with GCC 15.3.1 using
`gcc -O2 -march=armv8-a+crc -pthread -o nuxel-isp nuxel-isp.c $(pkg-config --cflags --libs libpipewire-0.3 egl glesv2 libdrm gbm) -lcrypto -lm`.
Source 53d60891c8cd736422d33a8763a58b29f92347ada174934ff4c000ddacfd7b06,
tone header unchanged. Installed /usr/libexec/nuxel/nuxel-isp
de9993d1cb86788c1eb998a37a69e2d6fb6d2824e841c1ab918f359c840818b3
by atomic rename at idle, restarted provider. Rollback at idle via
`cp -a /root/m23b-r12/isp.r11 /usr/libexec/nuxel/nuxel-isp.prev && mv -f /usr/libexec/nuxel/nuxel-isp.prev /usr/libexec/nuxel/nuxel-isp && systemctl restart nuxel-camera-provider`.
Supersedes geometry evidence for MemFd clients. No change to prior endurance,
audio, consent, teardown race or zero-copy paths.

Firefox RPM above, UID 1000 clean temporary profile with defaults, R9 page
on 127.0.0.1:18743 with loopback event logging. Normal prompts. One hidden
camera before grant, Nuxel-Camera after. Both live views visually upright
at 1080×1920, ceiling above subject. Times below are video.currentTime in
seconds. Firefox returned 0 for callback metadata.mediaTime throughout.
The digest belongs to the previous completed callback, quoted by its own count.

| CET and CIS | Owner / source / Firefox peer | RAW sequence/hash | Current time and presented | Decoded SHA256 prefixes |
|---|---|---|---|---|
| 09:48:34–39 S5K3J1 30a1 | 67121 / 5787 / 5821 | 122/252841f3 → 366/5f1f4462 | 7.168/173 → 11.275/270 | 148/51636541c85d88c0 → 246/c147ad832f6d984f |
| 09:49:14–19 S5K4HA 48ab | 68454 / 5950 / 5977 | 228/fbd76196 → 325/6ba7e15a | 6.197/146 → 10.336/240 | 122/00e95301d1d98aea → 218/c56e8d1da63bc931 |

Removed temporary permission live at 09:48:39, Track ended at 12.597 s,
zero peers at :40. Block at :51 returned NotAllowedError, STREAMOFF :56.
Changed role, reloaded and allowed, recovered above. Stop ended at 09:49:26,
STREAMOFF :32, zero links and all CSIS suspended :33. Quit Firefox confirmed
via UI. Process gone but transient r12-firefox.service timed out in stop-sigterm
at 09:49:59. Clean shutdown remains under investigation.
