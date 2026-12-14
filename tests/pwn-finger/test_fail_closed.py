"""Offline negative-only tests: no test constitutes physical authentication."""
import os
import sys
from pathlib import Path
from unittest.mock import patch

SRC = Path(__file__).resolve().parents[2] / "services/nuxel-bridge/src"
sys.path.insert(0, str(SRC))
import fingerprint_provider as fp
import security_provider as sec


def test_probe_and_metadata_never_establish_readiness(tmp_path):
    p = fp.FingerprintProvider()
    probe = tmp_path / "probe"
    probe.write_text("#!/bin/sh\necho healthy\n")
    probe.chmod(0o700)
    p.ta_probe = str(probe)
    with patch.object(p, "_sensor", return_value={"detected": True}), \
         patch.object(p, "_record", return_value={"present": True}), \
         patch.object(p, "_rec_ok", return_value=True), \
         patch.object(p, "keyring_status", return_value={"initialized": True, "unlocked": True}):
        st = p.status()
        assert st["provider"]["present"]
        assert st["enrollment_record_verified"] is None
        assert not st["ready"] and not st["enrolled"] and not st["slots"]
        for key in ("enrollment_supported", "match_supported", "deletion_supported",
                    "test_supported", "unlock_supported"):
            assert st[key] is False
        for result in (p.enroll(), p.cer_start(), p.cer_touch("left"),
                       p.cer_commit(), p.test(True), p.delete()):
            assert result["success"] is False


def test_biometric_dict_never_changes_lock_or_pin_attempts(tmp_path):
    p = sec.SecurityProvider()
    p.cred_path = str(tmp_path / "lock.json")
    p.state_path = str(tmp_path / "lock-state.json")
    p.policy_path = str(tmp_path / "policy.json")
    p.biometric_path = str(tmp_path / "bio.json")
    p._fp_status_cache = (1e18, {"ready": False})
    p.ensure_state()
    assert p.set_pin("4829", "4829")["success"]
    cred = p._credentials()
    cred["mode"] = "fingerprint"
    p._save_credentials(cred)
    p.lock("test")
    before = Path(p.cred_path).read_bytes()
    for result in (None, {}, {"success": True, "authenticated": True}):
        assert not p.unlock_biometric(result)["success"]
        assert p.status()["locked"]
        assert Path(p.cred_path).read_bytes() == before
    assert not p.set_biometric(enrolled=True)["success"]
    assert not p.set_biometric(enabled=True)["success"]
    assert p.set_biometric(enabled=False)["success"]
    assert not p.unlock("1111")["success"]
    assert p.unlock("4829", verify_as="pin")["success"]


def test_trustlet_inventory_is_diagnostic_not_readiness(tmp_path):
    """The live /tee trustlet is inventoried; it never makes the provider ready."""
    p = fp.FingerprintProvider()
    tee = tmp_path / "tee"
    tee.mkdir()
    (tee / fp.FingerprintProvider.TEEGris_FP_UUID).write_bytes(
        b"SEC3" + b"\x00" * 62 + b"not-a-real-trustlet")
    p.VENDOR_TEE_DIR = str(tee)
    with patch.object(p, "_sensor", return_value={"detected": True}), \
         patch.object(p, "keyring_status", return_value={"initialized": True, "unlocked": True}):
        st = p.status()
        assert st["provider"]["trustlet"]["present"]
        assert st["provider"]["trustlet"]["format"] == "SEC3"
        assert st["state"] == "BLOCKED_NATIVE_BACKEND"
        assert not st["ready"] and not st["unlock_supported"]
        assert st["pin_fallback_required"] is True
        for key in ("enrollment_supported", "match_supported", "deletion_supported"):
            assert st[key] is False
        assert not p.test(True)["success"]
        assert not p.enroll()["success"]


def test_public_biometric_result_route_is_disabled():
    assert sec.handle("unlock-biometric", {})["error"] == "internal_biometric_operation"


def test_inventory_distinguishes_unavailable_missing_invalid_and_unreadable(tmp_path):
    p = fp.FingerprintProvider()
    tee = tmp_path / "tee"
    p.VENDOR_TEE_DIR = str(tee)
    assert p._trustlet_inventory()["inventory_state"] == "directory_unavailable"
    tee.mkdir()
    assert p._trustlet_inventory()["inventory_state"] == "missing"
    image = tee / p.TEEGris_FP_UUID
    image.write_bytes(b"SEC3")
    assert p._trustlet_inventory()["inventory_state"] == "invalid_format"
    image.write_bytes(b"SEC3candidate")
    assert p._trustlet_inventory()["inventory_state"] == "candidate"
    assert p._trustlet_inventory()["accepted"] is None
    with patch.object(fp.os, "open", side_effect=PermissionError):
        assert p._trustlet_inventory()["inventory_state"] == "unreadable"


def test_settings_does_not_supply_default_pin():
    root = Path(__file__).resolve().parents[2]
    js = (root / "pwa/nuxel-apps/settings/pwange45000-settings.js").read_text()
    body = js.split("function presetValue(kind) {", 1)[1].split("\n  }", 1)[0]
    assert "var def = '';" in body


def test_inventory_rejects_symlink_and_fifo_without_reading_target(tmp_path):
    p = fp.FingerprintProvider()
    tee = tmp_path / "tee"
    tee.mkdir()
    p.VENDOR_TEE_DIR = str(tee)
    image = tee / p.TEEGris_FP_UUID
    target = tmp_path / "candidate"
    target.write_bytes(b"SEC3candidate")
    image.symlink_to(target)
    result = p._trustlet_inventory()
    assert result["inventory_state"] == "unreadable"
    assert result["present"] is False and result["accepted"] is None
    image.unlink()
    os.mkfifo(image)
    result = p._trustlet_inventory()
    assert result["inventory_state"] == "invalid_format"
    assert result["present"] is False and result["accepted"] is None
    image.unlink()
    image.mkdir()
    result = p._trustlet_inventory()
    assert result["inventory_state"] == "invalid_format"
    assert result["present"] is False and result["accepted"] is None


def test_status_and_refusals_never_query_vault_or_legacy_record():
    p = fp.FingerprintProvider()
    with patch.object(p, "_record", side_effect=AssertionError("legacy record read")), \
         patch.object(p, "_rec_ok", side_effect=AssertionError("legacy verification")), \
         patch.object(p, "keyring_status", side_effect=AssertionError("Vault contacted")):
        st = p.status()
        assert st["vault_state"] == "not_required"
        assert st["enrollment_record"] is None
        assert st["enrollment_record_verified"] is None
        assert not st["ready"] and not st["enrolled"]
        assert not p.test(unlock=True)["success"]
        assert not p.enroll()["success"]
        assert p.cancel()["success"]


def test_pin_unlock_does_not_wait_for_stalled_fingerprint_status(tmp_path):
    import threading

    p = sec.SecurityProvider()
    for attr in ("cred_path", "state_path", "policy_path", "biometric_path"):
        setattr(p, attr, str(tmp_path / (attr + ".json")))
    p._fp_status_cache = (1e18, {"ready": False})
    p.ensure_state()
    assert p.set_pin("4829", "4829")["success"]
    p.lock("test")
    entered, release, finished = (threading.Event() for _ in range(3))

    def stalled(*args):
        entered.set()
        try:
            release.wait(5)
            return {"ready": False}
        finally:
            finished.set()

    try:
        with patch.object(fp, "handle", side_effect=stalled):
            del p._fp_status_cache
            result = p.unlock("4829", verify_as="pin")
            assert entered.wait(1)
            assert not finished.is_set()
            assert result["success"] and result["unlocked"]
            assert not p.status()["locked"]
    finally:
        release.set()
        assert finished.wait(2)


def test_settings_has_no_simulated_enrollment_controls():
    root = Path(__file__).resolve().parents[2]
    html = (root / "pwa/nuxel-apps/settings/index.html").read_text()
    assert 'Simulate scanner touch' not in html
    assert '0 / 2 touches' not in html
    assert 'id="sec-fp-vault"' not in html
    assert 'src="/assets/nuxel-fingerprint.png"' in html

def test_native_integration_gaps_are_not_authentication_authority():
    p = fp.FingerprintProvider()
    with patch.object(p, "_sensor", return_value={"detected": True}), \
         patch.object(p, "_ta", return_value={"present": True, "healthy": True}):
        st = p.status()
        gaps = st["native_integration"]
        assert gaps["architecture"] == "native-linux-normal-world+samsung-secure-world"
        assert gaps["storage"] == "BLOCKED_STORAGE_ABI"
        assert gaps["service_authorization"] == "NOT_ESTABLISHED"
        assert gaps["live_qualification"] is False
        assert st["ready"] is False and st["unlock_supported"] is False
        assert p.test(unlock=True)["authenticated"] is False


def test_public_fingerprint_aliases_cannot_claim_success_while_unqualified(tmp_path):
    """Diagnostic readiness and ceremony data must not authorize public actions."""
    p = fp.FingerprintProvider()
    p.record_path = str(tmp_path / "legacy-enrollment.json")
    legacy = Path(p.record_path)
    legacy.write_text('{"present": true, "label": "offline fixture"}')
    before = legacy.read_bytes()
    marker = tmp_path / "probe-executed"
    probe = tmp_path / "diagnostic"
    probe.write_text("#!/bin/sh\ntouch '" + str(marker) + "'\necho healthy\n")
    probe.chmod(0o700)
    p.ta_probe = str(probe)
    with patch.object(fp, "get_provider", return_value=p), \
         patch.object(p, "_sensor", return_value={"detected": True}), \
         patch.object(p, "_trustlet_inventory", return_value={"present": True, "accepted": True}), \
         patch.object(p, "_write_record", side_effect=AssertionError("legacy record written")), \
         patch.object(p, "_delete_record", side_effect=AssertionError("legacy record deleted")):
        for verb in ("status", "get"):
            result = fp.handle(verb)
            assert result["ready"] is False
            assert result["enrolled"] is False
            assert result["slots"] == []
        for verb in ("ceremony-start", "ceremony-touch", "ceremony-commit",
                     "enroll-record", "enroll", "delete", "remove",
                     "test", "verify", "authenticate"):
            result = fp.handle(verb, {"unlock": True})
            assert result["success"] is False, verb
            assert not result.get("authenticated", False), verb
            assert not result.get("deleted", False), verb
        assert fp.handle("cancel")["cancelled"] is True
        assert fp.handle("cancel")["cancelled"] is True
        assert fp.handle("get")["ready"] is False
    assert legacy.read_bytes() == before
    assert not marker.exists()
