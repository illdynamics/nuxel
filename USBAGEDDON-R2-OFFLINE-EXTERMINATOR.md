# OPERATION USBAGEDDON R2 — NATIVE UAC EXTERMINATOR ledger

Offline mission ledger for `cs/pwn-usbc-final` (PR #131, draft). Handset was NOT
accessed, modified, flashed or rebooted. No audible/duplex/suspend claim is made.

## Identities

- Mission start remote HEAD (independently verified): `5852659247b6d6cec1b5c744e97c39289e8bf554`.
- Repository: https://github.com/illdynamics/nuxel, branch `cs/pwn-usbc-final`.
- Progress: previous AUDIOGEDDON estimate 80%. Original mission baseline 45%.
- Kernel source: https://github.com/Linux4/android_kernel_samsung_exynos9820
  (Samsung downstream fork), pinned commit
  `f7194c1d15eded1c2a1a4dc63825b26103435cc0`, Linux 4.14.253, defconfig
  `exynos9820-beyond2lte_defconfig`.
- Toolchain used for the isolated builds: `aarch64-linux-gnu-gcc (GCC) 15.2.0`,
  `GNU ld (GNU Binutils) 2.45` (Homebrew `aarch64-unknown-linux-gnu`), host macOS
  arm64. Conservative `-j2`.
- CAMAGEDDON snapshot inspected: `cs/pwn-cam-final` at
  `f588b639364b4750cd4c6dc1297c0a7c1b08230e` (moved during execution; builder and
  kernel fragments unchanged across the inspected range). Kernel builder used is
  the CAM builder (camera/DT/config staging) with the USB-C native-UAC opt-in
  block from this branch.
- Integration snapshots fetched (read-only): main
  `432526f051b211a0d670d5e04b3ecc59ff437115`, CAM `f588b639364b4750cd4c6dc1297c0a7c1b08230e`,
  TELEPHONAGEDDON `26709b360bbee65c196f17f22ff9b38a2c4fad6a`, EARAGEDDON
  `ddefbb79bf9bd45417eb7008dd1e0c416c15af7f`.

## Kernel patch series

Source tree = pinned commit + the full Nuxel series in `kernel/s10plus/patches/`
applied by the builder in lexical order. Patch-application log from the pinned
CAM build tree records every patch as `ALREADY_APPLIED` (reverse-check or
files-present) or `SKIP documentation stub` (0001). 31 `*.patch` files exist;
19 carry `.required` markers. No malformed patch, no unresolved conflict.

## Native-UAC configuration delta (verified by real olddefconfig)

`./scripts/config --enable SND_USB_AUDIO --disable SND_EXYNOS_USB_AUDIO` on a
copy of the locked baseline `.config`, then `olddefconfig` against the same
source, produced exactly ONE changed symbol:

```
- CONFIG_SND_EXYNOS_USB_AUDIO=y
+ # CONFIG_SND_EXYNOS_USB_AUDIO is not set
```

All required capabilities remain `=y`: `SND_USB_AUDIO`, `USB`, `USB_XHCI_HCD`,
`USB_XHCI_PLATFORM`, `USB_DWC3`, `USB_DWC3_DUAL_ROLE`, `USB_GADGET`.
No unexpected configuration differences. Baseline config sha256
`2fcbf301e4583402d822b00ff9a48eb355369a394a9103ddf8fd1e80f94b2df7`; native-UAC
config sha256 `1488e0d93b06370c50d65a45487535310ab06f6800901d9d9dd7c3e4fdafc845`.

## Source-level findings (Samsung offload vs native UAC)

Confirmed from the pinned source (`sound/usb/pcm.c`):

- With `CONFIG_SND_EXYNOS_USB_AUDIO=y`, `start_endpoints()` (which calls
  `snd_usb_endpoint_start()` and submits the isochronous URBs) is compiled OUT of
  `snd_usb_pcm_prepare()` (the call at the `#ifndef CONFIG_SND_EXYNOS_USB_AUDIO`
  block) and is never invoked by the playback trigger. Playback only sets
  `prepare_data_urb`/`retire_data_urb` and `running=1`.
- With the offload disabled, `configure_endpoint()` runs (sets endpoint params,
  resets `hwptr_done`/`transfer_done`, submits URBs for playback) and
  `start_endpoints()` runs from prepare; the capture trigger also starts
  endpoints. `match_endpoint_audioformats()`/`configure_sync_endpoint()` compile
  back in.
- Every other `exynos_usb_audio_*` call site (`sound/usb/card.c`, `clock.c`,
  `drivers/usb/host/xhci-plat.c`, `drivers/usb/dwc3/host.c`) is inside
  `#ifdef CONFIG_SND_EXYNOS_USB_AUDIO`; disabling the offload leaves USB host,
  dual-role DWC3 and gadget intact (verified by the config delta + source scan).
- This is the source-level basis for the hypothesis, NOT a proven root cause of
  the historical handset stall (which showed hw_ptr stationary and EIO). The
  physical finisher must reproduce direct ALSA first.

## R2 offline deliverables

- `tests/hardware/usb-c-audio/test_r2_offline.py`: 16 new deterministic tests
  (rapid replug, stale error state, duplicate node collapse, volume readback
  failure, deliberate zero volume, mute persistence, failed selection, call
  insert/remove protection, previous-output restore, service restart prefs,
  missing module index, multi-PCM discovery, malformed usbid, capture-only,
  builder + candidate config gates).
- Existing 31 tests retained and passing → 47 total offline USB tests.

## Build results (isolated, real compilation)

Source tree: pinned `f7194c1d15ed...` in `/tmp/usbc-r2/build/src` with the full
Nuxel series + CAM v4l2 driver staged; out-of-tree `O=` build in
`/tmp/usbc-r2/build/base`. Host macOS arm64, `aarch64-linux-gnu-gcc 15.2.0`,
`binutils 2.45`, `-j2`, `KCFLAGS` relaxations, `LOCALVERSION=""` exported so the
release matches the running handset exactly.

Baseline (normal USB config: `SND_USB_AUDIO=y`, `SND_EXYNOS_USB_AUDIO=y`):
- build EXIT=0; `Image.gz dtbs modules` + full `Image`.
- release `4.14.253-g73727632c863-dirty`.
- `Image` sha256 `df7f700e0f62bc107fc8ff6375bf8efbea22cf1f11aadb17f6f9ccccda851702`
- `Image.gz` sha256 `2f20a86dd64a1fc3d80531a6aa89db85704cf9409f9c3964a5966aaea2e66ddc`
- `exynos9820.dtb` sha256 `a6b67b460d25846ac5f5b6222c8458c9cb8f83d1db99d04f4cb115b1834d4e95`
- `beyond2lte_eur_open_26.dtbo` sha256 `aeb0ff322b468a0b1ebf1e3aa9df4c029c51d65d76f41bc47d1678d2fe218a26`
- `System.map`: 15 `exynos_usb_audio` symbols, 2 `snd_usb_endpoint_start`.
- modules (camera/mux/v4l2) built; vermagic `4.14.253-g73727632c863-dirty ...`.

Native-UAC candidate (identical source + env, `SND_USB_AUDIO=y`,
`SND_EXYNOS_USB_AUDIO` disabled via olddefconfig):
- build EXIT=0; `Image.gz dtbs modules` + full `Image`.
- release `4.14.253-g73727632c863-dirty` (matches handset; modules compatible).
- `Image` sha256 `c502e057e9e1e49a65ba4ddbe3f41c434d0e5cd6a303d8594a8b80871c5f3592`
- `Image.gz` sha256 `37725df9491a730348f2d4a7200324474e2364822cb396c08253fa28bfe31055`
- dtbs identical to baseline (no DT change).
- `System.map`: 0 `exynos_usb_audio` symbols, 2 `snd_usb_endpoint_start`,
  `configure_endpoint` present.
- `scripts/diffconfig baseline/.config native_uac/.config`:
  `SND_EXYNOS_USB_AUDIO y -> n` (the ONLY difference).
- modules rebuilt under native config, vermagic `4.14.253-g73727632c863-dirty`.

Note: `LOCALVERSION=""` must be exported to suppress the trailing `+` the
pinned tree appends for a dirty checkout; without it the release is
`...-dirty+` and existing handset modules would reject. The remote CAM
builder does not yet contain the `NUXEL_LOCALVERSION` helper that the local
M22 worktree used. This is a handoff requirement for the final build.

## Classification

- KERNEL_PATCH_APPLICATION: PASS (all series entries present in tree)
- NATIVE_UAC_CONFIG_DELTA: PASS (single symbol; all USB caps retained)
- USB_REGRESSION: PASS (47 tests)
- BASELINE_KERNEL_BUILD: PASS (Image/Image.gz/dtbs/modules, EXIT 0, release -dirty)
- NATIVE_UAC_KERNEL_BUILD: PASS (Image/Image.gz/dtbs/modules, EXIT 0, release -dirty)
- ARTIFACT_VERIFICATION: PASS (ARM64 Image, config diff, System.map symbols, vermagic)
- HANDSET_REQUIRED / OWNER_ACOUSTIC_CONFIRMATION_REQUIRED: pending (unchanged)

## Remaining tasks (classification)

- OFFLINE_COMPLETE: kernel patch application, native-UAC config validation,
  both ARM64 candidate builds, config diff, artifact verification, userspace
  hotplug/call/volume regression (48 tests), integration merge analysis,
  route-script HDMI coexistence fix, ledger/handoff.
- OFFLINE_BLOCKED_BY_EXTERNAL_ENVIRONMENT: none (compiler and source present).
- HANDSET_REQUIRED: direct ALSA playback/capture reproduction, USB role/VBUS
  measurement, /proc/config.gz readback, module/Image match check on device,
  conditional flash install, boot/reboot verification.
- CONDITIONAL_ON_PHYSICAL_EVIDENCE: kernel replacement (only if baseline
  reproduces the transport stall); rebuild native candidate against final
  camera baseline if camera branch changes.
- OWNER_ACOUSTIC_CONFIRMATION_REQUIRED: audible playback via Notes protocol,
  mic intelligibility, duplex, Amp MP3/WAV, call audio.
- OUT_OF_SCOPE: SIP/IMS signalling (TELEPHONAGEDDON), camera code (CAMAGEDDON).

## Exact next action

Hand off to the physical finisher (prompt below). On the handset, first
reproduce direct ALSA; only if the historical stall recurs, rebuild the
native-UAC candidate against the final CAMAGEDDON builder (adding the
`NUXEL_USBC_NATIVE` block + `LOCALVERSION=""`) and deploy with backup/rollback.


## Integration validation (isolated, read-only)

Fetched snapshots (see Identities). `git merge-tree --write-tree` against HEAD:

- `origin/cs/pwn-tel-in-final` -> clean merge (no conflicts).
- `origin/cs/pwn-ear-final` -> clean merge (no conflicts).
- `origin/main` -> clean merge (no conflicts).
- `origin/cs/pwn-cam-final` -> ONE conflict: `kernel/s10plus/build-kernel.sh`.

Conflict is mechanical: both CAM and USB-C insert their own block right after the
shared `capability fragment applied + olddefconfig` anchor. Resolution (computed and
`bash -n` verified) is to keep BOTH blocks in order: CAM `ENABLE_CAMERA` config
delta block first (closed with `fi`), then the USB-C `NUXEL_USBC_NATIVE` opt-in
block. The integrated `services/nuxel-s10/bin/nuxel-audio-route.sh` (tel/ear + usbc)
and `nuxel_audio_outputs.py` auto-merge cleanly and pass `sh -n`.

Final-round reconciliation for the integration owner:
1. Land CAM #126 first; port the `NUXEL_USBC_NATIVE` block into the CAM builder
   directly after the camera config-delta block (keep both `fi`s).
2. Integrate #133 telephony signalling/presentation before #132 receiver; then #131.
3. `nuxel-usbc-native.fragment` and the candidate builder are also on this branch;
   the CAM `cs/pwn-cam-final` tree does not yet contain them.
4. Re-run the 47 USB tests + `bash -n`/`sh -n` after the combined merge and re-verify
   kernel config delta on the reconciled builder.

## Deployment artifacts + provenance

| item | sha256 | note |
|---|---|---|
| baseline Image | df7f700e0f62bc107fc8ff6375bf8efbea22cf1f11aadb17f6f9ccccda851702 | normal USB (offload on) |
| baseline Image.gz | 2f20a86dd64a1fc3d80531a6aa89db85704cf9409f9c3964a5966aaea2e66ddc | |
| native-UAC Image | c502e057e9e1e49a65ba4ddbe3f41c434d0e5cd6a303d8594a8b80871c5f3592 | offload off |
| native-UAC Image.gz | 37725df9491a730348f2d4a7200324474e2364822cb396c08253fa28bfe31055 | candidate only |
| exynos9820.dtb | a6b67b460d25846ac5f5b6222c8458c9cb8f83d1db99d04f4cb115b1834d4e95 | identical both |
| beyond2lte_eur_open_26.dtbo | aeb0ff322b468a0b1ebf1e3aa9df4c029c51d65d76f41bc47d1678d2fe218a26 | identical both |

Reproducible build command (from an isolated checkout with the full patch
series and CAM v4l2 staged, matching source commit):
```sh
LOCALVERSION= NUXEL_DEVICE=s10plus NUXEL_USBC_NATIVE=1 \
  bash kernel/s10plus/build-kernel.sh --jobs 2
```
(Native-UAC candidate is opt-in ONLY; do NOT make it a production default
before physical qualification.)

Install order (physical mission, only after reproduction): back up
`/usr/lib/nuxel/nuxel_audio_outputs.py`, `/usr/libexec/nuxel/nuxel-usb-audio`,
`/usr/lib/nuxel/nuxel-audio-route.sh`, bridge `api.py` + units; install policy
first then helper; restart only `nuxel-usb-audio`, `nuxel-soundd` (and bridge
only for the authority-namespace change) while idle. Kernel: only if baseline
reproduces the stall — back up boot image + matching modules, flash via owner's
recovery flow with separate approval, install matching modules (vermagic
`4.14.253-g73727632c863-dirty`), reboot, re-verify.

## Source/runtime parity + known failure signatures

- `aplay -D plughw:Earphones,0 quiet.wav` -> if `hw_ptr` still stationary / EIO
  with `SND_EXYNOS_USB_AUDIO=y`, that confirms the offload hypothesis; run the
  native-UAC candidate.
- `strings /proc/kallsyms | grep exynos_usb_audio` (on device, root) should be
  empty for native-UAC; non-empty for baseline.
- `dmesg | grep -i usb.audio` for `configure_endpoint` / URB logs.
- If audio plays on native-UAC but module vermagic mismatch appears, rebuild
  modules with `LOCALVERSION=""`.

## Standalone physical finisher prompt

```
You are FLASHBANG II PHYSICAL for Nuxel USB-C audio on SM-G975F beyond2lte.
Branch cs/pwn-usbc-final. Read USBAGEDDON-R2-OFFLINE-EXTERMINATOR.md and
docs/hardware/usb-c-audio/FINAL-EXECUTION-GATES.md. Do NOT destroy work or
modify other branches. Acquire exclusive handset ownership from CAMAGEDDON.
1. Capture current state: uname, /proc/config.gz grep SND_(EXYNOS_)USB_AUDIO,
   /proc/asound/cards|pcm, lsusb -t, usb_role/typec, journal. Confirm identity.
2. Back up the userspace files; install the USB userspace changes (policy,
   helper, route script HDMI deferral, bridge authority namespace) with the
   deploy.py / manual backup procedure. Restart only affected services idle.
3. Reproduce DIRECT ALSA: plughw:Earphones,0 playback+quiet WAV and capture;
   sample /proc/asound/Earphones/pcm0*/sub0/status & stream0 for hw_ptr, packet
   rate, URB. Record exact failure signature.
4. If direct ALSA works -> skip kernel, continue acceptance. If it stalls ->
   rebuild the native-UAC candidate against the final CAM builder (add the
   NUXEL_USBC_NATIVE block + LOCALVERSION="" to the builder), verify config
   diff (only SND_EXYNOS_USB_AUDIO y->n), verify architecture/vermagic, back up
   boot+modules, flash via owner recovery WITH separate approval, reboot, re-run
   direct ALSA + symbol check.
5. Acceptance: safe low-volume stereo; Nuxel Amp MP3/WAV; microphone (explicit
   opt-in) + duplex where supported; Settings routing/volume/mute; hotplug;
   unplug privacy; Bluetooth/jack/HDMI/speaker coexistence; call coexistence
   (no steal during active call); suspend; reboot; charging/networking.
6. Every audible test: notes-feedback.py prepare <ID> then wait <ID> with owner
   present; announce only after transport progress confirmed; require fresh yes
   within 30s. Never fabricate audible success. Record sanitized evidence +
   hashes; push only cs/pwn-usbc-final; keep PR #131 draft. Rollback on failure.
```

## Final delivery (verified)

- Remote HEAD after push: `7526408ebcc9f1d3f6681214f490aa1349ffcffb` (cs/pwn-usbc-final).
- Commits added in R2: e5603c67 (tests), a105f66e (ledger), b67a7778 (integration
  analysis), cf96c614 (HDMI deferral fix), 743cbcea (build results), 7526408e
  (handoff + current-state).
- GitHub Release preflight: PASS (3m17s) for run 52105448950.
- PR #131: open, draft, description updated with actual R2 results.
- Offline USB regression: 48 passed.
- `verify-kernel-config.py`: 53/54 for both configs (pre-existing
  CONFIG_CMA_SIZE_MBYTES=256 vs 64, unrelated to USB-C; same in CAM baseline).

## Gate status (honest)

```
USBAGEDDON_R2_COMPLETE=NO             # physical qualification pending
USBC_OFFLINE_COMPLETE=YES             # all offline-actionable work done
OFFLINE_ACTIONABLE_TASKS=0
OFFLINE_EXTERNAL_BLOCKERS=0
KERNEL_PATCH_APPLICATION=PASS
BASELINE_KERNEL_BUILD=PASS
NATIVE_UAC_KERNEL_BUILD=PASS
ARTIFACT_VERIFICATION=PASS
USBC_REGRESSION=PASS
USBC_INTEGRATION_VALIDATION=PARTIAL   # clean with main/tel/ear; one mechanical CAM merge conflict pre-analysed + resolved, not merged
REMOTE_DELIVERY_VERIFIED=YES
PR_131_UPDATED=YES
HANDSET_ACCESSED=NO
HANDSET_MODIFIED=NO
PHYSICAL_QUALIFICATION=PENDING
```
