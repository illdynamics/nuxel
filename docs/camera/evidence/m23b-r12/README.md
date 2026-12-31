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

## Camera Web recording branch

Boot above, f120071e ISP, f8da3bca UI. Both front roles returned preview
mirror true, photo and video false. In the live preview the asymmetric
orange emblem faced left, chest print on screen left, blue frame behind
the subject on the left. Both saved JPEGs showed the opposite arrangement
upright. The old recording tee fed pre-mirrored frames straight to VP8.
S5K4HA WebM 5ed2037ca938720b07b12b72291abcb5d267b5c9ab568dc778ca30c87e8a6f6c
at 09:51:11 decoded upright but still mirrored like preview.

Read CameraGetPreferences for the authorized role, require boolean mirror_video
and flip only the video encoder branch when it differs from input parity.
No audio or preview changes. Host test-camera-native.py 4/4 including 40
preference combinations, test-mission24a-pwa.py 15/15. Applied just the
api.py Git diff to the R9 merged runtime cd383ecc… via patch -p1.
Installed /usr/lib/nuxel/nuxel-bridge/api.py
4ece8a10ceb09b366104493632946a42e3a1c2c9bf2780c2aa1eb0b58c047410 and
/usr/libexec/nuxel/nuxel-camera-preview-stream.py
acf6d2c0360b52b86d886f0d7dbe0376443e0ac65586b54f4b3275f2d38a090b
from camera_preview_stream.py. Backups /root/m23b-r12/api.r11 and
preview.r11 respectively. Restore both together at idle then restart
nuxel-http-bridge. Fresh launch and both post-change GUI recordings showed
upright decoded video matching the corresponding upright JPEG handedness,
while preview remained independently reflected. Physical left/right reference
confirmation pending. Media retained only in handset Gallery.

| Sensor / owner / serial | GUI JPEG 1080×1920 SHA256 | GUI WebM 1080×1920 VP8 SHA256 and FFprobe counts |
|---|---|---|
| S5K3J1 75860 / 6726 | 09:52:52 d29d1cc056650ec5792fc75c80308a856c962d9e96e6c90d4f71d47a90e9d8bd | 09:54:15 a5c36299784305814cd913487bc81ffe6f39ed0a90278e720fa447da6c9c2240 49 video, 114 stereo Opus 48 kHz |
| S5K4HA 68454 / 5950 then 79926 / 7211 | 09:50:50 9fd09a2c36f54b45114e342ebee4b0b3b7fc02a88241bad3270dafeeb2ef13a2 | 09:54:44 8b4c7335c5cc6d66fec72c40bab8c1143aff4dc18e2ae0952def62ff49e7fa4f 43 video, 111 stereo Opus 48 kHz |

At 09:51:23 switching mode and Next lens ~0.6 s apart gave a no-frames
error and rollback. Retry restored auxiliary, picker switched to main.
After recording fix Next lens with a two-second gap succeeded twice.
Investigate the overlapping requests separately.

## Rapid switch and integrated physical sweep

f120071e with f8cf5ba5. Camera Web Next lens, active python3.14 MJPEG
peers, matching owner, CIS probe and PipeWire source serial, 1080×1920
portrait. The same room anchors were visible across all three rear fields
of view. Chair left, table edge running up to the right, outlet strip and
cable to its left. Window above table on wide. Main was out of focus.
All upright. Front views and saves above. These post-fix checks supersede
the earlier 09:45 rear bridge sweep.

| CET | CIS | Generation / source / peer | RAW sequence/hash |
|---|---|---|---|
| 09:54:36 | S5K4HA 48ab | 79926 / 7211 / 7217 | Live and recorded above, fresh pair below |
| 09:55:03–10 | S5K2L4 20c4 | 80897 / 7357 / 7363 | 132/4815a57d, fresh pair below |
| 09:55:16–22 | S5K3P9 3109 | 81404 / 7411 / 7421 | 63/ea3bca81 → 296/f5c1e8b1 |
| 09:55:28–35 | S5K3M3 30d3 | 81842 / 7468 / 7474 | 19/c7502e97 → 134/4da47d58 |
| 09:55:41–45 | S5K3J1 30a1 | 82377 / 7522 / 7532 | 22/c7a5587d → 143/2c3752d8, Home STREAMOFF :51 |

At boot the shared pins gpc1-5 and gpc1-4 caused -22 at 6-0010 and
6-002d. The guarded switch physically probed both. The static diagnostic
expects S5K4H7 while live auxiliary CIS is S5K4HA. Probe failures retained.

Old mode handler stopped and reopened the same MJPEG stream on each tap.
Superseded first-frame retry could reconnect after generation changed, then
stop the new preview because both MediaStream objects were null. Now reuse
the live MJPEG connection through mode selection and abandon obsolete waits.
Microphone permission remains in startRecording. Node syntax clean and
test-mission24a-pwa.py 16/16 including mode callback test.
Served /usr/share/nuxel/pwa/nuxel-apps/camera-gallery/index.html
66c5d30223649514d55f24547304932fe5de11417cf7232fdf63a8e12f8723d4
and js/camera.js?v=m23b-r12-1
dff85d1b2be151e0233b95c1671b3c814c4d2c004f711160370725ac1f566001.
Backups /root/m23b-r12/{index.html,camera.js}.r11. Recents → Camera Web
Close and relaunch required to replace the running document.
At 09:59:40–47 upright S5K4HA 87715/8142/8337 advanced 0/44d1a3eb →
193/db0cae27. Same peer through mode toggle. Switched back to photo then
Next lens after 0.6 s. Only one new preview GET at :53. S5K2L4
90034/8400/8406 upright live at :54, 20/440dbcaf.
At 10:00:01 that same peer reached 137/ffd0541c before Home.

## Physical reference and G3

10:01:44–54 r12-reference.service displayed a handset choice of "My left"
(affirmative) and "My right" for the white chest print as worn. The owner
selected "My left" (Zenity successful exit in 10 s, timeout 100 s).
Thus the print belongs on viewer right in an unmirrored save. Both live
Camera Web previews had it on viewer left, both 1080×1920 JPEGs and both
corrected WebMs on viewer right. Ceiling and head above the torso. Together
with the reopen and switch above, this closes absolute orientation, preview
reflection and saved handedness for G3 at 894d376b. Prior denial, live
revoke, recovery, Gallery and audio rows retained from R9/R11. Any change
to the shared front mirror contract requires rechecking these outputs.

COSMIC UID 1000 m23b-r9 on the same ISP gave the opposite result. With
default preview flip on, capture flip off, front_main 90604/8458
MP_20261231_100038_985.jpg 01cd2514… showed the blue frame on viewer
left, opposite Camera Web saves. Disabling preview flip hides the capture
flip option. Even with mirror_captures true the save remained mirrored
(MP_20261231_100116_881.jpg 5d7d7b6d…). Restored both settings at 10:01.

## Final front mirror contract · supersedes the pre-mirrored input above

Snapshot 10:05:22 49a23cf7… reproduced COSMIC's reversed save. Both
apps mirror their own viewfinders. Disabled only the two front source
mirror flags, kept ccw rotation. Each client now controls its own view.
Both front configs, HTML and JS installed straight from Git. SHA256s below.
Applied the R12 API camera changes to R9's merged file. For GTK the deployed
R9 code shares a single JPEG between display and save. Apply
[gtk-runtime.patch](gtk-runtime.patch) to 70fd06ea… with patch -p0. The Git
GTK implementation already has separate branches using preferences.
At idle restore the previous set together with
`cd /root/m23b-r12/mirror && action=rollback bash install.sh`.
Reopen Camera Web via Recents Close to pick up changed assets.

| Installed path | SHA256 |
|---|---|
| /etc/nuxel/camera/calibration/s5k3j1-front-main.json | 52b68f6addd966b21ed3dfa32478b346a8e3c0b43432accac9e4f36b4ba64379 |
| /etc/nuxel/camera/calibration/s5k4ha-front-aux.json | 878ba7bf6c30f407040e6f3d1764611c725f1604409eb8386cbf7ae7e02652f9 |
| /usr/lib/nuxel/nuxel-camera-native/nuxel_camera_native.py | 34046bd328d39d52723c937a4895bb8b358f0745ce3c0774e6fbe7cb8e6057aa |
| /usr/lib/nuxel/nuxel-bridge/api.py | 13d149a9f6bd17b302d3f71560af4366d6e1ba72bb6545f3f8f34c7fde48fed9 |
| camera-gallery/index.html | c228ca2213b3d44e810298c2843b124d8a887ee520c982605190e839664d64b9 |
| camera-gallery/js/camera.js | c516c38586562aa394113c47dcc3e9b1449fcffbeaaf776d17b98469fbb61a37 |

### G2 and G3 physical results

Same boot, f120071e ISP and final files above. All preview and saved
pairs upright. The open panel on the asymmetric blue wall frame was on
the right of the frame in preview and left in saves. The chest print
when visible agreed with the owner reference. No new private media in Git.
Numbers are SHA256 of host-side files, checked by decoding over SSH.

| UI shutter / role / generation | CET | Saved image SHA256 |
|---|---|---|
| COSMIC main 103431/10019 | 10:08:07 | 14e6434798c2ee21ac57b81bac8ccc35d2459a08aba5c53ee1e186b1603841bc |
| Snapshot main 103431/10019 | 10:08:26 | 304cdccbb5faed487498e5601441b40547e1374e7f02f4b97271d053d72dff09 |
| Snapshot auxiliary 107190/10457 | 10:08:47 | d3c3097929aae6e21dc38fdb2763abd0a92d7a08c91c3bcf91e5cf293bf4cc57 |
| COSMIC auxiliary 107190/10457 | 10:09:19 | ab67b9176ac90063d5a713d9ef9e7691688bbf81bf3cf464082aaf276b5388ee |
| Camera Web auxiliary 109411/10737 | 10:10:24 | 705cfcad5c119f353e526ddedd518c225815700423d3d4b33cd681cd007e1def |
| Camera Web main 112024/11036 | 10:10:52 | f4a2ea0337f1bce56a6c6383850fe9b72891ad837fa2250cb2e981b8830e0bcf |
| GTK main 112024/11036 | 10:11:30 | bada22c36d6d92c9f7643a162f8853623bbe5c91513bc67b457ff7f28ee88358 |
| GTK auxiliary 113922/11279 | 10:11:45 | e892135913e2162e263b8e3de86c6b2a9813d40a375708e7da1bd68ab44063c3 |

COSMIC motion photos 909×1361, others 1080×1920. Both Flatpaks wrote to
/home/nuxel/Pictures/Camera. GUI Camera Web WebMs upright, same handedness
as JPEGs. Auxiliary 10:10:34 a8d0b8b7585a878d691a95ccfea27029e60ec148d347930ad53ab76f9834aa35
31 VP8 frames, main 10:11:03 06babc7c13c893cb1212ab67c7eadce72b153a3bdc0c5717f11534ef72a649ee
46 frames. Both FFprobe 1080×1920 and stereo Opus 48000 Hz.
S5K4HA 48ab peer 10877 0/850566d6 → 191/4d9ad91d then S5K3J1
30a1 peer 11049 29/6bccb49d → 151/13aad1ef. Home STREAMOFF 10:11:14.
GTK picker changed main to auxiliary, 11/3f89b634 → 486/b49cbef9,
window close exit 0 at 10:12:10, STREAMOFF :15.

### Native permission and lifecycle evidence

UID 1000, system Flatpaks from entry, --nodevice=all --device=dri.
COSMIC current symlink aarch64/m23b-r9 and binary 7e77585d… verified.
No video, media or subdevice nodes inside. Home Pictures/Videos inodes
149944/149945 matched inside and out without root overrides. R11 CI
artifact checksums passed 5/5 locally. R9 build recipe with 1eca0e54
dependencies retained. UID 1000 mounts only the public PipeWire socket.
R11 root daemon restart result does not qualify a UID 1000 daemon restart.

* COSMIC CLI deny while live 10:02:52 removed camera:input_1 at
  4903/a0511ec2, STREAMOFF :57. Denied startup 10:07:47 no camera,
  no marker. Grant and rescan recovered 0/22fbc259 → 356/85f18402.
  Exit 0 at 10:08:18. Auxiliary reopen 89/3c057b0e → 570/3f3ecab1.
  At 10:09:39 stopped provider, no node or owner. Restart automatically
  recovered in same window 109411 25/fd604d5b → 208/2efb987a.
  Exit 0 10:09:56, STREAMOFF 10:10:01.
* Snapshot denied 10:04:45 portal refusal, no link. Grant recovered.
  Main GUI exit 0 10:08:37. Auxiliary reopen 142/d08fa9e3 →
  434/cc4824f6. Deny 10:09:01 removed org.gnome.Snapshot:input_1,
  STREAMOFF :06. Closed window and process exited 0 at :31.
* Earlier transient systemd test wrappers timed out after GUI exit.
  r12-snapshot cgroup reported populated 0 with unit still running.
  Final native checks waited for the UID 1000 launcher directly. XDG
  decisions host/COSMIC yes and Snapshot no. Restored R8 grant/state
  timestamps after verifying only timestamps differed. Host native 5/5,
  GTK 9/9, wiring 7/7 and PWA 16/16.

## G4 final clean exit · d892a4f2

Same R11 Firefox RPM, UID 1000, fresh disposable default profile with
no seed or preference changes. Normal Allow on 127.0.0.1:18743 after
one hidden camera enumerated at 10:15:12. Same R9 harness and R12
[loopback logging](serve.py) as above. Secure context true, one
Nuxel-Camera. Direct, upright unmirrored WebRTC video after front source
change. Both streams 1080×1920. Reused the permission and crash checks above.

| Role / owner / source / peer | RAW sequence/hash | currentTime / presented | Decoded frame / SHA256 prefix |
|---|---|---|---|
| S5K4HA 48ab 113922 / 11279 / 11986 | 191/8e5c2e37 → 290/3d42591b | 3.093/69 → 7.179/164 | 45/e1c826fdabe4f334 → 142/4028c270a8d27960 |
| S5K3J1 30a1 121436 / 12055 / 12061 | 6/1400a745 → 250/4987eb4c | 1.045/344 → 9.269/539 | 319/1f5941e241675ecb → 515/48cd77b544f30754 |

Stop ended at 10:15:34 (13.856 s), guarded switch, Start, Stop ended
10:15:48 (9.355 s). Same element retained cumulative presented count but
time restarted, generation changed and pixels advanced. GUI close returned
process status 0 at :50. STREAMOFF :53, no Firefox PID, zero links and
four suspended receivers at :55. This resolves the earlier wrapper timeout
for the browser shutdown row. Firefox callback mediaTime remains zero,
HTMLMediaElement.currentTime demonstrates advancing playback.
