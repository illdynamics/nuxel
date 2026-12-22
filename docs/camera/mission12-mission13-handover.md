# Mission 12 -> Mission 13 handover (camera imaging foundation)

Mission 12 leaves a qualified five-eye imaging foundation for Missions 13-23.
This handover lists what Mission 13 (PipeWire and camera portal) and the
downstream missions can rely on.  Missions 13-23 are NOT started.

## Final production artifacts

Boot `acc5a30a-2d49-4a83-9819-2b08867fb0f9`, kernel
`4.14.253-g73727632c863-dirty #18` (unchanged; no reboot/flash in Mission 12).

| Artifact | Path | SHA256 |
| --- | --- | --- |
| Native ISP | `/usr/libexec/nuxel/nuxel-isp` | `e7927f89cd7960412bfe3148518611572a6a86e33aa5d25787f6accd5380fe9f` |
| Still lib | `/usr/lib64/libnuxelisp.so` | `3de682bec2cae389d5e87f584092e415aafaa26577439c084d3f423a3021bb1d` |
| Runtime gate | `/usr/lib/nuxel/nuxel-camera-runtime` | `20be9688a83b2e2c977140ddafa27a1518c09bf7471b7335b36ee336ec749e61` |
| Runtime approval | `/etc/nuxel/camera/runtime-approved.json` | `9bd17bba1cf46f4d28916c066a50af01fa54f7c7ea0d6abb09e6108c5f667e39` |
| PipeWire client-node | `/usr/lib64/pipewire-0.3/libpipewire-module-client-node.so` | `743dccca05d1747d8d1bdebb755799cf7e659b14c5c4c59806d1f78e08f3df1e` |
| Stock core | `/usr/lib64/libpipewire-0.3.so.0.1411.0` | `14f7aa4e2650f10b0e11a7442fc40f5a320fd1333f8caa1eaf9c4062a5ac8530` |
| Stock GStreamer pipewire | `/usr/lib64/gstreamer-1.0/libgstpipewire.so` | `7d0f31e195e027a524161640b8a6f001f56ca2cd9e3247d4ad2267433ecf499f` |

Source: branch `cs/pwn-cam-final`, PR #126 (open/unmerged).  The PipeWire
correction is tracked at
`shell/nuxel-camera-portal/pipewire/0001-client-node-retire-dead-consumer-busy.patch`
with installer `shell/nuxel-camera-portal/install-pipewire-client-node.sh`.
The ISP/still/runtime come from `shell/nuxel-camera-portal/` via
`install-camera-provider.sh`.

## Camera role mapping (stable)

| Role | Sensor | Capture node | Source mode | CFA | Delivered node |
| --- | --- | --- | --- | --- | --- |
| rear_main | S5K2L4 | /dev/video0 | 2016x1512 @30 | GRBG10LE | `org.nuxel.Camera.main` |
| rear_wide | S5K3P9 | /dev/video1 | 2304x1728 @60, decimated to 30 | GRBG10LE | same, role-selected |
| rear_tele | S5K3M3 | /dev/video2 via `--switch rear_tele` lease | 2016x1512 @30 | GRBG10LE | same, role-selected |
| front_main | S5K3J1 | /dev/video2 via `--switch front_main` lease (shared CSIS 17050000) | 1824x1368 @30 | GRBG10LE | same, role-selected |
| front_aux | S5K4HA | /dev/video3 | 3104x2326 @24 | GRBG10LE | same, role-selected |

Output: 1920x1080 NV12 through PipeWire (`org.nuxel.Camera.main` by default,
or a caller-chosen node name for isolated tests).  Telephoto and front main
share `/dev/video2`; every switch goes through the guarded runtime lease.
Rear ultrawide's 60 fps source is deliberately decimated to 30 fps for the
current processed preview rate.

## Interfaces

- Live preview publisher: `nuxel-isp <out_w> <out_h> <black> <white> <rgain> <ggain> <bgain> <node_name> <flags> <marker> <src_w> <src_h> <dev> [--ae --subdev DEV] [--src-fps N]`
  (see `shell/nuxel-camera-portal/nuxel-isp.c`), publishing a `pw_stream`
  OUTPUT/DRIVER/RT_PROCESS NV12 stream.
- Still capture: native RAW10 via `/usr/local/libexec/nuxel-camera-rawdump`
  plus `raw2jpeg.py` (native demosaic + orientation + front mirror), using the
  per-sensor profile in `/etc/nuxel/camera/calibration/`.
- Profiles: `s5k2l4-rear-main.json`, `s5k3p9-rear-ultrawide.json`,
  `s5k3m3-rear-telephoto.json`, `s5k3j1-front-main.json`,
  `s5k4ha-front-aux.json` (all currently `calibrated:false`; see limitations).
- Switch lease: `/usr/lib/nuxel/nuxel-camera-runtime --switch ROLE --command ...`
  (flock-based; `--status` reports bound sensors).

## Buffer ownership correction

The server-side `module-client-node` retire (details in
`docs/camera/mission12-reconnect-escalation.md`) makes unclean consumer exits
and reconnect safe: after a dead consumer is torn down the publisher no longer
sticks at `EBUSY`, and a live consumer sharing the same output pool is not
disturbed (only a stable `count == 1` reference is retired with a CAS).
Downstream Missions 13-23 can rely on:
- reconnect after SIGKILL/SIGTERM of a consumer at full rate;
- two concurrent consumers, one killed, survivor unaffected;
- link removal while the client stays alive and renegotiation/reconnect.

## Known genuine hardware limitations (carried forward)

- AF, flash, optical stabilisation, dynamic orientation: NOT implemented.
- Exposure, analogue gain and vertical blank are the only writable controls.
- Normal-light optical qualification is not yet claimed: the installed
  profiles are `calibrated:false` and colours remain source-backed defaults.
- The rear ultrawide 60 fps source is decimated to 30 fps processed output.
- `front_aux` (S5K4HA) is used as the front auxiliary; Mission 23 will
  repurpose it as the front ultrawide.

## Mission 13 entry prerequisites

1. Mission 12 PASS (`MISSION_12_ENGINEERING_PASS` + `READY_FOR_MISSION_13=YES`).
2. Use the installed artifacts above (verify hashes before/after).
3. The camera portal service (`nuxel-camera-portal`) is session-scoped and
   intentionally disabled at the system level; Mission 13 owns enabling it,
   D-Bus/portal policy, per-app authorization and revocation.
4. Run tests through the guarded switch lease only; never hold hardware
   concurrently across roles.

## Test commands (on the handset, root)

- 60 s matrix + cycles: `python3 tools/camera/mission12/qualsensor-rel.py all 60 10`
  with `NUXEL_QUAL_OUTPUT=... NUXEL_CYCLE_SECONDS=6`.
- 600 s endurance: `tools/camera/mission12/run-final-endurance.sh`.
- Reconnect matrix: `python3 /root/cam-m12-final/qual-final/prod-reconnect-matrix.py`.
- Buffer-ownership safety: `python3 tools/camera/mission12/multi-consumer.py`,
  `python3 tools/camera/mission12/link-removal-test.py`.
- Switching regression: `python3 /root/cam-m12-final/regression/camera-switch-test.py`.
- Verify loaded PipeWire module: `grep client-node /proc/$(pgrep -x pipewire)/maps`.

## Rollback

- PipeWire module: restore `/root/nuxel-camera-rollback/libpipewire-module-client-node.so.stock-2d573667`
  to `/usr/lib64/pipewire-0.3/libpipewire-module-client-node.so` then
  `systemctl restart nuxel-audio-session.service`.  The previous
  reconnect-candidate `...fa91d1f9-candidate-before-cas` is also retained.
- ISP/still/runtime: `/root/cam-m12-final/rollback/final-userspace/`.
- No reboot/flash was performed; boot ID and kernel are unchanged.
