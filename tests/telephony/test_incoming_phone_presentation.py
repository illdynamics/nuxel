#!/usr/bin/env python3
"""Offline regression tests: python3 -m unittest discover -s tests/telephony -v."""
import importlib.util
import pathlib
import sys
import types
import unittest
from unittest.mock import patch, Mock

ROOT = pathlib.Path(__file__).resolve().parents[2]

def load(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

present = load("present_phone", "services/nuxel-incoming-call/present-phone.py")

class Presentation(unittest.TestCase):
    def run_main(self, unlocked, offered, results=None):
        with patch.object(sys, "argv", ["present-phone", "42"]), \
             patch.object(present, "unlocked", side_effect=unlocked), \
             patch.object(present, "wake_screen", return_value=True), \
             patch.object(present, "offered", side_effect=offered), \
             patch.object(present, "SECRET", Mock(read_text=lambda: "a" * 64)), \
             patch.object(present, "post", side_effect=results or []) as post:
            rc = present.main()
            return rc, post.call_args_list

    def test_locked_never_launches(self):
        rc, calls = self.run_main([False], [])
        self.assertEqual((rc, calls), (2, []))

    def test_ended_offer_never_launches(self):
        rc, calls = self.run_main([True], [False])
        self.assertEqual((rc, calls), (2, []))

    def test_lock_during_token_mint_never_launches(self):
        rc, calls = self.run_main([True, False], [True], [{"token":"test"}])
        self.assertEqual(rc, 2)
        self.assertEqual(len(calls), 1)

    def test_end_during_token_mint_never_launches(self):
        rc, calls = self.run_main([True, True], [True, False], [{"token":"test"}])
        self.assertEqual(rc, 2)
        self.assertEqual(len(calls), 1)

    def test_only_canonical_phone_launch(self):
        rc, calls = self.run_main([True, True], [True, True],
                                   [{"token":"test"},{"success":True}])
        self.assertEqual(rc, 0)
        self.assertEqual(calls[1].args[0], "/apps/exec")
        self.assertEqual(calls[1].args[1], {"app_id":"org.nuxel.Home","target":"nuxel-dialer"})

    def test_locked_offer_wakes_without_token_or_app(self):
        with patch.object(present, "confirmed_locked", return_value=True), \
             patch.object(present, "wake_screen") as wake:
            with patch.object(sys, "argv", ["present-phone", "42"]), \
                 patch.object(present, "unlocked", return_value=False), \
                 patch.object(present, "offered", return_value=True), \
                 patch.object(present, "post") as post:
                self.assertEqual(present.main(), 2)
            wake.assert_called_once()
            post.assert_not_called()

    def test_screen_wake_missing_owner_never_blocks(self):
        with patch.object(present.os, "open", side_effect=OSError):
            self.assertFalse(present.wake_screen())

    def test_outbound_ringing_is_not_an_offer(self):
        fake = types.SimpleNamespace()
        bus = Mock()
        fake.bus = types.SimpleNamespace(BusConnection=lambda _: bus)
        fake.Interface = lambda *_: types.SimpleNamespace(GetCalls=lambda **_: [(42,"ringing","",False)])
        with patch.dict(sys.modules, {"dbus":fake}):
            self.assertFalse(present.offered(42))
        bus.close.assert_called_once()

    def test_waiting_inbound_is_an_offer(self):
        fake = types.SimpleNamespace()
        bus = Mock()
        fake.bus = types.SimpleNamespace(BusConnection=lambda _: bus)
        fake.Interface = lambda *_: types.SimpleNamespace(GetCalls=lambda **_: [(42,"waiting","",True)])
        with patch.dict(sys.modules, {"dbus":fake}):
            self.assertTrue(present.offered(42))

class SourceContract(unittest.TestCase):
    def test_bridge_broadcasts_and_uses_full_vtable_for_voice(self):
        s = (ROOT / "services/nuxel-radio-bridge/nuxel-radio-bridge.c").read_text()
        self.assertIn("g_dbus_connection_emit_signal(b->local, NULL, OBJ_PATH", s)
        self.assertIn("mobile && system_bus_owns_radio(b)", s)
        self.assertIn("forward_done", s)

    def test_dialer_reads_calls_independently(self):
        s = (ROOT / "shell/nuxel-shell/nuxel-dialer/main.c").read_text()
        start = s.index("static void\nnative_refresh(gpointer user)\n{")
        end = s.index("static gboolean\nnative_poll",start)
        refresh = s[start:end]
        self.assertLess(refresh.index('"GetCalls"'), refresh.index('"GetVoiceStatus"'))
        self.assertIn('is_incoming_offer(state, incoming)', s)
        self.assertIn('"RejectCall"', s)

    def test_staged_helper(self):
        s = (ROOT / "images/s10plus/build-phone-rootfs-inside-fedora.sh").read_text()
        self.assertIn("services/nuxel-incoming-call/present-phone.py", s)
        self.assertIn("nuxel-present-incoming-phone", s)

if __name__ == "__main__":
    unittest.main()
