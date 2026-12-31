#!/usr/bin/env python3
"""Synchronised call-state monitor: root, bridge and control signals plus
snapshots. Call IDs and states only; never numbers or names."""
import dbus, dbus.mainloop.glib, json, time
from gi.repository import GLib

dbus.mainloop.glib.DBusGMainLoop(set_as_default=True)
state = {'root': None, 'system': None, 'last': None}

def emit(stage, **fields):
    print(json.dumps(dict(stage=stage, monotonic_ns=time.monotonic_ns(),
                          realtime_ns=time.time_ns(), **fields)), flush=True)

def subscribe_root(bus):
    for name in ['IncomingCall', 'CallStateChanged']:
        def cb(*args, name=name):
            emit('root', event=name, id=int(args[0]),
                 state=str(args[1]) if len(args) > 1 else 'incoming')
        bus.add_signal_receiver(cb, bus_name='nl.nuxel.Radio1', signal_name=name,
                                dbus_interface='nl.nuxel.Radio1', path='/nl/nuxel/Radio1')

def subscribe_system(bus, stage, path):
    for name in ['IncomingCall', 'CallStateChanged']:
        def cb(*args, name=name, stage=stage):
            emit(stage, event=name, id=int(args[0]),
                 state=str(args[1]) if len(args) > 1 else 'incoming')
        bus.add_signal_receiver(cb, bus_name='nl.nuxel.Radio1', signal_name=name,
                                dbus_interface='nl.nuxel.Radio1', path=path)

def connect():
    if state['root'] is None:
        try:
            state['root'] = dbus.bus.BusConnection('unix:path=/run/nuxel-wayland/bus')
            subscribe_root(state['root'])
            emit('monitor', event='root-ready')
        except Exception:
            state['root'] = None
    if state['system'] is None:
        try:
            state['system'] = dbus.SystemBus(private=True)
            subscribe_system(state['system'], 'bridge', '/nl/nuxel/Radio1')
            subscribe_system(state['system'], 'control', '/nl/nuxel/Radio1Control')
            emit('monitor', event='system-ready')
        except Exception:
            state['system'] = None

def poll():
    connect()
    if state['root'] is None:
        emit('snapshot', error='unavailable')
        return True
    try:
        obj = state['root'].get_object('nl.nuxel.Radio1', '/nl/nuxel/Radio1', introspect=False)
        iface = dbus.Interface(obj, 'nl.nuxel.Radio1')
        calls = [{'id': int(c[0]), 'state': str(c[1]), 'incoming': bool(c[3])}
                 for c in iface.GetCalls(timeout=1)]
        voice = iface.GetVoiceStatus(timeout=1)
        media = iface.GetDiagnostics(timeout=1)
        snap = {'calls': calls, 'voice': {str(k): str(v) for k, v in voice.items() if str(k) in (
            'registration','call_list','pending','calls','audio_route','audio_route_verified',
            'volte','audio_volume','ear_guard')}, 'rtp': {str(k): int(v) for k, v in media.items()
            if str(k).startswith(('VoiceRtp','VoiceRtcp','VoiceMedia'))}}
        if snap != state['last']:
            emit('snapshot', **snap)
            state['last'] = snap
    except Exception as ex:
        # Include SystemError: dbus-python surfaces name-owner churn that way.
        state['root'] = None
        emit('snapshot', error=type(ex).__name__)
    return True

connect()
GLib.timeout_add(250, poll)
GLib.MainLoop().run()
