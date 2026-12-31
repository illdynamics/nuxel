# M23B R14 · 31 December 2026

Branch `cs/pwn-cam-m23` entered at `cffa1104`, equal to live origin.
Boot `88f0728b-1744-4c4e-bef5-2b2ae0afbc0d` continued from
[R13](mission23b-r13-final-acceptance.md). Its [checkpoint](evidence/m23b-r13/checkpoint-ledger.json),
source comparisons, five-sensor reconciliation and DMA-BUF results stand.
All 22 [manifest entries](evidence/m23b-r12/runtime.sha256) matched at entry.

## Chrome startup

Used the [R9 page](evidence/m23b-r9/webrtc.html) and
[R12 loopback server](evidence/m23b-r12/serve.py) at
`http://127.0.0.1:18743/`. The origin started at Ask without a camera
exception. Installed Chrome 157 ran on the UID 1000 Wayland session and
user bus with `--ozone-platform=wayland --disable-gpu` and the normal profile.

At 12:38:37 CET the first launch (329101) exited 139. The system journal
reported SIGSEGV in xkb_state_update_mask. The retry started with the
session keyboard visible, C.UTF-8 locale and explicit Wayland environment.
This establishes recovery only. The cause of the crash remains unconfirmed.

The default Secret Service alias changed from / to the Default Keyring
collection. Locked was false, the prompter was gone, Chrome (331087) had
the M23B title and the server received the page's enumeration at 12:39:37.
Secure context was true with zero camera inputs before consent. No password
was read or entered by the agent.

## Physical interaction

Chrome's first-run search-engine chooser covered the test page. The first
window ran from 12:41:55 to 12:43:55. At production scale 2 the confirmation
control was clipped. A temporary Wayland scale of 1 exposed **Set as default**.
The second window ran from 12:44:05 to 12:46:05. Polling every two seconds
checked foreground, choice completion and page events. The chooser was
still pending when the handset locked automatically during that window.
Scale 2 was restored, the window closed with browser status 0 and the
loopback server and files were removed. The camera permission remained Ask.

The security provider recorded a fresh owner unlock at 12:46:26.
A new launch at scale 1 exposed the full chooser from the start. Chrome
347171 reproduced secure enumeration with zero inputs at 12:46:54.
During the 12:47:10 owner window the choice completed and the page became
accessible. Start at 12:48:45 returned `NotFoundError Requested device not found`
before a permission prompt. Chrome closed with status 0.

## Chrome capture boundary

The portal reported IsCameraPresent true. R13 established that UID 1000
has no direct access to hardware video nodes. The
[launch correction](evidence/m23b-r14/launch-chrome.sh) enables Chrome's
WebRTC PipeWire backend. The first corrected run (351781) also enabled
filtered camera diagnostics. It enumerated one hidden input at 12:49:02.
The browser's own permission preview linked peer 41601 at 12:49:22.
The page had no live event at that point. The owner granted camera access
in the real prompt. At 12:49:30 the page reported Nuxel-Camera live and
revealed exactly one labelled input.

The R9 observer at 12:49:36.719 associated active Chrome peer 41664 with
source 12055, owner 121436, front_main, S5K3J1 at 2-0010, model 0x30a1.
The third receiver was active. The upright 1080×1920 preview showed a
person below a wall mirror, with the ceiling above. Presented count and
media time advanced from 34 at 1.03 s to 187 at 6.08 s. The asynchronous
pixel samples for frames 1 and 157 were 62fb561c59d0cea2 and
ae3caf31d1ac1913. No image is included in the evidence.

The handset locked during the live revoke window. Chrome peer 41664
remained linked at 12:50:36. Display lock did not revoke the origin's
grant. Closing the window at 12:51:55 generated Stopped ended at 145.115 s
and exit 0. Provider PID 121453 logged sensor STREAMOFF at 12:52:00.
At 12:52:06 the R9 observer found no peers and four suspended receivers.
This verifies window-close release. Live permission withdrawal requires
its own track-ended event.

## Revocation and recovery

The second interaction window detected normal owner unlock at 12:53:13.
The staged launcher matched Git (SHA-256 c3b5d4c2…).
With no diagnostic switches, the new process enumerated Nuxel-Camera
at 12:53:19 and delivered video at 12:53:26. The original owner grant
remained in effect. The agent used the normal site panel's Camera toggle
to revoke only the loopback origin. Chrome fired Track ended at 12:54:14
(currentTime 47.652 s). Sensor STREAMOFF followed at 12:54:19.
At 12:54:25 Start returned NotAllowedError Permission denied. Chrome's
camera setting was Block and the observer at 12:54:27 reported no peers
and all receivers suspended.

The guarded front_aux transition completed at 12:54:34. Chrome's Reset
permission restored Ask. Reload at 12:54:46 returned one hidden label.
The new permission preview at 12:55:02 linked peer 42729 to source 42664.

The owner allowed recovery at 12:56:54. The page reported 1080×1920,
26 frames at 1.01 s and 317 at 13.15 s. Decoded samples 268 and 292
were 08816bb9d4e869c3 and 0b918332fb1a510a. The visible subject was
upright in the wider portrait view. At 12:57:12.635 the R9 observer
identified active Chrome peer 43123 on serial 42664, owner 364309,
front_aux, 6-0010 S5K4HA model 0x48ab and the fourth receiver active.

## G5 decision · PASS with the PipeWire launch option

| Mandatory row | Result | Observation (CET) |
| --- | --- | --- |
| Production profile and secure context | PASS | UID 1000, real Default Keyring, loopback isSecureContext true |
| Enumeration and consent | PASS | One hidden input before grant, Chrome prompt, owner decision, one labelled Nuxel-Camera after grant |
| Front-main getUserMedia and upright video | PASS | S5K3J1, peer 41664, increasing decoded count and time, changing pixels |
| Live revoke and denial | PASS | Site control, Track ended, STREAMOFF, NotAllowedError and no peers |
| Reset, fresh permission and recovery | PASS | Ask, hidden label, native prompt and owner grant |
| Auxiliary getUserMedia and upright video | PASS | S5K4HA, peer 43123, increasing decoded count and time, changing pixels |
| Repeated Start and Stop | PASS | Live starts at 12:49:30, 12:53:26, 12:56:54 and 12:57:15. Stopped ended on page hide at 12:51:55 and on Stop at 12:57:13. Live withdrawal tested separately. |
| GUI close, process exit and idle | PASS | 12:51:55 clean exit 0 after capture, STREAMOFF at 12:52:00 and zero peers at 12:52:06 |

The auxiliary Stop at 12:57:13 ended a live track at 19.382 s. Restart
two seconds later reached 1,418 presented frames at 59.31 s by 12:58:14.
After SSH returned, the server log confirmed both transitions at 13:01:47.
The auxiliary receiver was still active then. SSH dropped during cleanup.
The previous boot's journal records system reboot at 13:02:08. The agent
issued no reboot command. The final process exit status was lost, so the
clean shutdown row relies exclusively on the earlier measured exit.
The reboot supplies no evidence for that row.

Qualification covers the [tested launcher](evidence/m23b-r14/launch-chrome.sh)
and stock profile. The R13 invocation without this option did not
expose the camera in this test. No global browser flags, desktop entries,
hardware node permissions or browser security settings were changed.

## G6 integration and restoration · PASS

[Checkpoint ledger](evidence/m23b-r14/checkpoint-ledger.json) ·
[R13 integration evidence](mission23b-r13-final-acceptance.md#integrated-smoke)

The Chrome consumer followed the single provider across the guarded role
change. The app lost access on revoke. The same origin recovered after
consent and delivered the auxiliary stream. No camera implementation or
calibration bytes changed. The launcher changes only this invocation.
R13's source reconciliation and physical transport results still apply.

On boot `8b3d8a9c-8668-43b3-aee2-8872c96f2245` the handset came up
on front_aux at display scale 1. Restored scale 2 and selected front_main
through the guarded system service. The reboot cleared the volatile
harness. A loopback camera grant survived. With Chrome closed and the
handset locked, the agent removed only the test origin's camera exception
from Default/Preferences as UID 1000. The rest of the file was preserved
and the parsed result compared with the original minus that member.
Final camera default Ask, zero matching exceptions. Default Keyring
alias retained. Other owner preferences left intact.

At 13:04:16–28 CET the approved loaded stack and all 22 strict runtime
digests passed. R8 grant and state comparisons matched 6/6. Global policy
matched R9. XDG host and COSMIC yes, Snapshot no. Portal present. The R11
timeout file matched byte for byte (300000 ms, never false, lock after
5000 ms). Button manager active, shell and security provider locked.
Torch zero, no idle inhibitor, failed units, Chrome, crashpad, prompter,
diagnostic worker, harness directory or port 18743 listener.

Provider 10760 active with zero restarts, owner 10768 and ISP 10783.
Sensor STREAMOFF at 13:03:58. The R9 observer at 13:04:26.518 found one
source (147), zero peers, S5K3J1 on front_main and four suspended receivers.
The sensor itself was suspended. No reboot initiated by the agent, no
flash and no build.

## Final matrix

| Gate | Decision | Evidence |
| --- | --- | --- |
| G1 privacy | PASS | [R13](mission23b-r13-final-acceptance.md#acceptance) and R14 site withdrawal and restoration |
| G2 native applications | PASS | [R13](mission23b-r13-final-acceptance.md#acceptance) |
| G3 production Camera Web | PASS | [R13](mission23b-r13-final-acceptance.md#acceptance) |
| G4 Firefox WebRTC | PASS | [R13](mission23b-r13-final-acceptance.md#acceptance) |
| G5 Chrome WebRTC | PASS | R14 Chrome rows above with WebRtcPipeWireCamera |
| G6 integrated regression | PASS | R13 five sensors and DMA-BUF, R14 Chrome integration and verified idle |

All six non-power gates are closed. M18B power qualification remains
pending. M12 artistic calibration stays deferred.
