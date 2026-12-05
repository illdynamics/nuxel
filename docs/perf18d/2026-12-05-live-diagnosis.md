# PERF18D Live Diagnosis — 2026-12-05 22:12 CET

## Authoritative owner observation
"Currently we have screen, but when I try to move anything I get a flashing
red colored version of the pattern lock screen for a flash... this happens at
every touch... the phone is unresponsive for the rest."

## Device (live, NOT rebooted)
- Boot ID: f19221b7-31ab-4af0-be74-5392c7b25e9b
- Kernel: 4.14.253-g73727632c863-dirty #6 SMP PREEMPT Sat Dec 5 17:06:22 CET 2026
- Uptime: ~2h38m at first contact
- phoc PID 275997, started 21:40:33, running 29+ min STABLE (no crash since)

## Runtime evidence (native-decon JSON)
- buffers_seen=2, reuse=~1030, submitted=~1030, completed=~1030
- fence_timeouts=0, failed_commits=0, fatal=false
- lock_generation=1, wake_generation=1, secure_authorized=true, wake_pending=false
- display_owned=1, backend=native-decon

## CONFIRMED: native Level 4 is ACTIVE (not fallback)
- phoc owns /dev/fb0 (fuser: 275997 phoc)
- WLR_BACKENDS=nuxel-decon,libinput ; WLR_RENDERER=gles2 ; MESA_KBASE_NODE=/dev/mali0
- Mali-G76 MC12 (Panfrost) GLES 3.2 Mesa 26.3.0-devel confirmed via EGL probe
- /run/nuxel-gpu-fallback and /var/lib/nuxel/graphics-safe both ABSENT
- live libwlroots-0.19.so sha256 a38875ee... == /work/wlroots-verify/build output

## Color byte-order fix IS deployed
- /work/wlroots-verify/backend/nuxel-decon.c line 221-231 maps:
  XRGB8888->DECON_PIXEL_FORMAT_ABGR_8888 (correct, per a33 golden-bytes test)
  ARGB8888->ABGR_8888; XBGR/ABGR->ARGB_8888
- idma_type = IDMA_VGF1 (VGRFS -> DPP1, scaling-capable) is present
- dpp_parm: rot=NORMAL, eq=CSC_STANDARD_SHIFT, comp_src=GPU, hdr_std=OFF
- This is the fix for the "red version of lockscreen" (red/blue byte swap)

## The live lib build is at 21:38, deployed 21:39
- A phoc SIGBUS core dump exists at 21:39:15 (core.phoc.0.f19221...147332)
  - crash: submit() in libwlroots, address submit+796 in the fail() path
  - This predates the current 21:40 phoc restart and is NOT recurring

## Root cause of "unresponsive / freeze" (Section 14 deadlock CONFIRMED)
- Deterministic GTK GL animation test (nuxel-gtk-animation):
  - WITHOUT graphics profile env: 0 frames (EGL dri2 screen failed)
  - WITH graphics profile env: GL_RENDERER=Mali-G76 MC12, but 2 frames / 10.3s = 0.194 FPS
- Live backend submits ~1 frame/second (submitted 1028->1032 over 7s)
- `kick()` timer re-arms every 4ms, but each commit/fence-complete cycle takes ~1s
- Command-mode DSI DECON fence retirement is NOT pacing at panel TE rate

## Secondary findings
- WLR_LIBINPUT_NO_DEVICES=1 + LD_PRELOAD=libnuxel-libinput-path.so routes touch
  (sec_touchscreen event2 accepted, matrix identity, dispatched correctly)
- /run/nuxel-wl-fb.* and /run/nuxel-fb-owner.lock (pid 275997) present; the old
  nuxel-wl-fb.service is DEAD (killed TERM 19:38:58); native DECON is sole fb0 owner
- nuxel-displayd.service handles external DP/decon_t/fb1 (NOT fb0) - correct

## Remaining work (ordered)
1. Fix continuous frame scheduling (~1 FPS -> 45-60 FPS). The command-mode DSI
   panel TE/vsync is not retiring fences at panel refresh rate.
2. Confirm the "red flash" is fully resolved with the 21:38 byte-order fix
   (owner observation required).
3. Re-qualify animation, then endurance, 3 reboots, Stremio.
