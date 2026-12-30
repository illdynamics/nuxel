# M23B R9 build and runtime manifest

2026-12-30 CET · SM-G975F beyond2lte rev26 · cs/pwn-cam-m23.
[Acceptance rows](../../mission23b-r9-final-acceptance.md) use the identifiers below.
Owner HEAD 426062e1 directly follows 1c0a4cb1. R8 history retained.
No media, credentials or application decisions are bundled.

## Handset

All observed boots ran 4.14.253-g73727632c863-dirty #2. The boot ID changed
between sessions. No reboot, flash or kernel replacement initiated here.

| ID | Boot |
|---|---|
| A | c39a3506-d40b-4632-832e-36a56d028812 |
| B | d3a24ab8-053b-408b-97c6-3a81624ec7be |
| C | 1b38090c-cfdf-412d-8529-3ed6101d1bcf |

PASS · verify_loaded in /usr/lib/nuxel/nuxel-camera-runtime checked kernel,
config, overlay, four modules and five sensor artifacts. Approved manifest
/etc/nuxel/camera/runtime-approved.json SHA256
852fd36f2ca86a6a411aa5ef96287f8f8d94742e44101cc634b3d8a968c392d1.
Global production camera.json unblocked, SHA256
8be2e3e586db36cb81c88df5c35f08f0ddebb1710375152ff3aa68a366684f97.
At C 21:21:07 the grant and state copies for CameraPWA, Snapshot and COSMIC
matched all six /root/m23b-r8 originals via cmp. XDG devices/camera host yes,
Snapshot no, COSMIC yes. Only the normal supervised runtime and ISP remained.

Collect a read-only observation with
`ssh nux 'python3 -' < docs/camera/evidence/m23b-r9/observe.py`.
Each peer lists the source serial, consumer name, consumer serial and link
state. Require the current generation, matching owner, role and source
serial, physical model, active peer and advancing sequence and hash alongside
the app output. Confirm teardown with the provider journal. For example,
at C 23:00:16 and 23:00:26 front_main 236118 / 21356 retained the same
852/467ead04 marker from before STREAMOFF at 22:49:36. Its age increased
from 646037 to 655396 ms, with zero peers and four suspended receivers.

### Installed files

Paths relative to /usr. SHA256 measured on C. Later rows supersede earlier copies. Source is the named commit
or its retained predecessor. See [R8](../m23b-r8/README.md) for preimages.

| Source | File | SHA256 |
|---|---|---|
| c003e9e6, 309086e4 | lib/nuxel/nuxel-permissions/nuxel-permd.py | bbc1c252350fc532329d2f03d289ccd608426436567a6814791d7c81eb86b20d |
| 309086e4 merged CLI | bin/nuxel-permd.py | 0e82529f6708a3c7e8c6189b6d692f222a4748fbae653186f9194d3c93319e50 |
| 3bb0ba39, ea03a04d | share/wireplumber/scripts/client/access-portal.lua | a3ec746f182d3539eab09ab402b8667d2e813f3a84d8311b7b3f55258b6dedd5 |
| 3bb0ba39 | share/wireplumber/scripts/linking/find-explicit-target.lua | 8faf5fbc08c1057ecb4d2dc451e9258e119cc5a5b3d903513c5776f7e7337c4c |
| 4c502c6f | lib/nuxel/nuxel-camera-switch-role | a2baad03faac2c14353358fe194ba81826e28c143c1228277dc52af566ab8c03 |
| 50edb1f3 | lib/nuxel/nuxel-camera-runtime | cff6551f713f25b185d6c5ec578993824b3df2454fd1e7275e37e75e682b7b78 |
| 50edb1f3 | libexec/nuxel/nuxel_camera_provider.py | 15bcbbc01c2a962fdf3559ea40dd817c9f45c6b202e4ca401647b0e38aff02b1 |
| ea03a04d merged GTK | lib/nuxel/nuxel-camera-native/nuxel_camera_native.py | 70fd06eae5ee1c5cbd0ce6c3d95078c719f73c639f226327d06741197bea42f9 |
| abe71787 | lib/nuxel/nuxel-bridge/bridge.py | 62b171d8e505b13bfb4ad9c57871c666a05dd8b4032985a067b8e0e1bd578065 |
| f1a1f19c, abe71787, 09b1d8fd, 6112b8e0 merged API | lib/nuxel/nuxel-bridge/api.py | cd383ecc5d025a0ef1cf9ee46f7e5733e5a504eef00d940f5f6a6c6dad38acd7 |
| R8 retained | libexec/nuxel/nuxel-camera-preview-stream.py | 994ebde20b954ccf717c22b1643e79709aadc3fba561d97328bc698edf89afbc |
| 6112b8e0 | share/nuxel/pwa/nuxel-apps/camera-gallery/js/camera.js | 61fb0a3398a9738189096e570675733e838c645d6186f217146d4e7914548918 |
| 6112b8e0 | share/nuxel/pwa/nuxel-apps/camera-gallery/index.html | 91d546be0efc4e5f5e3ec520ed3f3f463acd68ff8cc29e5a35ec16682b68c315 |
| f8da3bca | share/nuxel/pwa/nuxel-apps/camera-gallery/js/camera.js | 08583ff723e411e20afb3067cff7d28b033696942e2258bc8e85c55f4dbb0387 |
| f8da3bca | share/nuxel/pwa/nuxel-apps/camera-gallery/index.html | a7292a80b0486819636070f81a1a87e0c42276010de810326315b2ae1cf5ad80 |
| 5f603546 | share/nuxel/pwa/nuxel-apps/camera-gallery/css/camera.css | 8bef2afd42dd9c2cded273fe789663e5b94183e15402317e5b82c8a1ac961def |

PASS · camera merge reproduction at dd9688b5. Run from repository root with
full history. Copy /root/m23b-r9/pwa/api.py.orig and /root/m23b-r9/native.orig
and the two installed files by basename into a private snapshot directory.
Run `python3 docs/camera/evidence/m23b-r9/verify-runtime.py "$snapshot"`.
Use merge-cli.py with /root/m23b-r9/cli-before-revoke.py and a scratch output
path and compare against bin/nuxel-permd.py. The CLI keeps legacy non-camera
revoke behavior. API source SHA256
78e03d31cf8e745431c108bd1014885959c69051e6886dc2d3dd895888c28150.
The R8 API base preserves hardware management, lock controls, recorder
authorization, WAV and media path guards. The installed bridge and web assets
match source. GTK source SHA256
17e64f00f45ee7862a1d9cb60651132cfde29343a612226fe68ab068df7dcfea.
Only portal and stream lifecycle hunks went into the installed R8 GTK app.
Its older mode, preferences, mirror and role UI remain. Tests here cover that
installed variant. No blanket whole-file or undeployed UI qualification.

At 22:33 on C the 14 entry files matched, including the two 6112b8e0
web files. Reproduced API, GTK and CLI merges from the original bases.
At 22:46:30 both preimages were checked again, backed up under
`/root/m23b-r9/photo/` and replaced atomically per file with f8da3bca.
Verified matching hashes and relaunched Camera Web from Home.
The offline pixel comparison used the two 14:48 and 14:59 PWA JPEGs,
Chrome canvas with willReadFrequently, the bundled preference resolver
and all four preview/photo choices. The two new physical photos and
limitations are in the [matrix](../../mission23b-r9-final-acceptance.md).

### Applications

* Snapshot 51.0 stable ea4d2863b3936e46ae3706adedbf5bf5f02e6be2ec9b68e65c0fc97f567994fe.
  COSMIC 1.12.0 stable c290b236dd354eb6db1e76830578d545df152d78448e7261eafc44f86d00a906.
  System Flathub apps, launched with `--nodevice=all --device=dri`.
* Chrome 157.0.8103.50-1.aarch64 /opt/google/chrome/chrome SHA256
  65eab00291754ed6202768bef157dde14215c5dd4ea2e48d7a0738706ad0e388.
  Earlier loopback page dd9688b5 SHA256
  2b666aaa1a827df724257eb2c7057f7cd8984c6b64faf54f66ee97ba1ee2155f.
  [Updated browser page](webrtc.html) SHA256
  7fd695ec20a8490a6c426922a8d1300254c6e4290cbaae395c0285f2bd1b7a6c.
  Serve only that file at http://127.0.0.1:18743/ on the handset.
  For each live role record two changing presented counts, media times and
  decoded 64×64 RGBA SHA256 prefixes. Correlate with visible movement,
  active peer, kernel model and advancing provider hashes. Raw and decoded
  hashes cover different pixels. Stop tracks and server after testing.
  Host-only check on sandboxed Chrome 159.0.8154.113 verified loopback
  secure context and enumeration. On an existing physical R6 Snapshot JPEG
  (e1211aa1…), the helper agreed with Python hashlib (5d7a2dd78abfa605)
  and cleared the canvas. No video track opened. Handset WebRTC still pending.
* Fedora firefox-157.0.1-1.fc43.aarch64 /usr/lib64/firefox/libxul.so SHA256
  690a871da5b99163bf0f3d48b4f84ee848212b1477b3c5a55ef1f1394ade4338.
  [R8 rollback](../m23b-r8/README.md) retained under /root/m23b-r8, RPM SHA256
  c29695e35d7a6ee97ccc63886437321c313c7d9625ec7ca8a60e129f959eefc0.
  rpmkeys verified Fedora key C6E7F081CF80E13146676E88829B606631645531 and
  payload and header digests. Preserved /root/m23b-r5/ff-core.zst.
  Core SHA256 4b943cb50290874b5367e0a75aa29591cda9fcc7bf7b1703ab0db9db8d749a13.

**Rollback transaction on C.** At 22:54:13 the stock RPM alone failed its
transaction test. With openh264-2.6.0-2.fc43.aarch64 present, Firefox
requires mozilla-openh264 >= 2.1.1. Staged
[mozilla-openh264-2.6.0-2.fc43.aarch64](https://codecs.fedoraproject.org/openh264/43/aarch64/Packages/m/mozilla-openh264-2.6.0-2.fc43.aarch64.rpm)
under `/root/m23b-r9/firefox/` via fedora-cisco-openh264. SHA256
5a70e8a72700da7682c10df130ed5172c81fc575c5c08d15d7ebf95eb826b3ae.
Both Fedora signatures and payloads verified with `rpmkeys -Kv`.
`rpm -U --test --replacepkgs "$rollback" "$plugin"` passed at 22:54:47.
No package installed. Include the plugin in the candidate transaction
test if still missing. Retest rollback with the candidate installed.

## Candidate builds

Use [Firefox workflow](../../../../.github/workflows/m23b-firefox.yml) and
[build.sh](build.sh) on native ubuntu-24.04-arm in Fedora 43. The workflow
supports manual dispatch and an explicit branch push marker when the recipe
changes before registration on the default branch. No release or tag.
[Dist-git](https://src.fedoraproject.org/rpms/firefox/tree/1465e7dfc36e96ec3825c12f3dbed41c426e080d)
157.0.1-1.fc43, SHA512 lookaside sources, 6039a90a spec patch and R7 listener
patch checked with zero fuzz. Patched pipewire.cc SHA256
04b8b7d29cf6fb9672f25b5dac55ca481335a28403a0cb8a7992093102c1f71b.
The race checker stays enabled. Candidate RPMs are local builds without
Fedora signatures. Check commit, artifact SHA256SUMS, actual metadata,
requires and rpm upgrade transaction test before any installation.

| Source and Actions log | Result | Observation |
|---|---|---|
| [e8a70a53](https://github.com/illdynamics/nuxel/actions/runs/52755268305) | FAIL | Cargo 1.100 lock mismatch with Fedora vendored anyhow. Pipeline masked failure. No RPM. |
| [db8f112f](https://github.com/illdynamics/nuxel/actions/runs/52756186573) | FAIL | Signed Koji Rust 1.98.1, pipefail and artifact guard. SIGKILL in single-unit gkrust after 89 min, missing libxul. Build log SHA256 a93a549d1be4307bc41698e19af8440a29b8cb357f4fb8cd352d0599ceaeaa39. |
| [ff893bef](https://github.com/illdynamics/nuxel/actions/runs/52828975942) | BLOCKED | 24 GiB runner swap, cgroup diagnostics, propagate mach status. Waiting for ARM64 assignment. |
| [1fe3c96b](https://github.com/illdynamics/nuxel/actions/runs/52831998720) | BLOCKED | Superseded while queued. No artifact. |
| [c6484af8](https://github.com/illdynamics/nuxel/actions/runs/52833503178) | BLOCKED | Separate COSMIC test branch, ubuntu-26.04-arm, verified patch postimage. Awaiting runner. |

Second runner had 113 GiB free after SDK cleanup, 109 GiB after dependencies.
Lowest sampled free space 98,983,817,216 bytes, measured consumption
21,602,279,424 bytes through failure. Final peak unknown. Fedora image digest
sha256:f01112b9a1f1d0504ad962d9adfa401425033f8ab067e0a821904ebdde5b8ca5.
The retry preserves compiler settings and removes the status-masking pipe
in the spec. Logs, package list, toolchain hashes and storage samples are
in each run's artifact when produced.

[cosmic-build.sh](cosmic-build.sh) uses Flathub adad094191f6c5e0c29c6ca34e775b4ed0809616,
[upstream v1.12.0](https://github.com/cosmic-ext-orbit/cosmic-ext-camera/blob/2647ea3e58052b3fa38fd152ac5def39b59ab53b/src/app/mod.rs#L1363-L1386)
and [hotplug patch](cosmic-hotplug.patch) SHA256
0aa0688f42d6fa23432e25cedfccc6f58ad7746aa7265c71fa1b6e8993e7f4d1.
Only directly enumerated devices require visible V4L2 paths. Recheck
authorized PipeWire hotplug, revocation and exit before accepting a candidate.

### Local COSMIC build on 30 December

Both Actions jobs still had null runner IDs at 21:56 UTC during the
[assignment incident](https://stspg.io/8nth7qgx66br). Built c6484af8 locally
on Fedora Cloud Base Generic 43-1.6 aarch64, image SHA256
66031aea9ec61e6d0d5bba12b9454e80ca94e8a79c913d37ded4c60311705b8b.
Used cosmic-build.sh through dependency and source download. After a
rofiles-fuse failure, kept all work on one 9 GiB tmpfs and resumed with
`dbus-run-session -- flatpak-builder --disable-rofiles-fuse --disable-download --user --repo=repo --default-branch=m23b-r9 --jobs=3 build io.github.cosmic_utils.camera.yml`.
Same bundle and checksum commands. No runtime sandbox change. Builder
1.4.12, Cosmic.BaseApp 5a5f5541eb0f, SDK 26.08 c97f9dacf1df,
Rust 0002a00855ac, LLVM 92292d06ff5e, Platform c7ee145b703a.

| Local artifact | SHA256 or OSTree revision |
|---|---|
| Generated manifest | 5ff53bb855a330d7b95ebf5947466a75ab93632ddc3b6bad3113f644bbdbe302 |
| Patched src/app/mod.rs | 927714fd2a97a3f5a6d2f0096946beb49fc5abe7b46242e17826b150cc6340c4 |
| Build log build5.log | 29f334a204fadad1cdd3ad825cbbe794cfba2991c7aa80fdd28a02d539294d32 |
| Dependencies | df6c87968b7ce7cd64a7a60f6fcacc412e211f5a0b48d2beffc26d47d875f661 |
| Bundle | 140d0af70587f4e6280eba6f1491df5b92d6f6e7db2306b13bb49da4846faf78 |
| m23b-r9 ref | 77670cff748dc25814714a89a19a22e97f104544185fe18f450e0541ea4922f8 |
| Installed bin/camera | 7e77585ddf60670586b42073a7711c853a192c7c0b8abdfe2a635c9eb5630769 |

Verified with fetch-candidate.py's verify_files and handset sha256sum.
Private build cache on the Mac at `~/Library/Caches/nuxel/m23b-r9/cosmic-77670cff/`.
C 22:57 user bundle install and binary comparison passed. At 22:58:54
a non-graphical shell in the Flatpak confirmed the same executable hash,
48 ldd rows with none missing, only DRI and no video, media or v4l-subdev
nodes. System stable c290b236dd35 unchanged. Physical results are
tracked separately in the acceptance rows. Removed the test ref and
staging files at 23:02:44–46 after the session relocked. The cached
bundle remains available for an unlocked retest.

### Artifact verification

After successful builds, use Python 3.11+ and authenticated gh from the
repository root with fresh output directories. Check the reviewed commit
against the run, including any subsequent rebuilds.

```sh
fetch=docs/camera/evidence/m23b-r9/fetch-candidate.py
python3 "$fetch" firefox 52828975942 ff893bef "$scratch/firefox"
python3 "$fetch" cosmic 52833503178 c6484af8 "$scratch/cosmic"
```

[fetch-candidate.py](fetch-candidate.py) checks run identity, Actions ZIP
digest, independently pinned inputs and complete package checksums. No
automatic installation. The first green Firefox run was rejected for
unexpected spec content. The failed second run and queued retry were also
rejected. The independent ZIP SHA256 on the second run matched Actions
5689b0f9f47378fcac373ef85dedc565ca54832384c7f346fec800de84fea47d.
No successful Actions retrieval of an installable candidate yet.

### C exit verification

At 23:03:12–52 on C, verify_loaded and sha256sum checked the approved
kernel and runtime and all 14 latest files above, including both f8da3bca
assets. Global policy matched /root/m23b-r9/original-camera.json and six
application files matched the R8 originals. XDG decisions unchanged.
Only the existing NetworkManager-wait-online failure remained. No test
browser, loopback listener on 18743 or temporary client remained.

The zero-byte camera-capture.active file dates from 22:48:54, when
50edb1f3 started the native engine. The supervisor retains it until
engine exit. ISP 236136 retained fd 34 on video2 after idle STREAMOFF
at 22:49:36. The receiver states, links, frame age and journal distinguish
this supervised idle state from live capture. No marker was removed by hand.
