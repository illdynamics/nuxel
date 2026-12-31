# Mission 24 — Mode Negotiation (transactional switching)

Implementation: `shell/nuxel-camera-portal/nuxel_camera_switch.py`
(`TransactionalModeSwitcher`, batch 3 `2e7efcb1`). Tests:
`tools/s10plus/tests/test-mission24a-switching.py` — 32 tests, all passing.

## Boundary sequence (§10 order, enforced)

1. validate_sensor_mode — allowlist + gates + model resolution (fail closed on unknown ids).
2. permissions — camera:capture capability check.
3. privacy_state — provider privacy block refuses the switch.
4. ownership — runtime ownership of the sensor unit.
5. recording_state — mode changes refused while RECORDING_ACTIVE (previous config exists and target differs).
6. dependencies — kernel/subdev availability for the hardware path.
7. preserve_previous — snapshot of the working configuration captured before any mutation.
8. quiesce_capture → 9. drain_buffers → 10. resolve_fences_dma_buf → 11. stop_streaming (hardware boundaries begin here).
12. apply_sensor_config — V4L2 subdev: CID mode select `0x00a00001+0x1a82` (s10-compat.h), ioctl `0xC008561C` for sensor controls; `_subdev_set_fmt` negotiated resolution.
13. apply_receiver_config — matching MIPI/receiver configuration from the same §39 row.
14. renegotiate_buffers → 15. restart_streaming → 16. verify_runtime_output (frozen/stale output rejected: identical seq+timestamp = FROZEN_OUTPUT) → 17. publish_active_config.

## Rollback

Deterministic `_rollback` re-applies the preserved previous configuration
through the same pipeline, drains orphaned buffers and releases GPU fences /
DMA-BUF ownership before republishing. Fault injection (`FaultInjectionInterface`,
one-shot per boundary) is exercised at EVERY one of the 17 boundaries with
rollback verification; all pass. Mocked hardware responses are clearly labelled
in tests — physical evidence remains M24B.

## Max-still capture (§12)

`capture_max_still(role, still_mode)` performs a transactional transition to the
maximum-resolution photo mode, captures, then restores the previous preview
configuration even when capture fails mid-flight. Recording-state restrictions
apply; publication is atomic via the bridge media store.

## GTK binding

`shell/nuxel-camera-native/nuxel_camera_native.py` uses `V4L2Adapter` when
`/dev/v4l-subdev0`, `/dev/v4l-subdev1` and `/dev/video0` exist; otherwise an
honest provider-default fallback (no fabricated hardware behaviour). Transition
feedback and active-mode indication ("Active: mode · WxH · fps sensor") are
wired to the same switcher.
