"""Trusted keypad entry on a pattern device (2026-11-30 lock-screen regression).

The phone is stored as `mode=pattern` with a separate PIN fallback (3838).
The lock surface shows the universal keypad (as a fallback and, on a cold
boot, when the status answer is late).  A pinned regression: a keypad attempt
of the CORRECT pin got `invalid_credential` ("Auth failure") because
`unlock(verify_as="pin")` only checked the fallback verifier.

`unlock(verify_as="pin")` now verifies the fallback PIN AND the pattern itself
(both are proof of ownership) and still never accepts a wrong secret.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "services" / "nuxel-bridge" / "src"

PIN = "3838"
PATTERN = "0-1-2-3"   # as drawn on the matrix


def _load_provider():
    if str(SRC) not in sys.path:
        sys.path.insert(0, str(SRC))
    spec = importlib.util.spec_from_file_location("security_provider_under_test",
                                                  SRC / "security_provider.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _fresh(tmp_path):
    mod = _load_provider()
    p = mod.SecurityProvider()
    p.cred_path = str(tmp_path / "lock.json")
    p.state_path = str(tmp_path / "lock-state.json")
    p.policy_path = str(tmp_path / "lock-policy.json")
    p.biometric_path = str(tmp_path / "biometric.json")
    # Pretend the (hardware) fingerprint probe is settled so status() is fast.
    p._fp_status_cache = (1e18, {"ready": False})
    p.ensure_state()
    return p


def _pattern_device(tmp_path):
    # A pattern device is created the way Settings creates one: PIN first (it
    # is the required fallback), then the pattern.
    p = _fresh(tmp_path)
    assert p.set_pin(PIN, PIN)["success"]
    assert p.set_pattern(PATTERN, PATTERN)["success"]
    return p


def _locked(p):
    p._write_state(True, "test")
    return p


def test_pattern_device_reports_pattern_and_pin_fallback(tmp_path):
    p = _pattern_device(tmp_path)
    st = p.status()
    assert st["mode"] == "pattern"
    assert st["pin_fallback_set"] is True
    assert st["pattern_set"] is True


def test_fallback_pin_unlocks_on_a_pattern_device(tmp_path):
    p = _locked(_pattern_device(tmp_path))
    res = p.unlock(PIN, verify_as="pin")
    assert res["success"] is True and res["unlocked"] is True
    assert p.status()["locked"] is False


def test_fallback_pin_unlocks_without_verify_as_too(tmp_path):
    p = _locked(_pattern_device(tmp_path))
    assert p.unlock(PIN)["success"] is True


def test_pattern_unlocks_through_the_same_provider(tmp_path):
    p = _locked(_pattern_device(tmp_path))
    assert p.unlock(PATTERN)["success"] is True


def test_keypad_entry_accepts_a_digits_pattern(tmp_path):
    # The exact "3838 PIN doesn't work even" case: a 4-digit pattern with NO
    # separate fallback PIN, entered on the keypad as those same digits.
    p = _fresh(tmp_path)
    # Build the stored verifier the way set_pattern does, without a PIN gate.
    import secrets
    mod = _load_provider()
    doc = p._credentials()
    doc["stored_pattern_salt"] = secrets.token_hex(16)
    doc["stored_pattern_verifier"] = mod._derive("0-1-2-3", doc["stored_pattern_salt"])
    doc["mode"] = "pattern"
    doc.pop("fallback_pin_verifier", None)
    doc.pop("fallback_pin_salt", None)
    p._save_credentials(doc)
    _locked(p)
    # 0-1-2-3 drawn and entered as digits must still verify as the pattern.
    res = p.unlock("0123", verify_as="pin")
    assert res["success"] is True, res
    _locked(p)
    assert p.unlock("9999", verify_as="pin")["success"] is False


def test_wrong_pin_stays_locked_on_a_pattern_device(tmp_path):
    p = _locked(_pattern_device(tmp_path))
    res = p.unlock("1472", verify_as="pin")
    assert res["success"] is False
    assert res["error"] == "invalid_credential"
    assert p.status()["locked"] is True
