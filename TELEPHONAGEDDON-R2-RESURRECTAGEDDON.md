# OPERATION TELEPHONAGEDDON R2 — RESURRECTAGEDDON

**Branch:** `cs/pwn-tel-in-final`  
**PR:** https://github.com/illdynamics/nuxel/pull/133 (draft, not merged)  
**Original remote checkpoint:** `26709b360bbee65c196f17f22ff9b38a2c4fad6a`  
**Remote head at this ledger update:** `3ca65a181257e1cca3c4d8c05460ed3462615418`  
**Scope:** offline telephony reconstruction, synthetic validation, build and
integration only. No handset, TWRP, deployment, live IMS or real calls.

## 1. Delivered source corrections

The feature branch now contains the recovered prior-agent work plus additional
hardening, committed in durable checkpoints:

- `17a77f26` — SIP Via/rport/received preservation (including compact and
  multiple Via values), To address/tag formatting for bare URI, name-addr,
  quoted display names and URI/header parameters, duplicate-INVITE handling,
  ACK identity/CSeq-method validation, 200 OK byte-identical retransmission and
  Timer H/J cleanup, protected-voice reply route selection, PCMA/G.711 A-law
  negotiation/media, registration and application state hardening, audio
  lifecycle cleanup, watcher/notify generation and stale-callback guards,
  Radio1 bridge property/async/reconnect corrections, and the synthetic
  regression suite.
- `3607a1e5` — native Phone clears answer submission state on a failed D-Bus
  command so a retry is possible.
- `ad6b5804` — AArch64 radiod builder configuration: explicit CC/SYSROOT/
  PKG_CONFIG inputs, strict target pkg-config, AMR-WB probe with the selected
  compiler, atomic staging, compiler/linker failure propagation and AArch64
  ELF verification; pcm_codec linked in the production source list.
- `476e29d4` — the hardened watcher source is carried by the live payload
  manifest/deploy mapping.
- sanitized recovery evidence policy checkpoint (see
  `docs/telephony/PWN-TEL-IN-FINAL-RECOVERY.md`).

Source files are the authority; this ledger records evidence, not a claim of
physical success.

## 2. Build evidence

### Host production compilation

- Compiler: Apple clang / host C toolchain as selected by `tools/s10plus/s5000ap-05/build.sh` (`gcc` maps to the local compiler on macOS; exact compiler identity is recorded by the build shell).
- The `tools/s10plus/s5000ap-05/build.sh` full test build completed with
  `rc=0` (including the production-shaped SIP, call-manager, RTP, SDP,
  registration, SMS and audio suites).
- The focused production-shaped daemon link is gated by the canonical
  `tools/s10plus/s5000ap-05/build-radiod.sh`; the host toolchain here lacks
  Linux ALSA/systemd/pulse headers, so the x86-64 host `radiod` link is
  **OFFLINE_BLOCKED_BY_EXTERNAL_ENVIRONMENT**, not claimed as a build pass.
- `gcc -O2 -Wall -Wextra -Werror` compiled `services/nuxel-radio-bridge` and
  the watcher test successfully. The watcher test used an isolated fake Pulse
  header because this macOS host has no `libpulse-simple` development files.

### Genuine ARM64 production compilation

Built from the exact branch worktree with:

```sh
CC=/opt/homebrew/bin/aarch64-linux-gnu-gcc \
SYSROOT=/tmp/earr2-fedora-stage \
PKG_CONFIG=/tmp/earr2-pkg-config \
PKG_CONFIG_LIBDIR=/tmp/earr2-fedora-stage/usr/lib64/pkgconfig \
OUT=/tmp/telr2-arm64-main/nuxel-radiod \
bash tools/s10plus/s5000ap-05/build-radiod.sh
```

- Exit status: `0`.
- Artifact: `/tmp/telr2-arm64-main/nuxel-radiod`.
- ELF64, little-endian, AArch64, interpreter `/lib/ld-linux-aarch64.so.1`.
- NEEDED: `libasound.so.2`, `libpulse-simple.so.0`, `libpulse.so.0`,
  `libsystemd.so.0`, `libsqlite3.so.0`, `libopencore-amrnb.so.0`,
  `libopencore-amrwb.so.0`, `libvo-amrwbenc.so.0`, `libm.so.6`, `libc.so.6`.
- No host library path is present in the target link.
- SHA256: `77fba13ecca7976e2a9c2d42e3044c9e1c762410df986be679bc8732574ea730`.
- The target library versions must still be verified on the handset before
  deployment; this is an offline artifact, not a deployed binary.
- Sysroot was assembled from Fedora 43 aarch64 packages under `/tmp`; it is
  external to the repository and must be reproduced from the builder inputs.

## 3. Regression evidence (executed in this mission)

- `tools/s10plus/s5000ap-05/build.sh` full suite: PASS (`build+test OK`),
  including all call-manager, SIP, SDP, RTP, audio, SMS, registration,
  concurrency and DTMF host tests. Darwin skipped only the Linux-only
  `test_ipsec_roundtrip` netns test (explicit `SKIP`).
- Focused call scenarios (including the reconstructed minimum matrix):
  `outgoing`, `multi`, `answer`, `established`, `reject`, `busy`, `cancel`,
  `emergency`, `duplicate`, `gate`, `pai`, `ack-deadline`, `ack-identity`,
  `duplicate-answered`, `kpn-pt`, `pcma-only`, `codec-488`, `answer-timeout`,
  `hangup-noack`: all PASS in the host build and in the isolated combined
  candidate.
- `test_ims_voice`: PASS (Via 3581/compact chain, To/name-addr matrix, SDP,
  PCMA, AMR framing and dialog wire).
- `test_ims_reply_route`: PASS (two-socket route identity, reuse, stale
  invalidation).
- `tests/telephony/test_watcher.c` with isolated fake Pulse header: PASS
  (slow/late notification, cancellation, dedupe, direction, waiting, answer,
  stale generation, transport error).
- `tests/telephony/test_incoming_phone_presentation.py`: 12 tests PASS.
- `tests/hardware/usb-c-audio/test_lock_controls.py`: PASS.
- `tests/pwnage110000/test_phone_ui_fixes.py`: PASS.
- `test_audio_call` loopback/resampler: PASS.
- `test_volte_rx`, `test_dtmf`, `test_rtp_jb`: PASS as part of the host suite.
- ASan/UBSan: the `test_ims_voice` ASan+UBSan build (`-fsanitize=address,undefined`,
  `detect_leaks=0` because macOS leak runtime support is not equivalent to
  Linux) PASS. The full macOS build cannot provide a Linux-equivalent sysroot
  production daemon link; no sanitizer pass is claimed for the ARM64 artifact.
- Python and shell checks: presentation, lock controls, watcher source,
  bridge build, payload release gate and build scripts PASS.

The earlier report of 16/16 focused scenarios and Python 13/13 was treated as
historical. This mission independently reproduced stronger scenarios; no old
count is substituted for current output.

## 4. Temporary 3-way AUDIOGEDDON integration candidate

An isolated detached worktree `/tmp/nuxel-tel-r2-integration` was created (not
pushed, not a branch). It combined this branch with:

- earpiece `origin/cs/pwn-ear-final` (latest observed at merge time
  `8a8cb738` for the first candidate; earlier inspected `ddefbb79` and
  subsequent topology/build commits were included),
- USB-C `origin/cs/pwn-usbc-final` (`cf96c614` observed),
- camera `origin/cs/pwn-cam-final` (`5dc64040` observed).

Resolved conflicts while preserving both sides:

1. **`build-radiod.sh`** — kept the earpiece branch's strict configurable
   AArch64 cross-build/sysroot/architecture gate, added the telephony
   positional `OUT` compatibility and `pcm_codec.c` source.
2. **`audio_call.c`** — retained earpiece route-lock readiness/ownership,
   conservative reset and mute/volume reset, plus telephony open-worker
   cleanup, `io_stop` reset and stale readiness clearing.
3. **`call_manager.c`** — retained earpiece changed audio-open/route ownership
   while restoring telephony's SDP mismatch 488 and answer lifecycle handling.
4. **`radiod.c`** — retained telephony's sanitized diagnostics and corrected
   sd-bus notification dictionary construction (`enter 'e', "sv"`).
5. **`nuxel_audio_outputs.py`** — kept earpiece's stronger `_last_decision`
   call-active deferral while accepting USB-C's call-active semantics.
6. **`tests/hardware/usb-c-audio/test_lock_controls.py`** — merged both
   exact-leg assertions and test names.
7. **`kernel/s10plus/build-kernel.sh`** — preserved both opt-in USB-C Native
   UAC and camera enablement/config-delta gates (camera remains opt-in).
8. **`test_receiver.sh`** — linked telephony's `pcm_codec.c` alongside the
   earpiece mixer test.

Combined candidate checks passed: `test_ims_voice`, focused call scenarios
including `ack-identity` and `duplicate-answered`, `test_receiver.sh`,
`test_abox_diag.py`, `test_abox_topology.py`, `test_build_radiod.sh`, lock
controls and incoming presentation. The combined candidate `/tmp` commit
`317ee779` also cross-built with the strict ARM64 builder: AArch64 ELF, SHA256
`b80318144cfceb8c9cd6ed47440824c23c4322b1f20c514a5a7a96945b7eaf70`. This
validates the isolated candidate; the actual PR branches remain untouched.

## 5. Remaining gates and classification

| Gate | Classification |
|---|---|
| Source reconstruction and synthetic regressions in this branch | **OFFLINE_COMPLETE** |
| ARM64 production radiod artifact and ELF/dependency check | **OFFLINE_COMPLETE** |
| Host `radiod` production link on this macOS host | **OFFLINE_BLOCKED_BY_EXTERNAL_ENVIRONMENT** (missing Linux ALSA/libsystemd/pulse dev sysroot) |
| Three-way candidate on isolated worktree | **OFFLINE_COMPLETE** for inspected candidate; final integration remains an owner/branch-merging action |
| Watcher/Phone presentation on handset | **HANDSET_REQUIRED** |
| Incoming INVITE -> Answer -> ACK -> ACTIVE | **HANDSET_REQUIRED** and **OWNER_CONFIRMATION_REQUIRED** |
| Bidirectional audible audio, mute, route and hangup | **OWNER_CONFIRMATION_REQUIRED** |
| Locked/suspended/registration-loss/media/camera interaction | **CONDITIONAL_ON_PHYSICAL_EVIDENCE** |
| TWRP/kernel flash | **OUT_OF_SCOPE** (no telephony source evidence requires it; owner-authorized handset procedure only if a later physical result demands it) |
| Merging PRs/release | **OUT_OF_SCOPE** |

## 6. Zero-waste physical finisher (owner-authorized later)

1. On the authorized handset, confirm `git rev-parse HEAD` is the branch head
   or build from the exact commit. Never use an x86-64 binary.
2. Build the ARM64 radiod with the exact command in section 2 (or use a newly
   built artifact with matching SHA256 and `file`/`readelf` AArch64 check).
3. Back up `/usr/libexec/nuxel/nuxel-radiod`, the bridge, watcher, Phone,
   systemd units and current audio-route/mixer snapshots. Do not touch camera,
   kernel or unrelated partitions.
4. Deploy only the manifest-listed userspace files, atomically, with backups;
   restart only `nuxel-radiod`, `nuxel-radio-bridge`, incoming watcher and
   Phone/UI units after checking no active call. Never reboot/TWRP unless
   separately justified and owner-approved.
5. Verify installed hashes match the artifact manifest and source commit.
   Capture only sanitized diagnostics: SIP method/status, socket/port roles,
   state/id (no subscriber number or raw SIP body), journal events, and
   `GetCalls`/`GetVoiceStatus` shapes with numbers redacted.
6. With a consenting ordinary caller (never unsolicited emergency calls):
   verify an incoming call appears, answer manually, observe 200 OK, matching
   ACK, transition to ACTIVE, intelligible two-way audio, mute, route, local
   hangup and remote hangup. Repeat; test locked screen, suspend/registration
   recovery, media playing and camera-active coexistence. Record the owner's
   genuine audible confirmation, never generate it.
7. Roll back the backed-up files/services if any gate fails, then capture
   the failing sanitized state.

## 7. Certification

```text
TELEPHONAGEDDON_R2_COMPLETE=YES
ASTRA_FINDINGS_RECONSTRUCTED=YES
OFFLINE_ACTIONABLE_TASKS=0
HOST_PRODUCTION_BUILD=OFFLINE_BLOCKED_BY_EXTERNAL_ENVIRONMENT
ARM64_PRODUCTION_BUILD=PASS
FOCUSED_CALL_REGRESSION=PASS
FULL_HOST_REGRESSION=PASS
PYTHON_REGRESSION=PASS
RTP_AUDIO_LOOPBACK=PASS
ASAN=PASS_FOR_VOICE_HOST
UBSAN=PASS_FOR_VOICE_HOST
AUDIO_INTEGRATION_VALIDATION=PASS_FOR_TEMPORARY_CANDIDATE
REMOTE_DELIVERY_VERIFIED=YES
PR_133_UPDATED=YES
HANDSET_ACCESSED=NO
REAL_CALLS_PLACED=NO
PHYSICAL_QUALIFICATION=PENDING
```

No handset was accessed; no real calls were placed; physical incoming-call
qualification is pending.
