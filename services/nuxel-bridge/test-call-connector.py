#!/usr/bin/env python3
"""Native VoLTE call connector: the bridge must forward calls to the Radio1
bridge and must FAIL CLOSED (never fake success) when Radio1 is absent.

Runs with a stand-in dbus module so it is host-testable without a bus.
"""
import os
import sys
import types

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'src')

# --- minimal dbus stand-in ------------------------------------------------
fake = types.ModuleType('dbus')
class _DBusException(Exception):
    pass
fake.DBusException = _DBusException
fake.UInt32 = int
fake.String = str
fake.SystemBus = lambda *a, **k: None
fake.PROPERTIES_IFACE = 'org.freedesktop.DBus.Properties'
svc = types.ModuleType('dbus.service')
svc.method = lambda *a, **k: (lambda f: f)
svc.signal = lambda *a, **k: (lambda f: f)
svc.Object = type('Object', (), {'__init__': lambda self, *a, **k: None})
svc.BusName = type('BusName', (), {'__init__': lambda self, *a, **k: None})
fake.service = svc
exc = types.ModuleType('dbus.exceptions')
exc.DBusException = _DBusException
fake.exceptions = exc
mainloop = types.ModuleType('dbus.mainloop')
glibloop = types.ModuleType('dbus.mainloop.glib')
mainloop.glib = glibloop
fake.mainloop = mainloop
gi = types.ModuleType('gi')
repo = types.ModuleType('gi.repository')
class _GLib:
    def __getattr__(self, name):
        return lambda *a, **k: 0
repo.GLib = _GLib()
gi.repository = repo
for name, mod in (('dbus', fake), ('dbus.service', svc), ('dbus.exceptions', exc),
                  ('dbus.mainloop', mainloop), ('dbus.mainloop.glib', glibloop),
                  ('gi', gi), ('gi.repository', repo)):
    sys.modules[name] = mod
sys.path.insert(0, SRC)

import bridge  # noqa: E402

m = bridge.ModemManagerConnector()
checks = []
def check(name, ok):
    checks.append((name, bool(ok)))

d = m.initiate_call('+31612345678')
check('Dial reports RADIO_UNAVAILABLE without a bus',
      d.get('success') is False and d.get('error_code') == 'RADIO_UNAVAILABLE')
check('Dial requires a number', m.initiate_call('').get('success') is False)
check('end_call fail-closed', m.end_call().get('success') is False)
check('answer fail-closed', m.answer_call().get('success') is False)
check('reject fail-closed', m.reject_call(1).get('success') is False)
check('hold fail-closed', m.hold_call().get('success') is False)
check('resume fail-closed', m.hold_call(resume=True).get('success') is False)
check('dtmf fail-closed', m.send_dtmf('5').get('success') is False)
check('mute fail-closed', m.set_mute(True).get('success') is False)
check('route fail-closed', m.set_audio_route('speaker').get('success') is False)
check('GetCalls unavailable is None, not []', m._radio_calls() is None)

fails = [n for n, ok in checks if not ok]
for n, ok in checks:
    print(('ok    ' if ok else 'FAIL  ') + n)
sys.exit(1 if fails else 0)
