#!/usr/bin/env python3
"""Offline contracts for earpiece call ownership, bridge APIs and safety limits."""
from __future__ import annotations

import importlib
import json
import os
import re
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "services" / "nuxel-sound"))
import nuxel_audio_outputs as ao  # noqa: E402


def _sink(name, kind, volume, muted=False):
    props = {"media.class": "Audio/Sink", "node.name": name}
    if kind == ao.KIND_SPEAKER:
        props["api.alsa.path"] = "hw:0,1"
    if kind == ao.KIND_BLUETOOTH:
        props["device.bus"] = "bluetooth"
    return {
        "name": name,
        "description": name,
        "state": "IDLE",
        "mute": muted,
        "volume": {
            "front-left": {"value": int(655.36 * volume)},
            "front-right": {"value": int(655.36 * volume)},
        },
        "properties": props,
    }


class RecordingBackend:
    def __init__(self):
        self.calls = []
        self.volumes = []
        self.mutes = []

    def available(self):
        self.calls.append("available")
        return True

    def list_sinks(self):
        self.calls.append("list_sinks")
        return []

    def default_sink(self):
        self.calls.append("default_sink")
        return None

    def list_sink_inputs(self):
        self.calls.append("list_sink_inputs")
        return []

    def set_volume(self, name, percent):
        self.volumes.append((name, percent))
        return True

    def set_muted(self, name, muted):
        self.mutes.append((name, muted))
        return True


class CallOwnershipAndVolumeTests(unittest.TestCase):
    def _manager(self, tmp_path: Path, backend=None):
        return ao.AudioOutputManager(
            root=str(tmp_path),
            policy_path=str(tmp_path / "policy.json"),
            state_path=str(tmp_path / "state.json"),
            backend=backend or RecordingBackend(),
            hdmi_reader=lambda: {"available": False, "state": "absent"},
            jack_reader=lambda: ao.parse_jack_state(None),
        )

    def test_call_marker_liveness_is_fail_closed_and_recovers_stale_owner(self):
        old_root = os.environ.get("NUXEL_CALL_STATE_ROOT")
        try:
            with tempfile.TemporaryDirectory() as d:
                root = Path(d)
                os.environ["NUXEL_CALL_STATE_ROOT"] = d
                marker = root / "call-audio.state"
                marker.write_text("active=1\nroute=earpiece\npid=%d\n" % os.getpid())
                self.assertTrue(ao.call_active())
                marker.write_text("active=1\nroute=failed\npid=2147483647\n")
                self.assertFalse(ao.call_active())
                marker.write_text("active=1\nroute=earpiece\n")
                self.assertTrue(ao.call_active())
                marker.write_text("active=0\n")
                self.assertFalse(ao.call_active())
                (root / "legacy.state").write_text(
                    "active=1\nroute=earpiece\npid=%d\n" % os.getpid())
                self.assertTrue(ao.call_active())
        finally:
            if old_root is None:
                os.environ.pop("NUXEL_CALL_STATE_ROOT", None)
            else:
                os.environ["NUXEL_CALL_STATE_ROOT"] = old_root

    def test_reconcile_defers_all_multimedia_routing_while_call_is_live(self):
        old_root = os.environ.get("NUXEL_CALL_STATE_ROOT")
        try:
            with tempfile.TemporaryDirectory() as d:
                root = Path(d)
                os.environ["NUXEL_CALL_STATE_ROOT"] = d
                (root / "call-audio.state").write_text(
                    "active=1\nroute=earpiece\npid=%d\n" % os.getpid())
                backend = RecordingBackend()
                mgr = self._manager(root, backend)
                status = mgr.reconcile()
                self.assertEqual(status["last_decision"]["reason_code"], "call-active")
                self.assertEqual(backend.calls, [])
        finally:
            if old_root is None:
                os.environ.pop("NUXEL_CALL_STATE_ROOT", None)
            else:
                os.environ["NUXEL_CALL_STATE_ROOT"] = old_root

    def test_bluetooth_transition_caps_but_preserves_explicit_zero(self):
        with tempfile.TemporaryDirectory() as d:
            backend = RecordingBackend()
            mgr = self._manager(Path(d), backend)
            old_name = ao.SPEAKER_SINK
            target_name = "bluez_output.AA_BB_CC_DD_EE_FF.1"
            target = {"node_name": target_name, "kind": ao.KIND_BLUETOOTH,
                      "volume_percent": 70, "available": True}

            mgr._last_sinks = [_sink(old_name, ao.KIND_SPEAKER, 0)]
            mgr._copy_volume_and_mute(old_name, target)
            self.assertEqual(backend.volumes[-1], (target_name, 0))

            mgr._last_sinks = [_sink(old_name, ao.KIND_SPEAKER, 85)]
            mgr._copy_volume_and_mute(old_name, target)
            self.assertEqual(backend.volumes[-1], (target_name, 50))

            mgr._last_sinks = [_sink(old_name, ao.KIND_SPEAKER, 4)]
            mgr._copy_volume_and_mute(old_name, target)
            self.assertEqual(backend.volumes[-1], (target_name, 10))

            zero_target = dict(target, volume_percent=0)
            mgr._last_sinks = [_sink(old_name, ao.KIND_SPEAKER, 85)]
            mgr._copy_volume_and_mute(old_name, zero_target)
            self.assertEqual(backend.volumes[-1], (target_name, 0))


class ApiAndServiceContractTests(unittest.TestCase):
    def test_radio1_xml_matches_radiod_vtable(self):
        src = (ROOT / "tools/s10plus/s5000ap-05/src/radiod.c").read_text()
        vtable = re.search(
            r"static const sd_bus_vtable radiod_vtable\[\] = \{(.*?)\n\};",
            src, re.S)
        self.assertIsNotNone(vtable)
        methods = set(re.findall(r'SD_BUS_METHOD\("([^"]+)"', vtable.group(1)))
        xml = ET.parse(ROOT / "tools/s10plus/s5000ap-05/dbus/nl.nuxel.Radio1.xml")
        xml_methods = {e.attrib["name"] for e in xml.findall(".//interface/method")}
        self.assertEqual(methods, xml_methods)

    def test_radio_bridge_policy_and_source_trust_only_expected_control_callers(self):
        policy = ET.parse(
            ROOT / "services/nuxel-radio-bridge/dbus/nl.nuxel.Radio1-bridge.conf")
        allows = [
            e.attrib for e in policy.findall(".//policy[@user='nuxel-bridge']/allow")
        ]
        self.assertTrue(any(
            a.get("send_destination") == "nl.nuxel.Radio1Control" for a in allows))

        src = (ROOT / "services/nuxel-radio-bridge/nuxel-radio-bridge.c").read_text()
        self.assertIn('getpwnam("nuxel-bridge")', src)
        self.assertIn(
            "GDBusConnection *forward_bus = upstream_connection(b);\n"
            "    if (!forward_bus && system_bus_owns_radio(b))", src)
        sensitive = src.split("method_is_sensitive(const char *method)", 1)[1]
        sensitive = sensitive.split("\n}\n", 1)[0]
        for method in ("RejectCall", "HoldCall", "ResumeCall", "SendDtmf",
                       "SetMute", "SetAudioRoute", "SetCallVolume",
                       "StartCallRecording", "StopCallRecording",
                       "AcceptanceBegin", "AcceptanceEnd"):
            self.assertIn('!strcmp(method, "%s")' % method, sensitive)

    def test_dialer_clears_mute_and_invalidates_audio_ops_across_calls(self):
        src = (ROOT / "shell/nuxel-shell/nuxel-dialer/main.c").read_text()
        helper = src.split("dialer_reset_call_audio_state(NuxelDialer *dialer)\n{", 1)[1]
        helper = helper.split("\n}\n", 1)[0]
        self.assertIn("dialer->audio_op_gen++", helper)
        self.assertIn("dialer->muted = FALSE", helper)
        self.assertIn("g_clear_pointer(&dialer->route_pending, g_free)", helper)
        self.assertIn("if (new_call) dialer_reset_call_audio_state(dialer);", src)
        self.assertGreaterEqual(src.count("dialer_reset_call_audio_state(dialer);"), 5)

    @unittest.skipUnless(
        importlib.util.find_spec("dbus") and importlib.util.find_spec("gi"),
        "system dbus-python/PyGObject unavailable")
    def test_http_bridge_call_rpc_mappings_and_volume_validation(self):
        sys.path.insert(0, str(ROOT / "services/nuxel-bridge/src"))
        api = importlib.import_module("api")
        mapping = api.BridgeAPIHandler.RPC_METHODS
        expected = {
            "status": "CallGetStatus", "calls": "CallGetCalls",
            "answer": "CallAnswer", "mute": "CallSetMute",
            "set-mute": "CallSetMute", "audio-route": "CallSetAudioRoute",
            "set-audio-route": "CallSetAudioRoute",
            "volume": "CallSetVolume", "set-volume": "CallSetVolume",
        }
        for verb, method in expected.items():
            self.assertEqual(mapping.get(("call", verb)), method)
        builders = api.BridgeAPIHandler.RPC_ARG_BUILDERS
        self.assertEqual(builders["CallSetVolume"](None, {"level": "72"}),
                         [None, 72])
        self.assertEqual(builders["CallSetVolume"](None, {"level": 101}),
                         [None, 101])
        self.assertEqual(builders["CallSetVolume"](None, {"level": "bad"}),
                         [None, 101])
        self.assertEqual(
            builders["CallSetMute"](None, {"mute": True}), [None, True])

    @unittest.skipUnless(
        importlib.util.find_spec("dbus") and importlib.util.find_spec("gi"),
        "system dbus-python/PyGObject unavailable")
    def test_bridge_never_treats_radio_error_dict_as_success(self):
        sys.path.insert(0, str(ROOT / "services/nuxel-bridge/src"))
        bridge = importlib.import_module("bridge")
        svc = object.__new__(bridge.NuxelBridgeService)
        svc._check_capability = lambda app, cap: True
        svc._radio_call = lambda *_args: {"success": False, "error": "down"}
        for method, args in (("CallSetMute", (True,)),
                             ("CallSetAudioRoute", ("speaker",)),
                             ("CallSetVolume", (72,)),
                             ("CallAnswer", ())):
            reply = json.loads(getattr(svc, method)("app", *args))
            self.assertIs(reply.get("success"), False, (method, reply))

        calls = []
        def ok_volume(method, *args):
            calls.append((method, args))
            if method == "SetCallVolume":
                return True
            if method == "GetVoiceStatus":
                return {"audio_route_verified": "true", "audio_route": "earpiece",
                        "calls": "active", "audio_volume": "72"}
            return {"success": False}
        def wrong_volume(method, *args):
            if method == "SetCallVolume":
                return True
            return {"audio_route_verified": "true", "calls": "active", "audio_volume": "20"}
        svc._radio_call = wrong_volume
        self.assertFalse(json.loads(svc.CallSetVolume("app", 72))["success"])
        svc._radio_call = ok_volume
        reply = json.loads(svc.CallSetVolume("app", 72))
        self.assertEqual(reply, {"success": True, "level": 72})
        self.assertEqual(calls, [("SetCallVolume", (72,)), ("GetVoiceStatus", ())])


if __name__ == "__main__":
    unittest.main()
