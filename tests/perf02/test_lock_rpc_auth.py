"""PERF-02: the native host lock helper authenticates at the G0 token boundary.

``nuxel-security-lock-rpc`` persists a lock when a GTK/Flatpak window covers
Home.  The loopback origin is not proof of identity: on a shipped image the
bridge's ``_verify_auth`` answers 401 to a token-less RPC, so the old helper
silently dropped the lock.  This pins that the helper must mint a Home-scoped
token through the device launcher secret (the same authenticated path as
``nuxel-security-state-rpc``) and must never invent a lock on a refused answer.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOCK_RPC = (ROOT / "tools/s10plus/a45/nuxel-security-lock-rpc").read_text()
STATE_RPC = (ROOT / "tools/s10plus/a45/nuxel-security-state-rpc").read_text()


def test_lock_rpc_mints_launcher_bound_token():
    # The authenticated app-token exchange, mirroring the state publisher.
    assert "keyring-launcher.secret" in LOCK_RPC
    assert "api/v1/auth/app-token" in LOCK_RPC
    assert "X-Nuxel-Launcher-Secret" in LOCK_RPC
    assert "Authorization" in LOCK_RPC
    assert 'Bearer ' in LOCK_RPC


def test_lock_rpc_never_self_bootstraps_and_stays_loopback():
    # A self-bootstrap token (POST /api/v1/auth/token) claims an id without the
    # launcher proof and is insufficient for the native host path.
    assert "/api/v1/auth/token" not in LOCK_RPC
    assert "http://127.0.0.1:8080/api/v1/rpc" in LOCK_RPC


def test_lock_rpc_requires_confirmed_lock_not_just_not_false():
    # A successful RPC must report success is True and locked is True, exactly
    # like the provider's lock() answer; `success is not False` used to accept
    # an absent/malformed reply as if the lock had been persisted.
    assert 'result.get("success") is True' in LOCK_RPC
    assert 'result.get("locked") is True' in LOCK_RPC
    assert 'is not False' not in LOCK_RPC


def test_lock_rpc_matches_state_rpc_auth_shape():
    # Both helpers use the identical, single-launcher-secret mint shape.
    assert "X-Nuxel-Launcher-Secret" in STATE_RPC
    assert "api/v1/auth/app-token" in STATE_RPC


if __name__ == "__main__":
    import sys
    failures = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"PASS {name}")
            except AssertionError as exc:
                failures += 1
                print(f"FAIL {name}: {exc}")
    sys.exit(1 if failures else 0)
