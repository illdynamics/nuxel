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
"""
import dbus

RADIO_BUS = 'unix:path=/run/nuxel-wayland/bus'
USER_BUS = 'unix:path=/run/user/1000/bus'
AMP = 'org.mpris.MediaPlayer2.NuxelAmp'
PLAYER = 'org.mpris.MediaPlayer2.Player'
VISUALIZER = 'org.nuxel.Amp.Visualizer'
PROPS = 'org.freedesktop.DBus.Properties'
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


def handle(app_id, verb, params):
    if app_id != 'org.nuxel.Home':
        return {'success': False, 'error': 'capability_denied'}
    if verb not in ('status', 'play', 'pause', 'answer', 'hangup', 'set-visualization'):
        return {'success': False, 'error': 'unsupported_control'}

    radio_bus = dbus.bus.BusConnection(RADIO_BUS)
    user_bus = dbus.bus.BusConnection(USER_BUS)
    try:
        try:
            calls = _calls(radio_bus)
        except dbus.DBusException:
            # Radio may be starting/unavailable; treat as no active calls so
            # media controls remain usable while telephony state is unknown.
            calls = []

        if verb in ('answer', 'hangup'):
            try:
                call_id = int(params.get('call_id', -1))
            except (TypeError, ValueError):
                return {'success': False, 'error': 'invalid_call'}
            call = next((c for c in calls if c['id'] == call_id), None)
            # Radio1 Answer/Hangup have no id argument: refuse ambiguity.
            if not call or len(calls) != 1:
                return {'success': False, 'error': 'stale_or_ambiguous_call'}
            if verb == 'answer' and call['state'] not in ('incoming', 'ringing'):
                return {'success': False, 'error': 'not_incoming'}
            radio = dbus.Interface(
                radio_bus.get_object(RADIO, RADIO_PATH, introspect=False), RADIO)
            ok = radio.AnswerCall(timeout=3) if verb == 'answer' else radio.HangupCall(timeout=3)
            return {'success': bool(ok)}

        # MPRIS Nuxel Amp lives on the per-user session bus.  The player is
        # optional: status still succeeds (with playback 'Unavailable') when
        # Nuxel Amp is not running.
        try:
            amp = user_bus.get_object(AMP, AMP_PATH, introspect=False)
        except dbus.DBusException:
            amp = None
        player = dbus.Interface(amp, PLAYER) if amp is not None else None
        props = dbus.Interface(amp, PROPS) if amp is not None else None
        visualizer = dbus.Interface(amp, VISUALIZER) if amp is not None else None

        if verb == 'set-visualization':
            if visualizer is None:
                return {'success': False, 'error': 'player_unavailable'}
            try:
                visualizer.SetVisible(bool(params.get('on', False)), timeout=2)
            except dbus.DBusException:
                return {'success': False, 'error': 'player_unavailable'}
            return {'success': True}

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

        status = 'Unavailable'
        metadata = {}
        if props is not None:
            try:
                status = str(props.Get(PLAYER, 'PlaybackStatus', timeout=2))
            except dbus.DBusException:
                status = 'Unavailable'
            try:
                raw = props.Get(PLAYER, 'Metadata', timeout=2)
                metadata = {
                    'title': str(raw.get('xesam:title', '')),
                    'artist': ', '.join(str(x) for x in raw.get('xesam:artist', [])),
                    'album': str(raw.get('xesam:album', '')),
                }
            except dbus.DBusException:
                metadata = {}
        spectrum = []
        if visualizer is not None and status == 'Playing':
            try:
                spectrum = [round(float(x), 6) for x in visualizer.GetLevels(timeout=2)]
            except (dbus.DBusException, TypeError, ValueError):
                spectrum = []
        return {'success': True, 'playback': status, 'calls': calls,
                'metadata': metadata, 'spectrum': spectrum}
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
