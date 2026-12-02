# Discovery record (read-only, 2026-11-30T02:12:01Z)

## Repo
- HEAD: 6ea9806af8bb590dc22773f03e6e1f687e3841a3 (v0.9.5-beta — SMS final acceptance, SIM import/sync, contact names, VoLTE roadmap (#60))
- Remotes: origin	https://github.com/illdynamics/nuxel.git (fetch) origin	https://github.com/illdynamics/nuxel.git (push) 
- Branch: main

## Candidate source trees
- work/radio : 90 files (work/radio radiod.c     5592 lines; nexus-src radiod.c     5645)
- work/nexus-src/tools/s10plus/s5000ap-05 : 182 files (work/radio radiod.c     5592 lines; nexus-src radiod.c     5645)
- tools/s10plus/s5000ap-05 : 103 files (work/radio radiod.c     5592 lines; nexus-src radiod.c     5645)
- .tmp-emu/wenv/tools/s10plus/s5000ap-05 : 185 files (work/radio radiod.c     5592 lines; nexus-src radiod.c     5645)

## Branch candidates (git tracked)
- main @ 6ea9806a : 0 tracked files under tools/s10plus/s5000ap-05
- volte/physical-integration-20261128 @ 4062289a : 187 tracked files under tools/s10plus/s5000ap-05
- volte/voice-engine-20261128 @ 215393a5 : 185 tracked files under tools/s10plus/s5000ap-05
- cs/mob-round35-stage06 @ 1667daf4 : 156 tracked files under tools/s10plus/s5000ap-05
- cs/mob @ b2753b92 : 43 tracked files under tools/s10plus/s5000ap-05

## Dev vs branch drift (selected)
- radiod.c : DIFFERENT
- audio_call.c : DIFFERENT
- audio_call.h : DIFFERENT
- call_manager.c : DIFFERENT
- call_manager.h : DIFFERENT
- ims_security.c : DIFFERENT
- ims_security.h : DIFFERENT
- ims_sip_tr.c : DIFFERENT
- rtp_media.c : DIFFERENT

## Runtime observations (read-only SSH, device clock; not inferred from repo)
- uname -r: 4.14.253-gf7194c1d15ed-dirty
- /etc/os-release reports NAME=Windows 10 ID=windows (anomalous; do not treat as distro provenance evidence)
- nuxel-radiod.service active; MainPID 63221; exe -> /newroot/usr/libexec/nuxel/nuxel-radiod
- installed exe sha256 633abe829c2178448580b477c2e1b5eaeaa39a042351011653b9ee868276bbd7
- ExecStart argv: /usr/libexec/nuxel/nuxel-radiod --write-enable --arm-data-path
- only /dev/umts_ipc0 held open (pid 63221 fd 8); /dev/umts_boot0 not held at observation time
- /dev/umts_* present: boot0 ipc0 ipc1 rfs0 cass csd dm0 ramdump0 router
- nuxel-cpbootd-production.service active (MainPID 0 at sample; Type=oneshot likely)
- radiod drop-ins: 05-production-boot.conf (Requires cp bootd), 10-data-path.conf (ExecStart= override) -> effective argv differs from unit file
- rmnet0..7 present DOWN; only WAN egress is nuxclat via usb0/zt; observed test traffic must not be attributed to LTE

## Firmware / kernel provenance
- Kernel pinned downstream: Linux4/android_kernel_samsung_exynos9820 @ f7194c1d15eded1c2a1a4dc63825b26103435cc0 (4.14.253). Inherited Samsung modem_v1, not new work.
- No proprietary CP firmware, EFS/NV images or Samsung blobs to be extracted or redistributed.

## License observations
- Repo root LICENSE: MIT, Copyright (c) 2026 RikkeTik (https://rikketik.dev) — applies to repository as published by owner, not automatically to third-party/kernel code.
- All work/radio/src C sources sampled carry SPDX-License-Identifier: GPL-2.0-only (radiod, sipc5_fmt, rfs_policy, ims_*, rtp_media, audio_call).
- sipc5_fmt.c documents transcription of pinned kernel inline helpers; GPL-2.0-only appropriate.

## Missing referenced artifact
- ./nuxel-audio-telephony-final-polish.md is NOT present in the checkout (searched /Users/wicked/x depth 3).
  Volte continuity evidence survived in volte-report.md + prompts/*.log; final-polish evidence only has UI probe logs (no RX/RTP counters).
  Treated as UNRESOLVED GATE: referenced mission document absent.

## Latest verifiable acceptance evidence in repo (owner-supplied, not re-tested)
- volte-report.md + branch evidence: outgoing 1200 ACTIVE, SIP 100/200, RtpTx=200, RtpRx=0, Playback=0, owner heard beeps of unconfirmed origin.
- No bidirectional speech / RX counters / playback frames / decoded playback / post-call restoration / post-reboot persisted Recents in accessible evidence.
- Therefore full conversational VoLTE is NOT verified; inbound calls / inbound SMS / emergency / 6.x NOT TESTED.
