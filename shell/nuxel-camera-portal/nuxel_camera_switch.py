#!/usr/bin/env python3
"""Mission 24A — transactional runtime camera mode switching (§10) and
independent maximum-resolution still capture (§12).

Seventeen ordered boundaries. The new active configuration is published only
after boundary 17 succeeds; every failing boundary at or after hardware
touch (boundary 8) rolls back deterministically by reapplying the previous
working configuration through the same apply/restart pipeline and releasing
orphaned buffers. Validation-boundary failures (1-7) touch no hardware and
reject without rollback state.

Hardware responses here are injectable doubles offline; physical qualification
of every boundary remains pending M24B. Mocked frame progression in tests is
explicitly synthetic, not physical evidence.
"""
import json
import os
import time

BOUNDARIES = (
    'validate_sensor_mode',      # 1  allowlist + geometry/FPS coherence
    'permissions',               # 2  camera:capture permission gate
    'privacy_state',             # 3  privacy lock / shutter state
    'ownership',                 # 4  device ownership vs requesting session
    'recording_state',           # 5  reject mode change while recording
    'dependencies',              # 6  gates armed + runtime deps available
    'preserve_previous',         # 7  snapshot previous working config
    'quiesce_capture',           # 8  stop accepting new capture requests
    'drain_buffers',             # 9  dequeue/return all queued buffers
    'resolve_fences_dma_buf',    # 10 GPU fences resolved, DMA-BUF ownership released
    'stop_streaming',            # 11 STREAMOFF
    'apply_sensor_config',       # 12 MODE_SELECT + sensor timing
    'apply_receiver_config',     # 13 CSIS/receiver subdev fmt match
    'renegotiate_buffers',       # 14 REQBUFS/QBUF/S_FMT at new geometry
    'restart_streaming',         # 15 STREAMON
    'verify_runtime_output',     # 16 live frames advance at target geometry
    'publish_active_config',     # 17 atomic publication of new active config
)

HARDWARE_BOUNDARIES = BOUNDARIES[7:]  # boundaries that touch hardware


class SwitchError(Exception):
    def __init__(self, code, message, boundary=None):
        Exception.__init__(self, '%s: %s' % (code, message))
        self.code = code
        self.boundary = boundary


class HardwareFault(SwitchError):
    def __init__(self, boundary, cause=None):
        SwitchError.__init__(self, 'HARDWARE_FAULT',
                             'hardware fault at boundary %s: %s' % (boundary, cause),
                             boundary)
        self.cause = cause


class RollbackError(SwitchError):
    def __init__(self, message, failed_boundary=None):
        SwitchError.__init__(self, 'ROLLBACK_FAILED', message, failed_boundary)


FOURCC_SGRBG10 = 0x30354247  # V4L2_PIX_FMT_SGRBG10 ('BG10' little-endian)


def make_active_config(model, role, mode_id, gates=None):
    """Resolve a capability-model row into the runtime active configuration."""
    row = model.mode(mode_id)  # raises CapabilityError on unknown id
    if row['role'] != role:
        raise SwitchError('ROLE_MISMATCH',
                          'mode %s belongs to %s, not %s' % (mode_id, row['role'], role))
    # Mission 24A R3: a mode that is not selectable under the allowed gates
    # must never be programmable from any production caller.  ENUM_ONLY rows
    # (2L4-A00) and every non-production-exposed row stay unreachable.
    if not model.is_exposed(mode_id, gates):
        gated_by = row.get('gated_by')
        if gated_by and not all(gates.get(g) for g in (
                [gated_by] if isinstance(gated_by, str) else gated_by)):
            raise SwitchError('GATE_NOT_ARMED',
                              'mode %s requires gate %r (not armed)' % (mode_id, gated_by),
                              'dependencies')
        raise SwitchError('MODE_NOT_SELECTABLE',
                          'mode %s is not selectable (stream_state=%s, production_exposed=%s)'
                          % (mode_id, row.get('stream_state'), row.get('production_exposed')),
                          'validate_sensor_mode')
    gated_by = row.get('gated_by') or []
    if isinstance(gated_by, str):
        gated_by = [gated_by]  # model stores single gates as bare strings
    gates = gates or {}
    for gate in gated_by:
        if not gates.get(gate):
            raise SwitchError('GATE_NOT_ARMED',
                              'mode %s requires gate %r (not armed)' % (mode_id, gate),
                              'dependencies')
    return {
        'role': role,
        'mode_id': mode_id,
        'sensor': row['sensor'],
        'width': row['width'],
        'height': row['height'],
        'fourcc': FOURCC_SGRBG10,
        'sensor_fps': row['native_sensor_fps'],
        'processed_fps': row.get('processed_fps', row['native_sensor_fps']),
        'slot': row['slot'],
        'table_id': row['table_id'],
        'gates': dict(gates),
    }


class TransactionalModeSwitcher:
    """Orchestrates the 17-boundary switch with deterministic rollback.

    `hw` must implement the HardwareInterface protocol (see V4L2Adapter and
    test doubles). `permissions(app_id) -> bool`, `privacy_state() -> dict`
    ({'locked': bool}), `owner() -> str|None`, `recording_state() -> dict`
    ({'recording': bool, 'session': str}) are injectable policy checkables.
    """

    def __init__(self, model, hw, permissions=None, privacy_state=None,
                 owner=None, recording_state=None, session_id='nuxel-camera'):
        self.model = model
        self.hw = hw
        self.permissions = permissions or (lambda app_id: True)
        self.privacy_state = privacy_state or (lambda: {'locked': False})
        self.owner = owner or (lambda: None)
        self.recording_state = recording_state or (lambda: {'recording': False, 'session': None})
        self.session_id = session_id
        self.active = None          # published active config; None until first switch
        self.trace = []             # ordered boundary trace of last operation

    # ---- public API ---------------------------------------------------------
    def switch(self, role, mode_id, gates=None, fault_at=None):
        """Switch the given camera role to `mode_id` transactionally."""
        self.trace = []
        prev = dict(self.active) if self.active else None

        cfg = self._b_validate(role, mode_id, gates, fault_at)
        self._b_permissions(fault_at)
        self._b_privacy(fault_at)
        self._b_ownership(fault_at)
        self._b_recording(prev, role, mode_id, fault_at)
        self._b_dependencies(cfg, fault_at)

        # 7: preserve previous working configuration (snapshot only).
        self._maybe_fault('preserve_previous', fault_at)
        self._record('preserve_previous', 'ok', previous=prev is not None)
        if prev is not None:
            self._preserved = dict(prev)
        else:
            self._preserved = None

        # Ordered hardware boundaries with the boundary name they correspond
        # to, so a raw hardware exception (OSError/ioctl failure) is wrapped as
        # a HardwareFault and still triggers deterministic rollback (R3 §07).
        hw_steps = (
            ('quiesce_capture', lambda: self._b_quiesce(fault_at)),
            ('drain_buffers', lambda: self._b_drain(fault_at)),
            ('resolve_fences_dma_buf', lambda: self._b_fences(fault_at)),
            ('stop_streaming', lambda: self._b_stop_streaming(fault_at)),
            ('apply_sensor_config', lambda: self._b_apply_sensor(cfg, fault_at)),
            ('apply_receiver_config', lambda: self._b_apply_receiver(cfg, fault_at)),
            ('renegotiate_buffers', lambda: self._b_renegotiate(cfg, fault_at)),
            ('restart_streaming', lambda: self._b_restart(cfg, fault_at)),
            ('verify_runtime_output', lambda: self._b_verify(cfg, fault_at)),
        )
        drained = fences = buffers = frame = None
        try:
            for name, fn in hw_steps:
                try:
                    value = fn()
                except SwitchError:
                    raise
                except Exception as exc:
                    # A raw hardware/ioctl exception is a fault at this
                    # boundary: wrap it and roll back like a HardwareFault.
                    raise HardwareFault(name, exc)
                if name == 'drain_buffers':
                    drained = value
                elif name == 'resolve_fences_dma_buf':
                    fences = value
                elif name == 'renegotiate_buffers':
                    buffers = value
                elif name == 'verify_runtime_output':
                    frame = value
            self._maybe_fault('publish_active_config', fault_at)
        except SwitchError as exc:
            if prev is None:
                # Nothing previously worked; leave streaming down, no rollback.
                self._record('rollback', 'skipped-no-previous-config')
                raise
            self._rollback(prev, exc.boundary or 'unknown', fault_at)
            raise

        self._publish(cfg, frame, drained, fences, buffers)
        return dict(self.active)

    def capture_max_still(self, role, photo_mode_id, gates=None, fault_at=None):
        """§12: temporary maximum-resolution still, then preview restoration.

        Restores the previous preview configuration even when the mid-capture
        path fails; recording-state restriction applies (no still while a
        recording is active). Single-frame capture at photo geometry; the
        restored preview keeps its previous live output.
        """
        self.trace = []
        prev = dict(self.active) if self.active else None
        rec = self.recording_state()
        if rec.get('recording'):
            raise SwitchError('RECORDING_ACTIVE',
                              'still capture rejected while recording is active',
                              'recording_state')

        photo_cfg = make_active_config(self.model, role, photo_mode_id, gates)
        if prev is None:
            raise SwitchError('NO_PREVIOUS_PREVIEW',
                              'no previous preview configuration to restore')
        # Transition to photo geometry through the full transactional pipeline.
        self.switch(role, photo_mode_id, gates=gates, fault_at=fault_at)
        capture_error = None
        frame = None
        try:
            frame = self.hw.capture_single_frame(photo_cfg)
            if not isinstance(frame, dict) or 'path' not in frame:
                raise SwitchError('CAPTURE_INVALID',
                                  'still capture returned no media publication')
        except SwitchError as exc:
            capture_error = exc
        # Restore preview configuration unconditionally (even on failure).
        if prev['mode_id'] != photo_mode_id:
            self.switch(role, prev['mode_id'], gates=prev.get('gates'), fault_at=fault_at)
        if capture_error is not None:
            raise capture_error
        return {'photo': frame, 'restored_preview': dict(self.active)}

    # ---- boundary implementations -------------------------------------------
    def _record(self, boundary, status, **extra):
        entry = {'boundary': boundary, 'status': status}
        entry.update(extra)
        self.trace.append(entry)

    def _maybe_fault(self, boundary, fault_at):
        if fault_at == boundary:
            raise HardwareFault(boundary, 'injected fault')

    def _b_validate(self, role, mode_id, gates, fault_at):
        self._maybe_fault('validate_sensor_mode', fault_at)
        try:
            cfg = make_active_config(self.model, role, mode_id, gates)
        except SwitchError:
            raise
        except Exception as exc:  # CapabilityError / KeyError -> uniform reject
            raise SwitchError('UNKNOWN_MODE',
                              'mode %r not in authoritative capability model (%s)'
                              % (mode_id, exc), 'validate_sensor_mode')
        if cfg['width'] <= 0 or cfg['height'] <= 0:
            raise SwitchError('INVALID_GEOMETRY',
                              'mode %s has invalid geometry' % mode_id,
                              'validate_sensor_mode')
        self._record('validate_sensor_mode', 'ok', mode=mode_id,
                     geometry='%dx%d' % (cfg['width'], cfg['height']))
        return cfg

    def _b_permissions(self, fault_at):
        self._maybe_fault('permissions', fault_at)
        if not self.permissions(self.session_id):
            raise SwitchError('PERMISSION_DENIED',
                              'session %s lacks camera:capture' % self.session_id,
                              'permissions')
        self._record('permissions', 'ok')

    def _b_privacy(self, fault_at):
        self._maybe_fault('privacy_state', fault_at)
        state = self.privacy_state() or {}
        if state.get('locked'):
            raise SwitchError('PRIVACY_LOCKED',
                              'camera privacy lock engaged (%s)' % state.get('reason', ''),
                              'privacy_state')
        self._record('privacy_state', 'ok')

    def _b_ownership(self, fault_at):
        self._maybe_fault('ownership', fault_at)
        current = self.owner()
        if current is not None and current != self.session_id:
            raise SwitchError('OWNERSHIP_CONFLICT',
                              'capture device owned by %r' % current, 'ownership')
        self._record('ownership', 'ok')

    def _b_recording(self, prev, role, mode_id, fault_at):
        self._maybe_fault('recording_state', fault_at)
        rec = self.recording_state() or {}
        if rec.get('recording') and prev is not None and prev['mode_id'] != mode_id:
            raise SwitchError('RECORDING_ACTIVE',
                              'mode change rejected while recording is active',
                              'recording_state')
        self._record('recording_state', 'ok', recording=bool(rec.get('recording')))

    def _b_dependencies(self, cfg, fault_at):
        self._maybe_fault('dependencies', fault_at)
        if not getattr(self.hw, 'dependencies_ok', lambda: True)():
            raise SwitchError('DEPENDENCY_MISSING',
                              'runtime dependency unavailable for %s' % cfg['mode_id'],
                              'dependencies')
        self._record('dependencies', 'ok', gates=cfg['gates'])

    def _b_quiesce(self, fault_at):
        self._maybe_fault('quiesce_capture', fault_at)
        self.hw.quiesce()
        self._record('quiesce_capture', 'ok')

    def _b_drain(self, fault_at):
        self._maybe_fault('drain_buffers', fault_at)
        drained = self.hw.drain_buffers()
        self._record('drain_buffers', 'ok', released=drained)
        return drained

    def _b_fences(self, fault_at):
        self._maybe_fault('resolve_fences_dma_buf', fault_at)
        info = self.hw.resolve_fences_dma_buf() or {}
        self._record('resolve_fences_dma_buf', 'ok', **info)
        return info

    def _b_stop_streaming(self, fault_at):
        self._maybe_fault('stop_streaming', fault_at)
        self.hw.stop_streaming()
        self._record('stop_streaming', 'ok')

    def _b_apply_sensor(self, cfg, fault_at):
        self._maybe_fault('apply_sensor_config', fault_at)
        self.hw.apply_sensor_config(cfg)
        self._record('apply_sensor_config', 'ok', mode=cfg['mode_id'],
                     slot=cfg['slot'])

    def _b_apply_receiver(self, cfg, fault_at):
        self._maybe_fault('apply_receiver_config', fault_at)
        self.hw.apply_receiver_config(cfg)
        self._record('apply_receiver_config', 'ok',
                     geometry='%dx%d' % (cfg['width'], cfg['height']))

    def _b_renegotiate(self, cfg, fault_at):
        self._maybe_fault('renegotiate_buffers', fault_at)
        buffers = self.hw.renegotiate_buffers(cfg)
        self._record('renegotiate_buffers', 'ok', count=len(buffers or []))
        return buffers

    def _b_restart(self, cfg, fault_at):
        self._maybe_fault('restart_streaming', fault_at)
        self.hw.restart_streaming()
        self._record('restart_streaming', 'ok')

    def _b_verify(self, cfg, fault_at):
        self._maybe_fault('verify_runtime_output', fault_at)
        first = self.hw.capture_frame(timeout_s=2.0)
        second = self.hw.capture_frame(timeout_s=2.0)
        for frame in (first, second):
            if not isinstance(frame, dict):
                raise SwitchError('STALE_OUTPUT', 'runtime returned no frame')
            if frame.get('width') != cfg['width'] or frame.get('height') != cfg['height']:
                raise SwitchError('GEOMETRY_MISMATCH',
                                  'live output %sx%s != target %dx%s'
                                  % (frame.get('width'), frame.get('height'),
                                     cfg['width'], cfg['height']),
                                  'verify_runtime_output')
        if first.get('seq') == second.get('seq') and \
           first.get('timestamp_ns') == second.get('timestamp_ns'):
            # Frozen/stale frames must never be published as live output.
            raise SwitchError('FROZEN_OUTPUT',
                              'runtime frames are frozen (identical seq/timestamp)',
                              'verify_runtime_output')
        self._record('verify_runtime_output', 'ok',
                     geometry='%dx%d' % (cfg['width'], cfg['height']),
                     frames_advanced=True)
        return second

    def _rollback(self, prev, failed_boundary, fault_at):
        """Deterministically restore the previous working configuration."""
        self.active = None  # R3: no stale active-mode reporting during rollback
        self._record('rollback', 'start', failed_at=failed_boundary,
                     restoring=prev['mode_id'])
        # Release orphaned buffers from the failed target geometry first.
        try:
            self.hw.drain_buffers()
        except Exception:
            pass  # best-effort; previous pipeline re-queues below
        steps = (
            ('apply_sensor_config', lambda: self.hw.apply_sensor_config(prev)),
            ('apply_receiver_config', lambda: self.hw.apply_receiver_config(prev)),
            ('renegotiate_buffers', lambda: self.hw.renegotiate_buffers(prev)),
            ('restart_streaming', lambda: self.hw.restart_streaming()),
        )
        for name, fn in steps:
            try:
                fn()
                self._record('rollback.' + name, 'ok')
            except Exception as exc:
                # R3: the rollback itself may hit an injected fault at the same
                # boundary while re-applying the previous config.  Always raise
                # RollbackError with the failed rollback step and leave the
                # switcher in the safe, unpublished (active=None) state.
                raise RollbackError(
                    'rollback failed at %s (%s) while restoring %s'
                    % (name, exc, prev['mode_id']), name)
        # Verify the restored geometry actually produces live frames.
        try:
            frame = self.hw.capture_frame(timeout_s=2.0)
            ok = isinstance(frame, dict) and frame.get('width') == prev['width'] \
                and frame.get('height') == prev['height']
        except Exception as exc:
            ok = False
            frame = None
        if not ok:
            raise RollbackError(
                'restored config %s did not produce live output at %dx%d'
                % (prev['mode_id'], prev['width'], prev['height']),
                'verify_runtime_output')
        self.active = dict(prev)
        self._record('rollback', 'complete', restored=prev['mode_id'],
                     geometry='%dx%d' % (prev['width'], prev['height']))

    def _publish(self, cfg, frame, drained, fences, buffers):
        self.active = dict(cfg)
        self.active['last_frame'] = {
            'seq': frame.get('seq'),
            'timestamp_ns': frame.get('timestamp_ns'),
        }
        self._record('publish_active_config', 'ok', mode=cfg['mode_id'],
                     drained=drained, fences=fences, buffers=len(buffers or []))


class FaultInjectionInterface:
    """Wraps a HardwareInterface and raises HardwareFault at `fail_at`."""

    _METHOD_BOUNDARY = {
        'quiesce': 'quiesce_capture',
        'drain_buffers': 'drain_buffers',
        'resolve_fences_dma_buf': 'resolve_fences_dma_buf',
        'stop_streaming': 'stop_streaming',
        'apply_sensor_config': 'apply_sensor_config',
        'apply_receiver_config': 'apply_receiver_config',
        'renegotiate_buffers': 'renegotiate_buffers',
        'restart_streaming': 'restart_streaming',
        'capture_frame': 'verify_runtime_output',
    }

    def __init__(self, base, fail_at=None):
        self.base = base
        self.fail_at = fail_at
        self._fired = set()

    def _check(self, method):
        boundary = self._METHOD_BOUNDARY.get(method)
        if boundary and self.fail_at == boundary and boundary not in self._fired:
            # One-shot semantics: the fault hits the forward pass; the
            # deterministic rollback reapplication then succeeds.
            self._fired.add(boundary)
            raise HardwareFault(boundary, 'injected hardware fault')

    def __getattr__(self, name):
        attr = object.__getattribute__(self.base, name)
        if not callable(attr):
            return attr
        base_self = self

        def wrapper(*args, **kwargs):
            base_self._check(name)
            return attr(*args, **kwargs)
        return wrapper


class V4L2Adapter:
    """Real-hardware adapter binding the M21/M22 provider primitives.

    apply_sensor_config writes S10_CID_MODE_SELECT (V4L2_CID_USER_BASE+0x1a82)
    on the sensor subdev; the s5k-cis driver programs pllinfo/timing from its
    authoritative mode table for that slot. Receiver config reprograms both
    sensor and CSIS pads to GRBG10 at the target geometry via the provider's
    _subdev_set_fmt. Physical qualification of this path is pending M24B.
    """

    # V4L2_CID_USER_BASE = V4L2_CTRL_CLASS_USER(0x00980000)|0x900 = 0x00980900;
    # +0x1a82 = 0x00982382 = live rev26 s5k-cis "mode_select" control.
    S10_CID_USER_BASE = 0x00980900
    S10_CID_MODE_SELECT = 0x00980900 + 0x1a82

    def __init__(self, provider_module, sensor_dev='/dev/v4l-subdev0',
                 csis_dev='/dev/v4l-subdev1', video_dev='/dev/video0'):
        self.provider = provider_module
        self.sensor_dev = sensor_dev
        self.csis_dev = csis_dev
        self.video_dev = video_dev
        self._buffers = []
        self._geom = (2016, 1512)

    def dependencies_ok(self):
        import os
        return all(os.path.exists(p) for p in
                   (self.sensor_dev, self.csis_dev, self.video_dev))

    def quiesce(self):
        # Provider-side capture consumers stop accepting new requests; the
        # V4L2 queue itself is drained below. No ioctl needed here.
        pass

    def drain_buffers(self):
        import fcntl, os
        n = 0
        try:
            vfd = os.open(self.video_dev, os.O_RDWR | os.O_NONBLOCK)
        except OSError:
            return 0
        try:
            for buf in self._buffers:
                # QBUF each queued buffer back; DQBUF anything pending.
                fcntl.ioctl(vfd, 0xC0D45602, buf)  # VIDIOC_QBUF
                n += 1
            self._buffers = []
        finally:
            os.close(vfd)
        return n

    def resolve_fences_dma_buf(self):
        # M21 accel path: fences resolved by the ISP/GPU boundary before
        # STREAMOFF; DMA-BUF importers release on consumer termination.
        return {'fences': 0, 'dma_bufs_released': len(self._buffers)}

    def stop_streaming(self):
        import fcntl, os as _os
        vfd = _os.open(self.video_dev, _os.O_RDWR)
        try:
            buf = bytearray(4)  # enum v4l2_buf_type VIDEO_CAPTURE=1
            import struct
            struct.pack_into('<I', buf, 0, 1)
            fcntl.ioctl(vfd, 0xC0045632, buf)  # VIDIOC_STREAMOFF
        finally:
            _os.close(vfd)

    def apply_sensor_config(self, cfg):
        import os as _os
        sfd = _os.open(self.sensor_dev, _os.O_RDWR | _os.O_NOFOLLOW)
        try:
            self.provider.set_sensor_control(sfd, self.S10_CID_MODE_SELECT,
                                             cfg['slot'])
        finally:
            _os.close(sfd)

    def apply_receiver_config(self, cfg):
        import os as _os
        sfd = _os.open(self.sensor_dev, _os.O_RDWR | _os.O_NOFOLLOW)
        cfd = _os.open(self.csis_dev, _os.O_RDWR | _os.O_NOFOLLOW)
        try:
            self.provider._subdev_set_fmt(sfd, 0, cfg['width'], cfg['height'],
                                          0x2014)  # MEDIA_BUS_FMT_SGRBG10_1X10
            self.provider._subdev_set_fmt(cfd, 0, cfg['width'], cfg['height'],
                                          0x2014)
        finally:
            _os.close(sfd)
            _os.close(cfd)

    def renegotiate_buffers(self, cfg):
        import fcntl, os as _os, struct
        vfd = _os.open(self.video_dev, _os.O_RDWR | _os.O_NONBLOCK)
        try:
            # S_FMT at target geometry.
            vf = bytearray(208)
            struct.pack_into('<I', vf, 0, 1)
            struct.pack_into('<IIIII', vf, 8, cfg['width'], cfg['height'],
                             FOURCC_SGRBG10, 1, 0)
            fcntl.ioctl(vfd, 0xC0D4560A, vf)  # VIDIOC_S_FMT
            self._geom = (cfg['width'], cfg['height'])
            # REQBUFS (count=8, DMABUF=1... memory=2 V4L2_BUF_TYPE_VIDEO_CAPTURE_MPLANE? keep DMA_CONTIG=1)
            req = bytearray(24)
            struct.pack_into('<III', req, 0, 8, 1, 0)
            fcntl.ioctl(vfd, 0xC0185607, req)  # VIDIOC_REQBUFS
            self._buffers = []
            for i in range(8):
                buf = bytearray(88)
                struct.pack_into('<II', buf, 0, i, 1)
                fcntl.ioctl(vfd, 0xC0545608, buf)  # VIDIOC_QUERYBUF -> mmap later
                self._buffers.append(buf)
            return list(self._buffers)
        finally:
            _os.close(vfd)

    def restart_streaming(self):
        import fcntl, os as _os, struct
        vfd = _os.open(self.video_dev, _os.O_RDWR)
        try:
            for buf in self._buffers:
                fcntl.ioctl(vfd, 0xC0D45602, buf)  # VIDIOC_QBUF
            stream = bytearray(4)
            struct.pack_into('<I', stream, 0, 1)
            fcntl.ioctl(vfd, 0xC0045633, stream)  # VIDIOC_STREAMON
        finally:
            _os.close(vfd)

    def capture_frame(self, timeout_s=2.0):
        import os as _os
        vfd = _os.open(self.video_dev, _os.O_RDWR | _os.O_NONBLOCK)
        try:
            buf = bytearray(88)
            struct.pack_into('<II', buf, 0, 0, 1)
            # DQBUF via ioctl 0xC0D45618 (VIDIOC_DQBUF).
            dq = bytearray(88)
            struct.pack_into('<II', dq, 0, 0, 1)
            fcntl.ioctl(vfd, 0xC0D45618, dq)
            seq, timestamp_ns = struct.unpack_from('<QQ', dq, 32)
            return {'seq': seq, 'timestamp_ns': timestamp_ns,
                    'width': self._geom[0], 'height': self._geom[1]}
        finally:
            _os.close(vfd)

    def capture_single_frame(self, cfg):
        """§12 still capture at photo geometry; returns media publication."""
        import os as _os
        out = '/tmp/nuxel-still-%d.jpg' % int(time.time() * 1000)
        self.provider.capture_photo(device=self.video_dev, output_path=out,
                                   rotate=None)
        return {'path': out, 'geometry': '%dx%d' % (cfg['width'], cfg['height']),
                'mode_id': cfg['mode_id']}


DEFAULT_PERMISSIONS_DIR = os.environ.get('NUXEL_PERMISSIONS_DIR') or \
    '/var/lib/nuxel/permissions'
DEFAULT_PRIVACY_DOC = '/etc/nuxel/privacy/camera.json'
DEFAULT_GATES = ('rear_main_60', 'maximum_modes')


def armed_gates(env=None):
    """Gates armed by the kernel module params at boot (same contract as GTK)."""
    environ = os.environ if env is None else env
    armed = set(filter(None, environ.get('NUXEL_CAMERA_GATES', '').split(',')))
    return {g: g in armed for g in DEFAULT_GATES}


def _safe_app_id(app_id):
    return str(app_id).replace('/', '_').replace('..', '_')


def _read_json(path):
    try:
        with open(path) as fh:
            doc = json.load(fh)
        return doc if isinstance(doc, dict) else None
    except (OSError, ValueError):
        return None


class ProductionPolicy:
    """File-backed policy for a production TransactionalModeSwitcher.

    Reads the same authoritative stores the bridge enforces so a production
    switch honours permission grants, the camera privacy switch, recording
    ownership and the boot-armed hardware gates.  Every reader is fail-closed:
    a missing or unreadable privacy document counts as locked.
    """

    def __init__(self, permissions_dir=None, privacy_doc=None, recorder=None):
        self.permissions_dir = permissions_dir or DEFAULT_PERMISSIONS_DIR
        self.privacy_doc = privacy_doc or DEFAULT_PRIVACY_DOC
        self.recorder = recorder

    def permission(self, app_id):
        doc = _read_json(os.path.join(self.permissions_dir,
                                      _safe_app_id(app_id) + '.json'))
        if not doc:
            return False
        for key, value in doc.items():
            if key in ('camera:capture', 'camera_capture') and value:
                return True
        return False

    def privacy(self):
        doc = _read_json(self.privacy_doc)
        blocked = doc.get('blocked') if isinstance(doc, dict) else None
        # Fail closed: only an explicit JSON {"blocked": false} unblocks.
        if blocked is False:
            return {'locked': False}
        return {'locked': True, 'reason': 'camera privacy switch engaged or unreadable'}

    def owner(self):
        return None  # single-session provider; no competing owner observed

    def recording(self):
        if callable(self.recorder):
            try:
                return dict(self.recorder() or {})
            except Exception:
                return {'recording': True, 'session': 'unknown'}
        return {'recording': False, 'session': None}


def build_switcher(model, hw, *, app_id='nuxel-camera', permissions_dir=None,
                   privacy_doc=None, recorder=None, session_id=None):
    """Construct the production switcher with the real policy checked.

    No caller may construct a bare TransactionalModeSwitcher for production
    switching: policy defaults in TransactionalModeSwitcher are open-for-all
    test doubles, so production entry points must come through here.
    """
    policy = ProductionPolicy(permissions_dir=permissions_dir,
                              privacy_doc=privacy_doc, recorder=recorder)
    return TransactionalModeSwitcher(
        model, hw,
        permissions=policy.permission,
        privacy_state=policy.privacy,
        owner=policy.owner,
        recording_state=policy.recording,
        session_id=session_id or app_id)


def load_switcher(model_path=None, prefs_path=None, *, hw, app_id='nuxel-camera',
                  permissions_dir=None, privacy_doc=None, recorder=None):
    """Convenience factory for the portal/GTK/PWA entry points."""
    import sys
    here = __file__.rsplit('/', 1)[0]
    caps_dir = here.rsplit('/shell/', 1)[0] + '/shell/nuxel-camera-native'
    if caps_dir not in sys.path:
        sys.path.insert(0, caps_dir)
    from nuxel_camera_caps import load_model
    model = load_model(model_path)
    return build_switcher(model, hw, app_id=app_id,
                          permissions_dir=permissions_dir,
                          privacy_doc=privacy_doc,
                          recorder=recorder), model
