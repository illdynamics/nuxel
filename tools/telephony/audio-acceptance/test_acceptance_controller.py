import unittest
import tempfile
from pathlib import Path
import permit
from unittest.mock import patch
import acceptance_controller as controller
from acceptance_controller import parse_calls, parse_status, matches_event, OWNER_DECISION_SECONDS, GUI_APPS

class AcceptanceTests(unittest.TestCase):
    def test_earpiece_acceptance_policy(self):
        self.assertEqual(OWNER_DECISION_SECONDS, 30)
        self.assertEqual(GUI_APPS, ("nuxel-phone", "gnome-calls"))

    def test_no_gui_or_missing_guard_stops_before_prompt(self):
        with patch.object(controller.sys, "argv", ["test", "1", "earpiece"]), \
                patch.dict(controller.os.environ, {"NUXEL_OWNER_PRESENT": "1"}, clear=True), \
                patch.object(controller, "remote") as remote:
            self.assertEqual(controller.main(), 2)
            remote.assert_not_called()
            for app in GUI_APPS:
                controller.os.environ["NUXEL_ACCEPTANCE_APP"] = app
                remote.side_effect = ['a{ss} 3 registration registered volte available calls idle',
                                      'a(ussb) 0']
                self.assertEqual(controller.main(), 3)

    def test_observer_cannot_submit_or_set_route(self):
        with patch.object(controller, "remote") as remote:
            for method in ("Dial", "DialWithId", "SetAudioRoute", "SendDtmf"):
                with self.assertRaises(ValueError):
                    controller.bus(method)
            remote.assert_not_called()

    def test_cleanup_rejects_replaced_call_and_still_disarms(self):
        with patch.object(controller, "bus", side_effect=["a(ussb) 1 43 active 1200 false",
                                                          "b true"]) as bus:
            with self.assertRaises(RuntimeError):
                controller.cleanup(42, True)
            self.assertEqual([c.args[0] for c in bus.call_args_list],
                             ["GetCalls", "AcceptanceEnd"])

    def test_wrong_gui_or_unsafe_trim_never_arms(self):
        status = dict(ear_guard="1200-only", calls="active", audio_route="earpiece",
                      audio_route_verified="true", ear_origin="gnome-calls", audio_volume="20")
        with patch.object(controller, "bus"), patch.object(controller, "parse_status",
                return_value=status), patch.object(controller, "remote") as remote:
            self.assertFalse(controller.check_receiver("nuxel-phone"))
            status["audio_volume"] = "100"
            self.assertFalse(controller.check_receiver("gnome-calls"))
            remote.assert_not_called()

    def test_permit_needs_fresh_interactive_approval_and_never_dials(self):
        for app in GUI_APPS:
            with tempfile.TemporaryDirectory() as tmp, \
                    patch.object(permit, "DIRECTORY", Path(tmp)), \
                    patch.object(permit.sys, "argv", ["permit", app]), \
                    patch.object(permit.sys, "stdin") as stdin, \
                    patch.object(permit.os, "geteuid", return_value=0), \
                    patch.object(permit, "service_pid", return_value=42), \
                    patch.object(permit.subprocess, "check_output", return_value=b"a(ussb) 0") as query, \
                    patch("builtins.input", side_effect=["", f"approve one {app} 1200"]):
                stdin.isatty.return_value = True
                # A private fixture may be owned by a non-root test runner.
                mode = Path(tmp).stat().st_mode
                with patch.object(Path, "lstat") as info:
                    info.return_value.st_uid = 0
                    info.return_value.st_mode = mode
                    with self.assertRaises(SystemExit):
                        permit.main()
                    query.assert_not_called()
                    permit.main()
                query.assert_called_once()
                self.assertEqual(query.call_args.args[0][-1], "GetCalls")
                data = (Path(tmp) / "ear-allow").read_text()
                self.assertRegex(data, rf"^[0-9]+ 42 {app}\n\Z")

    def test_count_is_not_call_id(self):
        self.assertEqual(parse_calls('a(ussb) 1 42 "active" "1200" false'), [(42, "active", False)])
        self.assertEqual(parse_calls("a(ussb) 0"), [])
        self.assertEqual(parse_calls('a(ussb) 1 55 "incoming" "A B" true'), [(55, "incoming", True)])
    def test_test_destination_guard(self):
        self.assertEqual(parse_calls('a(ussb) 1 42 active 1200 false', expected_number='1200'), [(42, 'active', False)])
        for raw in ('a(ussb) 1 42 active 1201 false', 'a(ussb) 1 42 active 1200 true'):
            with self.assertRaises(ValueError):
                parse_calls(raw, expected_number='1200')

    def test_bad_reply(self):
        for raw in ("a(ussb) 1", "a(ussb) 1 0 active x false", "error"):
            with self.assertRaises(ValueError):
                parse_calls(raw)
    def test_registration_is_exact(self):
        self.assertEqual(parse_status('a{ss} 2 "registration" "unregistered" "volte" "unavailable"')["registration"], "unregistered")
    def test_event_binding(self):
        event = '{"event":"owner_audio_acceptance","call_id":42,"round":2,"route":"speaker","route_confirmed":"speaker","candidate":"abc","result":"PASS"}'
        self.assertEqual(matches_event(event, 42, 2, "speaker", "abc"), "PASS")
        for changed in (event.replace("42", "1"), event.replace('"abc"', '"old"'), event.replace('"route_confirmed":"speaker"', '"route_confirmed":"earpiece"')):
            self.assertIsNone(matches_event(changed, 42, 2, "speaker", "abc"))

if __name__ == "__main__":
    unittest.main()
