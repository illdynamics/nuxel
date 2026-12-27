#!/usr/bin/env python3
"""D-Bus monitor with reconnect: only call controls and reply metadata.

BecomeMonitor is a per-connection privilege, so the monitor is re-established
whenever the bus or the monitored owner restarts instead of exiting.
No identities are read or logged.
"""
import dbus, dbus.mainloop.glib, json, time
from gi.repository import GLib
import sys

dbus.mainloop.glib.DBusGMainLoop(set_as_default=True)
address = sys.argv[1] if len(sys.argv) > 1 else 'unix:path=/run/nuxel-wayland/bus'
members = ['AnswerCall', 'AnswerCallById', 'HangupCall', 'HangupCallById',
           'RejectCall', 'SetMute', 'SetAudioRoute', 'Dial', 'DialWithId']

def emit(**fields):
    print(json.dumps(dict(monotonic_ns=time.monotonic_ns(), realtime_ns=time.time_ns(), **fields)), flush=True)

state = {'bus': None, 'pending': {}}

def observe(connection, message):
    try:
        kind = message.get_type()
        pending = state['pending']
        if kind == dbus.lowlevel.MESSAGE_TYPE_METHOD_CALL:
            name = message.get_member()
            if name not in members:
                return
            serial = int(message.get_serial())
            sender = message.get_sender()
            pending[(sender, serial)] = name
            fields = dict(event='method', method=name, serial=serial, sender=sender)
            args = message.get_args_list()
            if args and isinstance(args[0], dbus.UInt32):
                fields['id'] = int(args[0])
            emit(**fields)
        elif kind in (dbus.lowlevel.MESSAGE_TYPE_METHOD_RETURN, dbus.lowlevel.MESSAGE_TYPE_ERROR):
            key = (message.get_destination(), int(message.get_reply_serial()))
            name = pending.pop(key, None)
            if name:
                emit(event='reply', method=name, serial=key[1], error=message.get_error_name())
    except Exception as ex:  # never let a malformed message kill monitoring
        emit(event='monitor-error', error=type(ex).__name__)

def connect():
    try:
        bus = dbus.bus.BusConnection(address)
        bus.add_message_filter(observe)
        rules = ["type='method_call',interface='nl.nuxel.Radio1',member='%s'" % m for m in members]
        rules += ["type='method_return'", "type='error'"]
        bus.call_blocking('org.freedesktop.DBus', '/org/freedesktop/DBus',
                          'org.freedesktop.DBus.Monitoring', 'BecomeMonitor',
                          'asu', (rules, dbus.UInt32(0)))
        state['bus'] = bus
        emit(event='monitor-ready')
    except Exception as ex:
        emit(event='monitor-retry', error=type(ex).__name__)
        state['bus'] = None

def watchdog():
    if state['bus'] is None:
        connect()
    return True

connect()
GLib.timeout_add(2000, watchdog)
GLib.MainLoop().run()
