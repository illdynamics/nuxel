#!/usr/bin/env python3
"""Offline, real-D-Bus integration for the receiver/call bridges.

This test never opens the modem, ALSA, PulseAudio or a handset.  It starts
three private dbus-daemons (root compositor analogue, system bus and user
session bus), a mock nl.nuxel.Radio1 service, the real radio/ofono/CallAudio
bridges, and checks the call/route/mute/volume contract end-to-end with busctl.
"""

import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

SYSTEM_PYTHON = "/usr/bin/python3"


def _run(cmd, env=None, timeout=15, check=False):
    result = subprocess.run(cmd, env=env, text=True, capture_output=True,
                            timeout=timeout)
    if check and result.returncode != 0:
        raise AssertionError(
            "command failed (%d): %s\nstdout: %s\nstderr: %s" %
            (result.returncode, " ".join(cmd), result.stdout, result.stderr))
    return result


def _run_mock_radio():
    """Run the mock Radio1 service in its own process and GLib loop."""
    import dbus
    import dbus.mainloop.glib
    import dbus.service
    from gi.repository import GLib

    dbus.mainloop.glib.DBusGMainLoop(set_as_default=True)
    bus = dbus.bus.BusConnection(os.environ["MOCK_BUS_ADDRESS"])

    class MockRadio(dbus.service.Object):
        IFACE = "nl.nuxel.Radio1"

        def __init__(self, connection):
            self.active = False
            self.incoming = False
            self.call_id = 42
            self.number = ""
            self.route = "earpiece"
            self.verified = False
            self.muted = False
            self.volume = 20
            super().__init__(connection, "/nl/nuxel/Radio1")

        def _state(self):
            if not self.active:
                return "idle"
            return "incoming" if self.incoming else "active"

        def _call(self):
            return dbus.Array([
                dbus.Struct((
                    dbus.UInt32(self.call_id),
                    dbus.String(self._state()),
                    dbus.String(self.number),
                    dbus.Boolean(self.incoming),
                ), signature="ussb")
            ], signature="(ussb)")

        @dbus.service.method(IFACE, in_signature="", out_signature="a{ss}")
        def GetVoiceStatus(self):
            calls = self._state()
            route = self.route if self.active else "earpiece"
            verified = self.verified and self.active and not self.incoming
            return dbus.Dictionary({
                "registration": "registered",
                "registered": "true",
                "volte": "available",
                "ims": "implemented",
                "calls": calls,
                "audio_route": route,
                "audio_route_verified": "true" if verified else "false",
                "call_list": "received" if self.active else "empty",
                "pending": "true" if self.incoming else "false",
            }, signature="ss")

        @dbus.service.method(IFACE, in_signature="", out_signature="a(ussb)")
        def GetCalls(self):
            if not self.active:
                return dbus.Array([], signature="(ussb)")
            return self._call()

        @dbus.service.method(IFACE, in_signature="", out_signature="s")
        def GetSimState(self):
            return "ready"

        @dbus.service.method(IFACE, in_signature="s", out_signature="b")
        def Dial(self, number):
            self.active = True
            self.incoming = False
            self.number = str(number)
            self.route = "earpiece"
            self.verified = True
            return True

        @dbus.service.method(IFACE, in_signature="s", out_signature="u")
        def DialWithId(self, number):
            self.active = True
            self.incoming = False
            self.number = str(number)
            self.route = "earpiece"
            self.verified = True
            return dbus.UInt32(self.call_id)

        @dbus.service.method(IFACE, in_signature="u", out_signature="b")
        def AnswerCallById(self, ident):
            if not self.active or not self.incoming or int(ident) != self.call_id:
                return False
            self.incoming = False
            self.route = "earpiece"
            self.verified = True
            return True

        @dbus.service.method(IFACE, in_signature="u", out_signature="b")
        def HangupCallById(self, ident):
            if not self.active or int(ident) != self.call_id:
                return False
            self.active = False
            self.incoming = False
            self.verified = False
            return True

        @dbus.service.method(IFACE, in_signature="u", out_signature="b")
        def RejectCall(self, ident):
            if not self.active or not self.incoming or int(ident) != self.call_id:
                return False
            self.active = False
            self.incoming = False
            self.verified = False
            return True

        @dbus.service.method(IFACE, in_signature="s", out_signature="b")
        def SetAudioRoute(self, route):
            route = str(route)
            if (not self.active or self.incoming or not self.verified or
                    route not in ("earpiece", "speaker")):
                return False
            self.route = route
            return True

        @dbus.service.method(IFACE, in_signature="b", out_signature="b")
        def SetMute(self, muted):
            if not self.active or self.incoming:
                return False
            self.muted = bool(muted)
            return True

        @dbus.service.method(IFACE, in_signature="u", out_signature="b")
        def SetCallVolume(self, level):
            if (not self.active or self.incoming or not self.verified or
                    int(level) > 100):
                return False
            self.volume = int(level)
            return True

        @dbus.service.method(IFACE, in_signature="", out_signature="a{st}")
        def GetDiagnostics(self):
            return dbus.Dictionary(
                {"MockCallVolume": dbus.UInt64(self.volume)}, signature="st")

        @dbus.service.method(IFACE, in_signature="", out_signature="ttb")
        def GetPacketStats(self):
            return (dbus.UInt64(0), dbus.UInt64(0), True)

    class MockControl(dbus.service.Object):
        IFACE = "nl.nuxel.MockControl"

        def __init__(self, connection, radio):
            self.radio = radio
            super().__init__(connection, "/nl/nuxel/MockControl")

        @dbus.service.method(IFACE, in_signature="s", out_signature="b")
        def SetIncoming(self, number):
            self.radio.active = True
            self.radio.incoming = True
            self.radio.number = str(number)
            self.radio.route = "earpiece"
            self.radio.verified = False
            return True

        @dbus.service.method(IFACE, in_signature="", out_signature="b")
        def SetIdle(self):
            self.radio.active = False
            self.radio.incoming = False
            self.radio.verified = False
            return True

        @dbus.service.method(IFACE, in_signature="", out_signature="a{ss}")
        def GetState(self):
            return dbus.Dictionary({
                "state": self.radio._state(),
                "route": self.radio.route,
                "verified": "true" if self.radio.verified else "false",
                "muted": "true" if self.radio.muted else "false",
                "volume": str(self.radio.volume),
            }, signature="ss")

    radio = MockRadio(bus)
    MockControl(bus, radio)
    # Keep BusName objects alive: dropping them releases the well-known names.
    names = [
        dbus.service.BusName("nl.nuxel.Radio1", bus),
        dbus.service.BusName("nl.nuxel.MockControl", bus),
    ]
    loop = GLib.MainLoop()
    import signal
    signal.signal(signal.SIGTERM, lambda *_: loop.quit())
    signal.signal(signal.SIGINT, lambda *_: loop.quit())
    loop.run()


def _run_mock_mobile_radio():
    """Own nl.nuxel.Radio1 on the system bus with radiod's mobile-only vtable.

    This reproduces production: radiod's full call/audio API is on the root
    session bus, while the same well-known name exists on the system bus with
    only GetSimState/data-session methods.  The bridge must prefer the full
    root-session vtable, not accidentally forward to this stub.
    """
    import dbus
    import dbus.mainloop.glib
    import dbus.service
    from gi.repository import GLib

    dbus.mainloop.glib.DBusGMainLoop(set_as_default=True)
    bus = dbus.bus.BusConnection(os.environ["MOCK_BUS_ADDRESS"])

    class MobileRadio(dbus.service.Object):
        IFACE = "nl.nuxel.Radio1"

        @dbus.service.method(IFACE, in_signature="", out_signature="s")
        def GetSimState(self):
            return "mobile-vtable-only"

    radio = MobileRadio(bus, "/nl/nuxel/Radio1")
    name = dbus.service.BusName("nl.nuxel.Radio1", bus)
    loop = GLib.MainLoop()
    import signal
    signal.signal(signal.SIGTERM, lambda *_: loop.quit())
    signal.signal(signal.SIGINT, lambda *_: loop.quit())
    loop.run()
    _ = (radio, name)


class PrivateBuses(unittest.TestCase):
    guarded = False

    @classmethod
    def setUpClass(cls):
        if not sys.platform.startswith("linux"):
            raise unittest.SkipTest("real D-Bus integration is Linux-only")
        needed = ("dbus-daemon", "busctl", "gcc", "pkg-config")
        missing = [name for name in needed if not shutil.which(name)]
        if missing:
            raise unittest.SkipTest("missing tools: " + ", ".join(missing))
        if not Path(SYSTEM_PYTHON).exists():
            raise unittest.SkipTest("system python3 unavailable")
        probe = _run(
            [SYSTEM_PYTHON, "-c", "import dbus, gi; from gi.repository import GLib"],
            check=False,
        )
        if probe.returncode != 0:
            raise unittest.SkipTest("system python lacks dbus-python or PyGObject")

        cls.root = Path(__file__).resolve().parents[3]
        cls.tmp = tempfile.TemporaryDirectory(prefix="nuxel-ear-dbus-")
        cls.tmp_path = Path(cls.tmp.name)
        cls.procs = []
        cls.logs = []
        cls._build_bridges()

        cls.root_bus, cls.root_addr = cls._start_bus("root")
        cls.system_bus, cls.system_addr = cls._start_bus("system")
        cls.user_bus, cls.user_addr = cls._start_bus("user")

        mock_env = os.environ.copy()
        mock_env["MOCK_BUS_ADDRESS"] = cls.root_addr
        cls._spawn("mock-radio", [SYSTEM_PYTHON, str(Path(__file__).resolve()),
                                  "--mock-radio"], mock_env,
                   cls.root_addr, "nl.nuxel.Radio1")
        cls._spawn("mock-control", [SYSTEM_PYTHON, str(Path(__file__).resolve()),
                                    "--mock-radio"], mock_env,
                   cls.root_addr, "nl.nuxel.MockControl")
        mobile_env = os.environ.copy()
        mobile_env["MOCK_BUS_ADDRESS"] = cls.system_addr
        cls._spawn("mock-mobile-radio", [SYSTEM_PYTHON, str(Path(__file__).resolve()),
                                         "--mock-mobile-radio"], mobile_env,
                   cls.system_addr, "nl.nuxel.Radio1")

        bridge_env = os.environ.copy()
        bridge_env.pop("NUXEL_EAR_TEST", None)
        if cls.guarded:
            bridge_env["NUXEL_EAR_TEST"] = "1"
        bridge_env["NUXEL_ROOT_BUS"] = cls.root_addr
        bridge_env["NUXEL_SYSTEM_BUS"] = cls.system_addr
        cls._spawn("radio-bridge", [str(cls.tmp_path / "nuxel-radio-bridge")],
                   bridge_env, cls.system_addr, "nl.nuxel.Radio1Bridge")
        cls._wait_name(cls.system_addr, "nl.nuxel.Radio1Control")
        cls._spawn("ofono-bridge", [str(cls.tmp_path / "nuxel-ofono-bridge")],
                   bridge_env, cls.system_addr, "org.ofono")

        callaudio_env = os.environ.copy()
        callaudio_env["DBUS_SYSTEM_BUS_ADDRESS"] = cls.system_addr
        callaudio_env["DBUS_SESSION_BUS_ADDRESS"] = cls.user_addr
        callaudio_env["PYTHONUNBUFFERED"] = "1"
        cls._spawn("callaudio-bridge", [
            SYSTEM_PYTHON,
            str(cls.root / "services/nuxel-callaudio-bridge/nuxel-callaudio-bridge.py"),
        ], callaudio_env, cls.user_addr, "org.mobian_project.CallAudio")

    @classmethod
    def tearDownClass(cls):
        for proc in reversed(cls.procs):
            if proc.poll() is None:
                proc.terminate()
        for proc in reversed(cls.procs):
            try:
                proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=3)
        for _label, log in cls.logs:
            log.close()
        cls.tmp.cleanup()

    @classmethod
    def _build_bridges(cls):
        cc = os.environ.get("CC", "gcc")
        cflags = _run(["pkg-config", "--cflags", "gio-2.0", "glib-2.0"],
                      check=True).stdout.split()
        libs = _run(["pkg-config", "--libs", "gio-2.0", "glib-2.0"],
                    check=True).stdout.split()
        sanitize = os.environ.get("NUXEL_DBUS_SANITIZE") == "1"
        opt = (["-O1", "-g", "-fsanitize=address,undefined",
                "-fno-sanitize-recover=all"] if sanitize else ["-O2"])
        for out_name, src in (
            ("nuxel-radio-bridge", "services/nuxel-radio-bridge/nuxel-radio-bridge.c"),
            ("nuxel-ofono-bridge", "services/nuxel-ofono-bridge/nuxel-ofono-bridge.c"),
        ):
            _run([cc, *opt, "-Wall", "-Wextra", "-Werror", "-std=gnu11",
                  *cflags, "-o", str(cls.tmp_path / out_name),
                  str(cls.root / src), *libs], check=True)

    @classmethod
    def _start_bus(cls, label):
        proc = subprocess.Popen(
            ["dbus-daemon", "--session", "--nofork", "--print-address=1"],
            text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        address = proc.stdout.readline().strip()
        if not address:
            err = proc.stderr.read()
            proc.kill()
            raise RuntimeError("dbus-daemon %s failed: %s" % (label, err))
        cls.procs.append(proc)
        return proc, address

    @classmethod
    def _spawn(cls, label, cmd, env, address, name):
        log = open(cls.tmp_path / (label + ".log"), "w+", encoding="utf-8")
        cls.logs.append((label, log))
        proc = subprocess.Popen(cmd, env=env, text=True, stdout=log, stderr=log)
        cls.procs.append(proc)
        try:
            cls._wait_name(address, name, proc=proc)
        except Exception as exc:
            log.flush()
            log.seek(0)
            detail = log.read()[-4000:]
            raise AssertionError("%s did not own %s: %s\n%s" %
                                 (label, name, exc, detail))
        return proc

    @classmethod
    def _wait_name(cls, address, name, timeout=8, proc=None):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if proc is not None and proc.poll() is not None:
                raise RuntimeError("process exited with %d before owning %s" %
                                   (proc.returncode, name))
            result = _run(["busctl", "--address=" + address, "--no-pager",
                           "call", "org.freedesktop.DBus",
                           "/org/freedesktop/DBus", "org.freedesktop.DBus",
                           "GetNameOwner", "s", name],
                          check=False, timeout=3)
            if result.returncode == 0 and result.stdout.startswith("s "):
                return
            time.sleep(0.1)
        raise TimeoutError("timed out waiting for bus name " + name)

    def setUp(self):
        # Every test starts from a known idle upstream mock.
        out = self.call(self.root_addr, "nl.nuxel.MockControl",
                        "/nl/nuxel/MockControl", "nl.nuxel.MockControl",
                        "SetIdle", check=True)
        self.assertIn("b true", out.stdout)

    def call(self, address, service, path, iface, method, *args, check=False):
        cmd = ["busctl", "--address=" + address, "--no-pager", "call",
               service, path, iface, method, *args]
        return _run(cmd, check=check)

    @classmethod
    def _diagnostics(cls):
        chunks = []
        for label, log in cls.logs:
            log.flush()
            pos = log.tell()
            log.seek(0)
            text = log.read()[-3000:]
            log.seek(pos)
            if text:
                chunks.append("--- %s ---\n%s" % (label, text))
        return "\n".join(chunks)

    def assert_call_ok(self, address, service, path, iface, method, *args):
        result = self.call(address, service, path, iface, method, *args)
        self.assertEqual(result.returncode, 0,
                         result.stderr + "\n" + self._diagnostics())
        return result.stdout.strip()


class GuardedBridgeTests(PrivateBuses):
    guarded = True

    def test_cli_cannot_originate_via_either_bridge(self):
        for name, path, iface, method, args in (
            ("nl.nuxel.Radio1Control", "/nl/nuxel/Radio1Control", "nl.nuxel.Radio1", "Dial", ("s", "1200")),
            ("nl.nuxel.Radio1Control", "/nl/nuxel/Radio1Control", "nl.nuxel.Radio1", "DialWithId", ("s", "1200")),
            ("org.ofono", "/nuxel0", "org.ofono.VoiceCallManager", "Dial", ("ss", "1200", "default")),
        ):
            result = self.call(self.system_addr, name, path, iface, method, *args)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Acoustic test guard", result.stderr)
        idle = self.assert_call_ok(self.system_addr, "nl.nuxel.Radio1Bridge",
                                   "/nl/nuxel/Radio1", "nl.nuxel.Radio1", "GetCalls")
        self.assertEqual(idle, "a(ussb) 0")


class DbusIntegrationTests(PrivateBuses):
    def test_radio_bridge_call_control_and_volume_contract(self):
        # Prove the mobile-only system-bus owner is really present, then make
        # sure full call/audio calls still reach the root-bus full vtable.
        mobile = self.assert_call_ok(
            self.system_addr, "nl.nuxel.Radio1", "/nl/nuxel/Radio1",
            "nl.nuxel.Radio1", "GetSimState")
        self.assertEqual(mobile, 's "mobile-vtable-only"')

        idle = self.assert_call_ok(
            self.system_addr, "nl.nuxel.Radio1Bridge", "/nl/nuxel/Radio1",
            "nl.nuxel.Radio1", "GetVoiceStatus")
        self.assertIn('"calls" "idle"', idle)

        dialed = self.assert_call_ok(
            self.system_addr, "nl.nuxel.Radio1Control",
            "/nl/nuxel/Radio1Control", "nl.nuxel.Radio1", "Dial", "s", "1200")
        self.assertEqual(dialed, "b true")
        active = self.assert_call_ok(
            self.system_addr, "nl.nuxel.Radio1Bridge", "/nl/nuxel/Radio1",
            "nl.nuxel.Radio1", "GetVoiceStatus")
        self.assertIn('"calls" "active"', active)
        self.assertIn('"audio_route" "earpiece"', active)
        self.assertIn('"audio_route_verified" "true"', active)

        self.assertEqual(self.assert_call_ok(
            self.system_addr, "nl.nuxel.Radio1Control",
            "/nl/nuxel/Radio1Control", "nl.nuxel.Radio1",
            "SetCallVolume", "u", "72"), "b true")
        # The real radiod rejects >100 with a D-Bus error; the mock returns
        # false through the bridge so forwarding and the signature stay visible.
        bad = self.call(self.system_addr, "nl.nuxel.Radio1Control",
                        "/nl/nuxel/Radio1Control", "nl.nuxel.Radio1",
                        "SetCallVolume", "u", "101")
        self.assertEqual(bad.returncode, 0, bad.stderr)
        self.assertEqual(bad.stdout.strip(), "b false")

        state = self.assert_call_ok(
            self.root_addr, "nl.nuxel.MockControl", "/nl/nuxel/MockControl",
            "nl.nuxel.MockControl", "GetState")
        self.assertIn('"volume" "72"', state)

        self.assertEqual(self.assert_call_ok(
            self.system_addr, "nl.nuxel.Radio1Control",
            "/nl/nuxel/Radio1Control", "nl.nuxel.Radio1",
            "SetAudioRoute", "s", "speaker"), "b true")
        self.assertIn('"route" "speaker"', self.assert_call_ok(
            self.root_addr, "nl.nuxel.MockControl", "/nl/nuxel/MockControl",
            "nl.nuxel.MockControl", "GetState"))
        self.assertEqual(self.assert_call_ok(
            self.system_addr, "nl.nuxel.Radio1Control",
            "/nl/nuxel/Radio1Control", "nl.nuxel.Radio1",
            "SetAudioRoute", "s", "earpiece"), "b true")

    def test_callaudio_bridge_routes_mute_and_rejects_unknown_property(self):
        self.assertEqual(self.assert_call_ok(
            self.system_addr, "nl.nuxel.Radio1Control",
            "/nl/nuxel/Radio1Control", "nl.nuxel.Radio1", "Dial", "s", "1200"),
            "b true")
        self.assertEqual(self.assert_call_ok(
            self.user_addr, "org.mobian_project.CallAudio",
            "/org/mobian/project/CallAudio", "org.mobian_project.CallAudio",
            "SelectMode", "u", "1"), "b true")
        self.assertEqual(self.assert_call_ok(
            self.user_addr, "org.mobian_project.CallAudio",
            "/org/mobian/project/CallAudio", "org.mobian_project.CallAudio",
            "EnableSpeaker", "b", "true"), "b true")
        self.assertEqual(self.assert_call_ok(
            self.user_addr, "org.mobian_project.CallAudio",
            "/org/mobian/project/CallAudio", "org.freedesktop.DBus.Properties",
            "Get", "ss", "org.mobian_project.CallAudio", "SpeakerState"),
            "v u 1")
        self.assertIn('"route" "speaker"', self.assert_call_ok(
            self.root_addr, "nl.nuxel.MockControl", "/nl/nuxel/MockControl",
            "nl.nuxel.MockControl", "GetState"))

        self.assertEqual(self.assert_call_ok(
            self.user_addr, "org.mobian_project.CallAudio",
            "/org/mobian/project/CallAudio", "org.mobian_project.CallAudio",
            "EnableSpeaker", "b", "false"), "b true")
        self.assertEqual(self.assert_call_ok(
            self.user_addr, "org.mobian_project.CallAudio",
            "/org/mobian/project/CallAudio", "org.freedesktop.DBus.Properties",
            "Get", "ss", "org.mobian_project.CallAudio", "SpeakerState"),
            "v u 0")

        self.assertEqual(self.assert_call_ok(
            self.user_addr, "org.mobian_project.CallAudio",
            "/org/mobian/project/CallAudio", "org.mobian_project.CallAudio",
            "MuteMic", "b", "true"), "b true")
        self.assertIn('"muted" "true"', self.assert_call_ok(
            self.root_addr, "nl.nuxel.MockControl", "/nl/nuxel/MockControl",
            "nl.nuxel.MockControl", "GetState"))

        bad = self.call(self.user_addr, "org.mobian_project.CallAudio",
                        "/org/mobian/project/CallAudio",
                        "org.freedesktop.DBus.Properties", "Get",
                        "ss", "org.mobian_project.CallAudio", "Bogus")
        self.assertNotEqual(bad.returncode, 0)
        self.assertIn("UnknownProperty", bad.stderr)

    def test_ofono_bridge_dial_answer_hangup_and_snapshot_reconciliation(self):
        modems = self.assert_call_ok(
            self.system_addr, "org.ofono", "/", "org.ofono.Manager", "GetModems")
        self.assertIn("/nuxel0", modems)
        self.assertIn('"Online"', modems)
        self.assertIn("true", modems)

        dialed = self.assert_call_ok(
            self.system_addr, "org.ofono", "/nuxel0",
            "org.ofono.VoiceCallManager", "Dial", "ss", "1200", "default")
        self.assertEqual(dialed, 'o "/nuxel0/voicecall42"')

        calls = self.assert_call_ok(
            self.system_addr, "org.ofono", "/nuxel0",
            "org.ofono.VoiceCallManager", "GetCalls")
        self.assertIn("/nuxel0/voicecall42", calls)
        self.assertIn('"State"', calls)
        self.assertIn("active", calls)

        self.assert_call_ok(
            self.system_addr, "org.ofono", "/nuxel0/voicecall42",
            "org.ofono.VoiceCall", "Hangup")
        self.assertIn('"calls" "idle"', self.assert_call_ok(
            self.system_addr, "nl.nuxel.Radio1Bridge", "/nl/nuxel/Radio1",
            "nl.nuxel.Radio1", "GetVoiceStatus"))

        # Missed-signal recovery: mutate upstream directly (no signal), then
        # force reconciliation through the oFono snapshot API.
        self.assertEqual(self.assert_call_ok(
            self.root_addr, "nl.nuxel.MockControl", "/nl/nuxel/MockControl",
            "nl.nuxel.MockControl", "SetIncoming", "s", "1200"), "b true")
        incoming = self.assert_call_ok(
            self.system_addr, "org.ofono", "/nuxel0",
            "org.ofono.VoiceCallManager", "GetCalls")
        self.assertIn("/nuxel0/voicecall42", incoming)
        self.assertIn("incoming", incoming)
        self.assert_call_ok(
            self.system_addr, "org.ofono", "/nuxel0/voicecall42",
            "org.ofono.VoiceCall", "Answer")
        active = self.assert_call_ok(
            self.system_addr, "org.ofono", "/nuxel0",
            "org.ofono.VoiceCallManager", "GetCalls")
        self.assertIn("/nuxel0/voicecall42", active)
        self.assertIn("active", active)
        self.assert_call_ok(
            self.system_addr, "org.ofono", "/nuxel0/voicecall42",
            "org.ofono.VoiceCall", "Hangup")
        self.assertIn('"calls" "idle"', self.assert_call_ok(
            self.system_addr, "nl.nuxel.Radio1Bridge", "/nl/nuxel/Radio1",
            "nl.nuxel.Radio1", "GetVoiceStatus"))


if __name__ == "__main__":
    if "--mock-radio" in sys.argv:
        _run_mock_radio()
    elif "--mock-mobile-radio" in sys.argv:
        _run_mock_mobile_radio()
    else:
        unittest.main()
