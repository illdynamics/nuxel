"""Restricted lockscreen controls: no app launch, URIs, metadata or unlock API."""
import dbus

ADDRESS = 'unix:path=/run/nuxel-wayland/bus'
AMP = 'org.mpris.MediaPlayer2.NuxelAmp'
PLAYER = 'org.mpris.MediaPlayer2.Player'
RADIO = 'nl.nuxel.Radio1'
ACTIVE = {'incoming', 'ringing', 'dialing', 'alerting', 'active', 'held', 'connecting', 'outgoing', 'proceeding', 'disconnecting'}


def handle(app_id, verb, params):
    if app_id != 'org.nuxel.Home':
        return {'success': False, 'error': 'capability_denied'}
    if verb not in ('status', 'play', 'pause', 'answer', 'hangup'):
        return {'success': False, 'error': 'unsupported_control'}
    bus = dbus.bus.BusConnection(ADDRESS)
    try:
        radio = dbus.Interface(bus.get_object(RADIO, '/nl/nuxel/Radio1', introspect=False), RADIO)
        calls = [{'id': int(c[0]), 'state': str(c[1])} for c in radio.GetCalls(timeout=2)]
        calls = [c for c in calls if c['state'] in ACTIVE]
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
            ok = radio.AnswerCall(timeout=3) if verb == 'answer' else radio.HangupCall(timeout=3)
            return {'success': bool(ok)}
        amp = bus.get_object(AMP, '/org/mpris/MediaPlayer2', introspect=False)
        if verb == 'play':
            if calls:
                return {'success': False, 'error': 'call_in_progress'}
            dbus.Interface(amp, PLAYER).Play(timeout=2)
        elif verb == 'pause':
            dbus.Interface(amp, PLAYER).Pause(timeout=2)
        try:
            status = str(dbus.Interface(amp, 'org.freedesktop.DBus.Properties').Get(PLAYER, 'PlaybackStatus', timeout=2))
        except dbus.DBusException:
            status = 'Unavailable'
        return {'success': True, 'playback': status, 'calls': calls}
    except dbus.DBusException:
        return {'success': False, 'error': 'provider_unavailable'}
    finally:
        bus.close()
