# OPERATION EARAGEDDON R2 — NSRC0 DUPLEX EXTERMINATOR

**Branch:** `cs/pwn-ear-final`  
**PR:** https://github.com/illdynamics/nuxel/pull/132 (draft; not merged)  
**Remote baseline at start:** `ddefbb79bf9bd45417eb7008dd1e0c416c15af7f`  
**R2 source checkpoints:** `8d1dee2e` (build/D-Bus/handset fixes), `ca3a3fa4` (topology and diagnostic harness), `6dd9b95e` (handoff and volume verification), `49316670` (readiness ownership during live calls), `8a8cb738` (GNOME Calls snapshot reconciliation).

**Progress:** original overall estimate 75%; previous AUDIOGEDDON estimate 87%; independently justified R2 offline estimate 96% (all actionable offline gates addressed; physical qualification remains). This is not a physical acoustic or production-readiness claim.

## 1. Scope and safety

This work was performed on `cs/pwn-ear-final` only. The handset was not contacted, accessed, changed, rebooted or flashed. No calls, IMS experiments, TWRP, deployments, service restarts or physical audio tests were performed. Other mission branches were inspected read-only. No credentials or subscriber data are included.

## 2. ARM64 radiod build

`tools/s10plus/s5000ap-05/build-radiod.sh` now:

- accepts `CC`, `SYSROOT`, `PKG_CONFIG`, `PKG_CONFIG_LIBDIR`, `PKG_CONFIG_PATH` and `OUT`;
- uses `--sysroot` for the selected compiler and asks target pkg-config for ALSA, PulseAudio, systemd and SQLite flags;
- probes the AMR-WB encoder with the selected compiler;
- compiles into a private staging directory before publishing;
- removes a stale output on architecture failure and propagates compiler/linker failure;
- rejects non-aarch64 compilers and non-AArch64 ELF artifacts;
- keeps the native `gcc` invocation compatible when no overrides are supplied.

A real cross-compile was performed with `aarch64-linux-gnu-gcc` 15.2 and a target-only Fedora 43 aarch64 sysroot assembled from the signed Fedora 43 package set (ALSA, PulseAudio, systemd, SQLite, OpenCORE AMR NB/WB, vo-amrwbenc and their headers/libraries). The production source linked successfully. Verification:

- ELF class: ELF64; machine: AArch64; interpreter: `/lib/ld-linux-aarch64.so.1`.
- NEEDED: `libsystemd.so.0`, `libsqlite3.so.0`, `libm.so.6`, `libasound.so.2`, `libpulse-simple.so.0`, `libpulse.so.0`, `libopencore-amrnb.so.0`, `libopencore-amrwb.so.0`, `libvo-amrwbenc.so.0`, `libc.so.6`.
- No host library is listed; the target sysroot supplied every link input.
- The isolated build was repeated with equivalent source and toolchain inputs; the final recorded artifact SHA256 is `449c70032713d92cac303febba42bb1eb18211d03269e732c691b2511f2c84cb` (a prior repeat: `149f03017c8f1606b0871278248dcf0b6ad6a090194b4a09964dbb4505a0182f`; link metadata varied, so the build is not byte-reproducible across all transient link metadata).
- The `libpulse-simple`/`libpulse` split and target `.so` dependencies are why the cross build uses both pkg-config packages.
- Build command is embedded in the script header; the one-off sysroot was assembled outside the worktree from Fedora 43 `Everything/aarch64` RPMs and is not checked in.

This verifies a genuine ARM64 binary and dependencies. It does not prove that the device has those exact library versions, nor does it authorize deployment. Never deploy the historical x86-64 diagnostic binary.

## 3. Source-backed ABOX topology

Authoritative files are preserved under `docs/ear-archive/` with hashes. The Samsung snapshot in the local audio reference and the public LineageOS `android_kernel_samsung_exynos9820` snapshot (commit `a412cfaf86b980ce35cae96a35f678c8ea551575`) were byte-identical for `abox_cmpnt_v20.c`, `exynos9820-beyond2lte_common.dtsi` and `beyond_madera.c`.

### Confirmed definitions

- Device tree: UAIF0 is I2S to CS47L93 (`&cs47l93`); UAIF1 is DSP_A with bitclock inversion to `cs35l40_l` and `cs35l40_r`; NSRC0 and NSRC1 are CPU DAI nodes under the beyond2lte ABOX sound card (`exynos9820-beyond2lte_common.dtsi` lines around 491–610).
- ABOX v2 mux vocabulary: `nsrcx_texts[]` is `RESERVED`, `SIFS0..4`, `RESERVED`, `RESERVED`, `UAIF0..3`; the enum values are 0–11, so UAIF0 is 8 and UAIF1 is 9. NSRC0/NSRC1 are DAPM muxes with UAIF0/UAIF1/UAIF2/UAIF3 and SIFS0–SIFS4 branches (`abox_cmpnt_v20.c` 3427–3466 and 3968–4054).
- SPUM capture chain: `SPUM ASRC1 -> NSRC0`, `SPUM ASRC2 -> NSRC1`; SIFM0 takes SPUM ASRC1, SIFM1 takes SPUM ASRC2; SIFM0 and SIFM1 are both selectable inputs of WDMA capture (`abox_cmpnt_v20.c` 4061–4087 and 5009–5018).
- Playback chain: WDMA/RDMA route tables and DAPM connect RDMA playback to SPUS inputs, SPUS ASRC then SPUS OUT, SIFS1 then UAIF1, and the receiver/speaker amplifier feed. The live route keeps `RDMA1 -> SPUS IN1 -> SPUS OUT1 -> SIFS1 -> UAIF1 -> SPKDAT1` (`abox_cmpnt_v20.c` 3753–3783, 3850–3928, 4945–4947; `audio_call.c` route_apply).
- Capture path currently used at boot is `CS47L93 UAIF0 -> NSRC0 -> SPUM ASRC1 -> SIFM0 -> WDMA1` (`services/nuxel-s10/bin/nuxel-mic-route.sh` 90–95). The runtime API adds the DAPM switch semantics for UAIF0 CAP and WDMA capture; an enum write alone is not a full route proof.

### Alternative candidates investigated

| Candidate | Source status | Conflict / decision |
|---|---|---|
| Keep NSRC0=UAIF1 for receiver and move microphone to **NSRC1 -> UAIF0 -> SPUM ASRC2 -> SIFM1 -> WDMA1** | Source enum and DAPM routes are present; NSRC1 is a separate mux, DSP_A/UAIF0 are distinct. | **Not physically verified.** The default remains unchanged. An opt-in `NUXEL_NSRC0_DUPLEX_CANDIDATE=1` path verifies `NSRC1=8`, `SIFM1=0`, `WDMA1_EN=1` and fails closed/rolls back when any readback fails. The target `.kcontrol` enums for SIFM1/NSRC1 must be confirmed live; no register write is guessed. |
| Move receiver feedback to NSRC1 or another NSRC while microphone uses NSRC0 | Generic NSRC1..6 DAPM vocabulary exists, but the amplifier/receiver feedback path was observed on NSRC0=UAIF1 and there is no beyond2lte source proof that 1–6 connect the class-D protection loop. | **Unsupported for production; unsafe to enable.** Do not rely on the generic mux table for a protection/feedback route. |
| Use RSRC/ASRC0/RECP, SIFS input, or an alternate SIFM/WDMA input | RSRC0/1 and RECP paths exist in the generic graph; no receiver-feedback evidence or beyond2lte qualification. | **Rejected offline.** No alternate protection path was proven; no code was added. |
| Combine both microphones or time-slice NSRC0 | No firmware or DAPM support proven; time-slicing creates lost samples and a race. | **Unsafe / rejected.** |
| Disable protection/boost or raw I2C register writes | No source-level safe basis; prior receiver work explicitly keeps the conservative gain and class-D protection. | **Unsafe / rejected.** |

The candidate is deliberately opt-in and unqualified. Do not claim simultaneous receiver playout plus microphone capture until an owner, on the handset, demonstrates both directions acoustically and with diagnostic snapshots.

## 4. Diagnostic harness

`tools/s10plus/s5000ap-05/diagnostics/nuxel-abox-diag` is a passive collector. It reads the confirmed beyondmadera card, relevant mixer controls/enums, PCM `info/status/hw_params`, DAPM/debugfs and ABOX state, state markers and bounded radiod/audio-route journal matching. It never writes a mixer control, places a call, records audio, restarts a service or collects credentials.

Fixture tests are in `tools/s10plus/s5000ap-05/tests/test_abox_diag.py` (3 passed). The collector has not been executed on the handset. Compare these labels:

1. `speaker-duplex`
2. `receiver`
3. `receiver-mic`
4. any source-supported alternative route, only after choosing it
5. `idle-after-call`

## 5. Receiver and D-Bus correctness changes

- `audio_call.c` keeps the known-good receiver values (NSRC0=9, Left AMP gain 4 / digital volume 789, right isolated, conservative initial volume 20%) and adds the default-off opt-in NSRC1 candidate with readback-verified rollback.
- `nuxel-audio-route.sh`, soundd and `nuxel_audio_outputs.py` now treat a marker with a dead owner PID as stale and a live marker as call ownership, preventing multimedia/USB route repair during a call.
- The HTTP bridge's `CallSetAudioRoute` publishes success only after `GetVoiceStatus` confirms `audio_route` and `audio_route_verified=true`; `CallSetVolume` is exposed through the API and bridge after a verified active call.
- The native radio bridge allowlist and the native phone radio client recognize `SetCallVolume`.
- `nuxel-callaudio-bridge.py` rejects unknown properties instead of returning a fabricated `255` and continues to derive speaker state from readback.

## 6. Regression and packaging evidence

- `python3 -m unittest discover -s tools/telephony/audio-acceptance -p 'test_*.py'`: 6 passed.
- `tools/s10plus/s5000ap-05/tests/test_build_radiod.sh`: passed (wrong architecture/missing pkg-config fail closed).
- `tools/s10plus/s5000ap-05/tests/test_receiver.sh`: passed (mock card, controls, readback, failure injection, lock contention, absent card).
- `tools/s10plus/s5000ap-05/tests/test_abox_diag.py`: 3 passed; `test_abox_topology.py`: 5 passed.
- Shell/Python syntax checks passed for changed scripts; `git diff --check` passed.
- Host bridge module logic was exercised with a stub D-Bus/RPC harness for route/volume acknowledgement versus verification.
- `systemd-analyze verify` is not available for these units on macOS (and the historical Linux verifier run failed in unit initialization before parsing); use the handset-installed units and dependency checks during the owner qualification window.
- The existing host C test binaries were not rebuilt for this note; the cross-compiled production binary was the genuine ARM64 build. ASan/UBSan remain unsupported on this ARM64 macOS host without a Linux runtime; previous AUDIOGEDDON results are not restated as new results.

## 7. Physical handoff procedures

**No flash is required.** Deploy only after an owner-qualified device window. Back up the installed radiod binary, radio-bridge binary, units/drop-ins, audio-route/soundd/bridge files and the mixer snapshot. Stage the matching ARM64 binary from the reproducible build above, verify its SHA256 and ABI, then install the matching bridge/route consumers together. Preserve newer unrelated telephony fixes and do not copy a partial checkout.

Use the read-only collector with the owner present and the phone away from the ear:

```sh
# Root on the SM-G975F, after confirming /proc/asound/card0/id = beyondmadera.
/usr/libexec/nuxel/nuxel-abox-diag --label speaker-duplex --output /tmp/abox-speaker.json
# During the owner's active, confirmed receiver call:
/usr/libexec/nuxel/nuxel-abox-diag --label receiver --output /tmp/abox-receiver.json
/usr/libexec/nuxel/nuxel-abox-diag --label receiver-mic --output /tmp/abox-receiver-mic.json
# After hangup and media restoration:
/usr/libexec/nuxel/nuxel-abox-diag --label idle-after-call --output /tmp/abox-idle.json
```

Run the existing owner acceptance controller from `tools/telephony/audio-acceptance/` separately for `NUXEL_ACCEPTANCE_APP=nuxel-phone` and `gnome-calls`; it alone captures the owner's DTMF star/hash decision. Never generate owner decisions, never treat a counter, mixer value, mock, emulated run or ARM64 build as audible confirmation. Test incoming and outgoing calls, receiver-first, explicit speaker switch/return, mute and volume, repeated calls, media restore, service recovery, suspend/reboot and rollback only with the owner's explicit readiness. HANDSET ACCESS IN THIS MISSION: NO.

## 8. Remaining classification

- ABOX source-level topology and rejected alternatives: **OFFLINE_COMPLETE**.
- ARM64 production build and artifact verification: **OFFLINE_COMPLETE** (exact target runtime library parity still needs target-side check).
- D-Bus/application audio interface, readback, and fixture tests: **OFFLINE_COMPLETE**.
- Handset DAPM/mixer/NSRC1 evidence, physical receiver audibility, simultaneous intelligible microphone/uplink, incoming/outgoing call qualification, suspend/reboot and acoustic rollback: **HANDSET_REQUIRED / OWNER_ACOUSTIC_CONFIRMATION_REQUIRED**.
- NSRC1 candidate production activation: **CONDITIONAL_ON_PHYSICAL_EVIDENCE**; default off.
- `systemd-analyze verify` on a compatible Linux host: **OFFLINE_BLOCKED_BY_EXTERNAL_ENVIRONMENT** (macOS has no systemd; target verification is required).

`EARAGEDDON_R2_COMPLETE=NO` until the handset evidence and owner acoustic decisions are recorded. **No physical duplex PASS is claimed.**
