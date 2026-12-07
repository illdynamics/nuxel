"""Tests for telephony call-state parsing and call-watcher transitions."""
import unittest

from nuxel_bookplayer import interruptions as I


class SignalShape:
    def __init__(self, value):
        self._value = value

    def unpack(self):
        return (self._value,)


class ParseCallStatesTest(unittest.TestCase):
    def test_nuxel_getcalls_shape(self):
        # GetCalls() -> a(ussb): (id, state, number, conference)
        values = [(1, "idle", "+000", False), (2, "active", "+31600000000", True)]
        self.assertEqual(I.parse_call_states(values), ["idle", "active"])

    def test_signal_params_shape(self):
        # CallStateChanged(u s) params: (id, state)
        params = SignalShape((7, "ringing"))
        self.assertEqual(I.parse_call_states(params.unpack()[0]), ["ringing"])

    def test_legacy_two_tuple(self):
        self.assertEqual(I.parse_call_states([(3, "ACTIVE")]), ["active"])

    def test_plain_string(self):
        self.assertEqual(I.parse_call_states("Idle"), ["idle"])

    def test_garbage_is_empty(self):
        self.assertEqual(I.parse_call_states(None), [])
        self.assertEqual(I.parse_call_states(object()), [])


class CallStateClassificationTest(unittest.TestCase):
    def test_states(self):
        for s in ("incoming", "ringing", "active", "dialing", "alerting", "held"):
            self.assertIn(s, I.ACTIVE_CALL_STATES)
        for s in ("idle", "ended", "failed", "disconnected"):
            self.assertIn(s, I.INACTIVE_CALL_STATES)


class CallWatcherTransitionTest(unittest.TestCase):
    def setUp(self):
        self.events = []
        self.w = I.CallWatcher(lambda: self.events.append("start"),
                               lambda: self.events.append("end"))
        # Capture deliveries synchronously (no GLib loop in tests).
        self.w._deliver = lambda fn: fn() if fn else None

    def test_start_then_end(self):
        self.w._apply(["active"])
        self.assertEqual(self.events, ["start"])
        self.w._apply(["active"])          # no duplicate start
        self.assertEqual(self.events, ["start"])
        self.w._apply(["idle"])
        self.assertEqual(self.events, ["start", "end"])

    def test_idle_first_does_not_emit(self):
        self.w._apply(["idle"])
        self.assertEqual(self.events, [])

    def test_multiple_handsets(self):
        self.w._apply(["idle", "active"])
        self.assertEqual(self.events, ["start"])
        self.w._apply(["ended", "active"])   # one still active
        self.assertEqual(self.events, ["start"])
        self.w._apply(["idle", "idle"])
        self.assertEqual(self.events, ["start", "end"])


if __name__ == "__main__":
    unittest.main()
