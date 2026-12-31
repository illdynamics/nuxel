#!/usr/bin/env python3
"""Mission 24A — shared capability model loader for Nuxel Camera (GTK side).

One authoritative runtime capability model (configs/nuxel/camera/capability-
model.json, schema v2) serves the native provider, GTK Camera, PWA Camera and
the trusted bridge. No hardcoded per-app capability lists: every resolution,
FPS, mirror support and profile decision resolves through this loader.

Pure stdlib; importable from tests without GTK.
"""
import json
import os
import pathlib

SCHEMA = 2
ROLES = ('rear_main', 'rear_wide', 'rear_tele', 'front_main', 'front_aux')
PROFILE_NAMES = ('balanced', 'performance', 'maximum_quality',
                 'high_resolution_video', 'slow_motion', 'low_power',
                 'pro_custom')

SEARCH_PATHS = (
    os.environ.get('NUXEL_CAMERA_CAPABILITY_MODEL'),
    '/usr/share/nuxel/camera/capability-model.json',
    # Live deploy maps configs/nuxel/* -> /etc/nuxel/* (nuxel-deploy-live.py).
    '/etc/nuxel/camera/capability-model.json',
    str(pathlib.Path(__file__).resolve().parents[2] /
        'configs/nuxel/camera/capability-model.json'),
)


class CapabilityError(Exception):
    """Model missing, corrupt or schema-incompatible."""


class ProfileUnavailable(Exception):
    """Profile cannot resolve for a role; carries the human explanation."""

    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


class CapabilityModel:
    def __init__(self, data):
        if not isinstance(data, dict) or data.get('schema') != SCHEMA:
            raise CapabilityError(
                'capability model schema %r expected %d' % (data.get('schema'), SCHEMA))
        for key in ('sensors', 'modes', 'profiles', 'mirroring'):
            if key not in data:
                raise CapabilityError('capability model missing %r' % key)
        self.data = data
        self.modes_by_id = {m['id']: m for m in data['modes']}
        ids = set(self.modes_by_id)
        if len(ids) != len(data['modes']):
            raise CapabilityError('duplicate mode ids')
        # Invariant: every production-exposed mode must be an ordinary stream.
        for m in data['modes']:
            if m['production_exposed'] and m['stream_state'] != 'STREAM_ORDINARY':
                raise CapabilityError(
                    '%s exposed but not STREAM_ORDINARY' % m['id'])

    @classmethod
    def load(cls, path=None):
        candidates = (path,) if path else SEARCH_PATHS
        for cand in candidates:
            if not cand:
                continue
            p = pathlib.Path(cand)
            if p.is_file():
                try:
                    return cls(json.loads(p.read_text()))
                except (ValueError, KeyError) as exc:
                    raise CapabilityError('bad capability model %s: %s' % (p, exc))
        raise CapabilityError('no capability model found in %r' % (SEARCH_PATHS,))

    # ---- queries ----------------------------------------------------------
    @property
    def source_authorization(self):
        return self.data['source_authorization']

    def sensors(self):
        return dict(self.data['sensors'])

    def roles(self):
        return {s: v['role'] for s, v in self.data['sensors'].items()}

    def sensor_of_role(self, role):
        for sid, info in self.data['sensors'].items():
            if info['role'] == role:
                return sid
        raise CapabilityError('unknown role %r' % role)

    def modes(self, role=None, sensor=None):
        out = list(self.data['modes'])
        if role is not None:
            out = [m for m in out if m['role'] == role]
        if sensor is not None:
            out = [m for m in out if m['sensor'] == sensor]
        return out

    def mode(self, mode_id):
        try:
            return self.modes_by_id[mode_id]
        except KeyError:
            raise CapabilityError('unknown mode %r' % mode_id)

    def armed_gates(self, rear_main_60=False, maximum_modes=False):
        """Runtime arming state reported by the kernel module parameters."""
        return {'rear_main_60': bool(rear_main_60), 'maximum_modes': bool(maximum_modes)}

    def is_exposed(self, mode_id, gates=None):
        m = self.mode(mode_id)
        if m['production_exposed']:
            return True
        gate = m.get('gated_by')
        if not gate:
            return False  # enumeration-only / blocked rows are never runtime-selectable
        gates = gates or {}
        return bool(gates.get(gate))

    def selectable_modes(self, role=None, gates=None):
        """Modes usable for live runtime selection (ordinary + armed gated)."""
        return [m for m in self.modes(role=role) if self.is_exposed(m['id'], gates)]

    # ---- profiles ----------------------------------------------------------
    def profile_names(self):
        return list(PROFILE_NAMES)

    def resolve_profile(self, role, name, gates=None):
        """Deterministic profile resolution with fallback chains.

        Returns {'profile', 'preview': mode, 'photo': mode, 'video': mode,
                 'fallbacks_used': [...], 'gated': [...]}. Raises
        ProfileUnavailable when no candidate resolves for the role.
        """
        if name not in PROFILE_NAMES:
            raise ProfileUnavailable('unknown profile %r' % name)
        prof = self.data['profiles'][name]
        if name == 'pro_custom':
            # Direct native selection: caller picks any selectable mode.
            return {'profile': name, 'preview': None, 'photo': None,
                    'video': None, 'fallbacks_used': [], 'gated': [],
                    'selectable': self.selectable_modes(role, gates)}
        spec = prof['roles'].get(role)
        if not spec:
            raise ProfileUnavailable(
                '%s profile has no configuration for %s' % (prof['label'], role))
        result = {'profile': name, 'fallbacks_used': [], 'gated': []}
        for kind in ('preview', 'photo', 'video'):
            chain = [spec[kind]] + [f for f in (spec.get('fallback_' + kind),) if f]
            chosen = None
            for cand in chain:
                m = self.mode(cand)  # unknown id -> CapabilityError, fail closed
                if self.is_exposed(cand, gates):
                    chosen = m
                    break
            if chosen is None:
                raise ProfileUnavailable(
                    '%s on %s: no available %s mode (%s gated/unqualified)'
                    % (prof['label'], role, kind, ' -> '.join(chain)))
            if cand != spec[kind]:
                result['fallbacks_used'].append('%s->%s' % (spec[kind], chosen['id']))
            if chosen.get('gated_by'):
                result['gated'].append(chosen['id'])
            # Slow motion is the high-speed class: native readout >= 60 fps
            # (the genuine rows on this hardware are 112/120/240 fps). A
            # fallback below that floor must refuse, not masquerade.
            if name == 'slow_motion' and kind in ('preview', 'video') \
                    and (chosen['native_sensor_fps'] or 0) < 60.0:
                raise ProfileUnavailable(
                    '%s on %s: no >=60 fps high-speed native mode available for %s '
                    '(best fallback %s @ %.1f fps; gated rows need maximum_modes '
                    'arming and M24B physical qualification)'
                    % (prof['label'], role, kind, chosen['id'],
                       chosen['native_sensor_fps'] or 0.0))
            result[kind] = chosen
        return result

    def profile_availability(self, role, gates=None):
        """Per-profile availability map with explanations for disabled profiles."""
        out = {}
        for name in PROFILE_NAMES:
            try:
                self.resolve_profile(role, name, gates)
                out[name] = {'available': True, 'reason': None}
            except ProfileUnavailable as exc:
                out[name] = {'available': False, 'reason': str(exc)}
        return out

    # ---- independent preview/photo/video options ---------------------------
    def stream_options(self, role, kind, gates=None):
        """Selectable (resolution, fps) options for preview/photo/video."""
        opts = []
        for m in self.selectable_modes(role, gates):
            caps = m['capabilities']
            if kind == 'preview' and not caps['preview']:
                continue
            if kind == 'video' and not caps['video']:
                continue
            # photo: every selectable mode can still-capture.
            opts.append({'id': m['id'], 'resolution': m['resolution'],
                         'width': m['width'], 'height': m['height'],
                         'fps': m['native_sensor_fps'], 'gated_by': m.get('gated_by')})
        return sorted(opts, key=lambda o: (-o['width'] * o['height'], -(o['fps'] or 0)))

    # ---- mirroring ----------------------------------------------------------
    def mirror_support(self):
        return dict(self.data['mirroring']['supported'])

    def mirror_defaults(self, role):
        defaults = self.data['mirroring']['defaults']
        if role not in defaults:
            raise CapabilityError('unknown role %r' % role)
        return dict(defaults[role])


def load_model(path=None):
    return CapabilityModel.load(path)
