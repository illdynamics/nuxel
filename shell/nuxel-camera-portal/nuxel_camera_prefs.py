#!/usr/bin/env python3
"""Mission 24A — one shared versioned per-camera preference contract.

Persisted per camera role: profile, preview/photo/video configuration (stable
native mode ids), the three independent mirror controls and applicable
supported hardware controls. Schema v1; atomic writes via tmp + os.replace;
invalid-preference and obsolete-mode recovery; reset to defaults; preservation
of existing explicit user preferences. No preference may bypass permissions or
hardware safety — the switcher re-validates everything at runtime.

Shared by the GTK app, the provider and the bridge (PWA); physical reboot
persistence remains pending M24B/M18.
"""
import json
import os
import threading
import pathlib
import time

SCHEMA_VERSION = 1
DEFAULT_PATH = '/var/lib/nuxel/camera-preferences.json'
ROLES = ('rear_main', 'rear_wide', 'rear_tele', 'front_main', 'front_aux')
PROFILE_NAMES = ('balanced', 'performance', 'maximum_quality',
                 'high_resolution_video', 'slow_motion', 'low_power',
                 'pro_custom')
MIRROR_KEYS = ('preview', 'photo', 'video')


class PreferenceError(Exception):
    pass


def default_path():
    return os.environ.get('NUXEL_CAMERA_PREFERENCES', DEFAULT_PATH)


def role_defaults(role, model=None):
    """Defaults derive from the shared capability model where possible."""
    mirror = {'preview': False, 'photo': False, 'video': False}
    if model is not None:
        try:
            mirror = dict(model.mirror_defaults(role))
        except Exception:
            pass
    return {
        'profile': 'balanced',
        'preview_mode': None,   # None -> resolve from profile at runtime
        'photo_mode': None,
        'video_mode': None,
        'mirror_preview': mirror['preview'],
        'mirror_photo': mirror['photo'],
        'mirror_video': mirror['video'],
        'controls': {},         # supported hardware controls (manual exposure etc.)
    }


def _validate_role_entry(role, entry):
    if not isinstance(entry, dict):
        raise PreferenceError('%s: entry must be an object' % role)
    profile = entry.get('profile', 'balanced')
    if profile not in PROFILE_NAMES:
        raise PreferenceError('%s: unknown profile %r' % (role, profile))
    for key in ('preview_mode', 'photo_mode', 'video_mode'):
        val = entry.get(key)
        if val is not None and not isinstance(val, str):
            raise PreferenceError('%s: %s must be a mode id string or null' % (role, key))
    for key in ('mirror_preview', 'mirror_photo', 'mirror_video'):
        val = entry.get(key)
        if not isinstance(val, bool):
            raise PreferenceError('%s: %s must be boolean' % (role, key))
    controls = entry.get('controls', {})
    if not isinstance(controls, dict):
        raise PreferenceError('%s: controls must be an object' % role)


def validate(data):
    if not isinstance(data, dict):
        raise PreferenceError('preference document must be an object')
    version = data.get('schema', SCHEMA_VERSION)
    if not isinstance(version, int) or version > SCHEMA_VERSION:
        raise PreferenceError('unsupported preference schema %r' % (version,))
    cameras = data.get('cameras', {})
    if not isinstance(cameras, dict):
        raise PreferenceError('cameras must be an object')
    for role, entry in cameras.items():
        if role not in ROLES:
            raise PreferenceError('unknown camera role %r' % role)
        _validate_role_entry(role, entry)
    return data


def migrate(data, model=None):
    """Bring any stored document up to schema v1.

    Legacy shapes accepted: missing 'schema' (treated as v0 flat {role: entry}
    or {'cameras': {...}} without mirror keys). Obsolete fields are dropped,
    never silently reinterpreted.
    """
    if not isinstance(data, dict):
        data = {}
    version = data.get('schema')
    cameras = data.get('cameras')
    if cameras is None:
        # v0 flat shape: {role: entry} at top level.
        cameras = {k: v for k, v in data.items()
                   if k in ROLES and isinstance(v, dict)}
    out_cameras = {}
    for role in ROLES:
        entry = cameras.get(role) or {}
        merged = role_defaults(role, model)
        # Preserve existing explicit preferences; only fill what is missing.
        for key in ('profile', 'preview_mode', 'photo_mode', 'video_mode',
                    'mirror_preview', 'mirror_photo', 'mirror_video', 'controls'):
            if key in entry:
                merged[key] = entry[key]
        # v0 stored mirrors under nested 'mirrors' object.
        legacy_mirrors = entry.get('mirrors')
        if isinstance(legacy_mirrors, dict):
            for sub in MIRROR_KEYS:
                if sub in legacy_mirrors and isinstance(legacy_mirrors[sub], bool):
                    merged['mirror_' + sub] = legacy_mirrors[sub]
        # R3 (§06): a persisted mode id that is unknown to the shared model or
        # not selectable under the unarmed production gates is recovered to
        # None so an upgrade can never resurrect a blocked configuration.
        if model is not None:
            for key in ('preview_mode', 'photo_mode', 'video_mode'):
                val = merged.get(key)
                if val is None:
                    continue
                try:
                    model.mode(val)
                    exposed = model.is_exposed(val, {})
                except Exception:
                    exposed = False
                if not exposed:
                    merged[key] = None
        out_cameras[role] = merged
    return {'schema': SCHEMA_VERSION, 'cameras': out_cameras}


_STORE_LOCK = threading.RLock()


class PreferenceStore:
    def __init__(self, path=None, model=None):
        self.path = pathlib.Path(path or default_path())
        self.model = model

    # ---- load / recovery ---------------------------------------------------
    def load(self):
        if not self.path.exists():
            return migrate({}, self.model)
        try:
            raw = json.loads(self.path.read_text())
        except (ValueError, OSError):
            return self._recover_corrupt()
        try:
            validate(raw)
        except PreferenceError:
            # Schema-invalid but parseable: migrate what we can salvage.
            return self._recover_invalid(raw)
        return migrate(raw, self.model)

    def _recover_corrupt(self):
        backup = self.path.with_suffix('.corrupt-%d.json' % int(time.time()))
        try:
            os.replace(str(self.path), str(backup))
        except OSError:
            pass
        data = migrate({}, self.model)
        self._write(data)
        return data

    def _recover_invalid(self, raw):
        backup = self.path.with_suffix('.invalid-%d.json' % int(time.time()))
        try:
            os.replace(str(self.path), str(backup))
        except OSError:
            pass
        data = migrate(raw if isinstance(raw, dict) else {}, self.model)
        self._write(data)
        return data

    # ---- write ---------------------------------------------------------------
    def _write(self, data):
        validate(data)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        # R3 (§08): a unique temp name per write (pid + thread + monotonic
        # ns) so concurrent writers never clobber each other's temp file and
        # the atomic os.replace never raises FileNotFoundError.
        tmp = self.path.with_suffix(
            '.tmp-%d-%d-%d' % (os.getpid(), threading.get_ident(), time.monotonic_ns()))
        with open(tmp, 'w') as fh:
            json.dump(data, fh, indent=1)
            fh.write('\n')
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(str(tmp), str(self.path))  # atomic publication

    def get(self, role):
        data = self.load()
        if role not in ROLES:
            raise PreferenceError('unknown camera role %r' % role)
        return dict(data['cameras'][role])

    def all(self):
        return self.load()['cameras']

    def _mode_selectable(self, role, mode_id, gates=None):
        """A mode preference may only reference a selectable capability row.

        R3 (§06): blocked / gated-without-arming / enumeration-only / unknown
        mode ids are never persisted as a selectable preference; callers get
        None (the resolver then falls back to the profile pin).  No private
        inventory: the shared capability model is authoritative.
        """
        if self.model is None:
            return True  # no model available: validated structurally only
        try:
            self.model.mode(mode_id)
        except Exception:
            return False
        try:
            return bool(self.model.is_exposed(mode_id, gates or {}))
        except Exception:
            return False

    def set_role(self, role, patch, gates=None):
        """Merge an explicit patch; unknown keys and invalid values fail closed."""
        if role not in ROLES:
            raise PreferenceError('unknown camera role %r' % role)
        # R3 (§08): serialize the read-modify-write so concurrent writers do
        # not lose each other's updates.
        with _STORE_LOCK:
            data = self.load()
            entry = dict(data['cameras'][role])
            allowed = set(role_defaults(role).keys())
            for key, val in patch.items():
                if key not in allowed:
                    raise PreferenceError('%s: unknown preference key %r' % (role, key))
                if key in ('preview_mode', 'photo_mode', 'video_mode') \
                        and val is not None and not self._mode_selectable(role, val, gates):
                    # Fail safe: drop an unauthorized mode id instead of persisting
                    # an unselectable mode that a later load would try to apply.
                    val = None
                entry[key] = val
            _validate_role_entry(role, entry)
            data['cameras'][role] = entry
            self._write(data)
            return dict(entry)

    def reset(self, role=None):
        """Reset one role or everything to model-derived defaults."""
        if role is not None and role not in ROLES:
            raise PreferenceError('unknown camera role %r' % role)
        data = migrate({}, self.model)
        self._write(data)
        return dict(data['cameras'][role]) if role else dict(data['cameras'])

    def obsolete_mode_recovery(self, role):
        """Drop persisted mode ids that no longer exist in the capability model."""
        entry = self.get(role)
        changed = False
        for key in ('preview_mode', 'photo_mode', 'video_mode'):
            val = entry[key]
            if val is not None and self.model is not None:
                if val not in self.model.modes_by_id:
                    entry[key] = None
                    changed = True
        if changed:
            return self.set_role(role, {k: entry[k] for k in ('preview_mode', 'photo_mode', 'video_mode')})
        return entry


def load_store(path=None, model=None):
    return PreferenceStore(path=path, model=model)
