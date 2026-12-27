"""DARK FORCE WoNQ — identify-failure precision + honest slot reporting.

Offline regression tests (no hardware, no credential, no token, no TEE). They
verify that the native identify path does NOT collapse the precise secure-world
reply to one ambiguous `secure_world_identify_failed`, and that the provider
status reports the enrolled-flag vs slot-inventory distinction honestly instead
of implying "zero fingers enrolled" when slot enumeration is simply unimplemented.
"""
import json
import sys
from pathlib import Path
from unittest.mock import patch

SRC = Path(__file__).resolve().parents[2] / "services/nuxel-bridge/src"
sys.path.insert(0, str(SRC))

import native_tee_backend as native
import fingerprint_provider as fp


# ---------------------------------------------------------------------------
# identify_reply_words: sanitized TA reply extraction, never biometric data
# ---------------------------------------------------------------------------

def test_identify_reply_words_extracts_last_reply_words():
    out = ("bauth_open result=0x00000000 origin=4\n"
           "bauth_identify_init result=0x00000000 origin=4 status2=0x00000000 out1=0x0 out2=0x0\n")
    w = native.identify_reply_words(out)
    assert w == {"result": "0x00000000", "origin": "0x00000004",
                 "status2": "0x00000000", "out1": "0x00000000", "out2": "0x00000000"}


def test_identify_reply_words_rejects_malformed_and_nonsecret():
    assert native.identify_reply_words("") is None
    # No secret material: a driver line carrying a token/path is not parsed as reply words.
    assert native.identify_reply_words("token=deadbeef") is None
    # A malformed result word is skipped; the still-valid origin word is kept.
    assert native.identify_reply_words("bauth_identify_init result=0xZZZ origin=4") == {"origin": "0x00000004"}


# ---------------------------------------------------------------------------
# _identify_transport_failure: session opened but identify never dispatched
# ---------------------------------------------------------------------------

def test_transport_failure_detected_when_open_without_identify():
    out = "bauth_open result=0x00000000 origin=4\n"
    assert native._identify_transport_failure(out) is True


def test_transport_failure_not_flagged_when_identify_dispatched():
    out = "bauth_open result=0x00000000 origin=4\nbauth_identify_init result=0x00000000 origin=4 status2=0x2a\nIDENTIFY_REFUSED reason=status2_0x0000002a\n"
    assert native._identify_transport_failure(out) is False


# ---------------------------------------------------------------------------
# fingerprint_identify surfaces precise errors instead of one ambiguous word
# ---------------------------------------------------------------------------

def test_identify_transport_failure_is_surfaced_not_collapsed(monkeypatch, tmp_path):
    token = tmp_path / "tok.bin"
    token.write_bytes(b"\x01" + b"\x00" * 68)
    monkeypatch.setenv("NUXEL_GK_TOKEN", str(token))
    monkeypatch.setattr(native, "FP_TOOL", "/nonexistent/fp-tool")
    stdout = "bauth_open result=0xffff0000 origin=0\n"
    with patch.object(native, "_exists_x", return_value=True), \
         patch.object(native.os, "stat", return_value=type("s", (), {"st_mode": 0o100600, "st_size": 69})()), \
         patch.object(native, "_run", return_value={"code": 4, "stdout": stdout}):
        r = native.fingerprint_identify()
    assert r["success"] is False
    assert r["error"] == "identify_transport_failure"
    assert isinstance(r["detail"], dict)
    assert r["detail"]["error"] == "identify_transport_failure"


def test_identify_refused_keeps_precise_status2(monkeypatch, tmp_path):
    token = tmp_path / "tok.bin"
    token.write_bytes(b"\x01" + b"\x00" * 68)
    monkeypatch.setenv("NUXEL_GK_TOKEN", str(token))
    monkeypatch.setattr(native, "FP_TOOL", "/nonexistent/fp-tool")
    stdout = ("bauth_open result=0x00000000 origin=4\n"
              "bauth_identify_init result=0xffff0001 origin=4 status2=0x0000002a\n"
              "IDENTIFY_REFUSED reason=status2_0x0000002a\n")
    with patch.object(native, "_exists_x", return_value=True), \
         patch.object(native.os, "stat", return_value=type("s", (), {"st_mode": 0o100600, "st_size": 69})()), \
         patch.object(native, "_run", return_value={"code": 4, "stdout": stdout}):
        r = native.fingerprint_identify()
    assert r["success"] is False
    assert r["error"] == "identify_refused"
    assert "status2_0x0000002a" in r["detail"]


def test_structured_detail_preserved_with_reply_words(monkeypatch, tmp_path):
    token = tmp_path / "tok.bin"
    token.write_bytes(b"\x01" + b"\x00" * 68)
    monkeypatch.setenv("NUXEL_GK_TOKEN", str(token))
    monkeypatch.setattr(native, "FP_TOOL", "/nonexistent/fp-tool")
    stdout = ("bauth_open result=0x00000000 origin=4\n"
              "bauth_identify_init result=0xffff0001 origin=4 status2=0x0000002a out1=0x0 out2=0x0\n")
    with patch.object(native, "_exists_x", return_value=True), \
         patch.object(native.os, "stat", return_value=type("s", (), {"st_mode": 0o100600, "st_size": 69})()), \
         patch.object(native, "_run", return_value={"code": 4, "stdout": stdout}):
        r = native.fingerprint_identify()
    assert r["success"] is False
    # Not collapsed to bare secure_world_identify_failed: reply words are kept.
    assert isinstance(r["detail"], dict)
    assert r["detail"]["reply"]["status2"] == "0x0000002a"


# ---------------------------------------------------------------------------
# provider status reports the enrolled/slots distinction honestly
# ---------------------------------------------------------------------------

def test_status_slot_inventory_is_honest_not_zero_enrolled(monkeypatch):
    p = fp.FingerprintProvider()
    monkeypatch.setenv("NUXEL_FP_NATIVE_ENABLED", "1")
    monkeypatch.setenv("NUXEL_FP_QUALIFIED", "1")
    monkeypatch.setenv("NUXEL_FP_STORAGE_READY", "1")
    with patch.object(p, "_sensor", return_value={"detected": True}), \
         patch.object(p, "_qualified", return_value=True):
        st = p.status()
    assert st["slots"] == []
    assert "slots_inventory" in st
    assert st["slots_inventory"]["available"] is False
    assert "not_implemented" in st["slots_inventory"]["reason"]


# ---------------------------------------------------------------------------
# _test_once surfaces structured native detail (json) rather than bare error
# ---------------------------------------------------------------------------

def test_test_once_surfaces_structured_identify_detail(monkeypatch, tmp_path):
    import fingerprint_events
    monkeypatch.setattr(fingerprint_events, "PATH", str(tmp_path / "events.jsonl"))
    p = fp.FingerprintProvider()
    ready = {"ready": True, "enrollment_supported": True, "provider": {"qualified": True}}
    monkeypatch.setenv("NUXEL_FP_QUALIFIED", "1")
    class Backend:
        def fingerprint_authorize_identify(self, credential):
            return {"success": True}
        def fingerprint_identify(self, **kwargs):
            return {"success": False, "matched": False, "code": 4, "nonce": kwargs["nonce"],
                    "error": "identify_transport_failure",
                    "detail": {"error": "identify_transport_failure",
                               "reply": {"origin": "0x00000000", "status2": "0x0000002a"}}}
    with patch.object(p, "status", return_value=ready), patch.object(p, "_native", return_value=Backend()):
        r = p.test(credential="1234")
    assert r["error"] == "identify_transport_failure"
    parsed = json.loads(r["detail"])
    assert parsed["reply"]["status2"] == "0x0000002a"
