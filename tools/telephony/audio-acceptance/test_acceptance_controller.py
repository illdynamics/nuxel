import unittest
from acceptance_controller import parse_calls, parse_status, matches_event, OWNER_DECISION_SECONDS, GUI_APPS

class AcceptanceTests(unittest.TestCase):
    def test_earpiece_acceptance_policy(self):
        self.assertEqual(OWNER_DECISION_SECONDS, 30)
        self.assertEqual(GUI_APPS, ("nuxel-phone", "gnome-calls"))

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
