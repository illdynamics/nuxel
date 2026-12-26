# Mission 21 — final accelerated lifecycle acceptance

Status: live candidate deployed; mandatory revised gates remain open.

Historical evidence retained in the accelerated pipeline and 60 FPS
investigation documents: 20 direct start/stop cycles, 10 forced consumer
reconnect cycles, five-sensor smoke and a 60-second full-rate rear-ultrawide
direct run. These results precede the final-finisher buffer correction.

Deployed source corrections: MemFd fallback RAW ownership,
EGL fence retirement after context binding, and integrity worker join before
RAW map teardown. Teardown now finishes submitted GPU work and destroys
remaining fences on the owning EGL context before releasing RAW imports. It
unmaps the actual exported buffer length. The idle V4L2 recycle path cannot
reuse the old RAW DMA-BUF exports and EGL imports after REQBUFS; the candidate
exits that generation for the provider's bounded restart instead of rendering
stale storage. Seamless accelerated idle reacquisition remains BLOCKED until
fresh export/import renewal and physical consumer tests pass.

Application close/reopen, recording cycles, 20 directed lens edges, ten idle
reacquisitions, five 60-second streams, 600-second sustained load and privacy
regression are pending on the updated artifact. No revised-scope PASS is
claimed.

## Second-pass gate review

| Gate | State | Evidence still needed |
| --- | --- | --- |
| 01 GPU acceleration | PASS | Fresh installed-artifact GPU buffer delivery |
| 02 Native RAW export | PASS | Fresh installed-artifact export log |
| 03 RAW CPU-copy elimination | PASS | Fresh installed-artifact `copy_raw=0` |
| 04 Rear-wide application 60 FPS | BLOCKED | Graphical consumer progression and idle recycle |
| 05 GTK acceleration | PENDING | Visible preview, copies, photo, recording |
| 06 PWA acceleration | PENDING | Visible preview, bridge copies, photo, recording |
| 07 Snapshot negotiation | PENDING | Actual negotiated buffer type and graphical result |
| 08 Five sensors | PENDING | Five 60-second updated-artifact streams |
| 09 Application lifecycle | PENDING | Close/reopen and reconnect cycles |
| 10 Recording lifecycle | PENDING | Ten record cycles and resource audit |
| 11 Lens switching | PENDING | Twenty directed edges |
| 12 Idle STREAMOFF | BLOCKED | Export/import renewal and ten reacquisitions |
| 13 Sustained performance | PENDING | 600-second load and metrics |
| 14 Privacy and ownership | PENDING | Revocation and resource audit on new artifact |
| 15 CPU/MemFd fallback | PENDING | Live regression after source correction |
| 16 Durable parity | PENDING | Build, install, hashes and source parity |
| 17 Regression tests | PENDING | C build and live ownership tests |
| 18 Scope transfer | PASS | Transfers recorded in mission brief and plan |

Revised scope verdict: `MISSION_21_BLOCKED`. Original broader contract:
`MISSION_21_IMPLEMENTATION_COMPLETE_PENDING_FINAL_QUALIFICATION` remains
historical, pending the transferred missions. `MISSION_22_READY=NO` until
the idle RAW import lifecycle and application starvation are qualified.

## 2026-12-26 R4 live deployment checkpoint

Source `2449fbea` (ISP source SHA-256 `2897e3f04dd262bc855d70a054b3e54642fc0d6556b82c86a6e12f8f9a292566`) was deployed as `/usr/libexec/nuxel/nuxel-isp` SHA-256 `031947ef7b3650809996726f42ff9484216b5ab18e44a3a7dbf4be78c4be802c`. The prior executable and provider/config copies are at `/root/nuxel-camera-rollback/mission21-r4-20261226/` with `SHA256SUMS`. Rollback: copy the saved `nuxel-isp` to a temporary file in `/usr/libexec/nuxel`, verify its SHA-256, atomically rename it to `nuxel-isp`, then restart only `nuxel-camera-provider.service` and check its status. No rollback was needed during this checkpoint.

Fresh provider generation: an authorized `nuxel` PipeWire client consumed 60 buffers with `gst-launch-1.0 pipewiresrc path=69 num-buffers=60 ! fakesink`; exit 0. Publisher negotiated DmaBuf; shutdown counters showed 61 GPU frames, `copy_raw=0`, `copy_pub=0`, `upload=0.000ms`, zero source gaps and zero PipeWire no-buffer events. A subsequent fresh-generation 3,600-buffer run exited 0; engine counters showed 3,613 GPU frames in 66.111 seconds, **54.7 processed FPS**, 3,937 source frames, zero sequence gaps, zero `pw_nobuf`, `copy_raw=0`, `copy_pub=0`, and `upload=0.000ms`. This is sustained generic transport, below the 60 FPS target. It does not qualify graphical preview or the required 600-second load.

After five-second idle STREAMOFF, the same authorized client timed out after nine seconds (`rc=124`, zero delivered buffers). The engine logged `RAW dmabuf idle reacquisition requires fresh engine generation`, then exited safely; the provider restarted it after two seconds, but the client remained linked to the old node. This proves an idle reacquisition defect at the V4L2/export generation to PipeWire node continuity boundary. A permanent fix requires rebuilding RAW exports and EGL imports for the new REQBUFS generation while preserving the linked PipeWire node, or an equivalent reconnect contract. Never reuse old exports. Gates 04 and 12 remain BLOCKED; application, endurance and privacy gates remain PENDING. Gate 16 source/build/install parity is PASS for this ISP artifact only. Gate 17 provider suite: 10 passed, 4 skipped on host; physical ownership regression remains PENDING. M21 revised scope remains `MISSION_21_BLOCKED`; `MISSION_22_READY=NO`. Reboots/flashes: 0/0.
## Subsequent live RAW generation correction

The ISP now detaches EGL on its owning PipeWire data thread, joins the integrity worker, stops the loop, finishes GPU work, destroys old fences/EGLImages/textures, unmaps exact RAW export lengths, closes old export fds, and then creates a new V4L2 REQBUFS generation with fresh exports. It restarts the same published PipeWire node. The first candidate delivered one idle cycle but failed the next because EGL remained bound to the old data thread; the second candidate added explicit data-thread detach. Installed second-candidate SHA-256: `52ef327bf042bf2643405624e0c1795dedf396559ab62541b59984fe885f7c5a`. Rollback: `/root/nuxel-camera-rollback/mission21-r4-recycle-v2-20261226/` (prior candidate); original pre-R4 executable: `/root/nuxel-camera-rollback/mission21-r4-20261226/`.

Ten consecutive authorized generic PipeWire client cycles after five-second idle STREAMOFF each delivered 60 buffers (`rc=0`) on unchanged node 71. Each cycle logged fresh 12-buffer exports and retained node continuity. At teardown: 600 GPU frames, zero source gaps, `copy_raw=0`, `copy_pub=0`, `upload=0.000ms`, zero no-buffer events; marker worker produced ten hashes after its restart correction. CSIS runtime power was suspended at idle. This qualifies the generic transport/reacquisition portion of gate 12; privacy indicator and graphical app reacquisition remain PENDING. Gate 04 remains PENDING for sustained 60 FPS and graphical delivery; revised mission remains `MISSION_21_BLOCKED` until mandatory gates pass. No reboot or flash.
## Active-stream recovery candidate and 120-second run

The installed v4 ISP SHA-256 `d9cd3abcfe2b0ed0a750b3d7b3625e96bec0c423b4711d45e1cae5764ea8b611` also routes bounded active capture-stall recycle through fresh RAW exports and EGL imports, retaining the PipeWire node. It queries the new V4L2 bytes-per-line for the EGL import pitch. Its predecessor delivered 4,421 frames at 60.0 FPS over 73.662 seconds with zero gaps, then V4L2 stalled and its unconverted RAW recycle path ended the node. The v4 candidate delivered 7,241 frames at 60.0 FPS over 120.684 seconds with zero gaps, zero `pw_nobuf`, `copy_raw=0`, `copy_pub=0`, and `upload=0.000ms`. The 600-second final load is still required; this shorter result is not endurance PASS.
