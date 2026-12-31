# M23B R10 · 2026-12-30 · incomplete

**No certification. Five groups still open; R10 session ended at an external
blocker (owner physical handset interaction) while GitHub Actions remained
queued.**

The R9 matrix remains authoritative for all physical evidence cited below.
This R10 pass verified the entry state on the same boot C and left every
gate unclosed. There are no new physical PASS rows and no new candidate
builds. All R10 observations are in
[evidence/m23b-r10/README.md](evidence/m23b-r10/README.md). R9's
[evidence manifest](evidence/m23b-r9/README.md) and
[acceptance matrix](mission23b-r9-final-acceptance.md) remain the reference
for every unchanged row.

## R10 entry verification (same boot C)

| Check | Result | Evidence |
|---|---|---|
| Branch, HEAD, remote parity | PASS | cs/pwn-cam-m23; HEAD and origin both 4631d880ad5b4485…; preserves 8daa71e1, f1a1f19c, 6039a90a, 1c0a4cb1, 94144654. |
| Kernel and boot | PASS | 4.14.253-g73727632c863-dirty #2; boot ID 1b38090c… identical to R9 C. |
| Runtime verification | PASS | `verify_loaded` passed against runtime-approved.json 852fd36f…; 14 installed files match R9 manifest hashes. |
| Global camera policy | PASS | /etc/nuxel/camera/camera.json unchanged since R9 C, unblocked. |
| Application permissions | PASS | All six CameraPWA/Snapshot/COSMIC permission and state files byte-identical to `/root/m23b-r8` originals; XDG host yes, Snapshot no, COSMIC yes. |
| Provider health and idle | PASS | provider active PID 236091; runtime owner front_main 236118 / serial 21356; observe.py zero peers, 4 CSIS suspended, stale marker 851/1aefa8b6…; portal True; STREAMOFF logged 23:34:36. |
| Clean session at entry | PASS | lock-state false/credential-verified; lock-enforcement `locked:false` at 23:29; no competing agent. |
| Build infrastructure | BLOCKED | Actions incident 7tc25rmr251l still investigating; runs 52828975942 (Firefox) and 52833503178 (COSMIC) queued with no runner. |
| Handset available for physical tests | BLOCKED | The handset's own 300 s idle timeout powered the display off at 23:34:22 CET (`IDLE_SCREEN_OFF`); watchdog set locked=true/display-off at 23:34:29. The designed FIFO/synthetic-input wake did not restore the display; an owner physical power press and normal unlock is required. Session remains locked with phoc alive and SSH healthy. |

## Gate matrix (unchanged from R9 where the evidence below does not supersede it)

| Gate | Result | Source and runtime | Remaining dependency |
|---|---|---|---|
| 1 Privacy | PASS | R9 A–C; unchanged runtime and original permissions re-verified at R10 entry | Revalidate only paths changed by future R10 fixes. |
| 2 Native applications | FAIL | stable Flatpak; c6484af8 candidate re-staged /root/m23b-r10, hash-verified | Owner unlock; install candidate; physical rescan, both roles, hotplug, revoke/recovery, exit and absolute handedness. |
| 3 Production Camera Web | BLOCKED | f8da3bca deployed; R9 relative geometry PASS | Owner-held upright asymmetric reference; absolute handedness and remaining PWA rows. |
| 4 Firefox | FAIL | stock 157.0.1 on handset; candidate workflow 52828975942 queued | Run 52828975942 still queued at incident; retrieve verified RPM when built, install, qualify WebRTC and teardown race. |
| 5 Chrome | BLOCKED | Chrome 157.0.8103.50 normal profile; first-run cleared in R9 | Owner keyring setup prompt and unlocked session; physical WebRTC qualification. |
| 6 Final regression | BLOCKED | R9 integrated evidence | All application gates above; then affected regression matrix. |

No candidate was compiled, installed, deployed or qualified in R10.
No reboot, flash, TWRP, kernel replacement or boot write occurred.
