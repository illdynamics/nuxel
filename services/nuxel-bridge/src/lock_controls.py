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
import dbus

RADIO_BUS = 'unix:path=/run/nuxel-wayland/bus'
USER_BUS = 'unix:path=/run/user/1000/bus'
AMP = 'org.mpris.MediaPlayer2.NuxelAmp'
PLAYER = 'org.mpris.MediaPlayer2.Player'
PROPS = 'org.freedesktop.DBus.Properties'
VISUAL = 'org.nuxel.Amp.Visualizer1'
MEDIA = 'org.nuxel.Amp.Media1'
RADIO = 'nl.nuxel.Radio1'
RADIO_PATH = '/nl/nuxel/Radio1'
AMP_PATH = '/org/mpris/MediaPlayer2'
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


def handle(app_id, verb, params):
    if app_id not in ('org.nuxel.Home', 'org.nuxel.Settings', 'nuxel-settings'):
        return {'success': False, 'error': 'capability_denied'}
    if verb not in ('status', 'play', 'pause', 'play-pause', 'next', 'previous', 'frame', 'answer', 'hangup'):
        return {'success': False, 'error': 'unsupported_control'}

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
            # truth (false + empty payload when not opted in / paused).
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

        return {'success': True, 'playback': status, 'calls': calls,
                'metadata': meta, 'can_go_next': can_go_next,
                'can_go_previous': can_go_previous,
                'persistent_card_enabled': persistent_card_enabled}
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
