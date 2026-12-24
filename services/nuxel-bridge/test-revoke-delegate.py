#!/usr/bin/env python3
"""RevokeCapability delegate semantics regression.

A delegate token (location:read / location:manage) is an independent per-app
switch.  Revoking one delegate must not collateral-delete its sibling delegate
nor an unrelated canonical resource record.  Revoking the canonical capability
(``location``) clears the whole family.  No D-Bus daemon or phone required.
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys
import tempfile
import types

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'src')
sys.path.insert(0, SRC)


def install_stubs():
    dbus = types.ModuleType('dbus')
    dbus.PROPERTIES_IFACE = 'org.freedesktop.DBus.Properties'
    dbus.Boolean = bool
    dbus.SystemBus = lambda *a, **k: None
    dbus.Interface = lambda *a, **k: None
    dbus.types = types.SimpleNamespace(String=lambda value, **kwargs: value)
    dbus.exceptions = types.SimpleNamespace(DBusException=Exception,
                                             NameExistsException=Exception)
    service = types.ModuleType('dbus.service')
    service.Object = object
    service.BusName = object
    service.method = lambda *a, **k: (lambda fn: fn)
    service.signal = lambda *a, **k: (lambda fn: fn)
    dbus.service = service
    mainloop = types.ModuleType('dbus.mainloop')
    glib = types.ModuleType('dbus.mainloop.glib')
    glib.DBusGMainLoop = lambda *a, **k: None
    mainloop.glib = glib
    sys.modules.update({
        'dbus': dbus, 'dbus.service': service, 'dbus.exceptions': dbus.exceptions,
        'dbus.mainloop': mainloop, 'dbus.mainloop.glib': glib,
        'gi': types.ModuleType('gi'), 'gi.repository': types.ModuleType('gi.repository'),
    })
    sys.modules['gi.repository'].GLib = types.SimpleNamespace(MainLoop=lambda *a, **k: None)


def load_bridge():
    spec = importlib.util.spec_from_file_location(
        'nuxel_bridge_revoke_under_test', os.path.join(SRC, 'bridge.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class _FakeService:
    """Minimal service object exposing the RevokeCapability state it reads."""

    def __init__(self, grants):
        self.capability_grants = grants
        self.events = []

    def PermissionChanged(self, payload):
        self.events.append(json.loads(payload))


def main():
    install_stubs()
    bridge = load_bridge()
    failures = []

    def check(cond, msg):
        print(('  OK   ' if cond else '  FAIL ') + msg)
        if not cond:
            failures.append(msg)

    with tempfile.TemporaryDirectory(prefix='nuxel-revoke-') as d:
        original_dir = bridge.PERMISSIONS_DIR
        bridge.PERMISSIONS_DIR = d
        try:
            path = os.path.join(d, 'org.nuxel.Maps.json')
            with open(path, 'w') as f:
                json.dump({
                    'location:read': {'duration': 'always', 'delegate': 'location:read'},
                    'location:manage': {'duration': 'always', 'delegate': 'location:manage'},
                    'location': {'duration': 'always', 'delegate': 'location:read'},
                }, f)
            grants = {
                'org.nuxel.Maps': {
                    'location:read': 'always',
                    'location:manage': 'always',
                    'location': {'duration': 'always', 'delegate': 'location:read'},
                },
            }
            svc = _FakeService(grants)
            bridge.NuxelBridgeService.RevokeCapability(svc, 'org.nuxel.Maps', 'location:read')
            disk = json.load(open(path))
            check('location:read' not in disk, 'delegate record revoked from disk')
            check('location:manage' in disk, 'sibling delegate survives delegate revoke')
            check('location' not in disk,
                  'resource record owned by revoked delegate is dropped')
            check('location:manage' in svc.capability_grants['org.nuxel.Maps'],
                  'sibling delegate survives in memory')
            check('location:read' not in svc.capability_grants['org.nuxel.Maps'],
                  'delegate gone from memory')
            # Now re-grant as the bridge would and revoke the canonical family.
            with open(path, 'w') as f:
                json.dump({
                    'location:read': {'duration': 'always'},
                    'location:manage': {'duration': 'always'},
                    'location': {'duration': 'always', 'delegate': 'location:read'},
                }, f)
            svc.capability_grants['org.nuxel.Maps'] = {
                'location:read': 'always', 'location:manage': 'always',
                'location': {'duration': 'always', 'delegate': 'location:read'}}
            bridge.NuxelBridgeService.RevokeCapability(svc, 'org.nuxel.Maps', 'location')
            disk = json.load(open(path))
            check(not any(k in disk for k in ('location', 'location:read', 'location:manage')),
                  'canonical revoke clears the whole capability family')
        finally:
            bridge.PERMISSIONS_DIR = original_dir

    if failures:
        print('FAILED: %d' % len(failures))
        return 1
    print('ALL OK')
    return 0


if __name__ == '__main__':
    sys.exit(main())
