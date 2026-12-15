import hashlib
import hmac
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "services" / "nuxel-nfc"))
sys.path.insert(0, str(ROOT / "tools" / "nuxel-nfc-hce"))

from nuxel_nfc import kernel_nci  # noqa: E402
import pixel_exchange  # noqa: E402


def test_dedicated_aid_is_non_payment_and_select_apdu_is_exact():
    assert pixel_exchange.AID == bytes.fromhex("F04E5558454C0001")
    assert pixel_exchange.SELECT == bytes.fromhex(
        "00A4040008F04E5558454C000100")
    xml = (ROOT / "tools/nuxel-nfc-hce/android/res/xml/apduservice.xml").read_text()
    manifest = (ROOT / "tools/nuxel-nfc-hce/android/AndroidManifest.xml").read_text()
    assert 'android:category="other"' in xml
    assert "category=\"payment\"" not in xml
    assert "F04E5558454C0001" in xml
    assert 'android:permission="android.permission.BIND_NFC_SERVICE"' in manifest
    assert "android.permission.NFC" in manifest


def test_native_helper_uapi_constants_match_pinned_linux_header():
    header = (ROOT / "kernel/s10plus/.build/src/include/uapi/linux/nfc.h").read_text()
    csrc = (ROOT / "tools/nuxel-nfc-hce/nuxel-nfc-aid.c").read_text()
    assert "#define NFC_PROTO_ISO14443\t4" in header
    assert "#define NFC_SOCKPROTO_RAW\t0" in header
    assert "struct sockaddr_nfc {" in header
    assert "uint32_t dev_idx;" in csrc and "uint32_t target_idx;" in csrc
    assert "#define AF_NFC 39" in csrc
    assert "socket(AF_NFC, SOCK_SEQPACKET, NFC_SOCKPROTO_RAW)" in csrc
    assert "#include <linux/nfc.h>" not in csrc


def test_pixel_challenge_response_is_exact_and_tamper_rejected():
    apdu, expected = pixel_exchange.challenge(bytes(range(16)))
    assert apdu[:5] == bytes([0x80, 0x10, 0, 0, 0x10])
    assert apdu[5:21] == bytes(range(16))
    assert apdu[21] == 0
    assert expected == hmac.new(pixel_exchange.TEST_KEY, bytes(range(16)),
                                hashlib.sha256).digest()[:16]
    ok, verdict = pixel_exchange.verify(expected + b"\x90\x00", expected)
    assert ok and verdict == "MATCHED"
    ok, verdict = pixel_exchange.verify(expected[:-1] + b"\x00\x90\x00", expected)
    assert not ok and verdict == "HMAC_MISMATCH"
    ok, verdict = pixel_exchange.verify(b"\x90\x00", expected)
    assert not ok and verdict == "SELECT_ACK_WITHOUT_CHALLENGE_RESPONSE"


def test_kernel_transceive_uses_native_helper_and_never_invents_response(tmp_path):
    # A fake helper emits the kernel's one-byte rawsock header + real payload.
    helper = tmp_path / "fake-helper"
    helper.write_text("#!/bin/sh\nprintf '\\000\\220\\000'\n")
    helper.chmod(0o755)
    old = os.environ.get("NUXEL_NFC_AID_HELPER")
    os.environ["NUXEL_NFC_AID_HELPER"] = str(helper)
    try:
        ctrl = kernel_nci.KernelNci()
        ctrl.dev_idx = 0
        ctrl.target_idx = 3
        ctrl.target_protocol = kernel_nci.NFC_PROTO_ISO14443
        assert ctrl.transceive(pixel_exchange.SELECT) == b"\x90\x00"
    finally:
        if old is None:
            os.environ.pop("NUXEL_NFC_AID_HELPER", None)
        else:
            os.environ["NUXEL_NFC_AID_HELPER"] = old


def test_kernel_transceive_helper_failure_is_structured_and_no_tag_claim(tmp_path):
    helper = tmp_path / "bad-helper"
    helper.write_text("#!/bin/sh\necho 'AF_NFC connect failed: No such device' >&2\nexit 1\n")
    helper.chmod(0o755)
    old = os.environ.get("NUXEL_NFC_AID_HELPER")
    os.environ["NUXEL_NFC_AID_HELPER"] = str(helper)
    try:
        ctrl = kernel_nci.KernelNci()
        ctrl.dev_idx = 0
        ctrl.target_idx = 3
        ctrl.target_protocol = kernel_nci.NFC_PROTO_ISO14443
        with pytest.raises(kernel_nci.KernelNciError) as exc:
            ctrl.transceive(pixel_exchange.SELECT)
        assert exc.value.code == "NFC_TRANSCEIVE_FAILED"
    finally:
        if old is None:
            os.environ.pop("NUXEL_NFC_AID_HELPER", None)
        else:
            os.environ["NUXEL_NFC_AID_HELPER"] = old


def test_hce_display_strings_are_in_external_pair_only():
    service = (ROOT / "tools/nuxel-nfc-hce/android/src/org/nuxel/hcetest/TestHceService.java").read_text()
    harness = (ROOT / "tools/nuxel-nfc-hce/run-hce-test.py").read_text()
    assert "HELLO PIXEL" in (ROOT / "tools/nuxel-nfc-hce/pixel_exchange.py").read_text()
    assert "HELLO NUXEL" in (ROOT / "tools/nuxel-nfc-hce/README.md").read_text()
    assert "TestHceService" in service
    # Nuxel runtime must not import Android.
    daemon = (ROOT / "services/nuxel-nfc/nuxel_nfc/daemon.py").read_text()
    assert "android.jar" not in daemon


def test_iso_dep_target_is_not_sent_type2_reads(tmp_path):
    from nuxel_nfc.daemon import NfcDaemon
    class Fake:
        def __init__(self):
            self.selected = None
        def targets(self, timeout_s):
            return [{"target_index": 5, "protocols": 16, "uid": "04:AA:BB:CC"}]
        def set_target(self, idx, proto, uid):
            self.selected = (idx, proto, uid)
    fake = Fake()
    d = NfcDaemon(kernel=fake, root=str(tmp_path), state_path=str(tmp_path / "state.json"))
    d.state = "READY"
    out = d.scan(timeout_s=1, read_ndef=True)
    assert out["success"] and out["tag"]["ndef_error"] == "ISO_DEP_REQUIRES_APPLICATION_SELECT"
    assert out["tag"]["protocol"] == "ISO14443-A"


def test_kernel_daemon_rearms_poll_between_scans(tmp_path):
    from nuxel_nfc.daemon import NfcDaemon
    class Fake:
        def __init__(self):
            self.starts = 0
            self.targets_seen = 0
        def start_poll(self, timeout_s):
            self.starts += 1
            return {"polling": True}
        def targets(self, timeout_s):
            self.targets_seen += 1
            return [{"target_index": self.targets_seen, "protocols": 16,
                     "uid": "04:AA:BB:CC"}] if self.targets_seen & 1 else []
        def set_target(self, *args):
            pass
        def close(self):
            pass
    fake = Fake()
    d = NfcDaemon(kernel=fake, root=str(tmp_path), state_path=str(tmp_path / "s.json"))
    d.state = "READY"
    assert d.scan(timeout_s=1, read_ndef=False)["success"]
    # A second scan must explicitly re-arm discovery; no UID is reused.
    assert d.scan(timeout_s=1, read_ndef=False)["success"]
    assert fake.starts >= 2


def test_iso_dep_batch_same_helper_invocation(monkeypatch):
    from types import SimpleNamespace
    ctrl = kernel_nci.KernelNci()
    ctrl.dev_idx, ctrl.target_idx, ctrl.target_protocol = 0, 5, kernel_nci.NFC_PROTO_ISO14443
    apdu, expected = pixel_exchange.challenge(bytes(range(16)))
    calls = []
    def run(argv, **kwargs):
        calls.append(argv)
        return SimpleNamespace(returncode=0, stderr=b"",
                               stdout=b"009000\n" + (b"\x00" + expected + b"\x90\x00").hex().encode() + b"\n")
    monkeypatch.setattr(subprocess, "run", run)
    assert ctrl.transceive_apdus((pixel_exchange.SELECT, apdu)) == [b"\x90\x00", expected + b"\x90\x00"]
    assert len(calls) == 1
    assert calls[0][-2:] == [pixel_exchange.SELECT.hex(), apdu.hex()]


def test_batch_rejects_missing_reply_and_accepts_select_rejection(monkeypatch):
    from types import SimpleNamespace
    ctrl = kernel_nci.KernelNci()
    ctrl.dev_idx, ctrl.target_idx, ctrl.target_protocol = 0, 5, kernel_nci.NFC_PROTO_ISO14443
    apdu, _ = pixel_exchange.challenge(bytes(range(16)))
    monkeypatch.setattr(subprocess, "run", lambda *a, **k:
                        SimpleNamespace(returncode=0, stderr=b"", stdout=b"009000\n"))
    with pytest.raises(kernel_nci.KernelNciError):
        ctrl.transceive_apdus((pixel_exchange.SELECT, apdu))
    monkeypatch.setattr(subprocess, "run", lambda *a, **k:
                        SimpleNamespace(returncode=0, stderr=b"", stdout=b"006a82\n"))
    assert ctrl.transceive_apdus((pixel_exchange.SELECT, apdu)) == [b"\x6a\x82"]
