"""Real private-bus regression; NUXEL_TEST_BRIDGE points to a fresh binary.

Uses isolated dbus-daemons and synthetic peers, never the handset radio.
Run on Linux with python3-dbus and PyGObject installed.
"""
import os
import pathlib
import subprocess
import sys
import tempfile
import time
import unittest

IFACE = 'nl.nuxel.Radio1'
PATH = '/nl/nuxel/Radio1'


def peer(address, mobile):
    import dbus
    import dbus.service
    import dbus.mainloop.glib
    from gi.repository import GLib
    dbus.mainloop.glib.DBusGMainLoop(set_as_default=True)
    bus = dbus.bus.BusConnection(address)
    name = dbus.service.BusName(IFACE, bus)

    class Radio(dbus.service.Object):
        @dbus.service.method(IFACE, in_signature='', out_signature='a(ussb)')
        def GetCalls(self):
            if mobile:
                raise dbus.exceptions.DBusException('mobile vtable has no GetCalls')
            return [(42, 'incoming', '', True)]

        @dbus.service.method(IFACE, in_signature='', out_signature='a{ss}', async_callbacks=('done', 'error'))
        def GetVoiceStatus(self, done, error):
            GLib.timeout_add(1500, lambda: (done({'registration': 'registered'}), False)[1])

        @dbus.service.method(IFACE, in_signature='u', out_signature='b')
        def RejectCall(self, call_id):
            return call_id == 42

        @dbus.service.method('org.freedesktop.DBus.Properties', in_signature='ss', out_signature='v')
        def Get(self, interface, prop):
            return dbus.UInt32(7)

        @dbus.service.method('org.freedesktop.DBus.Properties', in_signature='s', out_signature='a{sv}')
        def GetAll(self, interface):
            return {'Version': dbus.UInt32(7)}

        @dbus.service.signal(IFACE, signature='u')
        def IncomingCall(self, call_id):
            pass

        @dbus.service.method('nl.nuxel.Test', in_signature='', out_signature='')
        def Offer(self):
            self.IncomingCall(42)

    radio = Radio(bus, PATH)
    print('ready', flush=True)
    GLib.MainLoop().run()


@unittest.skipUnless(os.environ.get('NUXEL_TEST_BRIDGE'), 'set NUXEL_TEST_BRIDGE to a freshly compiled bridge')
class BridgeBus(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import dbus
        import dbus.mainloop.glib
        from gi.repository import GLib
        cls.dbus, cls.GLib = dbus, GLib
        dbus.mainloop.glib.DBusGMainLoop(set_as_default=True)
        cls.children = []
        cls.buses = {}
        cls.tmp = tempfile.TemporaryDirectory(prefix='nuxel-private-bus-')
        os.chmod(cls.tmp.name, 0o755)
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.addClassCleanup(cls.stop)
        cls.root_addr = cls.bus('root')
        cls.system_addr = cls.bus('system')
        cls.root = dbus.bus.BusConnection(cls.root_addr)
        cls.system = dbus.bus.BusConnection(cls.system_addr)
        cls.root_peer = cls.start_peer(cls.root_addr, False)
        cls.start_peer(cls.system_addr, True)
        env = dict(os.environ, NUXEL_ROOT_BUS=cls.root_addr, DBUS_SYSTEM_BUS_ADDRESS=cls.system_addr)
        cls.bridge = subprocess.Popen([os.environ['NUXEL_TEST_BRIDGE']], env=env,
                                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        cls.children.append(cls.bridge)
        cls.wait_for(lambda: cls.system.name_has_owner('nl.nuxel.Radio1Bridge'))
        cls.radio = dbus.Interface(cls.system.get_object('nl.nuxel.Radio1Bridge', PATH, introspect=False), IFACE)

    @classmethod
    def bus(cls, label):
        config = pathlib.Path(cls.tmp.name)/(label+'.conf')
        config.write_text('<busconfig><type>session</type><auth>EXTERNAL</auth>'
            '<listen>unix:path='+cls.tmp.name+'/'+label+'</listen>'
            '<policy context="default"><allow user="*"/><allow own="*"/>'
            '<allow send_destination="*"/><allow receive_sender="*"/></policy></busconfig>')
        p = subprocess.Popen(['dbus-daemon', '--config-file='+str(config), '--nofork', '--print-address=1'], stdout=subprocess.PIPE, text=True)
        cls.children.append(p)
        cls.buses[label] = p
        return p.stdout.readline().strip().split(',guid=')[0]

    @classmethod
    def start_peer(cls, addr, mobile):
        p = subprocess.Popen([sys.executable, __file__, '--peer', addr, str(int(mobile))],
                              stdout=subprocess.PIPE, text=True)
        cls.children.append(p)
        if p.stdout.readline().strip() != 'ready': raise RuntimeError('peer failed')
        return p

    @classmethod
    def wait_for(cls, check, timeout=4):
        until = time.monotonic()+timeout
        while time.monotonic() < until:
            while cls.GLib.MainContext.default().pending():
                cls.GLib.MainContext.default().iteration(False)
            if check(): return
            time.sleep(.01)
        raise AssertionError('condition timed out')

    @classmethod
    def stop(cls):
        for p in reversed(cls.children):
            if p.poll() is None: p.terminate()
            try: p.wait(timeout=3)
            except subprocess.TimeoutExpired: p.kill(); p.wait()
            if p.stdout: p.stdout.close()

    def test_full_calls_bypass_mobile_owner(self):
        calls = self.radio.GetCalls(timeout=2)
        self.assertEqual(int(calls[0][0]), 42)

    def test_property_is_not_double_boxed(self):
        props = self.dbus.Interface(self.system.get_object('nl.nuxel.Radio1Bridge', PATH, introspect=False),
                                    'org.freedesktop.DBus.Properties')
        value = props.Get(IFACE, 'Version', timeout=2)
        self.assertEqual(int(value), 7)
        self.assertEqual(value.variant_level, 1)
        self.assertEqual(int(props.GetAll(IFACE, timeout=2)['Version']), 7)

    def test_signal_and_call_not_blocked_by_slow_rpc(self):
        received, slow = [], []
        match = self.system.add_signal_receiver(lambda call_id: received.append(int(call_id)),
            signal_name='IncomingCall', dbus_interface=IFACE, path=PATH,
            bus_name='nl.nuxel.Radio1Bridge')
        # Synchronous daemon round trip ensures AddMatch has reached the bus.
        self.system.list_names()
        self.radio.GetVoiceStatus(reply_handler=lambda v: slow.append(v), error_handler=lambda e: slow.append(e))
        start = time.monotonic()
        self.dbus.Interface(self.root.get_object(IFACE, PATH), 'nl.nuxel.Test').Offer()
        self.assertEqual(int(self.radio.GetCalls(timeout=1)[0][0]), 42)
        self.wait_for(lambda: received)
        self.assertLess(time.monotonic()-start, 1)
        self.assertEqual(received, [42])
        self.assertFalse(slow)
        self.wait_for(lambda: slow)
        self.assertIsInstance(slow[0], dict)
        match.remove()

    def test_exact_id_rejection(self):
        ctrl = self.dbus.Interface(self.system.get_object('nl.nuxel.Radio1Control',
                                  '/nl/nuxel/Radio1Control', introspect=False), IFACE)
        self.assertTrue(ctrl.RejectCall(self.dbus.UInt32(42), timeout=2))
        self.assertFalse(ctrl.RejectCall(self.dbus.UInt32(99), timeout=2))

    @unittest.skipUnless(os.geteuid() == 0, 'cross-UID checks require root on isolated test buses')
    def test_uid1000_allowed_and_unprivileged_control_denied(self):
        code = """import dbus,sys
b=dbus.bus.BusConnection(sys.argv[1])
r=dbus.Interface(b.get_object('nl.nuxel.Radio1Control','/nl/nuxel/Radio1Control',introspect=False),'nl.nuxel.Radio1')
try:
 print('accepted' if r.RejectCall(dbus.UInt32(42),timeout=2) else 'refused')
except dbus.DBusException as e: print(e.get_dbus_name())
"""
        for uid, expected in [(1000, 'accepted'), (65534, 'nl.nuxel.Radio1.Error.AccessDenied')]:
            result = subprocess.run([sys.executable, '-c', code, self.system_addr],
                user=uid, group=uid, extra_groups=[], capture_output=True, text=True, timeout=5)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.strip(), expected)

    def test_owner_replacement(self):
        self.root_peer.terminate(); self.root_peer.wait(timeout=3)
        self.wait_for(lambda: not self.root.name_has_owner(IFACE))
        with self.assertRaises(self.dbus.DBusException): self.radio.GetCalls(timeout=2)
        type(self).root_peer = self.start_peer(self.root_addr, False)
        self.assertEqual(int(self.radio.GetCalls(timeout=2)[0][0]), 42)

    def test_z_root_bus_reconnection(self):
        self.root.close()
        self.buses['root'].terminate(); self.buses['root'].wait(timeout=3)
        addr = self.bus('root')
        type(self).root_peer = self.start_peer(addr, False)
        type(self).root = self.dbus.bus.BusConnection(addr)
        def recovered():
            try: return int(self.radio.GetCalls(timeout=1)[0][0]) == 42
            except self.dbus.DBusException: return False
        self.wait_for(recovered, timeout=6)

    def test_zz_system_bus_loss_exits_for_supervisor_restart(self):
        self.system.close()
        self.buses['system'].terminate(); self.buses['system'].wait(timeout=3)
        self.assertNotEqual(self.bridge.wait(timeout=4), 0)


if __name__ == '__main__':
    if len(sys.argv)>1 and sys.argv[1]=='--peer': peer(sys.argv[2], bool(int(sys.argv[3])))
    else: unittest.main()
