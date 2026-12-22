# Mission 12 final reconnect breakthrough (FLASHAGEDDON) — evidence index

This directory is the audit trail for the 2026-12-22 reconnect/ownership
breakthrough and its qualification.  Raw logs, binaries and private media stay
on the handset under `/root/cam-m12-final/`; nothing private is committed here.

## What was proven

- Root cause (2026-12-21, `docs/camera/mission12-reconnect-escalation.md`):
  a hard-killed consumer orphans its `spa_meta_busy` shared-memory reference;
  the surviving native publisher then gets `EBUSY` from
  `pw_stream_dequeue_buffer` forever.
- Correction: server-side `module-client-node` retirement in
  `client_node_resource_destroy()` — retires exactly a stable `count == 1`
  reference on the dead consumer's exported input mix with a
  compare-exchange (count>1 = a live consumer's reference, left alone).
  Tracked patch: `shell/nuxel-camera-portal/pipewire/0001-client-node-retire-dead-consumer-busy.patch`;
  installer: `shell/nuxel-camera-portal/install-pipewire-client-node.sh`.
  Installed artifact SHA256
  `743dccca05d1747d8d1bdebb755799cf7e659b14c5c4c59806d1f78e08f3df1e`.
- Before: reconnect throughput ~11-14 FPS with persistent EBUSY.
  After (installed final artifacts, boot `acc5a30a…`, kernel #18):
  reconnect after 3 SIGKILLs passed on all five physical cameras at
  300/300/299/302/240 buffers per 10 s (30.0/30.0/29.9/30.2/24.0 FPS),
  zero busy, zero dup/invalid/backward PTS.

## Key result files

- `runs/prod-reconnect-matrix.cas.json` — 5-role reconnect matrix on the
  final CAS-hardened module.
- `runs/multi-consumer-cas.out` — two concurrent consumers, SIGKILL one,
  survivor unaffected; five hard kills; graceful SIGTERM; fresh consumer.
- `runs/link-removal-renegotiate-cas.out` — link removal while the client
  stays alive, `pw_stream_update_params` renegotiation, four reconnect
  generations, fresh GStreamer consumer.
- `runs/cycles-50-cas.json` — final-artifact 50-cycle matrix, 50/50 strict +
  50/50 steady (also embeds the 60-second matrix: 1801/1801/1803/1814/1440).
- `runs/cycles-50-cas-attempt1-49of50.json` — first 50-cycle attempt with a
  single transient strict miss (front main cycle 2, 176 buffers in 6 s), kept
  for honesty.
- `runs/front_main-cycles-rerun.json` — front-main 10-cycle rerun, 10/10.

- `runs/endurance/<role>-600.json` — final-artifact 600 s endurance (5/5):
  18007/18008/18017/18159/14402 buffers at 30.01/30.01/30.03/30.27/24.00 FPS,
  zero busy, zero dup/invalid/backward PTS.
- `runs/switch-20.log` — 20 directed switching transitions, PASS.
- `runs/concurrency-crash.log` — concurrent-client rejection + inherited-lease
  recovery, PASS.

## Scripts

The `*.py` / `*.sh` / `*.c` files here are the (historical, untrimmed) scripts
the previous agent used while developing the correction.  The consolidated,
curated test tools live in `tools/camera/mission12/` and the tracked patch in
`shell/nuxel-camera-portal/pipewire/`.  `multi-consumer.py` and
`link-removal-test.py` / `native-reconnect.c` were promoted there.
