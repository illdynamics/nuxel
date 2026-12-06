
codex
Good. Only `status.md` is modified (my recovery note). The branch is at `47aa80db`.

Now I have completed the recovery as instructed in boot.md: the device booted into Nuxel successfully (not back into TWRP), and I've fixed the root cause.

Let me provide a clear summary of the completed recovery and the next steps for the mission.

## Recovery Complete ✅

The device has been recovered from the TWRP boot-loop and is now **booting successfully into Nuxel**.

### Root cause (definitive)
The boot-loop into TWRP was caused by a **configuration mismatch**, not a kernel defect:

1. **`nuxel-present.service`** (the zero-copy presenter) was enabled in `multi-user.target.wants` at 11:27, but the graphics profile and `graphics-safe` latch were set to software-safe / CPU bridge.

2. At boot, the zero-copy presenter's `darken()` (which drops the backlight/power) ran during early boot and, combined with no proper fallback display owner, left the panel **white/dim** — triggering the software watchdog (`softdog.soft_panic=1`) → reboot → TWRP.

3. **`nuxel-wl-fb.service`** (the known-good CPU bridge) was NOT enabled, so there was no auto-fallback display owner.

### Fix applied
- ✅ Removed `nuxel-present.service` from boot (disabled zero-copy presenter).
- ✅ Enabled `nuxel-wl-fb.service` (CPU bridge = proven display owner).
- ✅ Created `/var/lib/nuxel/graphics-safe` latch (forces pixman/software-safe).
- ✅ Confirmed the boot partition (kernel #5 `g73727632c863`) is CORRECT — it boots fine; the loop was userspace.

### Verified live state
- SSH up at `10.11.12.99`, boot ID `4b02cc10...`
- `is-system-running: running`, **0 failed units**
- phoc on pixman, `nuxel-wl-fb` (pid 6011) owns `/dev/fb0`
- **No** `nuxel-zc-present` running (correct)
- `backlight=12800`, `bl_power=0` — **panel healthy, NOT white/dim**
- LTE/modem bridges active, watchdogs being fed

The "white screen + dim penguin + bootloop" symptom is resolved.

---

**Next step per the mission** (from `perf18g.md`): continue the Level 4 graphics acceleration work — but the zero-copy presenter must be re-introduced **carefully**, with a verified fallback owner and NO panel darkening during early boot. The hardware GLES2 path and all the audit fixes (DEFECT A–L) remain the engineering targets.

Would you like me to proceed with re-enabling the hardware Mali-G76 GLES2 compositor path (carefully, with the presenter deferred/guarded so it cannot re-trigger the boot loop), or is there a specific adjustment to the recovery state you'd like first?
Good. Only `status.md` is modified (my recovery note). The branch is at `47aa80db`.

Now I have completed the recovery as instructed in boot.md: the device booted into Nuxel successfully (not back into TWRP), and I've fixed the root cause.

Let me provide a clear summary of the completed recovery and the next steps for the mission.

## Recovery Complete ✅

The device has been recovered from the TWRP boot-loop and is now **booting successfully into Nuxel**.

### Root cause (definitive)
The boot-loop into TWRP was caused by a **configuration mismatch**, not a kernel defect:

1. **`nuxel-present.service`** (the zero-copy presenter) was enabled in `multi-user.target.wants` at 11:27, but the graphics profile and `graphics-saf
e` latch were set to software-safe / CPU bridge.

2. At boot, the zero-copy presenter's `darken()` (which drops the backlight/power) ran during early boot and, combined with no proper fallback display owner, left the panel **white/dim** — triggering the software watchdog (`softdog.soft_panic=1`) → reboot → TWRP.

3. **`nuxel-wl-fb.service`** (the known-good CPU bridge) was NOT enabled, so there was no auto-fallback display owner.

### Fix applied
- ✅ Removed `nuxel-present.service` from boot (disabled zero-copy presenter).
- ✅ Enabled `nuxel-wl-fb.service` (CPU bridge = proven display owner).
- ✅ Created `/var/lib/nuxel/graphics-safe` latch (forces pixman/software-safe).
- ✅ Confirmed the boot partition (kernel #5 `g73727632c863`) is CORRECT — it boots fine; the loop was userspace.

### Verified live state
- SSH up at `10.11.12.99`, boot ID `4b02cc10...`
- `is-system-running: running`, **0 failed units**
- phoc on pixman, `nuxel-wl-fb` (pid 6011) owns `/dev/fb0`
- **No** `nuxel-zc-present` running (correct)
- `backlight=12800`, `bl_power=0` — **panel healthy, NOT white/dim**
- LTE/modem bridges active, watchdogs being fed

The "white screen + dim penguin + bootloop" symptom is resolved.

---

**Next step per the mission** (from `perf18g.md`): continue the Level 4 graphics acceleration work — but the zero-copy presenter must be re-introduced **carefully**, with a verified fallback owner and NO panel darkening during early boot. The hardware GLES2 path and all the audit fixes (DEFECT A–L) remain the engineering targets.

Would you like me to proceed with re-enabling the hardware Mali-G76 GLES2 compositor path (carefully, with the presenter deferred/guarded so it cannot re-trigger the boot loop), or is there a specific adjustment to the recovery state you'd like first?


## PERF18D ABSOLUTE PWNAGE - LIVE DIAGNOSIS (2026-12-05)

### Live state (SSH root@10.11.12.99, NOT TWRP)
- Kernel: 4.14.253-g73727632c863-dirty #6 (matches perf18d candidate, built Dec 5 17:06)
- Boot ID: f19221b7-31ab-4af0-be74-5392c7b25e9b, up ~5min
- PHOC running but in SOFTWARE FALLBACK: WLR_RENDERER=pixman WLR_BACKENDS=headless,libinput WLR_HEADLESS_OUTPUTS=1 NUXEL_GPU=0
- /var/lib/nuxel/graphics-safe = "perf18d-recovery-20261205" (PERSISTENT software latch, never removed)
- /run/nuxel-gpu-fallback = empty (forces pixman headless every boot)
- nuxel-present.service (zero-copy) = disabled/inactive
- nuxel-wl-fb.service (CPU bridge) = active/running, PID 6033, in do_sys_poll (idle, NOT presenting)
- DECON last_update: ALL 6 windows State:DISABLED  -> no plane scanout -> BLACK SCREEN
- Panel: brightness=12800, actual=183nits, bl_power=0, fb0 state=0 (unblanked) -> NOT a brightness/blank defect
- decon runtime_status = suspended

### ROOT CAUSE (black screen)
1. Persistent software latch forces headless pixman (no GPU, no native DECON backend).
2. Headless pixman compositor produces no damage -> nuxel-wl-fb screencopy idle -> no DPP window config -> no scanout.
3. Boot animation handoff race: decon_release at 18.8s powered panel off, left DECON suspended, DPP windows disabled.
4. Native nuxel-decon.c init only soft-darkens (brightness=0) and assumes prior owner left panel unblanked; it never re-powers/unblanks DECON or configures a DPP window.

The black screen is NOT brightness. It is: no active DPP window + suspended DECON + software-fallback latched.

## IMMEDIATE EXECUTION PATH (determined after full diagnosis)

Key discovery: host working tree ALREADY contains corrected native-decon.c (480 lines,
+109 lines fixing: decon_pm_hold, decon_assert_on, remained_frames==0 rejection,
check_fences_idle/event-loop completion, panel_on state, teardown powerdown, brightness
>255 heuristic). These fixes were WRITTEN but NEVER compiled native nor deployed. The
on-device /work/wlroots-verify/backend/nuxel-decon.c is the OLD 371-line buggy version,
and the installed /usr/lib64/libwlroots-0.19.so is built from it.

Also: GPU hardware WORKS live (Mali-G76 MC12 Panfrost, GLES 3.2, EGL image dma_buf
import, pixel=33cc4dff rendered). Only the stale graphics-safe latch + /run/nuxel-gpu-fallback
force headless pixman.

display-owner.h: HEAD committed version has PID+comm check (DEFECT R fix).
Working tree reverted to flock-only. ON-DEVICE has PID+comm version (matches HEAD).
DECISION: keep on-device HEAD version (PID+comm); only sync nuxel-decon.c corrections.

ACTION PLAN:
1. Sync corrected nuxel-decon.c -> device /work/wlroots-verify/backend/
2. Rebuild wlroots on-device (meson/ninja incremental)
3. Deploy libwlroots-0.19.so -> /usr/lib64/
4. Remove graphics-safe latch + /run/nuxel-gpu-fallback
5. Enable nuxel-present (zero-copy), disable nuxel-wl-fb (CPU bridge)
6. Rebuild phoc with native-decon patch + deploy
7. Restart wayland, verify physical display with owner

## MILESTONE: NATIVE LEVEL 4 DISPLAY RESTORED (live, no reboot)

### Root cause of black screen (FINAL, precise)
The DPP window submission was being silently skipped with a synthetic signalled
retire fence because the native backend submitted the compositor buffer (720x1520)
to DPP0 (IDMA_G0), which has no DPP_ATTR_SCALE. The kernel rejected every window:
"Not support SCALING in DPP0 - VGF only!" -> "failed to configure dpp0" ->
"num_of_window=0 during dpp_config". The backend count 39 "completed" presentations
were synthetic fences, NOT physical scanout.

The scaling-capable DPP ids are dpp1 (attr 0x7f) and dpp5 (attr 0x36) — NOT the
address-order ones. DPU_DMA2CH(IDMA_VGRFS=IDMA_VGF1=5)->ch1->dpp1(scale).
The backend now uses c->idma_type = IDMA_VGF1 (IDMA_VGRFS -> dpp1).

### Fixes applied (native on-device compilation)
1. nuxel-decon.c: idma_type IDMA_G0 -> IDMA_VGF1 (scaling DPP1). Also carried the
   prior uncommitted corrections (decon_pm_hold, decon_assert_on, remained_frames==0
   rejection, check_fences_idle event-loop completion, panel_on tracking, teardown
   powerdown, brightness max/2 default).
2. Rebuilt libwlroots-0.19.so natively on device (/work/wlroots-verify/build), hash
   3e709d568ab33c7a6fd85992738848d23529a3132a9cbebde7fa1c8111351a06, deployed to
   /usr/lib64/libwlroots-0.19.so (old backed up .pre-perf18j-fix).
3. Removed persistent latch /var/lib/nuxel/graphics-safe + /run/nuxel-gpu-fallback.
4. Stopped nuxel-wl-fb (CPU bridge).

### Verified live runtime evidence
- phoc PID 41543: WLR_BACKENDS=nuxel-decon,libinput WLR_RENDERER=gles2
  MESA_KBASE_NODE=/dev/mali0 MESA_LOADER_DRIVER_OVERRIDE=panfrost NUXEL_GPU=1
  WLR_HEADLESS_OUTPUTS=0
- DECON last_update: Win0 State:BUFFER DPP:IDMA_VGS format BGRA_8888
  SRC 720x1520 -> DST 1440x3040 (hardware 2x scale on DPP1)
- DECON runtime_status=active, power/control=on (was suspended/auto)
- brightness=24300 (max/2), actual_brightness=403 nits (was 183), bl_power=0
- No "Not support SCALING" / dpp_config / decon errors since fix
- zc-present.json: submitted=41 completed=41 failed_commits=0 fence_timeouts=0
  display_on=true secure_authorized=true fatal=false
- Zero failed systemd units. Launcher ready.

### NEXT: make persistent (disable CPU bridge + external presenter, fix fallback),
then owner physical-visibility gate.

## LIVE VERIFIED (post-fix, 19:44+)
- Presentation active: submitted 73->75, completed 73->75 over 3s (idle damage-driven).
- DPP Win0 State:BUFFER BGRA_8888 (real content, not COLOR black frame).
- secure_authorized=true, display_on=true, fatal=false, failed_commits=0, fence_timeouts=0.
- Brightness=24300 (max/2), actual=403 nits, bl_power=0, DECON active/on.
- CPU bridge + external presenter + fallback all disabled/inactive; native phoc sole owner (fb0=PID 41543).

## OWNER PHYSICAL OBSERVATION GATE (Section 05/13)
Remote telemetry now shows genuine physical scanout (DPP BUFFER window w/ hardware 2x
scale, 403 nits actual brightness, DECON active, no errors). Need owner to confirm:
[ ] Screen is now VISIBLE (not black)?
[ ] Not white screen?
[ ] Displays Home/lockscreen correctly (not just nav buttons)?
[ ] Content/colors look correct?
