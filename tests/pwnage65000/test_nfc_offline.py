"""Host regressions. All NFC I/O is intercepted."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[2]
HCE = ROOT / "tools/nuxel-nfc-hce"
spec = importlib.util.spec_from_file_location("runner", HCE / "run-hce-test.py")
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)
kn = runner.kernel_nci
from nuxel_nfc import daemon
import pixel_exchange


class Offline(unittest.TestCase):
    def exchange(self, replies, cleanup=None, targets=None):
        ctrl = Mock()
        ctrl.targets.return_value = targets or [
            {"target_index": 1, "protocols": kn.NFC_PROTO_ISO14443_MASK}]
        ctrl.transceive_apdus.side_effect = replies
        ctrl.close.side_effect = cleanup
        out = io.StringIO()
        with patch.object(kn, "KernelNci", return_value=ctrl), \
                patch.object(sys, "argv", ["test"]), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = runner.main()
        ctrl.close.assert_called_once()
        data = json.loads(out.getvalue())
        self.assertEqual(code == 0, data["success"])
        return code, data

    @staticmethod
    def valid(frames, timeout_s):
        _, expected = pixel_exchange.challenge(frames[1][5:21])
        return [runner.SW_OK, expected + runner.SW_OK]

    def test_cleanup_after_success(self):
        code, result = self.exchange(self.valid, OSError("down failed"))
        self.assertNotEqual(code, 0)
        self.assertEqual(result["challenge_verdict"], "MATCHED")
        self.assertIn("down failed", result["cleanup_error"])

    def test_primary_error_survives_cleanup(self):
        code, data = self.exchange(OSError("lost tag"), OSError("close failed"))
        self.assertIn("lost tag", data["error"])
        self.assertIn("close failed", data["cleanup_error"])

    def test_invalid_batch(self):
        for frames in ([], [b""], [b"x"], [runner.SW_OK],
                       [runner.SW_OK, runner.SW_OK], [runner.SW_OK] * 3):
            with self.subTest(frames=frames):
                code, data = self.exchange(lambda *a, **k: frames)
                self.assertNotEqual(code, 0)
                self.assertTrue(data["cleanup_ok"])

    def test_mixed_targets(self):
        code, data = self.exchange(self.valid, targets=[
            {"target_index": 0, "protocols": 0},
            {"target_index": 7, "protocols": kn.NFC_PROTO_ISO14443_B_MASK}])
        self.assertEqual(code, 0)
        self.assertEqual(data["target_index"], 7)

    def test_bad_attrs(self):
        for blob in (b"x", struct.pack("=HH", 12, 1), kn._attr(1, b"x") + b"x"):
            with self.assertRaises(kn.KernelNciError):
                kn._parse_attrs(blob)

    def test_stale_dump(self):
        ctrl = kn.KernelNci()
        ctrl._sock = Mock()
        ctrl._family = 35
        ctrl.dev_idx = 0
        with patch.object(kn, "_recv", return_value=[]) as recv:
            ctrl.targets()
            ctrl.targets()
        first, second = recv.call_args_list
        self.assertNotEqual(first.kwargs["seq"], second.kwargs["seq"])

    def test_rearm(self):
        ctrl = kn.KernelNci()
        ctrl.dev_idx = 0
        ctrl.protocols = kn.POLL_PROTOCOLS
        ctrl.set_target(3)
        with patch.object(ctrl, "_command", return_value=[]):
            ctrl.start_poll()
        self.assertIsNone(ctrl.target_idx)

    def test_failed_disable(self):
        with tempfile.TemporaryDirectory() as root:
            kernel = Mock(fd=9)
            kernel.close.side_effect = OSError("down failed")
            d = daemon.NfcDaemon(kernel=kernel, root=root, state_path=root + "/state")
            self.assertEqual(d.disable()["error_code"], "NFC_DISABLE_FAILED")
            self.assertEqual(d.state, "ERROR")

    def test_persistence_requires_confirmation(self):
        import nfc_provider as provider
        state = Mock()
        with patch.dict(sys.modules, {"interface_state": state}):
            for reply in ({}, {"success": True, "enabled": False}, {"success": False}):
                with patch.object(provider, "_rpc", return_value=reply):
                    self.assertFalse(provider.NfcProvider().set_enabled(True)["success"])
            state.set_desired.assert_not_called()
            with patch.object(provider, "_rpc", return_value={"success": True, "enabled": True}):
                self.assertTrue(provider.NfcProvider().set_enabled(True)["persisted"])
            state.set_desired.assert_called_once()

    def test_cooldown(self):
        with tempfile.TemporaryDirectory() as root, patch.object(daemon.time, "sleep"):
            kernel = Mock(fd=-1)
            kernel.open.side_effect = kn.KernelNciError("timeout", "NFC_NETLINK_TIMEOUT")
            d = daemon.NfcDaemon(kernel=kernel, root=root, state_path=root + "/state")
            self.assertFalse(d.enable()["success"])
            self.assertEqual(d.enable()["error_code"], "NFC_RECOVERY_COOLDOWN")
            self.assertEqual(kernel.open.call_count, 2)

    def test_cycles(self):
        with tempfile.TemporaryDirectory() as root, patch.object(daemon.time, "sleep"):
            kernel = Mock(fd=9)
            d = daemon.NfcDaemon(kernel=kernel, root=root, state_path=root + "/state")
            for i in range(1000):
                fail = kn.KernelNciError("timeout", "NFC_NETLINK_TIMEOUT")
                kernel.open.side_effect = [fail, None] if i % 10 == 0 else [None]
                self.assertTrue(d.enable()["success"])
                self.assertTrue(d.cancel()["cancelled"])
                self.assertTrue(d.disable()["success"])
                self.assertEqual(d.state, "OFF")
                self.assertIsNone(d.last_tag)
            self.assertEqual(kernel.open.call_count, 1100)
            self.assertEqual(kernel.start_poll.call_count, 1000)
            self.assertEqual(kernel.close.call_count, 1000)

    def test_helper_stops_at_rejection(self):
        # Wrap socket calls at link time. A second send fails the process.
        shim = """
#include <unistd.h>
#include <string.h>
int __wrap_socket(int a,int b,int c){return 9;}
int __wrap_connect(int a,void *b,int c){return 0;}
int __wrap_setsockopt(int a,int b,int c,void *d,int e){return 0;}
int __wrap_select(int a,void*b,void*c,void*d,void*e){return 1;}
ssize_t __wrap_send(int a,void*b,size_t n,int f){
    static int calls;
    if (++calls > 1) _exit(88);
    return n;
}
ssize_t __wrap_recv(int a,void*b,size_t n,int f){
    unsigned char reply[] = {0,0x6a,0x82};
    memcpy(b,reply,3);
    return 3;
}
"""
        with tempfile.TemporaryDirectory() as tmp:
            binary = str(Path(tmp) / "helper")
            flags = ["-Wl,--wrap=" + f for f in
                     ("socket", "connect", "setsockopt", "select", "send", "recv")]
            subprocess.run(["cc", str(HCE / "nuxel-nfc-aid.c"), "-x", "c", "-",
                            *flags, "-o", binary], input=shim, text=True, check=True)
            result = subprocess.run([binary, "0", "1", "4", "1", "00a4", "8010"],
                                    capture_output=True, timeout=3)
            self.assertEqual(result.returncode, 0)
            self.assertEqual(result.stdout, b"006a82\n")


if __name__ == "__main__":
    unittest.main()
