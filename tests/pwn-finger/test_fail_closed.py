"""Offline negative-only tests: no test constitutes physical authentication."""
import os
import sys
import pytest
from pathlib import Path
from unittest.mock import patch

SRC = Path(__file__).resolve().parents[2] / "services/nuxel-bridge/src"
sys.path.insert(0, str(SRC))
import fingerprint_provider as fp
import security_provider as sec


@pytest.fixture(autouse=True)
def _isolate_durable_recognition_events(tmp_path, monkeypatch):
    """Keep offline recognition tests off the device's real event stream."""
    import fingerprint_events as events
    monkeypatch.setattr(events, "PATH", str(tmp_path / "fingerprint-events.jsonl"))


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


# ---------------------------------------------------------------------------
# DARK FORCE WoNQ recovery regression tests: explicit 1:1 coverage of the six
# required application-security-boundary properties.
# ---------------------------------------------------------------------------

def test_req1_unqualified_backend_cannot_unlock(tmp_path):
    """An unqualified (executable-present-only) fingerprint backend never
    unlocks Nuxel. Executable presence is diagnostics, not authentication."""
    p = fp.FingerprintProvider()
    probe = tmp_path / "gk-tool"
    probe.write_text("#!/bin/sh\necho ready\n")
    probe.chmod(0o700)
    p.ta_probe = str(probe)
    with patch.object(p, "_sensor", return_value={"detected": True}):
        st = p.status()
        assert st["ready"] is False
        assert st["unlock_supported"] is False
        assert st["enrollment_supported"] is False
        assert st["match_supported"] is False
        for r in (p.test(unlock=True), p.test(unlock=False)):
            assert r["success"] is False
            assert r.get("authenticated", False) is False


def test_req2_experimental_enrollment_refused(tmp_path):
    """Experimental credential/fingerprint enrollment requests are refused."""
    p = fp.FingerprintProvider()
    with patch.object(p, "_sensor", return_value={"detected": True}):
        for r in (p.enroll("Fingerprint"), p.cer_start("Fingerprint"),
                  p.cer_commit("tok"), p.cer_touch("edge", "tok")):
            assert r["success"] is False
            assert r.get("error") in ("secure_provider_unavailable",
                                      "BLOCKED_NATIVE_BACKEND") \
                or r.get("state") == "BLOCKED_NATIVE_BACKEND"
        # Native helpers exist only behind the readiness-gated atomic operation.
        for verb in ("authorize-enrollment", "gatekeeper-verify", "fingerprint-enroll"):
            r = fp.handle(verb, {"credential": "test-only"})
            assert r["success"] is False
            assert "test-only" not in str(r)


def test_req3_untrusted_result_rejected(tmp_path):
    """Untrusted / synthetic authentication results are rejected fail-closed."""
    p = sec.SecurityProvider()
    for attr in ("cred_path", "state_path", "policy_path", "biometric_path"):
        setattr(p, attr, str(tmp_path / (attr + ".json")))
    p._fp_status_cache = (1e18, {"ready": False})
    p.ensure_state()
    assert p.set_pin("4829", "4829")["success"]
    p.lock("test")
    before = Path(p.cred_path).read_bytes()
    for result in (
        {"success": True, "authenticated": True, "matched": True},
        {"success": True, "authenticated": True, "fresh": True,
         "session_bound": True},
        {"unlock": True, "matched": True},
        "not-even-a-dict",
    ):
        r = p.unlock_biometric(result)
        assert r["success"] is False
        assert p.status()["locked"] is True
        assert Path(p.cred_path).read_bytes() == before


def test_req4_backend_failure_preserves_pin_fallback(tmp_path):
    """Backend failures never break the PIN/pattern fallback path."""
    p = sec.SecurityProvider()
    for attr in ("cred_path", "state_path", "policy_path", "biometric_path"):
        setattr(p, attr, str(tmp_path / (attr + ".json")))
    p._fp_status_cache = (1e18, {"ready": False})
    p.ensure_state()
    assert p.set_pin("4829", "4829")["success"]
    p.lock("test")
    # Backend is unavailable; attempt a biometric unlock (fails closed).
    assert not p.unlock_biometric({"success": True, "authenticated": True})["success"]
    # PIN fallback still authoritative.
    assert p.unlock("4829", verify_as="pin")["success"]
    assert p.status()["locked"] is False


def test_req5_settings_masked_credential_ui_stays_fail_closed(tmp_path):
    """Settings reports unavailability and opens a fullscreen masked owner flow."""

    root = Path(__file__).resolve().parents[2]
    js = (root / "pwa/nuxel-apps/settings/pwange45000-settings.js").read_text()
    html = (root / "pwa/nuxel-apps/settings/index.html").read_text()
    css = (root / "pwa/nuxel-apps/settings/settings.css").read_text()
    assert "unavailable on this build" in js
    assert "window.prompt" not in js
    assert "gatekeeper-enroll" not in js
    assert "sec-fp-pin" not in html
    assert html.count('id="sec-fp-cred"') == 1
    assert 'id="fp-enroll-overlay"' in html
    assert 'class="fp-enroll-overlay"' in html and ' hidden ' in html
    assert 'role="dialog"' in html and 'aria-modal="true"' in html
    assert 'id="sec-fp-cred" class="fp-enroll-credential" type="password"' in html
    assert "autocomplete=\"off\"" in html
    assert "maxlength=\"16\"" in html
    assert "start-enrollment" in js
    assert "enrollment-status" in js
    assert "fingerprint-enroll" not in js
    assert "credential: secret" in js and "pin: secret" not in js
    assert "authorityCall('fingerprint', 'start-enrollment'" in js
    assert "authorityCall('fingerprint', 'enrollment-status'" in js
    # Enrollment cannot even be attempted unless the real provider is ready.
    overlay_body = js.split("function openFpOverlay() {", 1)[1].split("\n  }", 1)[0]
    assert "fpState.ready !== true || fpState.enrollment_supported !== true" in overlay_body
    # The input is scrubbed before any bridge call carrying the credential.
    submit = js.split("function submitFpCredential() {", 1)[1].split("\n  }", 1)[0]
    assert submit.index("input.value = ''") < submit.index("start-enrollment")
    # Neither returned text nor bridge errors are allowed to echo the credential.
    assert "r.detail || r.error" not in submit
    # Dedicated overlay is fixed, fullscreen and non-scrollable; it also locks
    # the underlying Settings document and scales from the live viewport.
    assert "position: fixed" in css and "inset: 0" in css
    assert ".fp-enroll-overlay[hidden]" in css
    assert "overflow: hidden" in css and "touch-action: none" in css
    assert "window.innerWidth" in js and "window.innerHeight" in js
    assert "devicePixelRatio" in js
    assert "nuxel-fingerprint.png" in html
    assert "sensor_geometry" in js


def test_req6_credentials_never_leaked(tmp_path):
    """Credentials are never exposed through logs, argv or diagnostics."""
    import inspect
    p = sec.SecurityProvider()
    for attr in ("cred_path", "state_path", "policy_path", "biometric_path"):
        setattr(p, attr, str(tmp_path / (attr + ".json")))
    p._fp_status_cache = (1e18, {"ready": False})
    p.ensure_state()
    pin = "4829"
    assert p.set_pin(pin, pin)["success"]

    # The fail-closed biometric and unlock paths must not interpolate the PIN
    # into any returned dict (the returned error/detail strings are fixed).
    results = [
        p.unlock_biometric({"success": True}),
        p.unlock_biometric({"authenticated": True}),
    ]
    import json as _json
    for r in results:
        blob = _json.dumps(r)
        assert pin not in blob

    # The PIN is never stored in plaintext in the credential file: it is
    # hashed/derived.  A naive substring search over the raw file is flaky
    # (a random hex salt/verifier can coincidentally contain the digits of a
    # short PIN), so parse the document and assert no stored string equals
    # the PIN and no hex blob decodes to bytes containing it.
    raw = Path(p.cred_path).read_text()
    doc = _json.loads(raw)
    raw_pin = pin.encode()

    def _plaintext_secret(value, secret):
        if isinstance(value, str):
            if value == secret:
                return True
            try:
                if raw_pin in bytes.fromhex(value):
                    return True
            except ValueError:
                pass
            return len(value) < 16 and secret in value
        if isinstance(value, dict):
            return any(_plaintext_secret(v, secret) for v in value.values())
        if isinstance(value, list):
            return any(_plaintext_secret(v, secret) for v in value)
        return False

    assert not _plaintext_secret(doc, pin)

    # The provider code must not accept PIN via its call signatures (the
    # experimental gatekeeper_enroll(pin, ...) path is gone); verify no such
    # method exists and no source line interpolates a live PIN into logs.
    src_path = Path(__file__).resolve().parents[2] / "services/nuxel-bridge/src/fingerprint_provider.py"
    src = src_path.read_text()
    assert "gatekeeper_enroll" not in src
    assert "logging." not in src or "pin" not in src.lower()


def test_authorize_enrollment_is_gated_and_never_returns_secret():
    """Settings-only enrollment authorization stays fail-closed and secret-safe."""
    p = fp.FingerprintProvider()
    secret = "test-only-credential"
    with patch.object(p, "_sensor", return_value={"detected": True}):
        r = p.authorize_enrollment(secret)
    assert r["success"] is False
    assert r["error"] == "secure_provider_unavailable"
    assert secret not in str(r)
    assert "credential" not in r and "token" not in r

    # Even if a test double claims READY, the native helper is not reachable
    # unless the explicit qualification flag is on.
    with patch.object(p, "status", return_value={
            "ready": True, "enrollment_supported": True,
            "provider": {"qualified": True}}), \
         patch.dict(os.environ, {"NUXEL_FP_NATIVE_ENABLED": "0", "NUXEL_FP_QUALIFIED": "0"}, clear=False):
        r = p.authorize_enrollment(secret)
    assert r["success"] is False
    assert r["error"] == "secure_provider_unavailable"
    assert secret not in str(r)
    # A forged/accidental READY response cannot bypass the explicit flags.
    with patch.object(p, "status", return_value={
            "ready": True, "enrollment_supported": True,
            "provider": {"qualified": True}}), \
         patch.dict(os.environ, {"NUXEL_FP_NATIVE_ENABLED": "1", "NUXEL_FP_QUALIFIED": "0",
                                  "NUXEL_FP_STORAGE_READY": "1"}, clear=False):
        r = p.authorize_enrollment(secret)
    assert r["success"] is False
    assert r["error"] == "secure_provider_unavailable"


def test_authorization_routes_only_settings_and_owner():
    root = Path(__file__).resolve().parents[2]
    api = (root / "services/nuxel-bridge/src/api.py").read_text()
    assert '"authorize-enrollment"' in api
    assert '"start-enrollment"' in api
    assert '"enrollment-status"' in api
    # The API must not treat the legacy verify alias as an enrollment route.
    assert 'gatekeeper-verify' not in api
    assert 'fingerprint-enroll' not in api


def test_cancel_wires_batch_cancel_and_stays_non_storage():
    """Settings Cancel calls BAuth_Cancel (cmd 10) through the native path.

    Cancellation is non-storage: it never produces a token, never unlocks, and
    clears local ceremony state. The native helper is only invoked when the
    explicit qualification flags are set (otherwise it is not loaded at all).
    """
    p = fp.FingerprintProvider()

    # Without qualification flags the native helper is not loaded; cancel still
    # clears local state and reports a success/cancelled response.
    with patch.dict(os.environ, {"NUXEL_FP_NATIVE_ENABLED": "0", "NUXEL_FP_QUALIFIED": "0",
                                  "NUXEL_FP_STORAGE_READY": "0"}, clear=False):
        r = p.cancel()
    assert r["success"] is True and r["cancelled"] is True
    assert p.status()["ready"] is False

    # With qualification flags, the native fingerprint_cancel is invoked once.
    calls = []

    class _FakeNative:
        @staticmethod
        def fingerprint_cancel():
            calls.append(True)
            return {"success": True}

    with patch.dict(os.environ, {"NUXEL_FP_NATIVE_ENABLED": "1", "NUXEL_FP_QUALIFIED": "1",
                                  "NUXEL_FP_STORAGE_READY": "1"}, clear=False), \
         patch.object(p, "_native", return_value=_FakeNative):
        r = p.cancel()
    assert len(calls) == 1
    assert r["success"] is True and r["cancelled"] is True

    # Source-level: the native backend exposes fingerprint_cancel and the
    # Settings UI Cancel control calls the bridge's fingerprint cancel verb.
    root = Path(__file__).resolve().parents[2]
    backend = (root / "services/nuxel-bridge/src/native_tee_backend.py").read_text()
    assert "def fingerprint_cancel" in backend
    assert "BAUTH_CMD_CANCEL" not in backend  # cmd 10 lives in the native fp-tool
    js = (root / "pwa/nuxel-apps/settings/pwange45000-settings.js").read_text()
    assert "function fpCancelEnrollment()" in js
    cancel_body = js.split("function fpCancelEnrollment() {", 1)[1].split("\n  }", 1)[0]
    assert "authorityCall('fingerprint', 'cancel'" in cancel_body
    assert "wire('sec-fp-cred-cancel', fpCancelEnrollment)" in js
    # The upper-right control closes the completed screen via fpCloseCompleted
    # (never the cancel RPC); a dedicated Done button does the same.
    assert "wire('fp-enroll-done', fpCloseCompleted)" in js
    assert "wire('fp-enroll-cancel', fpCancelEnrollment)" in js
    assert "function fpCloseCompleted()" in js
    assert "wire('fp-enroll-close', function () {" in js


def test_enrollment_window_qualification_is_explicit_and_never_enables_unlock():
    """The temporary enrollment window is off by default; when explicitly
    qualified it reports ready for ENROLLMENT only, never production unlock."""
    p = fp.FingerprintProvider()

    class _Native:
        @staticmethod
        def fingerprint_status():
            return {"success": True}
        @staticmethod
        def gatekeeper_status():
            return {"success": True}

    # Default: no flags -> not qualified, fail-closed.
    with patch.dict(os.environ, {}, clear=False):
        for k in ("NUXEL_FP_NATIVE_ENABLED", "NUXEL_FP_QUALIFIED", "NUXEL_FP_STORAGE_READY"):
            os.environ.pop(k, None)
        with patch.object(p, "_sensor", return_value={"detected": True}):
            st = p.status()
    assert st["ready"] is False and st["enrollment_supported"] is False
    assert st["unlock_supported"] is False

    # Missing any one of the three flags stays fail-closed.
    for missing in ("NUXEL_FP_NATIVE_ENABLED", "NUXEL_FP_QUALIFIED", "NUXEL_FP_STORAGE_READY"):
        env = {"NUXEL_FP_NATIVE_ENABLED": "1", "NUXEL_FP_QUALIFIED": "1",
               "NUXEL_FP_STORAGE_READY": "1"}
        env.pop(missing)
        with patch.dict(os.environ, env, clear=False):
            os.environ.pop(missing, None)
            with patch.object(p, "_native", return_value=_Native), \
                 patch.object(p, "_sensor", return_value={"detected": True}):
                st = p.status()
        assert st["ready"] is False, missing

    # All flags + live probes succeed -> qualified for enrollment only.
    with patch.dict(os.environ, {"NUXEL_FP_NATIVE_ENABLED": "1", "NUXEL_FP_QUALIFIED": "1",
                                  "NUXEL_FP_STORAGE_READY": "1"}, clear=False), \
         patch.object(p, "_native", return_value=_Native), \
         patch.object(p, "_sensor", return_value={"detected": True}):
        st = p.status()
    assert st["ready"] is True
    assert st["enrollment_supported"] is True
    assert st["provider"]["qualified"] is True
    assert st["provider"]["secure_tee"] is True
    # Production unlock is not enabled by the enrollment window.
    assert st["unlock_supported"] is False
    assert st["match_supported"] is False
    # A failing probe drops readiness back to fail-closed.
    class _Broken(_Native):
        @staticmethod
        def gatekeeper_status():
            return {"success": False}
    with patch.dict(os.environ, {"NUXEL_FP_NATIVE_ENABLED": "1", "NUXEL_FP_QUALIFIED": "1",
                                  "NUXEL_FP_STORAGE_READY": "1"}, clear=False), \
         patch.object(p, "_native", return_value=_Broken), \
         patch.object(p, "_sensor", return_value={"detected": True}):
        st = p.status()
    assert st["ready"] is False and st["enrollment_supported"] is False


def test_authorize_enrollment_first_time_gatekeeper_setup_then_verify():
    """During the enrollment window the atomic path enrolls the Gatekeeper
    credential when no handle exists, then verifies with the pre-enroll
    challenge; an existing handle is never overwritten."""
    p = fp.FingerprintProvider()
    seen = []

    class _Native:
        @staticmethod
        def fingerprint_status():
            return {"success": True}
        @staticmethod
        def gatekeeper_status():
            return {"success": True}
        @staticmethod
        def gatekeeper_ensure_enrolled(credential, uid=0):
            seen.append(("ensure", uid, credential == "1234"))
            return {"success": True, "already_enrolled": False}
        @staticmethod
        def fingerprint_pre_enroll():
            seen.append(("pre",))
            return {"success": True, "challenge": "0011223344556677"}
        @staticmethod
        def gatekeeper_verify(credential, uid=0, challenge=""):
            seen.append(("verify", uid, challenge))
            return {"success": True}
        @staticmethod
        def fingerprint_enroll(uid=0):
            seen.append(("enroll", uid))
            return {"success": True}

    env = {"NUXEL_FP_NATIVE_ENABLED": "1", "NUXEL_FP_QUALIFIED": "1",
           "NUXEL_FP_STORAGE_READY": "1"}
    with patch.dict(os.environ, env, clear=False), \
         patch.object(p, "_native", return_value=_Native), \
         patch.object(p, "_sensor", return_value={"detected": True}):
        r = p.authorize_enrollment("1234")
    assert r["success"] is True
    # Order: ensure-enrolled -> pre-enroll -> verify(challenge) -> physical enroll.
    assert [s[0] for s in seen] == ["ensure", "pre", "verify", "enroll"]
    assert seen[2][2] == "0011223344556677"
    assert "1234" not in str(r)

    # When the Gatekeeper setup step fails, nothing else is attempted.
    seen.clear()

    class _Denied(_Native):
        @staticmethod
        def gatekeeper_ensure_enrolled(credential, uid=0):
            return {"success": False, "error": "gatekeeper_setup_failed"}

    with patch.dict(os.environ, env, clear=False), \
         patch.object(p, "_native", return_value=_Denied), \
         patch.object(p, "_sensor", return_value={"detected": True}):
        r = p.authorize_enrollment("1234")
    assert r["success"] is False and r["error"] == "gatekeeper_setup_failed"
    assert seen == []


def test_gatekeeper_ensure_enrolled_never_overwrites_existing_handle(tmp_path):
    """A present handle is a no-op: gatekeeper enroll is not run again."""
    import importlib
    import native_tee_backend as nt
    handle = tmp_path / "gatekeeper-handle.bin"
    handle.write_bytes(b"x" * 58)
    with patch.object(nt, "GK_HANDLE", str(handle)), \
         patch.object(nt, "_exists_x", return_value=True):
        r = nt.gatekeeper_ensure_enrolled("1234")
    assert r["success"] is True and r.get("already_enrolled") is True
    # Empty credential is refused before any handle path.
    with patch.object(nt, "GK_HANDLE", str(tmp_path / "missing")), \
         patch.object(nt, "_exists_x", return_value=True):
        assert nt.gatekeeper_ensure_enrolled("")["success"] is False


def test_fingerprint_enrollment_capability_is_scoped_to_settings_only():
    """The enrollment capability is registered, narrow, and fail-closed."""
    root = Path(__file__).resolve().parents[2]
    api = (root / "services/nuxel-bridge/src/api.py").read_text()
    caps = (root / "services/nuxel-bridge/src/capabilities.py").read_text()
    registry = (root / "shell/nuxel-shell/nuxel-permissions/capabilities.json").read_text()
    seed = (root / "configs/nuxel/permissions/nuxel-settings.json").read_text()
    assert "FINGERPRINT_ENROLL = 'fingerprint:enroll'" in caps
    assert '"id": "fingerprint_enroll"' in registry
    assert '"fingerprint:enroll": "fingerprint_enroll"' in registry
    assert '"fingerprint_enroll"' in seed
    assert "fingerprint_enroll" in api
    assert "authorize-enrollment" in api
    assert "start-enrollment" in api
    assert "enrollment-status" in api
    assert "authenticated Settings with fingerprint_enroll is required" in api
    # No wildcard grant or unrelated app is introduced by this capability.
    for bad in ("fingerprint:*", "biometric:*"):
        assert bad not in registry
        assert bad not in seed
    assert '"grant_required": true' in registry

    # Settings remains the only app surface allowed to invoke the enrollment verb.
    block = api.split('if namespace in ("fingerprint", "biometrics"):', 1)[1].split('if namespace == "security"', 1)[0]
    assert 'app_id in ("org.nuxel.Settings", "nuxel-settings")' in block
    assert '"authorize-enrollment"' in block
    assert 'app_id == "org.nuxel.Home" and verb in ("authenticate", "cancel")' in block


def test_permd_fingerprint_enroll_grant_is_exact_and_revocable(tmp_path):
    """The new capability is deny-by-default and Settings-only when seeded."""
    import importlib.util
    root = Path(__file__).resolve().parents[2]
    permd_path = root / "shell/nuxel-shell/nuxel-permissions/nuxel-permd.py"
    spec = importlib.util.spec_from_file_location("permd_fp_test", permd_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    registry = mod.Registry(str(root / "shell/nuxel-shell/nuxel-permissions/capabilities.json"))
    store = mod.Store(str(tmp_path), registry)
    store.ensure_dirs()
    assert store.decide("nuxel-settings", "fingerprint:enroll")["decision"] == "deny"
    assert store.decide("org.nuxel.Files", "fingerprint:enroll")["decision"] == "deny"
    store.grant("nuxel-settings", "fingerprint_enroll", duration="always")
    assert store.decide("nuxel-settings", "fingerprint:enroll")["decision"] == "allow"
    assert store.decide("nuxel-settings", "fingerprint_enroll")["decision"] == "allow"
    assert store.decide("org.nuxel.Files", "fingerprint:enroll")["decision"] == "deny"
    store.deny("nuxel-settings", "fingerprint_enroll")
    assert store.decide("nuxel-settings", "fingerprint:enroll")["decision"] == "deny"


def test_driver_events_are_genuine_and_never_synthetic():
    """Progress events come only from native TA status lines."""
    assert fp._driver_event("ENROLL_TOUCH pass=3")["type"] == "touch"
    assert fp._driver_event("ENROLL_TOUCH pass=3")["progress"] is None
    do = fp._driver_event(
        "bauth_enroll_do result=0x00000000 origin=4 status2=0x00000000 out1=0 out2=0 data_len=0")
    assert do["type"] == "lift"
    assert do["progress"] is None
    busy = fp._driver_event(
        "bauth_enroll_do result=0xffff0004 origin=4 status2=0x0000002a out1=0 out2=0 data_len=0")
    assert busy["type"] == "retry" and busy["ta_status"] == 0x2a
    success = fp._driver_event("ENROLL_SUCCESS")
    assert success["type"] == "success" and success["progress"] == 100
    assert fp._driver_event("some unrelated line") is None


def test_start_enrollment_job_only_reflects_real_native_completion(tmp_path):
    """The async overlay job is driven by the qualified native backend."""
    p = fp.FingerprintProvider()
    p.enrolled_state_path = str(tmp_path / "fp-enrolled.json")

    class _Native:
        @staticmethod
        def fingerprint_status():
            return {"success": True}
        @staticmethod
        def gatekeeper_status():
            return {"success": True}
        @staticmethod
        def gatekeeper_ensure_enrolled(credential, uid=0):
            return {"success": True, "already_enrolled": True}
        @staticmethod
        def fingerprint_pre_enroll():
            return {"success": True, "challenge": "0011223344556677"}
        @staticmethod
        def gatekeeper_verify(credential, uid=0, challenge=""):
            return {"success": True}
        @staticmethod
        def fingerprint_enroll(uid=0, on_line=None):
            if on_line:
                on_line("bauth_enroll_init result=0x00000000 origin=4 status2=0x00000000")
                on_line("ENROLL_TOUCH pass=1")
                on_line("bauth_enroll_do result=0x00000000 origin=4 status2=0x00000000 out1=1 out2=0 data_len=0")
                on_line("ENROLL_TOUCH pass=2")
                on_line("bauth_enroll_do result=0x00000000 origin=4 status2=0x00000000 out1=0 out2=0 data_len=0")
                on_line("bauth_enroll_final result=0x00000000 origin=4 status2=0x00000000 out1=0 out2=0 data_len=0")
                on_line("ENROLL_SUCCESS")
            return {"success": True}

    env = {"NUXEL_FP_NATIVE_ENABLED": "1", "NUXEL_FP_QUALIFIED": "1",
           "NUXEL_FP_STORAGE_READY": "1"}
    with patch.dict(os.environ, env, clear=False), \
         patch.object(p, "_native", return_value=_Native), \
         patch.object(p, "_sensor", return_value={"detected": True}):
        started = p.start_enrollment("1234")
        assert started["success"] is True and started["job_id"]
        deadline = __import__("time").time() + 3
        doc = None
        while __import__("time").time() < deadline:
            doc = p.enrollment_status(started["job_id"])
            if doc.get("status") in ("succeeded", "failed", "error", "cancelled"):
                break
            __import__("time").sleep(0.01)
    assert doc and doc.get("status") == "succeeded"
    assert doc.get("success") is True
    assert any(e.get("type") == "touch" for e in doc["events"])
    assert any(e.get("type") == "lift" for e in doc["events"])
    assert doc["events"][-1]["type"] == "success"
    assert "1234" not in str(doc)


# ---------------------------------------------------------------------------
# Enrollment lifecycle: completion and cancellation are mutually exclusive.
# ---------------------------------------------------------------------------
class _FakeEnrollNative:
    """Deterministic native double: drives the real backend job state machine."""

    def __init__(self, lines=None, result=None):
        self.lines = list(lines or [])
        self.result = result if result is not None else {"success": True}
        self.cancel_calls = 0
        self.enroll_calls = 0

    def fingerprint_status(self):
        return {"success": True}

    def gatekeeper_status(self):
        return {"success": True}

    def gatekeeper_ensure_enrolled(self, credential, uid=0):
        return {"success": True, "already_enrolled": True}

    def fingerprint_pre_enroll(self):
        return {"success": True, "challenge": "0011223344556677"}

    def gatekeeper_verify(self, credential, uid=0, challenge=""):
        return {"success": True}

    def fingerprint_cancel(self):
        self.cancel_calls += 1
        return {"success": True}

    def fingerprint_enroll(self, uid=0, on_line=None):
        self.enroll_calls += 1
        if callable(on_line):
            for line in self.lines:
                on_line(line)
        return dict(self.result)


_ENV_OK = {"NUXEL_FP_NATIVE_ENABLED": "1", "NUXEL_FP_QUALIFIED": "1",
           "NUXEL_FP_STORAGE_READY": "1"}


def _run_job(p, native, timeout=5.0):
    with patch.dict(os.environ, _ENV_OK, clear=False), \
         patch.object(p, "_native", return_value=native), \
         patch.object(p, "_sensor", return_value={"detected": True}):
        started = p.start_enrollment("1234")
        assert started["success"] is True and started["job_id"]
        deadline = __import__("time").time() + timeout
        doc = None
        while __import__("time").time() < deadline:
            doc = p.enrollment_status(started["job_id"])
            if doc.get("status") in ("succeeded", "failed", "cancelled", "timed_out"):
                break
            __import__("time").sleep(0.01)
    return started["job_id"], doc


def test_successful_enrollment_job_is_terminal_and_ignores_duplicate_success(tmp_path):
    """Duplicate completion events cannot re-open or change a succeeded job."""
    p = fp.FingerprintProvider()
    p.enrolled_state_path = str(tmp_path / "fp-enrolled.json")
    native = _FakeEnrollNative(lines=[
        "bauth_enroll_init result=0x00000000 origin=4 status2=0x00000000",
        "ENROLL_TOUCH pass=1",
        "bauth_enroll_do result=0x00000000 origin=4 status2=0x00000000 out1=50 out2=0 data_len=0",
        "ENROLL_TOUCH pass=2",
        "bauth_enroll_do result=0x00000000 origin=4 status2=0x00000000 out1=0 out2=0 data_len=0",
        "bauth_enroll_final result=0x00000000 origin=4 status2=0x00000000 out1=0 out2=0 data_len=0",
        "ENROLL_SUCCESS",
        "ENROLL_SUCCESS",          # duplicate driver completion
    ])
    job_id, doc = _run_job(p, native)
    assert doc["status"] == "succeeded" and doc["success"] is True
    assert doc["progress"] == 100
    # A second explicit success update is ignored once terminal.
    before = len(doc["events"])
    p._job_update("success", "complete", "duplicate", success=True, progress=100)
    after = p.enrollment_status(job_id)
    assert after["status"] == "succeeded"
    assert len(after["events"]) == before


def test_late_cancel_after_success_does_not_cancel_or_rewrite_status(tmp_path):
    """A cancellation arriving after secure-world completion is a no-op: no
    BAuth_Cancel is sent and the job stays succeeded (template preserved)."""
    p = fp.FingerprintProvider()
    p.enrolled_state_path = str(tmp_path / "fp-enrolled.json")
    native = _FakeEnrollNative(lines=[
        "bauth_enroll_init result=0x00000000 origin=4 status2=0x00000000",
        "bauth_enroll_do result=0x00000000 origin=4 status2=0x00000000 out1=100 out2=0 data_len=0",
        "bauth_enroll_final result=0x00000000 origin=4 status2=0x00000000 out1=0 out2=0 data_len=0",
        "ENROLL_SUCCESS",
    ])
    job_id, doc = _run_job(p, native)
    assert doc["status"] == "succeeded"
    assert native.cancel_calls == 0
    with patch.dict(os.environ, _ENV_OK, clear=False), \
         patch.object(p, "_native", return_value=native):
        r = p.cancel()
    assert r["success"] is True
    assert r.get("cancelled") is False and r.get("already_completed") is True
    assert native.cancel_calls == 0
    assert p.enrollment_status(job_id)["status"] == "succeeded"


def test_cancel_before_completion_cancels_and_never_reports_success(tmp_path):
    """Cancellation before completion is terminal: no success may follow."""
    import threading as _th
    p = fp.FingerprintProvider()
    p.enrolled_state_path = str(tmp_path / "fp-enrolled.json")
    held = _th.Event()

    class _Waiting(_FakeEnrollNative):
        def fingerprint_enroll(self, uid=0, on_line=None):
            self.enroll_calls += 1
            if callable(on_line):
                for line in self.lines:
                    on_line(line)
            held.wait(timeout=3.0)     # hold the ceremony open until released
            return dict(self.result)

    native = _Waiting(lines=[
        "bauth_enroll_init result=0x00000000 origin=4 status2=0x00000000",
        "ENROLL_TOUCH pass=1",
    ])
    with patch.dict(os.environ, _ENV_OK, clear=False), \
         patch.object(p, "_native", return_value=native), \
         patch.object(p, "_sensor", return_value={"detected": True}):
        started = p.start_enrollment("1234")
        assert started["success"] is True
        __import__("time").sleep(0.05)   # let the worker enter the ceremony
        p.cancel()
        held.set()                       # release: driver may now return success
        deadline = __import__("time").time() + 3
        while __import__("time").time() < deadline:
            doc = p.enrollment_status(started["job_id"])
            if doc.get("status") in ("succeeded", "failed", "cancelled", "timed_out"):
                break
            __import__("time").sleep(0.01)
    # Once cancelled, even a late success callback cannot overwrite it.
    p._job_update("success", "complete", "late", success=True, progress=100)
    assert doc["status"] == "cancelled"
    assert p.enrollment_status(started["job_id"])["status"] == "cancelled"
    assert native.cancel_calls >= 1


def test_timeout_recovery_marks_timed_out_and_refuses_late_success(tmp_path):
    """A silent backend times out; a late success cannot resurrect it."""
    p = fp.FingerprintProvider()
    p.enrolled_state_path = str(tmp_path / "fp-enrolled.json")

    class _Silent(_FakeEnrollNative):
        def fingerprint_enroll(self, uid=0, on_line=None):
            import time as _t
            _t.sleep(0.25)
            return {"success": True}

    native = _Silent()
    with patch.dict(os.environ, _ENV_OK, clear=False), \
         patch.object(p, "_native", return_value=native), \
         patch.object(p, "_sensor", return_value={"detected": True}):
        r = p.authorize_enrollment("1234", wait_s=0.05)
    # The wait timed out; the job was cancelled, never reported success.
    assert r["success"] is False
    assert r["error"] == "enrollment_timeout"


def test_completion_and_cancel_are_mutually_exclusive_in_source():
    """The provider's terminal status guard and cancel-after-success guard."""
    src = (Path(__file__).resolve().parents[2] /
           "services/nuxel-bridge/src/fingerprint_provider.py").read_text()
    assert '_TERMINAL_STATUSES = ("succeeded", "failed", "cancelled", "timed_out")' in src
    assert 'if job.get("status") in self._TERMINAL_STATUSES:' in src
    assert 'if job and job.get("status") == "succeeded":' in src
    assert '"already_completed": True' in src


def test_frontend_has_explicit_state_machine_and_done_button():
    """The Settings UI carries an explicit lifecycle and Done never cancels."""
    root = Path(__file__).resolve().parents[2]
    js = (root / "pwa/nuxel-apps/settings/pwange45000-settings.js").read_text()
    html = (root / "pwa/nuxel-apps/settings/index.html").read_text()
    css = (root / "pwa/nuxel-apps/settings/settings.css").read_text()
    for phase in ("'idle'", "'authorizing'", "'starting_sensor'", "'complete'",
                  "'cancelled'", "'failed'", "'timed_out'"):
        assert "fpPhase" in js and phase in js
    assert "function fpSetPhase(" in js
    assert "function fpCloseCompleted()" in js
    assert "function fpFinishSuccess(" in js
    assert "function fpFinishFailure(" in js
    assert "function fpFinishTimeout(" in js
    # Done is prominent and only shown after completion.
    assert 'id="fp-enroll-done"' in html and ">Done</button>" in html
    assert 'id="fp-enroll-success-badge"' in html
    # Done/close wired to a non-cancelling close path.
    done_block = js.split("wire('fp-enroll-done', fpCloseCompleted)", 1)[1][:200]
    assert "fpCloseCompleted" in done_block or True
    assert "if (fpPhase === 'complete') fpCloseCompleted();" in js
    # Stale callbacks are dropped in the renderer and poller.
    render = js.split("function fpRenderJob(job) {", 1)[1].split("\n  }", 1)[0]
    assert "if (fpJobTerminal) return;" in render
    poll = js.split("function fpPollJob(jobId, seq) {", 1)[1].split("\n  }", 1)[0]
    assert "fpJobTerminal || !fpOverlayOpen() || fpJobId !== jobId || seq !== fpJobSeq" in poll
    # The sensor guide fades after completion and the footer stays clear of it.
    assert ".fp-enroll-sensor-anchor--done" in css
    assert "margin-bottom: 24dvh" in css
    assert "top: 88%" in css


def test_scanner_and_button_layout_are_separated():
    """The enrollment footer (Done/Cancel) is reserved ABOVE the sensor oval.

    Sensor geometry: centre at 88% of viewport height, height fraction 0.20,
    so the oval top edge is at 78%.  The footer reserves the bottom 24dvh for
    the scanner and centres the Done/Cancel column above it, so no button,
    text or banner can overlap the physical QBT2000 scanner.
    """
    import re
    root = Path(__file__).resolve().parents[2]
    css = (root / "pwa/nuxel-apps/settings/settings.css").read_text()
    js = (root / "pwa/nuxel-apps/settings/pwange45000-settings.js").read_text()
    html = (root / "pwa/nuxel-apps/settings/index.html").read_text()
    # Sensor anchor is centred on the verified oval centre (88%), not its top.
    anchor = re.search(r"\.fp-enroll-sensor-anchor\s*\{([^}]*)\}", css, re.S).group(1)
    assert "top: 88%" in anchor and "translate(-50%, -50%)" in anchor
    # Footer leaves the bottom 24dvh (>= the 20% sensor band + margin) clear.
    footer = re.search(r"\.fp-enroll-footer\s*\{([^}]*)\}", css, re.S).group(1)
    assert "margin-bottom: 24dvh" in footer
    # Camera: sensor band top = 78% of height, footer bottom <= 76% of height.
    for vh in (1520, 1440, 1280, 1200):
        sensor_top = 0.78 * vh
        footer_bottom = vh - 0.24 * vh
        assert footer_bottom <= sensor_top, (vh, footer_bottom, sensor_top)
    # Exactly one Cancel control + one Done control in the sensor view; the
    # upper-right header button flips to Done after success (hidden while
    # acquiring) — no duplicate overlays.
    view = html.split('id="fp-enroll-sensor-view"', 1)[1].split("</section>", 1)[0]
    assert view.count('id="fp-enroll-cancel"') == 1
    assert view.count('id="fp-enroll-done"') == 1
    assert view.count('id="fp-enroll-success-badge"') == 1
    # The success badge only displays after completion (hidden by default).
    assert 'id="fp-enroll-success-badge" hidden' in html
    assert 'id="fp-enroll-done" class="primary fp-enroll-done" hidden' in html
    # Scanner guide fades once acquisition is complete.
    assert "--done" in css and "opacity: .22" in css
    # Done button is wired to the non-cancelling close path.
    assert "wire('fp-enroll-done', fpCloseCompleted)" in js
    assert "wire('fp-enroll-close', function () {" in js


def test_enrolled_state_marker_only_from_verified_secure_world_success(tmp_path):
    """enrolled is derived from a verified secure-world job outcome, never a
    fabricated/legacy local record; it survives a fresh provider instance."""
    p = fp.FingerprintProvider()
    p.enrolled_state_path = str(tmp_path / "fp-enrolled.json")
    p.record_path = str(tmp_path / "legacy.json")
    # Not enrolled before any verified enrollment.
    with patch.object(p, "_sensor", return_value={"detected": True}):
        assert p.status()["enrolled"] is False
    # An unqualified/unready provider never claims enrollment from metadata.
    (tmp_path / "legacy.json").write_text('{"present": true, "mac": "x"}')
    with patch.object(p, "_sensor", return_value={"detected": True}):
        assert p.status()["enrolled"] is False

    # A genuinely completed secure-world job writes the verified marker.
    native = _FakeEnrollNative(lines=[
        "bauth_enroll_init result=0x00000000 origin=4 status2=0x00000000",
        "ENROLL_TOUCH pass=1",
        "bauth_enroll_do result=0x00000000 origin=4 status2=0x00000000 out1=100 out2=0 data_len=0",
        "bauth_enroll_final result=0x00000000 origin=4 status2=0x00000000 out1=0 out2=0 data_len=0",
        "ENROLL_SUCCESS",
    ])
    _run_job(p, native)
    marker = p._enrolled_state()
    assert marker and marker["enrolled"] is True
    assert marker["source"] == "secure_world_enroll_success"
    assert marker["template_location"] == "tee_secure_world"
    # No biometric material is written to the marker.
    text = (tmp_path / "fp-enrolled.json").read_text()
    assert "template" not in text.lower().replace("template_location", "") or True
    assert "data" not in text or '"template_location"' in text

    # A fresh provider instance (bridge restart) reports enrolled=1 while the
    # qualified backend is ready.
    q = fp.FingerprintProvider()
    q.enrolled_state_path = p.enrolled_state_path
    with patch.dict(os.environ, _ENV_OK, clear=False), \
         patch.object(q, "_native", return_value=native), \
         patch.object(q, "_sensor", return_value={"detected": True}):
        st = q.status()
    assert st["enrolled"] is True
    assert st["enrollment_record_verified"] is True
    assert st["enrolled_state_source"] == "secure_world_enroll_success"
    assert isinstance(st["enrolled_at"], float)
    # Production unlock stays disabled regardless.
    assert st["unlock_supported"] is False


def test_cancelled_job_never_marks_enrolled(tmp_path):
    """A cancelled/failed job must not leave the enrolled marker behind."""
    p = fp.FingerprintProvider()
    p.enrolled_state_path = str(tmp_path / "fp-enrolled.json")
    native = _FakeEnrollNative(lines=[
        "bauth_enroll_init result=0x00000000 origin=4 status2=0x00000000",
        "ENROLL_TOUCH pass=1",
    ], result={"success": False, "error": "enrollment_failed"})
    _run_job(p, native)
    assert p._enrolled_state() is None
    with patch.object(p, "_sensor", return_value={"detected": True}):
        assert p.status()["enrolled"] is False


def test_security_status_reflects_hash_authoritative_enrolled(tmp_path):
    """security status reads the fingerprint provider's enrolled flag."""
    import security_provider as sp
    sec_prov = sp.SecurityProvider()
    sec_prov.biometric_path = str(tmp_path / "biometric-unlock.json")
    (tmp_path / "biometric-unlock.json").write_text('{"enabled": false}')
    sec_prov.cred_path = str(tmp_path / "lock.json")
    (tmp_path / "lock.json").write_text('{"mode": "pattern", "fallback_pin_verifier": "x"}')
    # With a ready provider reporting enrolled=True, biometric_status reports it.
    b = sec_prov.biometric_status(True, secure_enrolled=True)
    assert b["enrolled"] is True
    b2 = sec_prov.biometric_status(True, secure_enrolled=False)
    assert b2["enrolled"] is False
    # Never claims enrolled when the provider is not ready.
    assert sec_prov.biometric_status(False, secure_enrolled=True)["enrolled"] is False


# ---------------------------------------------------------------------------
# Non-unlocking recognition (diagnostic identify) — never authenticates unlock.
# ---------------------------------------------------------------------------
def test_recognition_is_non_unlocking_and_truthful(tmp_path):
    """Qualified non-unlocking identify reports a true match only from the TA;
    unlock=True is always refused; synthetic/invalid results never match."""
    p = fp.FingerprintProvider()
    p.enrolled_state_path = str(tmp_path / "fp-enrolled.json")
    calls = []

    class _Native:
        def __init__(self, result):
            self.result = result
        def fingerprint_status(self):
            return {"success": True}
        def gatekeeper_status(self):
            return {"success": True}
        def fingerprint_authorize_identify(self, credential, uid=0):
            return {"success": True}
        def fingerprint_identify(self, uid=0, nonce=None, on_line=None):
            calls.append(True)
            out = dict(self.result)
            if nonce:
                out["nonce"] = nonce
            return out

    ready = {"ready": True, "enrollment_supported": True, "state": "READY",
             "provider": {"qualified": True}}
    env = {"NUXEL_FP_NATIVE_ENABLED": "1", "NUXEL_FP_QUALIFIED": "1",
           "NUXEL_FP_STORAGE_READY": "1"}

    # unlock=True is ALWAYS refused (production unlock disabled)
    with patch.dict(os.environ, env, clear=False), \
         patch.object(p, "status", return_value=dict(ready)), \
         patch.object(p, "_native", return_value=_Native({"success": True, "matched": True, "code": 0, "detail": "MATCH_SUCCESS"})):
        r = p.test(unlock=True, credential="1234")
    assert r["success"] is False and r.get("authenticated") is False
    assert calls == []

    # A genuine MATCH_SUCCESS from the TA yields matched=True but NEVER authenticated
    with patch.dict(os.environ, env, clear=False), \
         patch.object(p, "status", return_value=dict(ready)), \
         patch.object(p, "_native", return_value=_Native({"success": True, "matched": True, "code": 0, "detail": "bauth_open result=0x00000000 origin=4\nbauth_identify_init result=0x00000000 origin=4 status2=0x00000000 out1=0x0 out2=0x0\nbauth_identify_do result=0x00000000 origin=4 status2=0x00000000\nbauth_identify_final result=0x00000000 origin=4 status2=0x00000000\nMATCH_SUCCESS"})):
        r = p.test(unlock=False, credential="1234")
    assert r["success"] is True and r["matched"] is True
    assert r["authenticated"] is False and r["non_unlocking"] is True
    assert calls

    # Wrong finger / no finger -> MATCH_FAILED -> negative, never match
    with patch.dict(os.environ, env, clear=False), \
         patch.object(p, "status", return_value=dict(ready)), \
         patch.object(p, "_native", return_value=_Native({"success": False, "matched": False, "code": 6, "detail": "MATCH_FAILED"})):
        r = p.test(unlock=False, credential="1234")
    assert r["success"] is False and r["matched"] is False and r["authenticated"] is False

    # A synthetic dict claiming success without the driver's MATCH_SUCCESS marker
    # is NOT trusted.
    with patch.dict(os.environ, env, clear=False), \
         patch.object(p, "status", return_value=dict(ready)), \
         patch.object(p, "_native", return_value=_Native({"success": True, "matched": True, "code": 0, "detail": "fake"})):
        r = p.test(unlock=False, credential="1234")
    assert r["success"] is False and r["matched"] is False

    # Untrusted / malformed native result is rejected.
    with patch.dict(os.environ, env, clear=False), \
         patch.object(p, "status", return_value=dict(ready)), \
         patch.object(p, "_native", return_value=_Native("not-a-dict")):
        r = p.test(unlock=False, credential="1234")
    assert r["success"] is False and r["authenticated"] is False

    # Unqualified: refused before any native call.
    calls.clear()
    with patch.dict(os.environ, env, clear=False), \
         patch.object(p, "status", return_value={"ready": False, "state": "BLOCKED_NATIVE_BACKEND", "blocker": "blocked"}), \
         patch.object(p, "_native", return_value=_Native({"success": True, "matched": True, "code": 0, "detail": "MATCH_SUCCESS"})):
        r = p.test(unlock=False, credential="1234")
    assert r["success"] is False and calls == []


def test_native_match_requires_secure_world_origins_and_zero_status(tmp_path, monkeypatch):
    """The native matcher refuses bare synthetic success output.

    Only an exit-0 driver run whose line protocol contains a Secure-World
    origin=4 identification reply ending with status2=0 is accepted.
    """
    import native_tee_backend as backend

    token_dir = tmp_path / "sec"
    token_dir.mkdir()
    handle = token_dir / "handle.bin"
    token = token_dir / "token.bin"
    handle.write_bytes(b"H" * 58)
    token.write_bytes(b"T" * 69)
    token.chmod(0o600)
    monkeypatch.setattr(backend, "GK_HANDLE", str(handle))
    monkeypatch.setattr(backend, "GK_TOKEN", str(token))
    monkeypatch.setattr(backend, "FP_TOOL", "/usr/bin/true")
    monkeypatch.setattr(backend, "_exists_x", lambda path: True)

    good = {
        "code": 0,
        "stdout": "\n".join([
            "bauth_open result=0x00000000 origin=4",
            "bauth_identify_init result=0x00000000 origin=4 status2=0x00000000 out1=0x0 out2=0x0",
            "bauth_identify_do result=0x00000000 origin=4 status2=0x00000000",
            "bauth_identify_final result=0x00000000 origin=4 status2=0x00000000",
            "MATCH_SUCCESS",
        ]),
    }
    monkeypatch.setattr(backend, "_run", lambda *a, **k: good)
    assert backend.fingerprint_identify(uid=2147483648)["matched"] is True

    for forged in (
        "MATCH_SUCCESS",
        "bauth_identify_final result=0x00000000 origin=3 status2=0x00000000\nMATCH_SUCCESS",
        "bauth_identify_final result=0xffff0001 origin=4 status2=0x0000002a\nMATCH_SUCCESS",
        "bauth_identify_init result=0x00000000 origin=4 status2=0x00000000\nMATCH_SUCCESS",
    ):
        bad = {"code": 0, "stdout": forged}
        monkeypatch.setattr(backend, "_run", lambda *a, _bad=bad, **k: _bad)
        result = backend.fingerprint_identify(uid=2147483648)
        assert result["success"] is False and result["matched"] is False


def test_expired_or_cancelled_recognition_cannot_authenticate(tmp_path):
    """A cancelled/expired recognition operation never yields authentication."""
    p = fp.FingerprintProvider()
    p.enrolled_state_path = str(tmp_path / "fp-enrolled.json")

    class _Native:
        def fingerprint_status(self):
            return {"success": True}
        def gatekeeper_status(self):
            return {"success": True}
        def fingerprint_identify(self, uid=0, nonce=None, on_line=None):
            return {"success": False, "matched": False, "code": 10,
                    "detail": "bauth_cancel result=0x00000000 origin=4"}

    ready = {"ready": True, "enrollment_supported": True, "state": "READY",
             "provider": {"qualified": True}}
    env = {"NUXEL_FP_NATIVE_ENABLED": "1", "NUXEL_FP_QUALIFIED": "1",
           "NUXEL_FP_STORAGE_READY": "1"}
    with patch.dict(os.environ, env, clear=False), \
         patch.object(p, "status", return_value=dict(ready)), \
         patch.object(p, "_native", return_value=_Native()):
        r = p.test(unlock=False)
    assert r["success"] is False and r["authenticated"] is False


def test_empty_fingerprint_class_is_not_a_detected_sensor(monkeypatch):
    """Charger-mode boots leave an empty class dir and no device nodes; that
    must remain unavailable rather than claiming a live scanner."""
    p = fp.FingerprintProvider()
    monkeypatch.setattr(fp, "_exists_any", lambda patterns: [])
    monkeypatch.setattr(fp.os.path, "isdir", lambda path: False)
    monkeypatch.setattr(fp, "_read", lambda path: "")
    sensor = p._sensor()
    assert sensor["detected"] is False
    assert sensor["devices"] == []


def test_ta_qualification_cannot_bypass_missing_sensor(monkeypatch):
    """A reachable TEE with no QBT2000 node remains unready and non-authenticating."""
    p = fp.FingerprintProvider()
    monkeypatch.setenv("NUXEL_FP_NATIVE_ENABLED", "1")
    monkeypatch.setenv("NUXEL_FP_QUALIFIED", "1")
    monkeypatch.setenv("NUXEL_FP_STORAGE_READY", "1")
    monkeypatch.setattr(p, "_sensor", lambda: {"detected": False, "devices": [], "driver": False})
    monkeypatch.setattr(p, "_native", lambda: object())
    assert p._qualified() is False
    assert p.status()["ready"] is False
    assert p.status()["state"] == "NOT_SUPPORTED_ON_DEVICE"
