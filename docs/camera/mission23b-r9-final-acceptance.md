# M23B R9 · 2026-12-30 · incomplete

**Five groups open. No certification or integration handover.**
[Runtime, SHA256s and builds](evidence/m23b-r9/README.md) define A, B and C.
All observations are CET on 30 December. Frame pairs are provider sequence
and SHA256 prefix correlated with an application link and the selected sensor.
An unchanged last marker after shutdown is stale. Media stays on the handset.
[R8](mission23b-r8-final-acceptance.md) and its cited R7 evidence still apply
where indicated.

| Gate | Result | Source and runtime | Remaining dependency |
|---|---|---|---|
| 1 Privacy | PASS | A–C, 8daa71e1, c003e9e6, 3bb0ba39, 309086e4, ea03a04d, 50edb1f3 | Tested production policy and clients below. Recheck any changed consumer. |
| 2 Native applications | FAIL | B/C, 3bb0ba39, ea03a04d, stable Flatpaks, c6484af8 test build | Stable COSMIC intermittently disconnects. Test build needs physical rescan and exit checks. Absolute saved handedness pending. |
| 3 Production Camera Web | BLOCKED | B/C, abe71787 through f8da3bca | Absolute saved orientation and handedness need a known physical reference. |
| 4 Firefox | FAIL | R5 crash, C stock 157.0.1, candidate 6039a90a with ff893bef | Obtain and qualify a working RPM. |
| 5 Chrome | BLOCKED | B/C Chrome 157.0.8103.50, dd9688b5 | First-run screen cleared. Normal keyring setup and unlocked session needed. |
| 6 Final regression | BLOCKED | B/C, ea03a04d, 6112b8e0, 50edb1f3, f8da3bca | Complete affected application and browser rows. |

## Privacy

| Check | Result | Source, runtime and evidence |
|---|---|---|
| Deny and revoke | PASS | A c003e9e6. Before repair, camera deny left delegate grants active at 14:04:58, seq 4156 → 4521. After repair both D-Bus and CLI denied all three capabilities. B 309086e4 also cleared both delegates on revoke and synchronized the portal. |
| Snapshot isolation and recovery | PASS | 8daa71e1 [R8](mission23b-r8-final-acceptance.md), COSMIC continued 2304/715c4610 → 2549/e2be5385. Snapshot recovered on S5K4HA through 187/eb494171. |
| Reverse isolation | PASS | B 3bb0ba39, S5K3J1 14:58:29 camera:input_1 and org.gnome.Snapshot:input_1 at 371/6838a448. CLI deny COSMIC set XDG no. Only Snapshot remained at 624/d0c6fbaf → 886/a9f4bfb2 → 1147/82db2ac5 and saved a JPEG at 14:58:39. |
| COSMIC recovery | PASS | B 3bb0ba39, restored XDG yes, reopened S5K4HA at 43/f4ffca50 → 324/953c9bff and saved at 14:59:24. Both apps closed by GUI, no Flatpak process, STREAMOFF. |
| Direct device and unrestricted PipeWire | PASS | B 3bb0ba39, ea03a04d. At entry untagged UID 1000 could see node 41. At 14:54:44 node permissions were ----- on pipewire-0 and pipewire-0-manager. At 15:17:37 a real pipewiresrc request on each socket failed target not found, exit 255, during GTK preview. C no read or write access for nuxel across 24 video, media and subdevice nodes. |
| Portal discovery | PASS | B ea03a04d. Only the portal camera monitor received read-only discovery. GTK streamed through OpenPipeWireRemote. Untagged unprivileged targets denied, privileged system services retained. Scope excludes root containment. |
| Global disable and restore | PASS | B 6112b8e0 PWA block 15:24:33, STREAMOFF :39, restore 15:24:50 at 0/00732479 → 119/7134d317. COSMIC initially stayed linked. C intermediate supervisor left ISP 43130 alive. After 50edb1f3 S5K4HA 101/5d2515ee → 291/5373aef9, global block 21:06:44. At :45 no link, owner, verification marker, runtime or ISP, portal false. Restore brought portal true and new runtime 48260 and ISP 48270. COSMIC delivered through 284/7a6680c6, STREAMOFF 21:07:42. R7 denied startup retained. |
| Resource release and decisions | PASS | C 50edb1f3, 21:21:00 STREAMOFF and 21:21:07 six files matched R8, XDG restored, see manifest. |

## Independent applications

| Check | Result | Source, runtime and evidence |
|---|---|---|
| Snapshot both roles, exit | PASS | 8daa71e1 R8 main and auxiliary saves. B Snapshot 51.0 JPEG 14:58:39 SHA256 79cb3b653f9ab22b96302a611a1202fc5b169f8b05eb5e08f8dadcf4246816f4. C 50edb1f3 21:10:41–21:11:21 0/f773cb1d → 119/694d4a9e → 1215/5f946f61, GUI close, denial restored. |
| COSMIC both roles, exit | PASS | R8 main and B 3bb0ba39 auxiliary MP_20261230_145924_696.jpg SHA256 e3d8e3a29dcb2ef75f3288b51d189d6a94e6f7ad8c536560507a2895846604b3. B both GUI exits and C standalone COSMIC close released camera. |
| COSMIC stable hotplug | FAIL | C 50edb1f3 stable 1.12.0. At 21:12:36 0/abab7dee → 478/6e8c3d63. At 21:13:51 startup found camera then dropped it at rescan. /root/m23b-r9/cosprobe.log and cos-exec.log. Same sandbox still enumerated live node 61. Hotplug requires a visible /dev/video2 for PipeWire entries. |
| COSMIC test packaging and device restrictions | PASS | C 1fe3c96b, c6484af8. Local aarch64 build [77670cff](evidence/m23b-r9/README.md#local-cosmic-build-on-30-december), verified after installation at 22:57. At 22:58:54 in-sandbox SHA256 7e77585d…, zero missing dependencies, DRI only, no video, media or subdevice nodes. |
| Candidate rescan, capture, revoke, recovery and exit | NOT RUN | C c6484af8. Session relocked at 22:54:36 before installation. Removed only the test ref at 23:02:44 and verified stable c290b236dd35. Requires a normal unlock. |
| Relative geometry | PASS | B COSMIC auxiliary preview to save had 89 horizontal-flip inliers vs 4 direct. COSMIC and PWA auxiliary saves agreed upright, 72 direct inliers. SIFT height 900, contrast 0.009, ratio 0.74, affine RANSAC 4 px. R8 Snapshot auxiliary 88 flipped vs 7 direct and main saves 51 direct vs 2 flipped. |
| Absolute saved orientation and handedness | BLOCKED | B stable apps, 3bb0ba39. No confirmed asymmetric reference. Need one known upright word facing front cameras. |
| Full graceful matrix | BLOCKED | B/C successful X closes above. Complete authorized reconnect and close after correcting stable hotplug, retaining restricted device access. |

## Production Camera Web

| Check | Result | Source, runtime and evidence |
|---|---|---|
| Front main preview and photo | PASS | B c003e9e6 repaired production backend, S5K3J1 14:48:07 0/46b2de65 → 244/0611f051. JPEG SHA256 17bc36a48715048f57c2acc179083ba913919d3b7710671ffb9fe5b434e5eae3. |
| Front auxiliary preview, photo and switch | PASS | B abe71787, 4c502c6f S5K4HA 14:59:41 0/8eda7b2f → 286/df590a45, JPEG eef1ff6db2c0139197493bbfdcc21cf108aab37ef4a70f52fd3b9e4fb75c1a43. GUI switched to S5K3J1 generation 43165 serial 3193 at 15:00:11, 140/9fd2cd31. |
| Independent JPEG mirror setting | PASS | C f8da3bca. Earlier B auxiliary save matched the preview directly (91 vs 3 flipped inliers). Canvas ignored mirror_photo. On C the original JavaScript gave identical pixel arrays for both settings on both B photos. The replacement flipped the full 1080×1920 arrays exactly when required, independently of preview. PWA tests 15/15. |
| Main photo after correction | PASS | C f8da3bca. Home → Camera Web 22:49:04, S5K3J1 0x30a1, generation 236118 serial 21356, 0/efd4a798 → 244/5514158e through active input 21426. JPEG 22:49:10 SHA256 71f7eb898765ebaad9cde8b4c5d62e4b99f1bc136a51244afd6f2391e7d93050. Home STREAMOFF 22:49:36. |
| Auxiliary photo after correction | PASS | C f8da3bca. Next lens from S5K3J1 to S5K4HA 0x48ab, generation 233704 serial 21075, 16/c279ced3 → 209/502fac77 → 1454/06882c85. JPEG 22:48:39 SHA256 def2159285c09f0772cd28463e6f51e93fd632595a2ad7ee124978309330c914. Home STREAMOFF 22:48:48. |
| Preview vs save | PASS | C f8da3bca. Three viewfinder grabs per shutter, grim region 90,114 180×320 at scale 2. Compare grayscale to area-resized JPEG at 360×640. Pearson correlation direct vs horizontally reflected for third grab, main −0.038 vs 0.603, auxiliary −0.077 vs 0.822. All three pairs per role favored reflection. |
| Absolute saved handedness | BLOCKED | C f8da3bca. No legible asymmetric reference in either scene. Relative reflection alone cannot establish physical left and right. |
| Denial, live revoke, retry and recovery | PASS | B abe71787 15:00:25 STREAMOFF and permission revoked UI. Denied retry had no links, stale 381/c4d48465. Restore and Retry delivered 0/d5f7a647 → 119/95019801. B 09b1d8fd, 309086e4 recording revoke dropped both links and discarded output, no partial or control files, STREAMOFF 15:18:15. UI confirmed discard at 15:21:04. |
| Home, close, reopen | PASS | B 5f603546 launcher graceful:recents-close-button at 15:03:09, reopened main 0/99fe6757 → 244/89e87d4a. B 6112b8e0 resumed after role change at generation 86101 serial 8240, 14/095d33c9 → 136/410d2fcd. Home STREAMOFF 15:24:12. |
| Gallery and playback | PASS | B 5f603546 replaced wrong-frame 403 with registered Photos launch 15:03:26. Photos search 20261230T13 showed both JPEGs and WebM, camera-media 200 at 15:03:57. Playback advanced 00:01/00:14 at 15:04:11. No video thumbnail. Independent FFmpeg decode below. |
| Main recording | PASS | B c003e9e6 WebM dfe47978b8c2778720821b255b378d989eda1948f1284d33092bf4d12a2dec15, 14.2 s, 72 decoded VP8 frames at 1080×1920, stereo Opus 48 kHz, 1,363,200 samples, mean −21.8 dB. Low frame rate and visible blocking in this early recording. |
| Auxiliary recording and photo after preview repair | PASS | B 6112b8e0 15:22:55 preview GET 200, one camera link and FL/FR microphone, 193/8fbf2890 → 378/01010c3d. WebM 6c510a811f6c79e4729edc69d3ca46ba9dc37e7c822a34f5ed0e798cec05f546, 17.62 s, 350 decoded VP8 frames 1080×1920, stereo Opus 48 kHz, 1,691,520 samples, mean −21.4 dB. JPEG 15:23:35 SHA256 531f02586fcd0b964b533626dd88d19578988709654e0a18562571ebaea607e1. |
| Main recording after preview and provider changes | PASS | C 6112b8e0, 50edb1f3. 21:30:32 S5K3J1 0/885dfc5a → 360/754fc0ca. During recording 607/1efcb519 → 843/7bc50f3d with physical microphone FL/FR. WebM b1d36cb59d3833046841a3fccf40cea8a3a1ca046fc63070c44969e181f26d78, FFmpeg 274 VP8 1080×1920 frames in 10.1 s, stereo Opus 48 kHz, 969,600 samples, mean −23.8 dB, peak −10.6 dB. |
| Next lens after recording | PASS | C 6112b8e0, 50edb1f3. S5K4HA 0x48ab at 21:31:19, generation 94205 serial 8950, 119/7a04753b → 311/b20aa1cf. Home STREAMOFF 21:31:39, guarded return to front_main generation 95043 serial 9054, STREAMOFF 21:31:48. |
| Source and installed camera code | PASS | C dd9688b5 and f8da3bca [manifest](evidence/m23b-r9/README.md) and exact reproduction of API merge, JS and bridge hashes. |

## Browsers

Each row refers to the [exact stock binaries, candidate and loopback page](evidence/m23b-r9/README.md).
No synthetic inputs, permission overrides, sandbox changes or keyring resets.

| Check | Firefox 157.0.1, 6039a90a / ff893bef | Chrome 157.0.8103.50, dd9688b5 |
|---|---|---|
| Entry | FAIL · R5 stock OnStreamProcess video_capture_pipewire.cc:428 RaceDetected. Two ARM64 builds failed. | BLOCKED · B normal-profile navigation returned HTTP 200 then SIGSEGV in xkb_state_update_mask. With persistent keyboard, B 15:06:21 and C 21:22:02 reached Additional Terms. C normal profile 22:37:30, First Run file 22:38:42, Welcome to Google Chrome and gcr-prompter. Login collection locked on graphical bus, user default alias /. |
| Candidate or production secure context, prompt and enumeration | NOT RUN · [52828975942](https://github.com/illdynamics/nuxel/actions/runs/52828975942) queued at 22:02 UTC, no runner or RPM. Signed rollback plus plugin transaction test passed C 22:54:47 CET. | BLOCKED · owner keyring prompt, then session locked. Server self-check at 22:37:45 excluded along with R7 guest run. |
| getUserMedia, fresh S5K3J1 and S5K4HA identity | NOT RUN · no RPM | NOT RUN · keyring |
| Grant, deny, live revoke, restore and recovery | NOT RUN · no RPM | NOT RUN · keyring |
| Repeated start and stop, prior crash lifecycle | NOT RUN · no RPM | NOT RUN · keyring |
| Clean browser shutdown after video, provider idle and STREAMOFF | NOT RUN · no RPM | NOT RUN · keyring |
| Interrupted test cleanup | NOT RUN · no candidate | FAIL · after relock, SIGTERM to diagnostic main PID 215060 at 23:02:07. Transient unit timed out at 23:02:22. At 23:02:32 no Chrome, crashpad, prompter, test keyboard, loopback listener or unit remained. No successful GUI shutdown claimed. |

## Affected regression

C 50edb1f3 plus 4c502c6f and ea03a04d. One live GTK cycle. Kernel
s5k-cis model lines, role-switch.json generation and serial, pw-link and
provider-verified.json. B confirms the prior GTK photo and earlier sequences.

| Physical path | Result | CET, sensor, generation / serial, frames |
|---|---|---|
| Front main | PASS | 21:19:31 S5K3J1 2-0010 0x30a1, 50715 / 4063, 0/5118ccc6 → 244/919837c8 |
| Front main → Front auxiliary | PASS | 21:19:54 S5K4HA 6-0010 0x48ab, 73277 / 6587, new 105/d2921452. B 15:17:23 3/b6f88dce → 92/0d2e681b. |
| Front auxiliary → rear telephoto | PASS | 21:20:04 S5K3M3 6-002d 0x30d3, 73715 / 6637, 8/2c062e12 → 129/3e7e6d2c |
| Rear ultrawide | PASS | 21:20:15 S5K3P9 1-002d 0x3109, 74158 / 6687, 9/e41cbe0c → 246/c70a5098 |
| Rear main | PASS | 21:20:25 S5K2L4 0-0010 0x20c4, 74603 / 6740, 3/218189f3 → 124/5efe2aa1 |
| Rear main → front main | PASS | 21:20:35 S5K3J1 0x30a1, 75065 / 6788, 132/2a74869a → 376/d6b06089 |
| GTK preview and photo | PASS | B ea03a04d 15:16:22 S5K3J1 0/230be69c → 479/c1e95d6b, JPEG 73f422d3be4bc739ad9cd3b80e4d625c21cf314a60244d60837cb899b7e4eb2e |
| GPU ISP and DMA-BUF | PASS | C 50edb1f3 Mali-G76 Panfrost shader ISP, NV12, 12 RAW DMA-BUF exports with pitches 6208, 4032, 4608, 4032, 3648 in switch order. MemFd negotiated for some consumers. |
| PWA, Gallery, microphone | PASS | B 6112b8e0 preview, decoded stereo WebM and 5f603546 Gallery rows above. C 50edb1f3 main WebM and f8da3bca JPEGs on both roles. Absolute geometry separate. |
| Permissions, global off and recovery | PASS | B/C 50edb1f3 and privacy rows above. |
| Independent consumers | FAIL | Snapshot PASS, COSMIC hotplug FAIL on C as above. |
| Firefox and Chrome | BLOCKED | No candidate RPM, locked graphical session and unresolved Chrome keyring prompt. |
| Live kernel and units | PASS | C since 21:00 no camera warnings during exercises. Only NetworkManager-wait-online failed, no camera-related failed unit. No kernel changes. |
| Entry probe diagnostics | FAIL | B and C boot only. C 20:49:13 gpc1-5 held by 2-0010 and gpc1-4 by 0-0010 caused -22 on 6-0010 and 6-002d. Guarded switching releases conflicting pins. Both sensors physically worked above. IRQ 443 warning refers to ssp-shub-int. |
| Worker cleanup and idle | PASS | C GTK closed 21:20:55. Provider PID 75090 recorded STREAMOFF 21:21:00, stale 498/8dc27a2a, no links or detached ISP. NRestarts 0. |
| Affected offline checks | PASS | dd9688b5 through f8da3bca host permissions 33, PWA 15, wiring 7, capture 1, provider 7, orientation 5, runtime 19, native 3, switch 2. Portal ownership, bridge, frontend, Lua access/relink, JS, shell, actionlint and diff checks clean. Portal provider 12 plus 4 GI skips on Mac, 16/16 against matching C code. |
| Exit on C | PASS | 23:03:12–52, 50edb1f3, f8da3bca, observer db16607c. Approved kernel and runtime, 14/14 current hashes, global policy and six grant/state files byte-identical, XDG host and COSMIC yes, Snapshot no. STREAMOFF 22:49:36, front_main 236118 / 21356, stale 852/467ead04, no links, four suspended CSIS, provider 236091 with supervised runtime and ISP 236136 only, zero restarts. No new camera kernel warnings or failed camera units. Scale 2 restored, session left locked. |

Unchanged R6 endurance retained via R8. Front/front and front/rear 50/50
each, preview 20/20, auxiliary JPEGs 20/20, 619.68 s recording, 14,869
encoded frames, natural stereo and approximately 24.2 FPS auxiliary capture.
No repeat endurance, artistic calibration or power qualification.
