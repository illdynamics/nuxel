"""Regression for a PipeWire client serial equal to the camera node ID."""
import json
import runpy
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

switch = runpy.run_path(str(Path(__file__).with_name("nuxel-camera-switch-role")))
listing = '''    id 41, type PipeWire:Interface:Node/3
        object.serial = "42"
        node.name = "org.nuxel.Camera.main"
'''
node = {"id": 41, "type": "PipeWire:Interface:Node",
        "info": {"props": {"node.name": switch["NODE"], "object.serial": 42,
                           "media.class": "Video/Source", "media.role": "Camera"}}}


class Snapshot(unittest.TestCase):
    def snapshot(self, rows):
        links = "org.nuxel.Camera.main:capture_1\n  |-> camera:input_1\n"
        with patch("subprocess.run", side_effect=[SimpleNamespace(stdout=s)
                   for s in (listing, json.dumps(rows), links)]):
            return switch["_pw_snapshot"]()

    def test_serial_collision(self):
        client = {"id": 40, "type": "PipeWire:Interface:Client",
                  "info": {"props": {"object.serial": 41}}}
        self.assertEqual(self.snapshot([client, node]), (42, 1))

    def test_fail_closed(self):
        for rows in ([], [node, node], [dict(node, id=43)],
                     [dict(node, type="PipeWire:Interface:Client")]):
            self.assertIsNone(self.snapshot(rows))
        for key in node["info"]["props"]:
            props = dict(node["info"]["props"])
            del props[key]
            self.assertIsNone(self.snapshot([dict(node, info={"props": props})]))
        with patch.dict(node["info"]["props"], {"object.serial": 43}):
            self.assertIsNone(self.snapshot([node]))


if __name__ == "__main__":
    unittest.main()
