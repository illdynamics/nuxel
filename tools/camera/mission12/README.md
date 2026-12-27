# Mission 12 experimental qualification artifacts

`qualsensor-rel.py` is recovered from `/root/pw-fix/qualsensor-rel.py`.
Cleanup now matches the exact configured ISP executable and exact marker argument,
including the experimental `nuxel-isp-rel` name. Consumer timeout also executes
worker cleanup. This harness reports measurements; its historical `ok` flag only
means some buffers arrived and MUST NOT be interpreted as Mission 12 acceptance.

`async-ring.experimental.patch` backports the buffer-ID exchange visible in the
recovered PipeWire 1.6.12 source into the existing experimental 1.4.11 tree.
Apply with `patch -p1`; rebuild using `ninja -C /root/pw-fix/build`.
It is NOT a qualified production fix. The base experimental tree already contains
other changes; this patch alone does not reproduce that whole tree.

Client-only test against stock daemon failed: 365 delivered buffers in 60 seconds,
last delivery at 12.13 seconds, while physical capture processed 1829 frames with
zero source gaps. Candidate library SHA-256:
`0c2addfbf9f75f807effb92de64933ceeabad6c9539b997e77b02c8ae5ba7556`.
No busy checks or reference counts were bypassed.

## 2026-12-22 ownership-safety qualification helpers

These three helpers proved the server-side `module-client-node` dead-consumer
busy-retirement correction (see `docs/camera/mission12-reconnect-escalation.md`)
on the final installed artifacts:

- `multi-consumer.py` — starts one isolated publisher and two concurrent
  consumers (a GStreamer `pipewiresrc` consumer and a minimal native
  `pw_stream` consumer), SIGKILLs one, and verifies the survivor keeps
  full-rate clean delivery across and after the kill; then five alternating
  hard kills plus a fresh consumer, and a graceful SIGTERM plus a fresh
  consumer.  Proves the retirement does not clobber a live consumer's
  reference (count>1) and that `EBUSY` default contention is intact.
- `link-removal-test.py` (with `native-reconnect.c`) — disconnect the link
  (`pw_stream_disconnect()`) while the client object stays alive, renegotiate
  caps (`pw_stream_update_params`), reconnect for several generations, then a
  fresh GStreamer consumer.  Exercises link removal, buffer renegotiation,
  old-generation retirement and reconnection.
- `native-reconnect.c` — the native consumer used by the link-removal test;
  negotiates `SPA_META_Header` so PTS/sequence continuity is checked per
  generation.

Build `native-reconnect.c` against the handset's libpipewire-0.3 from the
staged PipeWire headers, e.g.:

    gcc -O2 -I/root/pw-fix/stage/root/pw-fix/inst/include/pipewire-0.3 \
        -I/root/pw-fix/stage/root/pw-fix/inst/include/spa-0.2 \
        -o native-reconnect native-reconnect.c /usr/lib64/libpipewire-0.3.so.0

The reconnect escalation's "BLOCKED" labels describe the 2026-12-21 state
before the `module-client-node` correction; that correction, its tracked
patch (`shell/nuxel-camera-portal/pipewire/`), the installer
(`shell/nuxel-camera-portal/install-pipewire-client-node.sh`) and the 2026-12-22
qualification results supersede them.
