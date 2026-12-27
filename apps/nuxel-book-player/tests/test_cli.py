"""Regression tests for command-line parsing, validation and action mapping."""
import math
import unittest

from nuxel_bookplayer import cli


class ParseValidationTest(unittest.TestCase):
    def test_invalid_speed_text(self):
        with self.assertRaises(SystemExit):
            cli.parse_arguments(["--set-speed", "fast"])

    def test_non_finite_values_rejected(self):
        for value in ("nan", "inf", "-inf", "Infinity"):
            with self.assertRaises(SystemExit):
                cli.parse_arguments(["--seek-relative", value])
            with self.assertRaises(SystemExit):
                cli.parse_arguments(["--seek-absolute", value])
            with self.assertRaises(SystemExit):
                cli.parse_arguments(["--set-speed", value])

    def test_out_of_range_speed_rejected(self):
        for value in ("0.1", "0.49", "3.01", "10"):
            with self.assertRaises(SystemExit):
                cli.parse_arguments(["--set-speed", value])

    def test_valid_values(self):
        ns = cli.parse_arguments(["--seek-relative", "-10.5",
                                  "--seek-absolute", "3600",
                                  "--set-speed", "1.5"])
        self.assertEqual(ns.seek_relative, -10.5)
        self.assertEqual(ns.seek_absolute, 3600.0)
        self.assertEqual(ns.set_speed, 1.5)

    def test_positional_path_opens(self):
        ns = cli.parse_arguments(["/tmp/Some Book"])
        self.assertEqual(ns.open, "/tmp/Some Book")

    def test_repeatable_add_library(self):
        ns = cli.parse_arguments(["--add-library", "/a", "--add-library", "/b", "--scan"])
        self.assertEqual(ns.add_library, ["/a", "/b"])
        self.assertTrue(ns.scan)


class CoerceOptionsTest(unittest.TestCase):
    def test_forwarded_invalid_values_are_disabled(self):
        opts = cli.coerce_options({"seek_relative": "nan", "seek_absolute": "oops",
                                   "set_speed": 9})
        self.assertIsNone(opts["seek_relative"])
        self.assertIsNone(opts["seek_absolute"])
        self.assertIsNone(opts["set_speed"])

    def test_forwarded_finite_values_survive(self):
        opts = cli.coerce_options({"seek_relative": "-10", "set_speed": "2.0"})
        self.assertEqual(opts["seek_relative"], -10.0)
        self.assertEqual(opts["set_speed"], 2.0)
        self.assertTrue(math.isfinite(opts["seek_relative"]))


class ActionMappingTest(unittest.TestCase):
    def test_open_never_resumes_previous_book(self):
        actions = cli.pending_options({"open": "/new/book", "play": True, "resume": True})
        self.assertIn(("open", "/new/book"), actions)
        self.assertNotIn(("play", None), actions)
        self.assertNotIn(("resume", None), actions)

    def test_play_without_open_targets_current(self):
        actions = cli.pending_options({"play": True})
        self.assertEqual(actions, [("play", None)])

    def test_back_to_back_seeks_preserve_order(self):
        actions = cli.pending_options({"seek_relative": 31.0, "seek_absolute": 90.0,
                                       "seek_relative": 5.0})
        # The last relative value is the one argparse would have kept; the
        # mapping must emit each distinct command once, in a fixed order.
        kinds = [a for a, _ in actions]
        self.assertEqual(kinds, ["seek_relative", "seek_absolute"])

    def test_open_and_scan_sequence(self):
        actions = cli.pending_options({"open": "/x", "add_library": ["/lib"], "scan": True})
        self.assertEqual(actions[0], ("add_roots", ["/lib"]))
        self.assertEqual(actions[1], ("scan", None))
        self.assertEqual(actions[2], ("open", "/x"))

    def test_no_actions_for_bare_invocation(self):
        self.assertEqual(cli.pending_options({}), [])

    def test_speed_and_bookmark(self):
        actions = cli.pending_options({"set_speed": 2.0, "bookmark": True})
        self.assertIn(("bookmark", None), actions)
        self.assertIn(("set_speed", 2.0), actions)


if __name__ == "__main__":
    unittest.main()
