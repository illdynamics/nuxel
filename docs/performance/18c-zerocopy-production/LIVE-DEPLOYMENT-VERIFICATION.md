# LIVE-DEPLOYMENT-VERIFICATION (PERF18C)

Verified on the physical phone (root@10.11.12.99) during this mission:

| Check | Result |
|-------|--------|
| SSH reachable | yes |
| Kernel unchanged | `4.14.253-gf7194c1d15ed-dirty` |
| Presentation owner | `nuxel-wl-fb` (CPU bridge) |
| Zero-copy presenter | NOT running (opt-in only) |
| Compositor (phoc) | running (1 process) |
| Failed units | 0 |
| `/dev/fb0` | present |
| `/dev/udmabuf` | present (0666) |
| `/dev/mali0` | present (0666) |
| Wayland socket | `/run/nuxel-wayland/wayland-0` present |
| Rollback script | `/usr/local/bin/nuxel-perf18c-rollback.sh` installed + tested |
| Backup | timestamped sha256 manifest at `/root/nuxel-perf18c-backup-*/` |

## Zero-copy bounded test (this mission)

- `nuxel-zc-present-prod2` started, acquired single-owner lock, allocated a
  3-buffer pool, presented frame 1 (`presented=1 failed=0`), then the compositor
  closed the connection on frame 2 (strace `recvmsg()=0`).
- This reproduces the panfrost LINEAR udmabuf import blocker documented in
  ZERO-COPY-PROOF.md and FINAL_REPORT.md; it is not a presenter bug.

The phone was left in the clean, stable CPU-bridge state.
