"""Restricted lockscreen controls: no app launch, URIs, metadata or unlock API.

Topology (measured on the S10+ handset):

  * nl.nuxel.Radio1 (radiod GetCalls) lives on the root compositor session bus
    /run/nuxel-wayland/bus (and the system bus).  Native GUI apps run as uid
    1000 and CANNOT join that bus (EXTERNAL auth), so radio call state is read
    from the compositor bus.

  * org.mpris.MediaPlayer2.NuxelAmp (the native GTK4 Nuxel Amp player) runs as
    uid 1000 and publishes MPRIS on the per-user session bus
    /run/user/1000/bus.  The previous single-bus implementation read the wrong
    bus for MPRIS and the lockscreen never saw the player.

Visualization frames are served through MPRIS org.nuxel.Amp.Visualizer1.GetFrame
which returns (available, preset, levels[24], wave[128]).  Frames are only
available when the player has opted in (MENU -> Lock-screen visualizer) and is
currently playing; the bounded lease makes this safe and event-scoped, never a
raw PCM capture interface.  No metadata paths or arbitrary D-Bus forwarding.
"""
import glob
import importlib.util
import json
import os
import time
from pathlib import Path

import dbus

RADIO_BUS = 'unix:path=/run/nuxel-wayland/bus'
USER_BUS = 'unix:path=/run/user/1000/bus'
AMP = 'org.mpris.MediaPlayer2.NuxelAmp'
PLAYER = 'org.mpris.MediaPlayer2.Player'
PROPS = 'org.freedesktop.DBus.Properties'
VISUAL = 'org.nuxel.Amp.Visualizer1'
MEDIA = 'org.nuxel.Amp.Media1'
VOLUME = 'org.nuxel.Amp.Volume1'
ROOT = 'org.mpris.MediaPlayer2'
RADIO = 'nl.nuxel.Radio1'
RADIO_PATH = '/nl/nuxel/Radio1'
AMP_PATH = '/org/mpris/MediaPlayer2'
VISUAL_OWNERS = ('org.nuxel.Home', 'org.nuxel.Settings', 'nuxel-settings')
# Surfaces allowed to read frames / drive media transport while locked.  There
# is deliberately NO launcher, filesystem, settings-write or arbitrary D-Bus
# verb here.
MEDIA_VERBS = ('status', 'frame', 'play', 'pause', 'play-pause', 'next',
               'previous', 'volume-step', 'volume-set', 'authorize-boost',
               'revoke-boost', 'consent-cancel', 'release-display')
# The restricted consent action is valid only for this exact source.
CONSENT_SOURCE = 'org.nuxel.Home'
# A single renderer owns the visualization lease at a time, so opening an
# unrelated app cannot keep the analysis pipeline armed.
_visual_lease = {'owner': None, 'until': 0.0}
ACTIVE = {'incoming', 'ringing', 'dialing', 'alerting', 'active', 'held',
          'connecting', 'outgoing', 'proceeding', 'disconnecting'}


def _calls(radio_bus):
    """Return active calls from the compositor-bus Radio1 service, or []."""
    radio = dbus.Interface(
        radio_bus.get_object(RADIO, RADIO_PATH, introspect=False), RADIO)
    raw = radio.GetCalls(timeout=2)
    calls = [{'id': int(c[0]), 'state': str(c[1])} for c in raw]
    return [c for c in calls if c['state'] in ACTIVE]


def _metadata(props):
    """Extract safe display metadata from MPRIS Metadata property."""
    if props is None:
        return {}
    try:
        meta = props.Get(PLAYER, 'Metadata', timeout=2)
    except dbus.DBusException:
        return {}
    if not isinstance(meta, dbus.Dictionary):
        return {}
    def _s(key):
        try:
            v = meta.get(key)
        except Exception:
            return ''
        if isinstance(v, dbus.String):
            return str(v)
        if isinstance(v, (dbus.Array, list)):
            return ', '.join(str(x) for x in v)
        return str(v) if v is not None else ''
    return {
        'title': _s('xesam:title'),
        'artist': _s('xesam:artist'),
        'album': _s('xesam:album'),
    }


def _media_volume_module():
    try:
        from nuxel_media_volume import MediaVolume  # installed alongside this file
        return MediaVolume
    except ImportError:
        here = Path(__file__).resolve().parent
        for cand in glob.glob(str(here / 'nuxel_media_volume.py')) + \
                    glob.glob('/usr/lib/nuxel/nuxel-sound/nuxel_media_volume.py'):
            spec = importlib.util.spec_from_file_location('nuxel_media_volume_rc', cand)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            return mod.MediaVolume
        raise


def _volume_snapshot():
    try:
        mv = _media_volume_module()()
        snap = mv.snapshot()
        snap['success'] = True
        return snap
    except Exception as exc:  # fail closed; the UI shows the normal range
        return {'success': False, 'error': 'volume_state_unavailable',
                'volume_percent': 100, 'effective_percent': 100,
                'extended_volume_authorized': False,
                'max_media_volume': 100, 'consent_required': False,
                'boost': False, 'detail': str(exc)}


def _qs_disabled_path():
    return Path(os.environ.get('NUXEL_QS_MEDIA_DISABLED',
                               '/var/lib/nuxel/quick-settings-media-disabled'))


def _player_prefs_path():
    return Path(os.environ.get('NUXEL_AMP_STATE',
                               '/home/nuxel/.local/share/nuxel-amp/state.json'))


def _qs_disabled():
    """The permanent switch lives in Nuxel Amp's own atomic state file.
    Bridge-side presence of the disabled marker is accepted as a fallback for
    a player that is not running."""
    try:
        prefs = json.loads(_player_prefs_path().read_text(encoding='utf-8'))
        if isinstance(prefs, dict) and prefs.get('show_quick_settings_player') is False:
            return True
        if isinstance(prefs, dict) and prefs.get('show_quick_settings_player') is True:
            return False
    except (OSError, ValueError):
        pass
    return _qs_disabled_path().exists()


def _claim_visual(app_id, ttl=1.5):
    """Renew the single-renderer visualization lease for this surface."""
    now = time.monotonic()
    owner, until = _visual_lease['owner'], _visual_lease['until']
    if owner not in (None, app_id) and now < until:
        return False
    _visual_lease['owner'] = app_id
    _visual_lease['until'] = now + ttl
    return True


def _visual_held(app_id):
    return _visual_lease['owner'] == app_id and time.monotonic() < _visual_lease['until']


def _lock_state():
    """Read-only current lock state for the hardware volume-key consent gate."""
    path = Path(os.environ.get('NUXEL_LOCK_STATE', '/var/lib/nuxel/security/lock-state.json'))
    try:
        doc = json.loads(path.read_text(encoding='utf-8'))
        return bool(doc.get('locked', True))
    except (OSError, ValueError, AttributeError):
        return True


def _scalar(dbus_value):
    try:
        if isinstance(dbus_value, dbus.Boolean):
            return bool(dbus_value)
        if isinstance(dbus_value, (dbus.Int16, dbus.Int32, dbus.Int64, dbus.UInt16,
                                   dbus.UInt32, dbus.UInt64, dbus.Byte)):
            return int(dbus_value)
        if isinstance(dbus_value, dbus.Double):
            return float(dbus_value)
    except Exception:
        return None
    return None


def _playback_details(props):
    """Safe scalar timing/volume details.  No paths, no URIs beyond art."""
    out = {'position': 0.0, 'duration': 0.0, 'rate': 1.0,
           'mpris_volume': 0.0, 'embedded_art': False}
    if props is None:
        return out
    try:
        out['mpris_volume'] = float(props.Get(PLAYER, 'Volume', timeout=1))
    except (dbus.DBusException, TypeError, ValueError):
        pass
    for key in ('Position', 'Rate'):
        try:
            val = _scalar(props.Get(PLAYER, key, timeout=1))
            if val is not None:
                out['position' if key == 'Position' else 'rate'] = val / 1e6 if key == 'Position' else float(val)
        except dbus.DBusException:
            pass
    try:
        meta = props.Get(PLAYER, 'Metadata', timeout=1)
        if isinstance(meta, dbus.Dictionary) and 'mpris:length' in meta:
            out['duration'] = float(meta['mpris:length']) / 1e6
        art = meta.get('mpris:artUrl') if isinstance(meta, dbus.Dictionary) else None
        if art:
            out['embedded_art'] = True
            out['art_url'] = str(art) if str(art).startswith('file://') else ''
    except (dbus.DBusException, TypeError, ValueError):
        pass
    return out


def _volume_verb(verb, params):
    try:
        mv = _media_volume_module()()
    except Exception:
        return {'success': False, 'error': 'volume_state_unavailable'}
    if verb == 'volume-step':
        try:
            direction = int(params.get('delta', 1))
        except (TypeError, ValueError):
            return {'success': False, 'error': 'invalid_delta'}
        direction = 1 if direction >= 0 else -1
        snap = mv.step(direction)
    elif verb == 'volume-set':
        try:
            value = float(params.get('percent'))
        except (TypeError, ValueError):
            return {'success': False, 'error': 'invalid_volume'}
        if value != value or value in (float('inf'), float('-inf')):
            return {'success': False, 'error': 'invalid_volume'}
        snap = mv.request(value)
    elif verb == 'authorize-boost':
        # Auth is enforced by the bridge caller (lockscreen PIN gate); the
        # volume namespace itself never grants permanent consent on its own.
        if params.get('source') != CONSENT_SOURCE or params.get('authed') is not True:
            return {'success': False, 'error': 'authentication_required'}
        snap = mv.authorize()
    elif verb == 'revoke-boost':
        snap = mv.revoke()
    else:  # consent-cancel
        return {'success': True, 'cancelled': True,
                'volume': _volume_snapshot()}
    snap = dict(snap)
    snap['success'] = bool(snap.get('success', True))
    return snap


def handle(app_id, verb, params):
    if app_id not in VISUAL_OWNERS:
        return {'success': False, 'error': 'capability_denied'}
    if verb not in MEDIA_VERBS + ('answer', 'hangup'):
        return {'success': False, 'error': 'unsupported_control'}
    params = params or {}
    # Volume and visual-lease verbs need no bus connection at all.
    if verb in ('volume-step', 'volume-set', 'authorize-boost',
                'revoke-boost', 'consent-cancel'):
        return _volume_verb(verb, params)
    if verb == 'release-display':
        if app_id == 'org.nuxel.Home':
            _visual_lease['owner'] = None
            _visual_lease['until'] = 0.0
        return {'success': True, 'released': True}

    radio_bus = dbus.bus.BusConnection(RADIO_BUS)
    user_bus = dbus.bus.BusConnection(USER_BUS)
    try:
        try:
            calls = _calls(radio_bus)
        except dbus.DBusException:
            calls = []

        if verb in ('answer', 'hangup'):
            try:
                call_id = int(params.get('call_id', -1))
            except (TypeError, ValueError):
                return {'success': False, 'error': 'invalid_call'}
            call = next((c for c in calls if c['id'] == call_id), None)
            if not call or len(calls) != 1:
                return {'success': False, 'error': 'stale_or_ambiguous_call'}
            if verb == 'answer' and call['state'] not in ('incoming', 'ringing'):
                return {'success': False, 'error': 'not_incoming'}
            radio = dbus.Interface(
                radio_bus.get_object(RADIO, RADIO_PATH, introspect=False), RADIO)
            ok = radio.AnswerCall(timeout=3) if verb == 'answer' else radio.HangupCall(timeout=3)
            return {'success': bool(ok)}

        try:
            amp = user_bus.get_object(AMP, AMP_PATH, introspect=False)
        except dbus.DBusException:
            amp = None
        player = dbus.Interface(amp, PLAYER) if amp is not None else None
        props = dbus.Interface(amp, PROPS) if amp is not None else None
        visual = dbus.Interface(amp, VISUAL) if amp is not None else None

        if verb == 'release-display':
            if app_id == 'org.nuxel.Home':
                _visual_lease['owner'] = None
                _visual_lease['until'] = 0.0
            return {'success': True, 'released': True}

        if verb == 'play':
            if calls:
                return {'success': False, 'error': 'call_in_progress'}
            if player is None:
                return {'success': False, 'error': 'player_unavailable'}
            player.Play(timeout=2)
        elif verb == 'pause':
            if player is None:
                return {'success': False, 'error': 'player_unavailable'}
            player.Pause(timeout=2)
        elif verb == 'play-pause':
            if player is None:
                return {'success': False, 'error': 'player_unavailable'}
            player.PlayPause(timeout=2)
        elif verb == 'next':
            if player is None:
                return {'success': False, 'error': 'player_unavailable'}
            try:
                player.Next(timeout=2)
            except dbus.DBusException as e:
                return {'success': False, 'error': 'next_unavailable'}
        elif verb == 'previous':
            if player is None:
                return {'success': False, 'error': 'player_unavailable'}
            try:
                player.Previous(timeout=2)
            except dbus.DBusException as e:
                return {'success': False, 'error': 'previous_unavailable'}
        elif verb == 'frame':
            # Opt-in visualization frame: always answered, availability is the
            # truth (false + empty payload when not opted in / paused).  The
            # lease makes an unrelated foreground app release analysis.
            if not _claim_visual(app_id):
                return {'success': True, 'frame': {'available': False, 'preset': 'mode:busy',
                                                   'levels': [], 'wave': []}}
            if visual is None:
                return {'success': True, 'frame': {'available': False, 'preset': '',
                                                   'levels': [], 'wave': []}}
            try:
                available, preset, levels, wave = visual.GetFrame(timeout=1)
            except dbus.DBusException:
                available, preset, levels, wave = False, -1, [], []
            # levels/wave are dbus.Byte arrays; convert to integers clamped 0..255.
            def _bytes(v):
                out = []
                for b in v:
                    x = int(b)
                    out.append(max(0, min(255, x)))
                return out
            return {'success': True, 'frame': {
                'available': bool(available),
                'preset': str(preset) if preset is not None else '',
                'levels': _bytes(levels),
                'wave': _bytes(wave),
            }}

        status = 'Unavailable'
        meta = {}
        can_go_next = False
        can_go_previous = False
        persistent_card_enabled = True
        if props is not None:
            try:
                persistent_card_enabled = bool(props.Get(MEDIA, 'ShowQuickSettingsPlayer', timeout=2))
            except dbus.DBusException:
                persistent_card_enabled = True
            try:
                status = str(props.Get(PLAYER, 'PlaybackStatus', timeout=2))
            except dbus.DBusException:
                status = 'Unavailable'
            try:
                meta = _metadata(props)
            except Exception:
                meta = {}
            try:
                can_go_next = bool(props.Get(PLAYER, 'CanGoNext', timeout=2))
            except dbus.DBusException:
                can_go_next = False
            try:
                can_go_previous = bool(props.Get(PLAYER, 'CanGoPrevious', timeout=2))
            except dbus.DBusException:
                can_go_previous = False

        details = _playback_details(props)
        vol = _volume_snapshot()
        # The owner's "Show persistent Quick Settings player" switch must survive
        # EVERY surface (it lives in the player's own settings) and the bridge
        # only re-creates the card when this prefs record says so.
        return {'success': True, 'playback': status, 'calls': calls,
                'metadata': meta, 'can_go_next': can_go_next,
                'can_go_previous': can_go_previous,
                'persistent_card_enabled': persistent_card_enabled and not _qs_disabled(),
                'details': details, 'volume': vol, 'identity': 'Nuxel Amp',
                'lock': _lock_state(), 'visual_lease': _visual_held(app_id)}
    except dbus.DBusException:
        return {'success': False, 'error': 'provider_unavailable'}
    finally:
        try:
            radio_bus.close()
        except Exception:
            pass
        try:
            user_bus.close()
        except Exception:
            pass
