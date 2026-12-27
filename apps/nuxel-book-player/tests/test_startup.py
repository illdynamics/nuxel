"""Regression tests for the launch/single-instance failures of 1.0.1.

1.0.1 launched with Gio.ApplicationFlags.HANDLES_COMMAND_LINE and returned 0
from do_handle_local_options for a bare launch.  On the device's GIO that is
"handled" -> the application never registered, never activated and exited
silently (the reported "Book Player hangs").  These tests pin the contract:
a bare launch must fall through to activate(), and second launches must be
relayed to the running instance instead of starting a duplicate.
"""
import ast
import os
import unittest
from pathlib import Path
from unittest import mock

SRC = Path(__file__).resolve().parents[1] / "nuxel_bookplayer"


class StartupFlagContractTest(unittest.TestCase):
    def test_main_window_is_non_unique_and_registers_in_startup(self):
        src = (SRC / "application.py").read_text(encoding="utf-8")
        tree = ast.parse(src)
        # the Application must not rely on GApplication command-line dispatch
        init_src = next(
            ast.get_source_segment(src, n) for n in ast.walk(tree)
            if isinstance(n, ast.FunctionDef) and n.name == "__init__"
            and "super().__init__(application_id=APP_ID" in ast.get_source_segment(src, n))
        self.assertIn("NON_UNIQUE", init_src)
        code = "\n".join(line.split("#", 1)[0] for line in init_src.splitlines())
        self.assertNotIn("HANDLES_COMMAND_LINE", code)
        # startup must register the app explicitly before Adw/Gtk startup
        startup = next(n for n in ast.walk(tree)
                       if isinstance(n, ast.FunctionDef) and n.name == "do_startup")
        startup_src = ast.get_source_segment(src, startup)
        self.assertIn("self.register(None)", startup_src)
        self.assertLess(startup_src.index("self.register(None)"),
                        startup_src.index("Adw.Application.do_startup(self)"))

    def test_bare_local_options_continue_startup(self):
        src = (SRC / "application.py").read_text(encoding="utf-8")
        tree = ast.parse(src)
        local = next(n for n in ast.walk(tree)
                     if isinstance(n, ast.FunctionDef) and n.name == "do_handle_local_options")
        body = ast.get_source_segment(src, local)
        self.assertIn("return -1", body)
        # it must not raise/present before startup registered the app
        self.assertNotIn("self._raise()\n            return 0", body)

    def test_deferred_restore_never_blocks_present(self):
        src = (SRC / "application.py").read_text(encoding="utf-8")
        tree = ast.parse(src)
        core = next(n for n in ast.walk(tree)
                    if isinstance(n, ast.FunctionDef) and n.name == "_build_session_core")
        body = ast.get_source_segment(src, core)
        self.assertIn("GLib.idle_add(self._deferred_restore)", body)
        self.assertLess(body.index('self.window.connect("close-request"'),
                        body.index("GLib.idle_add(self._deferred_restore)"))


class SingleInstanceRelayTest(unittest.TestCase):
    def test_forward_roundtrip_contract(self):
        from nuxel_bookplayer import single_instance as si
        calls = {}

        class FakeBus:
            def call_sync(self, name, path, iface, method, params, rt, flags, timeout, cancel):
                calls.update(name=name, path=path, iface=iface, method=method,
                             args=params.unpack()[0])
                return mock.Mock(unpack=lambda: ([True],))

        with mock.patch.object(si.Gio, "bus_get_sync", return_value=FakeBus()):
            ok = si.forward_to_running(["", "--pause"])
        self.assertTrue(ok)
        self.assertEqual(calls["name"], si.BUS_NAME)
        self.assertEqual(calls["method"], "Command")
        self.assertEqual(list(calls["args"]), ["", "--pause"])

    def test_forward_returns_false_without_owner(self):
        from nuxel_bookplayer import single_instance as si
        from gi.repository import GLib
        err = GLib.Error.new_literal(GLib.quark_from_string("g-io-error-quark"),
                                     "no owner", 0)

        class NoBus:
            def call_sync(self, *a, **k):
                raise err

        with mock.patch.object(si.Gio, "bus_get_sync", return_value=NoBus()):
            self.assertFalse(si.forward_to_running([]))

    def test_instance_lock_is_exclusive(self):
        import tempfile
        from nuxel_bookplayer.single_instance import InstanceLock
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "instance.lock")
            first, second = InstanceLock(path), InstanceLock(path)
            self.assertTrue(first.acquire())
            try:
                self.assertFalse(second.acquire())
            finally:
                first.release()
            self.assertTrue(second.acquire())
            second.release()


class ForwardedCommandTest(unittest.TestCase):
    def test_forwarded_args_are_idled_into_controller_actions(self):
        from nuxel_bookplayer.application import BookPlayerApplication
        app = BookPlayerApplication.__new__(BookPlayerApplication)
        app.window = None
        app._cli_revision = 0
        app._pending_args = {}
        app._pending_revision = 0
        idled = []
        with mock.patch("nuxel_bookplayer.application.GLib.idle_add",
                        side_effect=lambda fn, *a: idled.append(fn) or 1), \
                mock.patch.object(BookPlayerApplication, "_raise", create=True) as raised, \
                mock.patch.object(BookPlayerApplication, "_parse_args",
                                  return_value={"pause": True}):
            ok = BookPlayerApplication.handle_forwarded_command(app, ["", "--pause"])
        self.assertTrue(ok)
        # Raising/presenting is marshalled to the main loop: it must never run
        # inside GDBus dispatch (that used to block the bus and race the UI).
        raised.assert_not_called()
        self.assertEqual(app._pending_args, {"pause": True})
        self.assertEqual(len(idled), 1)
        # The handler itself never raises; presentation is deferred to the loop
        # (the object is a mock-built instance, so the idled dispatcher's own
        # present() would need a rooted GApplication - not asserted here).


if __name__ == "__main__":
    unittest.main()
