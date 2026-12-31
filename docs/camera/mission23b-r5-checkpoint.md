# M23B R5 checkpoint — Darknessageddon (2026-12-29)

- Current HEAD: `fa15bcd9b9698e44b0e4825cf150f0f53c4f92af` (R5 evidence commit
  on top in this round; see `git log`).
- Branch: `cs/pwn-cam-m23`; remote `origin` parity verified after push.
- Target: nuxel-s10 SM-G975F rev26, kernel `4.14.253-g73727632c863-dirty #2`.
- Installed camera artifacts (approved):
  - `s5k-cis.ko` `c329e07d496e9d6dbdd51973d975b5be59cb33464ecdfa3756368b250d06c623`
  - firmware: 2l4 `4293e0b9…`, 3j1 `882507b7…`, 3m3 `a8185019…`,
    3p9 `496c10f6…`, 4ha `07cb8b88…`
  - `nuxel-camera-runtime` = restored R4 build (see
    `/usr/lib/nuxel/nuxel-camera-runtime.bak-r5-20261229T1925Z` for pre-R5 drift)
  - `runtime-approved.json` = restored R4 manifest for `#2` baseline.
- Completed this round: camera runtime/artifact drift restored; all five
  sensors bound; front_aux + rear_main verified frames via Panfrost shader-ISP;
  production PWA launch via launcher FIFO confirmed ACTIVE + front_aux switch.
- Outstanding: low-light exposure/gain sweep; front-main/aux optical coverage;
  Firefox WebRTC (libwebrtc PipeWire abort on this Firefox build); Chrome WebRTC
  (EGL/ANGLE + renderer navigation failure); independent app re-check; PWA
  capture/record/gallery/permission matrix; final regression + certification.
- Last reproducible failure: Firefox `VideoCaptureModulePipeWire::OnStreamProcess`
  fatal `!race_checker428.RaceDetected()` (core `/root/m23b-r5/ff-core.zst`,
  sha256 `4b943cb5…`). Chrome: EGL_NOT_INITIALIZED, document stays about:blank.
- Next action: complete PWA capture/record matrix via GUI in the running
  session, re-run exposure/gain sweep with localized reference, re-check
  cosmic camera/Snapshot; browser WebRTC stays blocked until browser runtime
  issues are fixed (not a camera driver defect).
- Rollback: restore `/usr/lib/nuxel/nuxel-camera-runtime.bak-r5-20261229T1925Z`
  and `/etc/nuxel/camera/runtime-approved.json.bak-r5-*` only if a rollback is
  explicitly required; R5 changes only restored the intended approved state.
- Healthy idle: role rear_main, provider inactive, no temp servers.
