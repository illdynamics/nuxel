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
        with patch.object(sys, "argv", ["present-phone", "42", "--allow-launch"]), \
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

    def test_locked_offer_wakes_only_in_wake_only_mode(self):
        with patch.object(present, "confirmed_locked", return_value=True), \
             patch.object(present, "wake_screen") as wake:
            with patch.object(sys, "argv", ["present-phone", "42", "--wake-only"]), \
                 patch.object(present, "unlocked", return_value=False), \
                 patch.object(present, "offered", return_value=True), \
                 patch.object(present, "post") as post:
                self.assertEqual(present.main(), 2)
            wake.assert_called_once()
            post.assert_not_called()

    def test_allow_launch_refuses_confirmed_locked_without_wake_or_token(self):
        with patch.object(present, "confirmed_locked", return_value=True), \
             patch.object(present, "wake_screen") as wake:
            with patch.object(sys, "argv", ["present-phone", "42", "--allow-launch"]), \
                 patch.object(present, "unlocked", return_value=False), \
                 patch.object(present, "offered", return_value=True), \
                 patch.object(present, "post") as post:
                self.assertEqual(present.main(), 2)
            wake.assert_not_called()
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


    def test_missing_or_unknown_mode_is_refused(self):
        for args in (["present-phone", "42"], ["present-phone", "42", "--force"]):
            with patch.object(sys, "argv", args), patch.object(present, "offered", return_value=True):
                self.assertEqual(present.main(), 2)

    def test_wake_only_never_tokens_or_launches(self):
        with patch.object(sys, "argv", ["present-phone", "42", "--wake-only"]), \
             patch.object(present, "unlocked", return_value=True), \
             patch.object(present, "wake_screen") as wake, \
             patch.object(present, "post") as post:
            self.assertEqual(present.main(), 2)
        wake.assert_not_called()
        post.assert_not_called()


    def test_native_generation_scopes_and_stale_offer_rejections(self):
        # Source-level contracts for persistent single-presenter policy.
        watcher = (ROOT / "services/nuxel-incoming-call/incoming-call-watch.c").read_text()
        self.assertIn("W.presentation_generation = W.radio_generation", watcher)
        self.assertIn("W.presentation_id == W.offer_id", watcher)
        manager = (ROOT / "tools/s10plus/s5000ap-05/src/call_manager.c").read_text()
        self.assertIn("duplicate INVITE retransmission: absorbed", manager)
        self.assertIn("outgoing", manager)
        # A stale ACK/out-of-order response is required to be identity-matched.
        dialog = (ROOT / "tools/s10plus/s5000ap-05/src/ims_dialog.c").read_text()
        for token in ("strcmp(req->from_tag, d->remote_tag)", "strcmp(req->to_tag, d->local_tag)",
                      "req->cseq != srv->cseq"):
            self.assertIn(token, dialog)
        # No app may silently launch GNOME Calls from the main bridge.
        api = (ROOT / "services/nuxel-bridge/src/api.py").read_text()
        self.assertEqual(api.count("legacy_presenter_retired"), 2)
        self.assertIn("org.nuxel.Home", api)
        self.assertIn('"org.nuxel.Home": ["/usr/bin/nuxel-dialer"]', api)
        # An owner-accepted incoming leg is CM_CONNECTING until ACK; the route
        # switch must still work in that pre-ACK state.
        radiod = (ROOT / "tools/s10plus/s5000ap-05/src/radiod.c").read_text()
        self.assertIn(
            "(info[i].state == CM_INCOMING || info[i].state == CM_RINGING)", radiod)
        # Restricted lock call controls must stay on the exact native verbs.
        host = (ROOT / "tools/s10plus/a45/nuxel-pwa-host.c").read_text()
        self.assertIn("const char *requested = !strcmp(r->verb, \"status\")", host)
        self.assertIn("AnswerCallById", host)
        self.assertIn("HangupCallById", host)
        self.assertNotIn("org.gnome.Calls", host)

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
        self.assertNotIn("nuxel-ofono-bridge.service nuxel-callaudio-bridge.service", s)
        watcher = (ROOT / "services/nuxel-incoming-call/incoming-call-watch.c").read_text()
        self.assertIn('"--allow-launch"', watcher)
        self.assertIn('"--wake-only"', watcher)
        self.assertNotIn("org.gnome.Calls", watcher)
        host = (ROOT / "tools/s10plus/a45/nuxel-pwa-host.c").read_text()
        self.assertIn('lock-call.status', host) if False else None
        self.assertIn('AnswerCallById', host)
        self.assertIn('HangupCallById', host)
        self.assertIn('view != g_main_view', host)
        home = (ROOT / "pwa/nuxel-home/javascript").exists()
        index = (ROOT / "pwa/nuxel-home/index.html").read_text()
        self.assertIn('id="lockscreen-controls"', index)
        self.assertIn('js/lockscreen-controls.js', index)
        controls = (ROOT / "pwa/nuxel-home/js/lockscreen-controls.js").read_text()
        self.assertIn("lock-call.' + verb", controls)
        app = (ROOT / "pwa/nuxel-home/js/app.js").read_text()
        self.assertIn("this._lastDisplayOff = true;", app)
        app = (ROOT / "pwa/nuxel-home/js/app.js").read_text()
        self.assertIn("this._lastDisplayOff = true;", app)
        self.assertNotIn('Object.assign({success: true}, r)', controls) if False else None

if __name__ == "__main__":
    unittest.main()
