import json
from pathlib import Path
import unittest

from analyze import controlled, discharge, summarize


def point(current, voltage):
    return dict(
        owner="BATTERYAGEDDON-R1",
        power={"ac/online": "0", "usb/online": "0", "wireless/online": "0"},
        battery=dict(status="Discharging", current_now=current, voltage_now=voltage),
    )


class Audit(unittest.TestCase):
    def test_paired_power(self):
        result = discharge([point("-100", "4000000"), point("-200", "3800000")])
        self.assertEqual(result["mean_mA"], 150)
        self.assertEqual(result["mean_mW"], 580)

    def test_reject_power_and_unit_errors(self):
        for current, voltage in [(100, 4000000), (-100000, 4000000), (-100, 4000)]:
            self.assertIsNone(discharge([point(current, voltage)]))
        for supply in ["ac", "usb", "wireless"]:
            p = point(-100, 4000000)
            p["power"][supply + "/online"] = "1"
            self.assertIsNone(discharge([point(-100, 4000000), p]))
        for status in ["Full", "Charging", "Unknown"]:
            p = point(-100, 4000000)
            p["battery"]["status"] = status
            self.assertIsNone(discharge([p]))

    def test_controls(self):
        snap = dict(calls=0, gauge=dict(current_now=-100, batt_current_ua_now=-100000))
        sample = dict(point(-100, 4000000), panel=dict(brightness="0"))
        self.assertEqual(controlled("off", snap, snap, [sample])["mean_mW"], 400)
        self.assertIsNone(controlled("on", snap, snap, [sample]))
        self.assertIsNone(controlled("off", snap, dict(snap, calls=1), [sample]))
        self.assertIsNone(
            controlled(
                "off", snap, snap, [sample, dict(sample, panel=dict(brightness="1"))]
            )
        )
        snap["gauge"]["batt_current_ua_now"] = 100000
        self.assertIsNone(controlled("off", snap, snap, [sample]))

    def test_replay(self):
        for letter in "abcd":
            path = (
                Path(__file__).resolve().parents[3]
                / "docs/battery-r1"
                / (letter + ".jsonl")
            )
            lines = path.read_text().splitlines()
            result = summarize(lines)
            self.assertIsNone(result["discharge"])
            self.assertTrue(0 < result["cpu_busy_pct"] < 100)
            self.assertGreater(result["intr_s"], 0)
            with self.assertRaises(ValueError):
                summarize(lines[:2] + lines[3:])
            p = json.loads(lines[2])
            p["sample"]["boot"] += 30
            lines[2] = json.dumps(p)
            with self.assertRaises(ValueError):
                summarize(lines)
