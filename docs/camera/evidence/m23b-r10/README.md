# M23B R10 entry manifest

2026-12-30 CET · SM-G975F beyond2lte rev26 · cs/pwn-cam-m23.
[Acceptance matrix](../../mission23b-r10-final-acceptance.md) uses these
observations. R9 evidence and its cited R8/R7/R6 records still apply where
not explicitly superseded. Nothing here replaces R9 physical evidence.

## Source and handset

| Item | Value |
|---|---|
| HEAD at entry | 4631d880ad5b4485435eb4bab2a7e9b4755f3fe9 |
| remote cs/pwn-cam-m23 | 4631d880ad5b4485435eb4bab2a7e9b4755f3fe9 |
| Branch | cs/pwn-cam-m23 |
| Kernel | 4.14.253-g73727632c863-dirty #2 |
| Boot ID | 1b38090c-cfdf-412d-8529-3ed6101d1bcf (boot C, unchanged from R9) |
| Worktree | clean main branch relative to origin |

R9-preserved commits 8daa71e1, f1a1f19c, 6039a90a, 1c0a4cb1 and 94144654
remain ancestors. 94144654 is followed by db16607c and 4631d880.

## Entry verification on boot C

Re-run at entry (23:29–23:47 CET):

- `verify_loaded` in `/usr/lib/nuxel/nuxel-camera-runtime` passed and matched
  approved manifest `/etc/nuxel/camera/runtime-approved.json` SHA256
  `852fd36f2ca86a6a411aa5ef96287f8f8d94742e44101cc634b3d8a968c392d1`.
- Installed runtime hashes matched the R9 manifest: provider
  `15bcbbc0…`, runtime `cff6551f…`, API `cd383ecc…`, bridge `62b171d8…`,
  GTK native `70fd06ea…`, Preview stream `994ebde2…`, Lua scripts
  `a3ec746f…` / `8faf5fbc…`, CLI `0e82529f…`, camera.js `08583ff7…`,
  index.html `a7292a80…`, camera.css `8bef2afd…`.
- Global policy `/etc/nuxel/camera/camera.json` unblocked (SHA256
  `0383a9f0d303690dd56447d115687809a8373679159ced9f60d3988717aeb092`;
  same 2026-12-29 21:42:45 mtime as R9 C exit; unblocked) and approved
  runtime manifest unchanged.
- Six application permission/state files matched the `/root/m23b-r8`
  originals byte-for-byte (CameraPWA, Snapshot, COSMIC); XDG
  devices/camera host yes, Snapshot no, COSMIC yes.
- Provider `nuxel-camera-provider.service` active, PID 236091. Runtime
  status `busy=true`, owner front_main, generation 236118, serial 21356.
  `observe.py` at 23:46:49: role front_main, sensor S5K3J1 model
  0x30a1 2-0010, generation 236118 / serial 21356, zero peers, four CSIS
  suspended, marker seq 851 / 1aefa8b6… age 738929 ms (stale idle marker,
  STREAMOFF logged 23:34:36). Portal `IsCameraPresent=true`.
- Disk: 10 GiB free on handset root (91% used); Mac 17 GiB free, 32 GiB RAM.
- Kernel: no new camera-related warnings after R9 (entry check 23:29–23:47).
  Only failed unit: NetworkManager-wait-online.service.
- Session state at 23:29: lock enforcement `locked:false`,
  `security/lock-state.json` `locked:false, reason=credential-verified`,
  graphical shell and portal processes active.
- GitHub: Actions incident `7tc25rmr251l` still "Run start delays,
  investigating" at 23:44 UTC; Firefox run 52828975942 and COSMIC run
  52833503178 still `queued` with no start timestamp.

## Entry checkpoint artifacts staged

- COSMIC candidate (c6484af8, R9 local build) re-staged to handset
  `/root/m23b-r10/`. All five artifacts verified against SHA256SUMS:
  bundle `140d0af70587f4e6280eba6f1491df5b92d6f6e7db2306b13bb49da4846faf78`,
  manifest `5ff53bb8…`, patch `0aa0688f…`, binary `bac37447…`,
  dependencies `df6c8796…`.
- Candidate not installed: `flatpak info --user …//m23b-r9` -> not installed;
  stable system `c290b236…` unchanged.
- Signed Firefox rollback `/root/m23b-r8/firefox-157.0.1-1.fc43.aarch64.rpm`
  retained (R9 verified).

## Session interruption (recorded honestly)

At 23:34:22 the handset's own 300 s idle screen timeout fired
(`IDLE_SCREEN_OFF timeout_ms=300000 idle_ms=300120`) while a Snapshot launch
was active. The display-off watchdog later recorded `DISPLAY_OFF`
(`owner=native-decon, wake_pending=1`), the security provider set
`locked:true, reason=display-off` at 23:34:29, and the phoc output stays
powered down. Even with the permission grant the app's pipewire link was
created at 23:34:02 and released by STREAMOFF at 23:34:36; once the display
went off the session could not render (grim timed out). The display did not
respond to the designed `nuxelctl display on` FIFO, a synthetic touch via
the supported injector, or the documented power-key path without the
physical hardware key; the handset therefore requires the owner to press
the physical power button and unlock normally.

During the pre-timeout Snapshot experiment the Snapshot camera grant in
`/var/lib/nuxel/permissions/` was restored from `/root/m23b-r8/` originals
immediately after the test (all three apps again match originals; check
returns `denied`), and no XDG setting was changed. The phone is in the
normal locked-screen state; no reboot, kernel, boot partition, TWRP, or
application candidate was changed this session.
